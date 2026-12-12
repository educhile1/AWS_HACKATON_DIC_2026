"""Plan comunitario (SageMaker -> Bedrock) e interpretación de pedidos libres."""

from __future__ import annotations

import os
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from services.repository import calcular_distancia_metros

from services.bedrock.comun import (
    BEDROCK_MODE,
    _normalizar_texto,
    bedrock_live_activo,
    contar_coincidencias,
)
from services.bedrock import live as bedrock_live
from services.bedrock.emergencias import (
    detectar_emergencia,
)
from services.bedrock.tarjetas import (
    _construir_resumen_ejecutivo,
    _construir_tarjeta_cuidado_mayor,
    _construir_tarjetas_manos_barrio,
    _construir_tarjetas_mesa_compartida,
)


def generar_plan_comunitario(
    prediccion: dict[str, Any],
    estado_comunidad: dict[str, Any],
    contexto: dict[str, Any],
    punto_referencia: dict[str, Any] | None = None,
    radio_metros: int = 500,
) -> dict[str, Any]:
    """Traduce la predicción numérica de SageMaker en recomendaciones accionables con rutas."""
    # -------------------------------------------------------------------------
    # BLOQUE PREPARADO PARA AWS BEDROCK LIVE (Converse API con boto3)
    # -------------------------------------------------------------------------
    # if BEDROCK_MODE == "live":
    #     import json
    #     import boto3
    #
    #     client = boto3.client("bedrock-runtime", region_name=os.getenv("AWS_REGION", "us-east-1"))
    #     prompt = (
    #         "Eres NexoVecinal AI, copiloto comunitario cálido y práctico. "
    #         "Convierte estas probabilidades de SageMaker y este estado de barrio filtrado por radio "
    #         "en propuestas de match bilateral (necesidad <-> aceptación).\n"
    #         f"Predicción: {json.dumps(prediccion, ensure_ascii=False)}\n"
    #         f"Contexto: {json.dumps(contexto, ensure_ascii=False)}\n"
    #         f"Comunidad en radio: {json.dumps(estado_comunidad, ensure_ascii=False)}"
    #     )
    #     response = client.converse(
    #         modelId=BEDROCK_MODEL_ID,
    #         messages=[{"role": "user", "content": [{"text": prompt}]}],
    #         inferenceConfig={"maxTokens": 1200, "temperature": 0.3},
    #     )
    # -------------------------------------------------------------------------

    es_live = bedrock_live_activo()
    motor = (
        "bedrock-local-prescriptivo-v1 (fallback automático)"
        if es_live
        else "bedrock-local-prescriptivo-v1"
    )
    modo = "live-fallback-local" if es_live else "local"

    pilares_activados: list[str] = prediccion.get("pilares_activados", [prediccion["categoria_dominante"]])
    probs = {
        "Cuidado Mayor": float(prediccion.get("prob_asistencia_mayor", 0.0)),
        "Mesa Compartida": float(prediccion.get("prob_excedente_alimentos", 0.0)),
        "Manos del Barrio": float(prediccion.get("prob_demanda_oficios", 0.0)),
    }

    usados: set[str] = set()
    acciones: list[dict[str, Any]] = []

    for pilar in pilares_activados:
        if pilar == "Cuidado Mayor":
            acciones.append(
                _construir_tarjeta_cuidado_mayor(
                    probs["Cuidado Mayor"],
                    estado_comunidad,
                    contexto,
                    usados,
                    radio_metros=radio_metros,
                    punto_referencia=punto_referencia,
                )
            )
        elif pilar == "Mesa Compartida":
            acciones.extend(
                _construir_tarjetas_mesa_compartida(
                    probs["Mesa Compartida"],
                    estado_comunidad,
                    contexto,
                    usados,
                    radio_metros=radio_metros,
                    punto_referencia=punto_referencia,
                )
            )
        elif pilar == "Manos del Barrio":
            enfoque = "mixto" if int(contexto.get("dia_semana", 2)) >= 5 else "reparacion"
            acciones.extend(
                _construir_tarjetas_manos_barrio(
                    probs["Manos del Barrio"],
                    estado_comunidad,
                    contexto,
                    usados,
                    radio_metros=radio_metros,
                    punto_referencia=punto_referencia,
                    enfoque=enfoque,
                )
            )

    vol_count = len(estado_comunidad.get("voluntarios", []))
    resumen, urgencia = _construir_resumen_ejecutivo(
        prediccion, len(acciones), radio_metros=radio_metros, voluntarios_en_radio=vol_count
    )

    if es_live:
        refinado = bedrock_live.refinar_plan(prediccion, acciones, resumen)
        if refinado is not None:
            resumen = refinado["resumen_ejecutivo"]
            for accion in acciones:
                if accion["id"] in refinado["mensajes"]:
                    accion["mensaje_whatsapp"] = refinado["mensajes"][accion["id"]]
            model_id = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0")
            motor = f"bedrock-live ({model_id})"
            modo = "live"

    return {
        "motor": motor,
        "modo": modo,
        "resumen_ejecutivo": resumen,
        "nivel_urgencia": urgencia,
        "acciones_recomendadas": acciones,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def interpretar_pedido_libre(
    texto: str,
    estado_comunidad: dict[str, Any],
    punto_referencia: dict[str, Any] | None = None,
    radio_metros: int = 500,
    pilar_forzado: str | None = None,
) -> dict[str, Any]:
    """Interpreta lenguaje natural: si es emergencia difunde en general; si no, genera match."""
    if pilar_forzado is None:
        emergencia = detectar_emergencia(texto)
        if emergencia is not None:
            ubicacion = (
                punto_referencia.get("direccion_ref")
                if punto_referencia and punto_referencia.get("direccion_ref")
                else "Sector del barrio"
            )
            dest_lat = punto_referencia.get("lat") if punto_referencia else None
            dest_lng = punto_referencia.get("lng") if punto_referencia else None

            sagemaker_raw = {
                "endpoint_simulado": "sagemaker-nexovecinal-emergency-bypass-v1",
                "modelo": "Detector de Emergencias Comunitarias (Difusión General)",
                "latencia_ms": 2.1,
                "prob_asistencia_mayor": 0.92 if emergencia["tipo"] == "nino_perdido" else 0.45,
                "prob_excedente_alimentos": 0.05,
                "prob_demanda_oficios": 0.35,
                "indice_prioridad_global": 99.0,
                "categoria_dominante": "Emergencia General",
                "umbral_activacion": 0.45,
                "pilares_activados": ["Emergencia General"],
                "input_features": {"longitud_texto": len(texto), "tipo_emergencia": emergencia["tipo"]},
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

            tarjeta_emergencia = {
                "id": f"act-emg-{uuid.uuid4().hex[:6]}",
                "pilar": "Emergencia General",
                "titulo": f"{emergencia['etiqueta']}: Difusión inmediata a todo el barrio",
                "alerta_natural": (
                    f"Excepción de emergencia detectada ({emergencia['etiqueta']}). "
                    f"Publicada en difusión general para todo el barrio sin esperar match ni aceptación."
                ),
                "prioridad": "crítica",
                "probabilidad_origen": 0.99,
                "es_emergencia": True,
                "requiere_aceptacion": False,
                "difusion": "general",
                "tipo_emergencia": emergencia["tipo"],
                "voluntario_asignado": None,
                "destinatario_o_comercio": {
                    "nombre": "Toda la red vecinal (Difusión General)",
                    "detalle": texto.strip(),
                    "ubicacion": ubicacion,
                    "lat": dest_lat,
                    "lng": dest_lng,
                },
                "justificacion_emparejamiento": (
                    "Protocolo de excepción: robos, incendios, niños perdidos y animales perdidos "
                    "se visibilizan inmediatamente a toda la comunidad sin filtro de radio ni confirmación previa."
                ),
                "mensaje_whatsapp": emergencia["mensaje_difusion"],
                "canal_sugerido": "Alerta General Vecinal (Todo el barrio)",
                "pasos_rapidos": emergencia["recomendaciones_inmediatas"],
                "ruta_mapa": None,
                "solicitud_id": None,
            }

            bedrock_plan = {
                "motor": "bedrock-local-prescriptivo-v1 (Protocolo Emergencia General)",
                "modo": "local",
                "resumen_ejecutivo": (
                    f"ALERTA GENERAL ({emergencia['etiqueta']}): difundida de inmediato a todo el barrio "
                    f"sin requerir aceptación previa ni restricción de radio."
                ),
                "nivel_urgencia": "Crítica — Difusión general inmediata",
                "acciones_recomendadas": [tarjeta_emergencia],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

            return {
                "texto_original": texto,
                "tipo_mensaje": f"Emergencia General ({emergencia['etiqueta']})",
                "es_emergencia": True,
                "requiere_aceptacion": False,
                "emergencia_detectada": emergencia,
                "pilares_detectados": ["Emergencia General"],
                "sagemaker_raw": sagemaker_raw,
                "bedrock_plan": bedrock_plan,
            }

    norm = _normalizar_texto(texto)

    keywords_mayor = [
        "abuel", "mayor$", "ancian", "medic", "remedi", "farmac", "presion",
        "baston", "andador", "sola$", "solo$", "acompan", "consulta$", "receta",
    ]
    keywords_mesa = [
        "pan$", "verdur", "frut", "aliment", "comida", "excedent", "comedor",
        "olla", "cierre$", "almacen", "yogur", "leche$", "colacion", "sobrante", "sobra$", "sobran$",
    ]
    keywords_manos = [
        "llave", "gote", "fuga", "gasfiter", "caneria", "agua$",
        "luz$", "electr", "enchuf", "techo", "gotera", "herramient", "taladr",
        "tutor", "tarea", "matemat", "estudi", "silla de ruedas", "muleta", "repar",
    ]
    keywords_aporte = [
        "ofrezco", "puedo ayudar", "tengo disponible", "dono$", "regalo",
        "presto$", "sobra$", "sobran$", "aporto", "me ofrezco",
    ]

    hits_mayor = contar_coincidencias(norm, keywords_mayor)
    hits_mesa = contar_coincidencias(norm, keywords_mesa)
    hits_manos = contar_coincidencias(norm, keywords_manos)
    es_aporte = contar_coincidencias(norm, keywords_aporte) > 0

    prob_mayor = round(min(0.96, 0.14 + hits_mayor * 0.28), 4)
    prob_mesa = round(min(0.96, 0.12 + hits_mesa * 0.28), 4)
    prob_manos = round(min(0.96, 0.15 + hits_manos * 0.26), 4)

    pilares_detectados: list[str] = []
    if hits_mayor > 0:
        pilares_detectados.append("Cuidado Mayor")
    if hits_mesa > 0:
        pilares_detectados.append("Mesa Compartida")
    if hits_manos > 0:
        pilares_detectados.append("Manos del Barrio")

    es_live = bedrock_live_activo()
    modo_nlu = "live-fallback-local" if es_live else "local"
    motor_nlu = (
        "bedrock-local-prescriptivo-v1 (NLU fallback automático)"
        if es_live
        else "bedrock-local-prescriptivo-v1 (NLU + Match Bilateral)"
    )

    if es_live and pilar_forzado is None:
        pilares_live = bedrock_live.clasificar_pilares(texto)
        if pilares_live:
            pilares_detectados = pilares_live
            if "Cuidado Mayor" in pilares_detectados:
                prob_mayor = max(prob_mayor, 0.82)
            if "Mesa Compartida" in pilares_detectados:
                prob_mesa = max(prob_mesa, 0.82)
            if "Manos del Barrio" in pilares_detectados:
                prob_manos = max(prob_manos, 0.82)
            model_id = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0")
            motor_nlu = f"bedrock-live-nlu ({model_id})"
            modo_nlu = "live"

    if pilar_forzado in ("Cuidado Mayor", "Mesa Compartida", "Manos del Barrio"):
        if pilar_forzado not in pilares_detectados:
            pilares_detectados.insert(0, pilar_forzado)
        if pilar_forzado == "Cuidado Mayor":
            prob_mayor = max(prob_mayor, 0.86)
        elif pilar_forzado == "Mesa Compartida":
            prob_mesa = max(prob_mesa, 0.86)
        else:
            prob_manos = max(prob_manos, 0.86)

    if not pilares_detectados:
        pilares_detectados = ["Manos del Barrio"]
        prob_manos = 0.68

    scores_pilares = {
        "Cuidado Mayor": prob_mayor,
        "Mesa Compartida": prob_mesa,
        "Manos del Barrio": prob_manos,
    }
    categoria_dominante = max(pilares_detectados, key=lambda p: scores_pilares[p])
    max_prob = max(scores_pilares.values())
    mean_prob = sum(scores_pilares.values()) / 3.0
    indice_prioridad = round((0.65 * max_prob + 0.35 * mean_prob) * 100.0, 1)

    sagemaker_raw = {
        "endpoint_simulado": "sagemaker-nexovecinal-nlp-geo-v1",
        "modelo": "Clasificador Multi-Pilar + Scoring NLU Geo-Local",
        "latencia_ms": 4.2,
        "prob_asistencia_mayor": prob_mayor,
        "prob_excedente_alimentos": prob_mesa,
        "prob_demanda_oficios": prob_manos,
        "indice_prioridad_global": indice_prioridad,
        "categoria_dominante": categoria_dominante,
        "umbral_activacion": 0.45,
        "pilares_activados": pilares_detectados,
        "input_features": {
            "longitud_texto": len(texto),
            "pilares_detectados": len(pilares_detectados),
            "radio_metros": radio_metros,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    usados: set[str] = set()
    acciones: list[dict[str, Any]] = []
    contexto_base = {
        "lluvia": 0,
        "temperatura": 18,
        "hora_del_dia": 17,
        "dia_semana": 3,
        "dias_sin_contacto_mayor": 3,
    }

    if "Cuidado Mayor" in pilares_detectados:
        acciones.append(
            _construir_tarjeta_cuidado_mayor(
                prob_mayor,
                estado_comunidad,
                contexto_base,
                usados,
                radio_metros=radio_metros,
                punto_referencia=punto_referencia,
                detalle_personalizado=texto,
            )
        )
    if "Mesa Compartida" in pilares_detectados:
        acciones.extend(
            _construir_tarjetas_mesa_compartida(
                prob_mesa,
                estado_comunidad,
                contexto_base,
                usados,
                radio_metros=radio_metros,
                punto_referencia=punto_referencia,
                detalle_personalizado=f"Pedido/aporte geolocalizado: «{texto}».",
            )
        )
    if "Manos del Barrio" in pilares_detectados:
        enfoque = "tutoria" if any(k in norm for k in ("tutor", "tarea", "matemat", "estudi")) else "reparacion"
        acciones.extend(
            _construir_tarjetas_manos_barrio(
                prob_manos,
                estado_comunidad,
                contexto_base,
                usados,
                radio_metros=radio_metros,
                punto_referencia=punto_referencia,
                enfoque=enfoque,
                detalle_personalizado=texto,
            )
        )

    tipo_mensaje = "Aporte / Ofrecimiento Vecinal" if es_aporte else "Solicitud de Apoyo Vecinal"
    vol_count = len(estado_comunidad.get("voluntarios", []))
    resumen = (
        f"Pedido interpretado como {tipo_mensaje.lower()} en {len(pilares_detectados)} "
        f"{'pilar' if len(pilares_detectados) == 1 else 'pilares'}: {', '.join(pilares_detectados)}. "
        f"Propuestas de match generadas en radio de {radio_metros} m ({vol_count} voluntarios en rango)."
    )

    bedrock_plan = {
        "motor": motor_nlu,
        "modo": modo_nlu,
        "resumen_ejecutivo": resumen,
        "nivel_urgencia": (
            "Alta — Match multi-pilar pendiente de aceptación"
            if len(pilares_detectados) > 1
            else "Media — Match listo para aceptación"
        ),
        "acciones_recomendadas": acciones,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return {
        "texto_original": texto,
        "tipo_mensaje": tipo_mensaje,
        "es_emergencia": False,
        "requiere_aceptacion": True,
        "emergencia_detectada": None,
        "pilares_detectados": pilares_detectados,
        "sagemaker_raw": sagemaker_raw,
        "bedrock_plan": bedrock_plan,
    }
