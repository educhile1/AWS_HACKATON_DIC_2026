"""Integración opcional con Amazon Bedrock (Converse API) para `BEDROCK_MODE=live`.

Principio de diseño: el emparejamiento (voluntarios, distancias Haversine) siempre es
determinista y local. Bedrock solo *redacta* (resumen y mensajes) o *clasifica* texto libre, y
toda respuesta se valida; ante cualquier error se vuelve al motor local sin romper la API.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)

PILARES_VALIDOS = ("Cuidado Mayor", "Mesa Compartida", "Manos del Barrio")

SYSTEM_PROMPT = (
    "Eres NexoVecinal AI, un copiloto comunitario cálido, claro y práctico para vecinos sin "
    "conocimientos técnicos. Responde SIEMPRE y SOLO con un objeto JSON válido, sin texto extra."
)


def _modelo() -> str:
    return os.getenv("BEDROCK_MODEL_ID", "us.amazon.nova-lite-v1:0")


def _cliente() -> Any:
    """Crea el cliente `bedrock-runtime` (import perezoso para no exigir boto3 en modo local)."""
    import boto3  # noqa: WPS433

    return boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION", "us-east-1"))


def invocar_converse(system: str, prompt: str, max_tokens: int = 900, cliente: Any = None) -> str:
    """Llama a `converse` y devuelve el texto de la respuesta."""
    cli = cliente or _cliente()
    resp = cli.converse(
        modelId=_modelo(),
        system=[{"text": system}],
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        inferenceConfig={"maxTokens": max_tokens, "temperature": 0.3},
    )
    partes = resp["output"]["message"]["content"]
    return "".join(p.get("text", "") for p in partes)


def extraer_json(texto: str) -> dict[str, Any] | None:
    """Extrae el primer objeto JSON balanceado de un texto (tolera ```json ... ```)."""
    inicio = texto.find("{")
    if inicio < 0:
        return None
    profundidad = 0
    en_cadena = False
    escape = False
    for i in range(inicio, len(texto)):
        ch = texto[i]
        if en_cadena:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                en_cadena = False
            continue
        if ch == '"':
            en_cadena = True
        elif ch == "{":
            profundidad += 1
        elif ch == "}":
            profundidad -= 1
            if profundidad == 0:
                try:
                    data = json.loads(texto[inicio : i + 1])
                except json.JSONDecodeError:
                    return None
                return data if isinstance(data, dict) else None
    return None


def refinar_plan(
    prediccion: dict[str, Any],
    acciones: list[dict[str, Any]],
    resumen_local: str,
    cliente: Any = None,
) -> dict[str, Any] | None:
    """Pide a Bedrock un resumen y mensajes más naturales. Retorna `None` si algo falla."""
    try:
        resumen_acciones = [
            {
                "id": a["id"],
                "pilar": a["pilar"],
                "titulo": a["titulo"],
                "voluntario": (a.get("voluntario_asignado") or {}).get("nombre"),
                "distancia_m": (a.get("voluntario_asignado") or {}).get("distancia_metros"),
                "destinatario": (a.get("destinatario_o_comercio") or {}).get("nombre"),
                "mensaje_actual": a.get("mensaje_whatsapp", ""),
            }
            for a in acciones
            if not a.get("es_emergencia") and not a.get("sin_cobertura")
        ]
        if not resumen_acciones:
            return None

        prompt = (
            "Probabilidades del modelo predictivo (SageMaker):\n"
            f"{json.dumps({k: prediccion.get(k) for k in ('prob_asistencia_mayor', 'prob_excedente_alimentos', 'prob_demanda_oficios', 'categoria_dominante', 'indice_prioridad_global')}, ensure_ascii=False)}\n\n"
            f"Acciones propuestas (emparejamientos ya decididos, NO los cambies):\n{json.dumps(resumen_acciones, ensure_ascii=False)}\n\n"
            "Devuelve JSON con la forma exacta: "
            '{"resumen_ejecutivo": "<2 frases cálidas>", "mensajes": {"<id_accion>": "<mensaje breve de WhatsApp>"}}. '
            "Mantén nombres y distancias tal cual; máximo 280 caracteres por mensaje."
        )
        data = extraer_json(invocar_converse(SYSTEM_PROMPT, prompt, cliente=cliente))
        if not data:
            return None

        resumen = data.get("resumen_ejecutivo")
        mensajes = data.get("mensajes")
        if not isinstance(resumen, str) or not resumen.strip() or not isinstance(mensajes, dict):
            return None

        ids_validos = {a["id"] for a in resumen_acciones}
        mensajes_ok = {
            k: v.strip()[:400]
            for k, v in mensajes.items()
            if k in ids_validos and isinstance(v, str) and v.strip()
        }
        if not mensajes_ok:
            return None
        return {"resumen_ejecutivo": resumen.strip()[:600], "mensajes": mensajes_ok}
    except Exception:
        logger.exception("Error invocando Amazon Bedrock (%s) en refinar_plan", _modelo())
        return None


def clasificar_pilares(texto: str, cliente: Any = None) -> list[str] | None:
    """Clasifica un pedido libre en 1 o más pilares válidos. `None` si falla o es inválido."""
    try:
        prompt = (
            "Clasifica este pedido vecinal en uno o más pilares: "
            f"{', '.join(PILARES_VALIDOS)}.\nTexto: «{texto}»\n"
            'Responde JSON exacto: {"pilares": ["<pilar>", ...]}'
        )
        data = extraer_json(invocar_converse(SYSTEM_PROMPT, prompt, max_tokens=200, cliente=cliente))
        if not data or not isinstance(data.get("pilares"), list):
            return None
        pilares = [p for p in data["pilares"] if p in PILARES_VALIDOS]
        return list(dict.fromkeys(pilares)) or None
    except Exception:
        logger.exception("Error invocando Amazon Bedrock (%s) en clasificar_pilares", _modelo())
        return None
