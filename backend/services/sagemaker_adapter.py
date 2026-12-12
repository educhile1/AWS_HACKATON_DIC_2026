"""Adaptador predictivo simulando Amazon SageMaker (con soporte de endpoint real).

Prioridad de ejecución:
1. Si existe `SAGEMAKER_ENDPOINT_NAME`, invoca `sagemaker-runtime` vía `boto3`.
2. Si no está configurado o falla, intenta cargar de forma perezosa `modelo_comunitario.joblib`
   (solo en entorno local con dependencias ML instaladas; nunca escribe en `/var/task` de Lambda).
3. Si no hay artefacto ML local o faltan librerías pesadas, usa un respaldo heurístico
   determinista en Python puro y reporta `modo_ml: "live-fallback-heuristico"`.
"""

from __future__ import annotations

import json
import logging
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BACKEND_DIR / "ml" / "modelo_comunitario.joblib"
FEATURE_NAMES = [
    "temperatura",
    "lluvia",
    "hora_del_dia",
    "dia_semana",
    "dias_sin_contacto_mayor",
    "cierre_comercio_proximo",
    "solicitudes_abiertas",
]

UMBRAL_ACTIVACION_PILAR = 0.45
NOTA_DATOS_SINTETICOS = (
    "Métricas obtenidas sobre un dataset sintético de 2.500 registros generado con "
    "reglas conocidas. En producción se reentrena con datos históricos reales en Amazon SageMaker."
)

_MODEL_CACHE: dict[str, Any] | None = None


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x))))


def _predecir_heuristico(fila: dict[str, Any]) -> dict[str, float]:
    """Respaldo determinista en Python puro sin pandas/joblib/scikit-learn (ideal AWS Lambda)."""
    temp = float(fila["temperatura"])
    lluvia = int(fila["lluvia"])
    hora = int(fila["hora_del_dia"])
    dia = int(fila["dia_semana"])
    dias_sin = int(fila["dias_sin_contacto_mayor"])
    cierre = int(fila["cierre_comercio_proximo"])
    abiertas = int(fila["solicitudes_abiertas"])

    frio = max(0.0, (14.0 - temp) / 6.0)
    score_mayor = -1.1 + 1.35 * lluvia + 0.55 * dias_sin + 0.75 * frio + 0.12 * abiertas
    score_mesa = (
        -1.6
        + 2.45 * cierre
        + (1.2 if 18 <= hora <= 21 else -0.4)
        + 0.14 * abiertas
    )
    es_finde = 1 if dia >= 5 else 0
    score_manos = -0.85 + 1.45 * es_finde + 0.65 * lluvia + 0.22 * abiertas

    return {
        "Cuidado Mayor": round(min(0.99, max(0.01, _sigmoid(score_mayor))), 4),
        "Mesa Compartida": round(min(0.99, max(0.01, _sigmoid(score_mesa))), 4),
        "Manos del Barrio": round(min(0.99, max(0.01, _sigmoid(score_manos))), 4),
    }


def _es_entorno_solo_lectura(target_dir: Path) -> bool:
    """Detecta AWS Lambda (`/var/task`) o directorios sin permiso de escritura."""
    if os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        return True
    try:
        return not os.access(target_dir, os.W_OK)
    except OSError:
        return True


def _cargar_modelo_local() -> dict[str, Any] | None:
    """Carga perezosa de `modelo_comunitario.joblib`; retorna `None` si no es viable."""
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE

    try:
        import joblib  # noqa: WPS433

        if MODEL_PATH.exists():
            _MODEL_CACHE = joblib.load(MODEL_PATH)
            return _MODEL_CACHE

        if _es_entorno_solo_lectura(MODEL_PATH.parent):
            logger.info(
                "Entorno de solo lectura sin artefacto %s; se usará respaldo heurístico.",
                MODEL_PATH,
            )
            return None

        from ml.train_local_model import train_and_save_model  # noqa: WPS433

        _MODEL_CACHE = train_and_save_model()
        return _MODEL_CACHE
    except Exception:
        logger.warning(
            "No fue posible cargar el modelo local %s; usando respaldo heurístico.",
            MODEL_PATH,
            exc_info=True,
        )
        return None


def _invocar_endpoint_real(endpoint_name: str, fila: dict[str, Any]) -> dict[str, float] | None:
    """Llama a un endpoint real de SageMaker; registra y retorna `None` ante cualquier error."""
    try:
        import boto3  # noqa: WPS433

        sm_runtime = boto3.client("sagemaker-runtime", region_name=os.getenv("AWS_REGION", "us-east-1"))
        response = sm_runtime.invoke_endpoint(
            EndpointName=endpoint_name,
            ContentType="application/json",
            Body=json.dumps({"instances": [fila]}),
        )
        payload = json.loads(response["Body"].read().decode("utf-8"))
        return {
            "Cuidado Mayor": round(float(payload["prob_asistencia_mayor"]), 4),
            "Mesa Compartida": round(float(payload["prob_excedente_alimentos"]), 4),
            "Manos del Barrio": round(float(payload["prob_demanda_oficios"]), 4),
        }
    except Exception:
        logger.exception("Error invocando endpoint de Amazon SageMaker '%s'", endpoint_name)
        return None


def predecir_necesidades_barrio(contexto: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta inferencia ML sobre las variables del barrio y retorna JSON técnico."""
    inicio = time.perf_counter()

    fila = {
        "temperatura": float(contexto.get("temperatura", 18.0)),
        "lluvia": int(bool(contexto.get("lluvia", 0))),
        "hora_del_dia": int(contexto.get("hora_del_dia", 17)),
        "dia_semana": int(contexto.get("dia_semana", 2)),
        "dias_sin_contacto_mayor": int(contexto.get("dias_sin_contacto_mayor", 2)),
        "cierre_comercio_proximo": int(bool(contexto.get("cierre_comercio_proximo", 0))),
        "solicitudes_abiertas": int(contexto.get("solicitudes_abiertas", 3)),
    }

    endpoint_env = os.getenv("SAGEMAKER_ENDPOINT_NAME", "").strip()
    probabilidades = _invocar_endpoint_real(endpoint_env, fila) if endpoint_env else None
    artifact: dict[str, Any] | None = None
    modelo_usado = "Amazon SageMaker Endpoint"

    if probabilidades is not None:
        modo_ml = "live"
    else:
        artifact = _cargar_modelo_local()
        if artifact is not None:
            try:
                import pandas as pd  # noqa: WPS433

                feature_names: list[str] = artifact.get("feature_names", FEATURE_NAMES)
                df_input = pd.DataFrame(
                    [[fila[col] for col in feature_names]], columns=feature_names
                )
                pillar_models = artifact["pillar_models"]
                probabilidades = {
                    "Cuidado Mayor": round(
                        float(pillar_models["Cuidado Mayor"].predict_proba(df_input)[0, 1]), 4
                    ),
                    "Mesa Compartida": round(
                        float(pillar_models["Mesa Compartida"].predict_proba(df_input)[0, 1]), 4
                    ),
                    "Manos del Barrio": round(
                        float(pillar_models["Manos del Barrio"].predict_proba(df_input)[0, 1]), 4
                    ),
                }
                modo_ml = "live-fallback-local" if endpoint_env else "local"
                modelo_usado = artifact.get("model_type", "GradientBoostingClassifier")
            except Exception:
                logger.warning(
                    "Falló la inferencia local con joblib/pandas; usando respaldo heurístico.",
                    exc_info=True,
                )
                probabilidades = None

        if probabilidades is None:
            probabilidades = _predecir_heuristico(fila)
            modo_ml = "live-fallback-heuristico" if endpoint_env else "local-heuristico"
            modelo_usado = "HeuristicFallbackPython"

    categoria_dominante = max(probabilidades, key=probabilidades.get)
    max_prob = max(probabilidades.values())
    mean_prob = sum(probabilidades.values()) / len(probabilidades)
    indice_prioridad_global = round((0.65 * max_prob + 0.35 * mean_prob) * 100.0, 1)

    pilares_activados = [
        pilar
        for pilar, prob in sorted(probabilidades.items(), key=lambda item: item[1], reverse=True)
        if prob >= UMBRAL_ACTIVACION_PILAR
    ]
    if not pilares_activados:
        pilares_activados = [categoria_dominante]

    latencia_ms = round((time.perf_counter() - inicio) * 1000.0, 2)

    return {
        "endpoint_simulado": endpoint_env if modo_ml == "live" else "sagemaker-nexovecinal-gbdt-v1",
        "modo_ml": modo_ml,
        "modelo": modelo_usado,
        "latencia_ms": latencia_ms,
        "prob_asistencia_mayor": probabilidades["Cuidado Mayor"],
        "prob_excedente_alimentos": probabilidades["Mesa Compartida"],
        "prob_demanda_oficios": probabilidades["Manos del Barrio"],
        "indice_prioridad_global": indice_prioridad_global,
        "categoria_dominante": categoria_dominante,
        "umbral_activacion": UMBRAL_ACTIVACION_PILAR,
        "pilares_activados": pilares_activados,
        "input_features": fila,
        "datos_sinteticos": True,
        "nota_datos": NOTA_DATOS_SINTETICOS,
        "metricas_modelo": artifact.get("metrics", {}) if artifact else {},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
