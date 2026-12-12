"""Adaptador generativo prescriptivo simulando Amazon Bedrock.

Transforma la salida numérica de `sagemaker_adapter.py` más el estado de
`comunidad_db.json` en planes humanos cálidos, emparejamientos concretos y
mensajes listos para enviar por WhatsApp o voz.
"""

from __future__ import annotations

import os
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

BEDROCK_MODE = os.getenv("BEDROCK_MODE", "local").strip().lower()
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0")


def _normalizar_texto(texto: str) -> str:
    """Convierte a minúsculas y elimina tildes para clasificación robusta."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sin_tildes.lower().strip()


def _seleccionar_voluntario(
    voluntarios: list[dict[str, Any]],
    habilidades_preferidas: list[str],
    excluir_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Empareja al voluntario disponible con mayor afinidad de habilidades y menor distancia."""
    excluir = excluir_ids or set()
    candidatos = [v for v in voluntarios if v.get("disponible", True) and v.get("id") not in excluir]
    if not candidatos:
        candidatos = [v for v in voluntarios if v.get("disponible", True)] or voluntarios

    def _puntaje(vol: dict[str, Any]) -> tuple[int, int]:
        habs = set(vol.get("habilidades", []))
        coincidencias = sum(1 for h in habilidades_preferidas if h in habs)
        distancia = int(vol.get("distancia_metros", 999))
        return (-coincidencias, distancia)

    return min(candidatos, key=_puntaje)


def _seleccionar_adulto_mayor(
    adultos_mayores: list[dict[str, Any]],
    contexto: dict[str, Any],
) -> dict[str, Any]:
    """Elige al adulto mayor con mayor prioridad según lluvia, movilidad y días sin contacto."""
    lluvia = bool(contexto.get("lluvia", 0))

    def _prioridad(am: dict[str, Any]) -> tuple[int, int]:
        dias = int(am.get("dias_sin_contacto", 0))
        mov = _normalizar_texto(am.get("condicion_movilidad", ""))
        sensible_lluvia = 2 if (lluvia and ("lluvia" in mov or "andador" in mov or "baston" in mov)) else 0
        return (-(dias + sensible_lluvia), -int(am.get("edad", 70)))

    return min(adultos_mayores, key=_prioridad)


def _formatear_voluntario(vol: dict[str, Any]) -> dict[str, Any]:
    """Proyecta los campos clave del voluntario para la tarjeta del copiloto."""
    return {
        "id": vol["id"],
        "nombre": vol["nombre"],
        "rol": vol.get("rol", "Voluntario vecinal"),
        "distancia_metros": vol["distancia_metros"],
        "telefono": vol.get("telefono", ""),
        "habilidades": vol.get("habilidades", []),
        "recursos": vol.get("recursos", []),
        "sector": vol.get("sector", ""),
    }


def _construir_tarjeta_cuidado_mayor(
    prob: float,
    estado_comunidad: dict[str, Any],
    contexto: dict[str, Any],
    usados: set[str],
    detalle_personalizado: str | None = None,
) -> dict[str, Any]:
    """Construye la recomendación accionable para el pilar Cuidado Mayor."""
    voluntarios = estado_comunidad.get("voluntarios", [])
    adultos = estado_comunidad.get("adultos_mayores", [])
    solicitudes = estado_comunidad.get("solicitudes_activas", [])

    mayor = _seleccionar_adulto_mayor(adultos, contexto)
    necesita_farmacia = detalle_personalizado and "farmacia" in _normalizar_texto(detalle_personalizado)
    habilidades = ["farmacia", "enfermeria", "compras", "acompanamiento"] if necesita_farmacia else [
        "acompanamiento",
        "enfermeria",
        "compras",
        "farmacia",
    ]
    voluntario = _seleccionar_voluntario(voluntarios, habilidades, excluir_ids=usados)
    usados.add(voluntario["id"])

    lluvia = bool(contexto.get("lluvia", 0))
    temp = float(contexto.get("temperatura", 18))
    dias = max(int(mayor.get("dias_sin_contacto", 1)), int(contexto.get("dias_sin_contacto_mayor", 1)))

    sol_relacionada = next(
        (s for s in solicitudes if s.get("estado") == "abierta" and s.get("pilar") == "Cuidado Mayor"),
        None,
    )

    if detalle_personalizado:
        alerta = (
            f"Un vecino reportó una urgencia de cuidado y farmacia para adulto mayor. "
            f"{voluntario['nombre']} está a solo {voluntario['distancia_metros']} m y cuenta con "
            f"{', '.join(voluntario.get('recursos', [])[:2])}."
        )
        titulo = "Retiro de farmacia y acompañamiento prioritario"
        mensaje = (
            f"Hola {mayor['nombre']}, le escribe {voluntario['nombre']} de NexoVecinal (su vecina a "
            f"{voluntario['distancia_metros']} m). Hoy paso a buscar sus remedios a la farmacia para "
            f"que no tenga que salir. ¿Me confirma su receta por aquí o la llamo en 5 minutos?"
        )
    elif lluvia or temp <= 12:
        alerta = (
            f"Clima frío/lluvioso ({temp:.0f}°C) y {dias} días desde el último contacto con "
            f"{mayor['nombre']}. Se recomienda visita preventiva y retiro de compras/medicamentos."
        )
        titulo = f"Acompañamiento preventivo por clima para {mayor['nombre']}"
        mensaje = (
            f"Hola {mayor['nombre']}, soy {voluntario['nombre']} del pasaje (a {voluntario['distancia_metros']} m). "
            f"Como está lloviendo y hace frío, no salga de casa: puedo pasar a las 17:30 hrs con sus compras "
            f"y revisar que todo esté bien. ¿Le acomoda a esa hora?"
        )
    else:
        alerta = (
            f"{mayor['nombre']} lleva {dias} días sin seguimiento registrado. "
            f"Conviene activar visita breve de acompañamiento y control general."
        )
        titulo = f"Seguimiento y compras para {mayor['nombre']}"
        mensaje = (
            f"Hola {mayor['nombre']}, le saluda {voluntario['nombre']} de la red vecinal. "
            f"¿Necesita que pasemos hoy por pan, verduras o algún trámite de farmacia?"
        )

    return {
        "id": f"act-mayor-{uuid.uuid4().hex[:6]}",
        "pilar": "Cuidado Mayor",
        "titulo": titulo,
        "alerta_natural": alerta,
        "prioridad": "alta" if prob >= 0.70 or lluvia or dias >= 4 else "media",
        "probabilidad_origen": round(prob, 4),
        "voluntario_asignado": _formatear_voluntario(voluntario),
        "destinatario_o_comercio": {
            "nombre": mayor["nombre"],
            "detalle": f"{mayor['edad']} años · {mayor['condicion_movilidad']}",
            "ubicacion": mayor["direccion_ref"],
        },
        "justificacion_emparejamiento": (
            f"{voluntario['nombre']} ({voluntario['rol']}) está a {voluntario['distancia_metros']} m, "
            f"tiene habilidades en {', '.join(voluntario['habilidades'][:3])} y atiende cerca de {mayor['direccion_ref']}."
        ),
        "mensaje_whatsapp": mensaje,
        "canal_sugerido": "WhatsApp (Letra clara) / Llamada breve",
        "pasos_rapidos": [
            f"Enviar mensaje de confirmación a {mayor['nombre']}.",
            f"Coordinar salida de {voluntario['nombre']} desde {voluntario.get('sector', 'su domicilio')}.",
            "Marcar visita realizada para reiniciar contador de contacto.",
        ],
        "solicitud_id": sol_relacionada["id"] if sol_relacionada else None,
    }


def _construir_tarjetas_mesa_compartida(
    prob: float,
    estado_comunidad: dict[str, Any],
    contexto: dict[str, Any],
    usados: set[str],
    detalle_personalizado: str | None = None,
) -> list[dict[str, Any]]:
    """Construye una o dos recomendaciones accionables para Mesa Compartida."""
    voluntarios = estado_comunidad.get("voluntarios", [])
    comercios = estado_comunidad.get("comercios", [])
    solicitudes = estado_comunidad.get("solicitudes_activas", [])
    sol_relacionada = next(
        (s for s in solicitudes if s.get("estado") == "abierta" and s.get("pilar") == "Mesa Compartida"),
        None,
    )

    vol_transporte = _seleccionar_voluntario(
        voluntarios,
        ["transporte_alimentos", "retiro_excedentes", "logistica"],
        excluir_ids=usados,
    )
    usados.add(vol_transporte["id"])

    vol_distribucion = _seleccionar_voluntario(
        voluntarios,
        ["distribucion_alimentos", "cocina_comunitaria", "compras"],
        excluir_ids=usados,
    )
    usados.add(vol_distribucion["id"])

    com_1 = comercios[0]
    com_2 = comercios[1] if len(comercios) > 1 else comercios[0]
    hora = int(contexto.get("hora_del_dia", 19))

    tarjetas = [
        {
            "id": f"act-mesa-{uuid.uuid4().hex[:6]}",
            "pilar": "Mesa Compartida",
            "titulo": f"Rescate antes del cierre en {com_1['nombre']}",
            "alerta_natural": (
                detalle_personalizado
                or f"Ventana crítica de rescate ({hora}:30 hrs): {com_1['nombre']} cierra a las "
                f"{com_1['horario_cierre']} y libera aproximadamente {com_1['excedente_habitual']}."
            ),
            "prioridad": "alta" if prob >= 0.65 else "media",
            "probabilidad_origen": round(prob, 4),
            "voluntario_asignado": _formatear_voluntario(vol_transporte),
            "destinatario_o_comercio": {
                "nombre": com_1["nombre"],
                "detalle": f"Cierre {com_1['horario_cierre']} · {com_1['excedente_habitual']}",
                "ubicacion": f"{com_1['direccion_ref']} → {com_1['destino_sugerido']}",
            },
            "justificacion_emparejamiento": (
                f"{vol_transporte['nombre']} está a {vol_transporte['distancia_metros']} m y cuenta con "
                f"furgón y cajas térmicas para trasladar el excedente antes de las {com_1['horario_cierre']}."
            ),
            "mensaje_whatsapp": (
                f"Hola {vol_transporte['nombre']}, alerta rápida de Mesa Compartida: {com_1['encargado']} de "
                f"{com_1['nombre']} ({com_1['direccion_ref']}) tiene {com_1['excedente_habitual']} para retirar "
                f"antes de las {com_1['horario_cierre']}. ¿Puedes pasar con las cajas térmicas hacia {com_1['destino_sugerido']}?"
            ),
            "canal_sugerido": "WhatsApp rápido de coordinación logística",
            "pasos_rapidos": [
                f"Confirmar stock disponible con {com_1['encargado']}.",
                f"Retirar excedente con {vol_transporte['nombre']} antes de las {com_1['horario_cierre']}.",
                f"Entregar en {com_1['destino_sugerido']}.",
            ],
            "solicitud_id": sol_relacionada["id"] if sol_relacionada else None,
        }
    ]

    # En escenario pico de cierre comercial agregamos segundo comercio para impacto claro en demo
    if prob >= 0.72 and len(comercios) > 1:
        tarjetas.append(
            {
                "id": f"act-mesa2-{uuid.uuid4().hex[:6]}",
                "pilar": "Mesa Compartida",
                "titulo": f"Distribución de frutas y verduras desde {com_2['nombre']}",
                "alerta_natural": (
                    f"{com_2['nombre']} cierra a las {com_2['horario_cierre']} con {com_2['excedente_habitual']}. "
                    f"Ideal para reforzar canastas de adultos mayores."
                ),
                "prioridad": "media",
                "probabilidad_origen": round(prob, 4),
                "voluntario_asignado": _formatear_voluntario(vol_distribucion),
                "destinatario_o_comercio": {
                    "nombre": com_2["nombre"],
                    "detalle": f"Cierre {com_2['horario_cierre']} · {com_2['excedente_habitual']}",
                    "ubicacion": f"{com_2['direccion_ref']} → {com_2['destino_sugerido']}",
                },
                "justificacion_emparejamiento": (
                    f"{vol_distribucion['nombre']} coordina la red alimentaria a {vol_distribucion['distancia_metros']} m "
                    f"y tiene bolsas reutilizables listas para repartir en el pasaje."
                ),
                "mensaje_whatsapp": (
                    f"Hola {vol_distribucion['nombre']}, en {com_2['nombre']} quedan {com_2['excedente_habitual']} "
                    f"para retirar antes de las {com_2['horario_cierre']}. ¿Lo coordinamos para {com_2['destino_sugerido']}?"
                ),
                "canal_sugerido": "WhatsApp grupal Red Alimentaria",
                "pasos_rapidos": [
                    f"Avisar a {com_2['encargado']} el retiro vecinal.",
                    f"Distribuir cajones en {com_2['destino_sugerido']}.",
                ],
                "solicitud_id": None,
            }
        )

    return tarjetas


def _construir_tarjetas_manos_barrio(
    prob: float,
    estado_comunidad: dict[str, Any],
    contexto: dict[str, Any],
    usados: set[str],
    enfoque: str = "mixto",
    detalle_personalizado: str | None = None,
) -> list[dict[str, Any]]:
    """Construye recomendaciones de oficios, reparación preventiva, tutorías o préstamo."""
    voluntarios = estado_comunidad.get("voluntarios", [])
    solicitudes = estado_comunidad.get("solicitudes_activas", [])
    sol_relacionada = next(
        (s for s in solicitudes if s.get("estado") == "abierta" and s.get("pilar") == "Manos del Barrio"),
        None,
    )

    lluvia = bool(contexto.get("lluvia", 0))
    dia_semana = int(contexto.get("dia_semana", 2))
    tarjetas: list[dict[str, Any]] = []

    if enfoque in ("reparacion", "mixto"):
        vol_oficio = _seleccionar_voluntario(
            voluntarios,
            ["gasfiteria", "reparaciones_hogar", "sellado_techumbres", "electricidad"],
            excluir_ids=usados,
        )
        usados.add(vol_oficio["id"])

        if detalle_personalizado:
            titulo = "Reparación domiciliaria de gasfitería / hogar"
            alerta = (
                f"Se detectó una necesidad de oficio en el hogar ({detalle_personalizado}). "
                f"{vol_oficio['nombre']} tiene experiencia en gasfitería y está a {vol_oficio['distancia_metros']} m."
            )
            mensaje = (
                f"Hola {vol_oficio['nombre']}, una vecina del sector necesita ayuda con una llave que gotea. "
                f"Estás a {vol_oficio['distancia_metros']} m y cuentas con tu caja de herramientas. "
                f"¿Puedes darte una vuelta hoy para revisarla en el banco de tiempo?"
            )
        elif lluvia:
            titulo = "Revisión preventiva de filtraciones y llaves por lluvia"
            alerta = (
                "La lluvia incrementa fallas en canaletas, sellados y llaves en casas de adultos mayores. "
                "Conviene activar visita preventiva de gasfitería/mantención."
            )
            mensaje = (
                f"Hola {vol_oficio['nombre']}, por la lluvia de hoy el modelo anticipa demanda de reparaciones "
                f"preventivas en Pasaje Los Aromos. ¿Tienes disponibilidad de 30 min para revisar la fuga reportada?"
            )
        else:
            titulo = "Arreglo domiciliario y préstamo de herramientas"
            alerta = (
                "Alta actividad en el hogar este fin de semana: oportunidad ideal para resolver "
                "reparaciones pendientes y prestar herramientas compartidas."
            )
            mensaje = (
                f"Hola {vol_oficio['nombre']}, tenemos solicitud abierta en Manos del Barrio para reparar "
                f"una llave de lavaplatos en Pasaje Los Aromos. ¿Agendamos una hora esta mañana?"
            )

        tarjetas.append(
            {
                "id": f"act-manos-{uuid.uuid4().hex[:6]}",
                "pilar": "Manos del Barrio",
                "titulo": titulo,
                "alerta_natural": alerta,
                "prioridad": "alta" if prob >= 0.70 or detalle_personalizado else "media",
                "probabilidad_origen": round(prob, 4),
                "voluntario_asignado": _formatear_voluntario(vol_oficio),
                "destinatario_o_comercio": {
                    "nombre": sol_relacionada["solicitante"] if sol_relacionada else "Hogares priorizados del barrio",
                    "detalle": sol_relacionada["descripcion"] if sol_relacionada else "Mantención preventiva y herramientas",
                    "ubicacion": "Pasaje Los Aromos / Sector Norte",
                },
                "justificacion_emparejamiento": (
                    f"{vol_oficio['nombre']} domina {', '.join(vol_oficio['habilidades'][:3])}, "
                    f"vive a {vol_oficio['distancia_metros']} m y aporta {', '.join(vol_oficio['recursos'][:2])}."
                ),
                "mensaje_whatsapp": mensaje,
                "canal_sugerido": "WhatsApp directo (Banco de Tiempo)",
                "pasos_rapidos": [
                    "Confirmar horario con el hogar solicitante.",
                    f"Registrar horas aportadas por {vol_oficio['nombre']} en el banco de tiempo.",
                ],
                "solicitud_id": sol_relacionada["id"] if sol_relacionada else None,
            }
        )

    # En fin de semana o enfoque educativo agregamos tutoría + préstamo de herramientas/artículos
    if enfoque == "tutoria" or (dia_semana >= 5 and prob >= 0.60):
        vol_tutor = _seleccionar_voluntario(
            voluntarios,
            ["tutoria_escolar", "matematicas", "lectura", "apoyo_digital"],
            excluir_ids=usados,
        )
        usados.add(vol_tutor["id"])

        tarjetas.append(
            {
                "id": f"act-tutor-{uuid.uuid4().hex[:6]}",
                "pilar": "Manos del Barrio",
                "titulo": "Jornada de tutoría escolar y préstamo de herramientas",
                "alerta_natural": (
                    "El fin de semana concentra demanda de reforzamiento escolar en matemáticas/lectura "
                    "y retiro de herramientas o artículos médicos en préstamo."
                ),
                "prioridad": "alta" if prob >= 0.70 else "media",
                "probabilidad_origen": round(prob, 4),
                "voluntario_asignado": _formatear_voluntario(vol_tutor),
                "destinatario_o_comercio": {
                    "nombre": "Estudiantes y familias de Villa Esperanza",
                    "detalle": "Reforzamiento escolar + banco de préstamo (taladro, silla de ruedas, muletas)",
                    "ubicacion": "Sede Vecinal / Avenida Central",
                },
                "justificacion_emparejamiento": (
                    f"{vol_tutor['nombre']} ({vol_tutor['rol']}) está disponible los fines de semana a "
                    f"{vol_tutor['distancia_metros']} m y cuenta con notebook, impresora y guías."
                ),
                "mensaje_whatsapp": (
                    f"Hola {vol_tutor['nombre']}, se abrió bloque de tutoría escolar para hoy en Manos del Barrio "
                    f"(matemáticas 7° básico y apoyo digital). ¿Confirmamos a las 11:30 hrs en la sede vecinal?"
                ),
                "canal_sugerido": "WhatsApp comunitario + cartel de sede",
                "pasos_rapidos": [
                    "Confirmar asistencia de estudiantes inscritos.",
                    "Dejar disponible inventario de préstamo de herramientas y artículos médicos.",
                ],
                "solicitud_id": None,
            }
        )

    return tarjetas


def _construir_resumen_ejecutivo(prediccion: dict[str, Any], num_acciones: int) -> tuple[str, str]:
    """Genera un resumen ejecutivo cálido en lenguaje natural y nivel de urgencia."""
    dominante = prediccion["categoria_dominante"]
    indice = float(prediccion["indice_prioridad_global"])

    if indice >= 70:
        urgencia = "Alta — Acción inmediata recomendada"
    elif indice >= 45:
        urgencia = "Media — Coordinación preventiva sugerida"
    else:
        urgencia = "Baja — Monitoreo comunitario estable"

    resumen = (
        f"El motor predictivo detectó prioridad {urgencia.split(' — ')[0].lower()} "
        f"(índice {indice}/100) con foco principal en {dominante}. "
        f"Se proponen {num_acciones} acciones concretas con vecinos cercanos listos para ayudar."
    )
    return resumen, urgencia


def generar_plan_comunitario(
    prediccion: dict[str, Any],
    estado_comunidad: dict[str, Any],
    contexto: dict[str, Any],
) -> dict[str, Any]:
    """Traduce la predicción numérica de SageMaker en recomendaciones accionables estilo Bedrock."""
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
    #         "Convierte estas probabilidades de SageMaker y este estado de barrio en acciones "
    #         "con emparejamiento de voluntarios y mensajes cortos de WhatsApp.\n"
    #         f"Predicción: {json.dumps(prediccion, ensure_ascii=False)}\n"
    #         f"Contexto: {json.dumps(contexto, ensure_ascii=False)}\n"
    #         f"Comunidad: {json.dumps(estado_comunidad, ensure_ascii=False)}"
    #     )
    #     response = client.converse(
    #         modelId=BEDROCK_MODEL_ID,
    #         messages=[{"role": "user", "content": [{"text": prompt}]}],
    #         inferenceConfig={"maxTokens": 1200, "temperature": 0.3},
    #     )
    #     # Parsear response["output"]["message"]["content"][0]["text"] en JSON estructurado
    # -------------------------------------------------------------------------

    motor = "bedrock-local-prescriptivo-v1 (fallback automático)" if BEDROCK_MODE == "live" else "bedrock-local-prescriptivo-v1"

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
                _construir_tarjeta_cuidado_mayor(probs["Cuidado Mayor"], estado_comunidad, contexto, usados)
            )
        elif pilar == "Mesa Compartida":
            acciones.extend(
                _construir_tarjetas_mesa_compartida(probs["Mesa Compartida"], estado_comunidad, contexto, usados)
            )
        elif pilar == "Manos del Barrio":
            enfoque = "mixto" if int(contexto.get("dia_semana", 2)) >= 5 else "reparacion"
            acciones.extend(
                _construir_tarjetas_manos_barrio(
                    probs["Manos del Barrio"], estado_comunidad, contexto, usados, enfoque=enfoque
                )
            )

    resumen, urgencia = _construir_resumen_ejecutivo(prediccion, len(acciones))

    return {
        "motor": motor,
        "modo": "local" if BEDROCK_MODE != "live" else "live-fallback-local",
        "resumen_ejecutivo": resumen,
        "nivel_urgencia": urgencia,
        "acciones_recomendadas": acciones,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def interpretar_pedido_libre(
    texto: str,
    estado_comunidad: dict[str, Any],
) -> dict[str, Any]:
    """Interpreta lenguaje natural de un vecino, clasifica en 1 o más pilares y genera plan."""
    norm = _normalizar_texto(texto)

    keywords_mayor = [
        "abuel", "mayor", "ancian", "medic", "remedi", "farmac", "presion",
        "baston", "andador", "sola", "solo", "acompan", "consulta", "receta",
    ]
    keywords_mesa = [
        "pan", "verdur", "frut", "aliment", "comida", "excedent", "comedor",
        "olla", "cierre", "almacen", "yogur", "leche", "colacion", "sobr",
    ]
    keywords_manos = [
        "llave", "gote", "fuga", "gasfiter", "cañeria", "caneria", "agua",
        "luz", "electr", "enchuf", "techo", "gotera", "herramient", "taladr",
        "tutor", "tarea", "matemat", "estudi", "silla de ruedas", "muleta", "repar",
    ]
    keywords_aporte = [
        "ofrezco", "puedo ayudar", "tengo disponible", "dono", "regalo",
        "presto", "sobra", "sobran", "aporto", "me ofrezco",
    ]

    hits_mayor = sum(1 for kw in keywords_mayor if kw in norm)
    hits_mesa = sum(1 for kw in keywords_mesa if kw in norm)
    hits_manos = sum(1 for kw in keywords_manos if kw in norm)
    es_aporte = any(kw in norm for kw in keywords_aporte)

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
        "endpoint_simulado": "sagemaker-nexovecinal-nlp-triage-v1",
        "modelo": "Clasificador Multi-Pilar + Scoring NLU Local",
        "latencia_ms": 4.2,
        "prob_asistencia_mayor": prob_mayor,
        "prob_excedente_alimentos": prob_mesa,
        "prob_demanda_oficios": prob_manos,
        "indice_prioridad_global": indice_prioridad,
        "categoria_dominante": categoria_dominante,
        "umbral_activacion": 0.45,
        "pilares_activados": pilares_detectados,
        "input_features": {"longitud_texto": len(texto), "pilares_detectados": len(pilares_detectados)},
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    usados: set[str] = set()
    acciones: list[dict[str, Any]] = []
    contexto_base = {"lluvia": 0, "temperatura": 18, "hora_del_dia": 17, "dia_semana": 3, "dias_sin_contacto_mayor": 3}

    if "Cuidado Mayor" in pilares_detectados:
        acciones.append(
            _construir_tarjeta_cuidado_mayor(
                prob_mayor, estado_comunidad, contexto_base, usados, detalle_personalizado=texto
            )
        )
    if "Mesa Compartida" in pilares_detectados:
        acciones.extend(
            _construir_tarjetas_mesa_compartida(
                prob_mesa,
                estado_comunidad,
                contexto_base,
                usados,
                detalle_personalizado=f"Pedido/aporte directo del vecino: «{texto}».",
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
                enfoque=enfoque,
                detalle_personalizado=texto,
            )
        )

    tipo_mensaje = "Aporte / Ofrecimiento Vecinal" if es_aporte else "Solicitud de Apoyo Vecinal"
    resumen = (
        f"Pedido interpretado como {tipo_mensaje.lower()} en {len(pilares_detectados)} "
        f"{'pilar' if len(pilares_detectados) == 1 else 'pilares'}: {', '.join(pilares_detectados)}. "
        f"Se asignaron {len(acciones)} voluntarios cercanos."
    )

    bedrock_plan = {
        "motor": "bedrock-local-prescriptivo-v1 (NLU Multi-Pilar)",
        "modo": "local",
        "resumen_ejecutivo": resumen,
        "nivel_urgencia": "Alta — Atención coordinada multi-pilar" if len(pilares_detectados) > 1 else "Media — Atención vecinal activa",
        "acciones_recomendadas": acciones,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    return {
        "texto_original": texto,
        "tipo_mensaje": tipo_mensaje,
        "pilares_detectados": pilares_detectados,
        "sagemaker_raw": sagemaker_raw,
        "bedrock_plan": bedrock_plan,
    }
