"""Adaptador predictivo local simulando un endpoint de Amazon SageMaker.

Carga el modelo entrenado `backend/ml/modelo_comunitario.joblib` (GradientBoostingClassifier)
y expone `predecir_necesidades_barrio(contexto)` retornando probabilidades técnicas.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from ml.train_local_model import FEATURE_NAMES, MODEL_PATH, train_and_save_model

UMBRAL_ACTIVACION_PILAR = 0.45

_MODEL_CACHE: dict[str, Any] | None = None


def _get_model_artifact() -> dict[str, Any]:
    """Carga y cachea el artefacto del modelo; si no existe, lo entrena automáticamente."""
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE

    model_file = Path(MODEL_PATH)
    if not model_file.exists():
        _MODEL_CACHE = train_and_save_model()
    else:
        _MODEL_CACHE = joblib.load(model_file)
    return _MODEL_CACHE


def predecir_necesidades_barrio(contexto: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta inferencia ML sobre las variables del barrio y retorna JSON técnico.

    En producción AWS, este adaptador invocaría un endpoint real de SageMaker:
        import json, boto3
        sm_runtime = boto3.client("sagemaker-runtime", region_name="us-east-1")
        response = sm_runtime.invoke_endpoint(
            EndpointName="nexovecinal-predictivo-prod",
            ContentType="application/json",
            Body=json.dumps({"instances": [fila_ordenada]}),
        )
        payload = json.loads(response["Body"].read().decode("utf-8"))
    """
    inicio = time.perf_counter()
    artifact = _get_model_artifact()

    feature_names: list[str] = artifact.get("feature_names", FEATURE_NAMES)
    fila = {
        "temperatura": float(contexto.get("temperatura", 18.0)),
        "lluvia": int(bool(contexto.get("lluvia", 0))),
        "hora_del_dia": int(contexto.get("hora_del_dia", 17)),
        "dia_semana": int(contexto.get("dia_semana", 2)),
        "dias_sin_contacto_mayor": int(contexto.get("dias_sin_contacto_mayor", 2)),
        "cierre_comercio_proximo": int(bool(contexto.get("cierre_comercio_proximo", 0))),
        "solicitudes_abiertas": int(contexto.get("solicitudes_abiertas", 3)),
    }

    df_input = pd.DataFrame([[fila[col] for col in feature_names]], columns=feature_names)

    pillar_models = artifact["pillar_models"]
    prob_mayor = float(pillar_models["Cuidado Mayor"].predict_proba(df_input)[0, 1])
    prob_mesa = float(pillar_models["Mesa Compartida"].predict_proba(df_input)[0, 1])
    prob_manos = float(pillar_models["Manos del Barrio"].predict_proba(df_input)[0, 1])

    probabilidades = {
        "Cuidado Mayor": round(prob_mayor, 4),
        "Mesa Compartida": round(prob_mesa, 4),
        "Manos del Barrio": round(prob_manos, 4),
    }

    categoria_dominante = max(probabilidades, key=probabilidades.get)
    max_prob = max(probabilidades.values())
    mean_prob = sum(probabilidades.values()) / len(probabilidades)
    indice_prioridad_global = round((0.65 * max_prob + 0.35 * mean_prob) * 100.0, 1)

    pilares_activados = [
        pilar for pilar, prob in sorted(probabilidades.items(), key=lambda item: item[1], reverse=True)
        if prob >= UMBRAL_ACTIVACION_PILAR
    ]
    if not pilares_activados:
        pilares_activados = [categoria_dominante]

    latencia_ms = round((time.perf_counter() - inicio) * 1000.0, 2)

    return {
        "endpoint_simulado": "sagemaker-nexovecinal-gbdt-v1",
        "modelo": artifact.get("model_type", "GradientBoostingClassifier"),
        "latencia_ms": latencia_ms,
        "prob_asistencia_mayor": probabilidades["Cuidado Mayor"],
        "prob_excedente_alimentos": probabilidades["Mesa Compartida"],
        "prob_demanda_oficios": probabilidades["Manos del Barrio"],
        "indice_prioridad_global": indice_prioridad_global,
        "categoria_dominante": categoria_dominante,
        "umbral_activacion": UMBRAL_ACTIVACION_PILAR,
        "pilares_activados": pilares_activados,
        "input_features": fila,
        "metricas_modelo": artifact.get("metrics", {}),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
