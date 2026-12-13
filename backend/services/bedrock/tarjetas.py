"""Construcción de tarjetas accionables por pilar comunitario."""

from __future__ import annotations

import os
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from services.repository import calcular_distancia_metros

from services.bedrock.comun import (
    _normalizar_texto,
)
from services.bedrock.emparejamiento import (
    _construir_ruta_mapa,
    _formatear_voluntario,
    _seleccionar_adulto_mayor,
    _seleccionar_voluntario,
    _tarjeta_sin_cobertura,
)


def _construir_tarjeta_cuidado_mayor(
    prob: float,
    estado_comunidad: dict[str, Any],
    contexto: dict[str, Any],
    usados: set[str],
    radio_metros: int = 500,
    punto_referencia: dict[str, Any] | None = None,
    detalle_personalizado: str | None = None,
) -> dict[str, Any]:
    """Construye la recomendación accionable para el pilar Cuidado Mayor."""
    voluntarios = estado_comunidad.get("voluntarios", [])
    adultos = estado_comunidad.get("adultos_mayores", [])
    solicitudes = estado_comunidad.get("solicitudes_activas", [])

    mayor = _seleccionar_adulto_mayor(adultos, contexto)
    if punto_referencia and punto_referencia.get("lat") is not None:
        dest_lat = float(punto_referencia["lat"])
        dest_lng = float(punto_referencia["lng"])
        dest_nombre = punto_referencia.get("solicitante") or (mayor["nombre"] if mayor else "Adulto mayor del punto")
        dest_ubicacion = punto_referencia.get("direccion_ref") or "Punto marcado en el mapa"
        dest_detalle = detalle_personalizado or (
            f"{mayor['edad']} años · {mayor['condicion_movilidad']}" if mayor else "Requerimiento geolocalizado"
        )
    elif mayor:
        dest_lat = float(mayor["lat"]) if mayor.get("lat") is not None else None
        dest_lng = float(mayor["lng"]) if mayor.get("lng") is not None else None
        dest_nombre = mayor["nombre"]
        dest_ubicacion = mayor["direccion_ref"]
        dest_detalle = f"{mayor['edad']} años · {mayor['condicion_movilidad']}"
    else:
        return _tarjeta_sin_cobertura(
            "Cuidado Mayor",
            prob,
            radio_metros,
            "Punto de búsqueda actual",
            f"Sin adultos mayores ni voluntarios registrados en {radio_metros} m",
            "Radio seleccionado",
            punto_referencia.get("lat") if punto_referencia else None,
            punto_referencia.get("lng") if punto_referencia else None,
        )

    necesita_farmacia = bool(detalle_personalizado and "farmacia" in _normalizar_texto(detalle_personalizado))
    habilidades = (
        ["farmacia", "enfermeria", "compras", "acompanamiento"]
        if necesita_farmacia
        else ["acompanamiento", "enfermeria", "compras", "farmacia"]
    )
    voluntario, dist_exacta = _seleccionar_voluntario(
        voluntarios,
        habilidades,
        excluir_ids=usados,
        target_lat=dest_lat,
        target_lng=dest_lng,
    )
    if voluntario is None:
        return _tarjeta_sin_cobertura(
            "Cuidado Mayor",
            prob,
            radio_metros,
            dest_nombre,
            dest_detalle,
            dest_ubicacion,
            dest_lat,
            dest_lng,
        )

    usados.add(voluntario["id"])
    lluvia = bool(contexto.get("lluvia", 0))
    temp = float(contexto.get("temperatura", 18))
    dias = max(
        int(mayor.get("dias_sin_contacto", 1)) if mayor else 2,
        int(contexto.get("dias_sin_contacto_mayor", 1)),
    )
    sol_relacionada = next(
        (s for s in solicitudes if s.get("estado") in ("abierta", "pendiente_aceptacion") and s.get("pilar") == "Cuidado Mayor"),
        None,
    )

    if detalle_personalizado:
        alerta = (
            f"Solicitud vecinal de acompañamiento/cuidado en {dest_ubicacion}. "
            f"{voluntario['nombre']} está a {dist_exacta} m y puede recibir la propuesta de match."
        )
        titulo = "Retiro de farmacia y acompañamiento prioritario"
        mensaje = (
            f"Hola {dest_nombre}, le escribe {voluntario['nombre']} de BarrioVivo AI (a {dist_exacta} m). "
            f"Puedo pasar a ayudarle con su pedido para que no tenga que salir. ¿Confirmamos el horario?"
        )
    elif lluvia or temp <= 12:
        alerta = (
            f"Clima frío/lluvioso ({temp:.0f}°C) y {dias} días sin contacto con {dest_nombre}. "
            f"Visita preventiva sugerida con {voluntario['nombre']} (a {dist_exacta} m), sujeta a aceptación."
        )
        titulo = f"Acompañamiento preventivo por clima para {dest_nombre}"
        mensaje = (
            f"Hola {dest_nombre}, soy {voluntario['nombre']} del barrio (estoy a {dist_exacta} m). "
            f"Como está lloviendo y hace frío, puedo pasar a las 17:30 hrs con sus compras. ¿Le acomoda?"
        )
    else:
        alerta = (
            f"{dest_nombre} lleva {dias} días sin seguimiento registrado. "
            f"{voluntario['nombre']} está a {dist_exacta} m para visita de acompañamiento."
        )
        titulo = f"Seguimiento y compras para {dest_nombre}"
        mensaje = (
            f"Hola {dest_nombre}, le saluda {voluntario['nombre']} de la red vecinal (a {dist_exacta} m). "
            f"¿Necesita que pasemos hoy por pan, verduras o algún trámite de farmacia?"
        )

    return {
        "id": f"act-mayor-{uuid.uuid4().hex[:6]}",
        "pilar": "Cuidado Mayor",
        "titulo": titulo,
        "alerta_natural": alerta,
        "prioridad": "alta" if prob >= 0.70 or lluvia or dias >= 4 else "media",
        "probabilidad_origen": round(prob, 4),
        "es_emergencia": False,
        "requiere_aceptacion": True,
        "estado_match": "sin_proponer",
        "voluntario_asignado": _formatear_voluntario(voluntario, dist_exacta),
        "destinatario_o_comercio": {
            "nombre": dest_nombre,
            "detalle": dest_detalle,
            "ubicacion": dest_ubicacion,
            "lat": dest_lat,
            "lng": dest_lng,
        },
        "justificacion_emparejamiento": (
            f"{voluntario['nombre']} ({voluntario['rol']}) está a {dist_exacta} m exactos de {dest_ubicacion}, "
            f"y domina {', '.join(voluntario['habilidades'][:3])}."
        ),
        "mensaje_whatsapp": mensaje,
        "canal_sugerido": "Match bilateral + WhatsApp (Letra clara)",
        "pasos_rapidos": [
            f"Proponer match a {voluntario['nombre']}.",
            "Esperar aceptación de la contraparte (o reasignar al instante).",
            "Confirmar visita y aviso en letra clara.",
        ],
        "ruta_mapa": _construir_ruta_mapa(
            voluntario, dest_nombre, dest_lat, dest_lng, dist_exacta, "Cuidado Mayor"
        ),
        "solicitud_id": sol_relacionada["id"] if sol_relacionada else None,
    }


def _construir_tarjetas_mesa_compartida(
    prob: float,
    estado_comunidad: dict[str, Any],
    contexto: dict[str, Any],
    usados: set[str],
    radio_metros: int = 500,
    punto_referencia: dict[str, Any] | None = None,
    detalle_personalizado: str | None = None,
) -> list[dict[str, Any]]:
    """Construye recomendaciones accionables por cercanía para Mesa Compartida."""
    voluntarios = estado_comunidad.get("voluntarios", [])
    comercios = estado_comunidad.get("comercios", [])
    solicitudes = estado_comunidad.get("solicitudes_activas", [])
    sol_relacionada = next(
        (s for s in solicitudes if s.get("estado") in ("abierta", "pendiente_aceptacion") and s.get("pilar") == "Mesa Compartida"),
        None,
    )

    if punto_referencia and punto_referencia.get("lat") is not None:
        dest_lat = float(punto_referencia["lat"])
        dest_lng = float(punto_referencia["lng"])
        dest_nombre = punto_referencia.get("solicitante") or "Punto de entrega/retiro vecinal"
        dest_ubicacion = punto_referencia.get("direccion_ref") or "Punto marcado en el mapa"
        dest_detalle = detalle_personalizado or "Requerimiento geolocalizado de alimentos"

        vol_trans, dist_exacta = _seleccionar_voluntario(
            voluntarios,
            ["transporte_alimentos", "retiro_excedentes", "distribucion_alimentos", "logistica"],
            excluir_ids=usados,
            target_lat=dest_lat,
            target_lng=dest_lng,
        )
        if vol_trans is None:
            return [
                _tarjeta_sin_cobertura(
                    "Mesa Compartida",
                    prob,
                    radio_metros,
                    dest_nombre,
                    dest_detalle,
                    dest_ubicacion,
                    dest_lat,
                    dest_lng,
                )
            ]
        usados.add(vol_trans["id"])
        return [
            {
                "id": f"act-mesa-{uuid.uuid4().hex[:6]}",
                "pilar": "Mesa Compartida",
                "titulo": f"Coordinación alimentaria en {dest_ubicacion}",
                "alerta_natural": (
                    f"Requerimiento alimentario activo en {dest_ubicacion}. "
                    f"{vol_trans['nombre']} está a {dist_exacta} m para confirmar retiro/entrega."
                ),
                "prioridad": "alta",
                "probabilidad_origen": round(prob, 4),
                "es_emergencia": False,
                "requiere_aceptacion": True,
                "estado_match": "sin_proponer",
                "voluntario_asignado": _formatear_voluntario(vol_trans, dist_exacta),
                "destinatario_o_comercio": {
                    "nombre": dest_nombre,
                    "detalle": dest_detalle,
                    "ubicacion": dest_ubicacion,
                    "lat": dest_lat,
                    "lng": dest_lng,
                },
                "justificacion_emparejamiento": (
                    f"{vol_trans['nombre']} está a {dist_exacta} m del punto marcado y cuenta con "
                    f"{', '.join(vol_trans.get('recursos', [])[:2])}."
                ),
                "mensaje_whatsapp": (
                    f"Hola {vol_trans['nombre']}, tenemos un match propuesto de Mesa Compartida en {dest_ubicacion} "
                    f"(a {dist_exacta} m de ti): «{detalle_personalizado or dest_detalle}». ¿Aceptas cubrirlo?"
                ),
                "canal_sugerido": "Match bilateral + WhatsApp logístico",
                "pasos_rapidos": [
                    f"Proponer match a {vol_trans['nombre']} ({dist_exacta} m).",
                    "Confirmar aceptación de retiro y entrega.",
                ],
                "ruta_mapa": _construir_ruta_mapa(
                    vol_trans, dest_nombre, dest_lat, dest_lng, dist_exacta, "Mesa Compartida"
                ),
                "solicitud_id": sol_relacionada["id"] if sol_relacionada else None,
            }
        ]

    if not comercios:
        return [
            _tarjeta_sin_cobertura(
                "Mesa Compartida",
                prob,
                radio_metros,
                "Comercios del barrio",
                f"Sin comercios adheridos dentro de {radio_metros} m",
                "Radio seleccionado",
                None,
                None,
            )
        ]

    com_1 = comercios[0]
    vol_transporte, dist_1 = _seleccionar_voluntario(
        voluntarios,
        ["transporte_alimentos", "retiro_excedentes", "logistica"],
        excluir_ids=usados,
        target_lat=com_1.get("lat"),
        target_lng=com_1.get("lng"),
    )
    if vol_transporte is None:
        return [
            _tarjeta_sin_cobertura(
                "Mesa Compartida",
                prob,
                radio_metros,
                com_1["nombre"],
                f"Cierre {com_1['horario_cierre']} · {com_1['excedente_habitual']}",
                com_1["direccion_ref"],
                com_1.get("lat"),
                com_1.get("lng"),
            )
        ]
    usados.add(vol_transporte["id"])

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
            "es_emergencia": False,
            "requiere_aceptacion": True,
            "estado_match": "sin_proponer",
            "voluntario_asignado": _formatear_voluntario(vol_transporte, dist_1),
            "destinatario_o_comercio": {
                "nombre": com_1["nombre"],
                "detalle": f"Cierre {com_1['horario_cierre']} · {com_1['excedente_habitual']}",
                "ubicacion": f"{com_1['direccion_ref']} → {com_1['destino_sugerido']}",
                "lat": com_1.get("lat"),
                "lng": com_1.get("lng"),
            },
            "justificacion_emparejamiento": (
                f"{vol_transporte['nombre']} está a {dist_1} m exactos de {com_1['nombre']} y cuenta con "
                f"{', '.join(vol_transporte.get('recursos', [])[:2])}."
            ),
            "mensaje_whatsapp": (
                f"Hola {vol_transporte['nombre']}, alerta rápida de Mesa Compartida: {com_1['encargado']} de "
                f"{com_1['nombre']} ({com_1['direccion_ref']}, a {dist_1} m de ti) tiene {com_1['excedente_habitual']} "
                f"para retirar antes de las {com_1['horario_cierre']}. ¿Aceptas el retiro?"
            ),
            "canal_sugerido": "Match bilateral + WhatsApp logístico",
            "pasos_rapidos": [
                f"Enviar propuesta de match a {vol_transporte['nombre']}.",
                f"Confirmar aceptación antes de las {com_1['horario_cierre']}.",
                f"Entregar en {com_1['destino_sugerido']}.",
            ],
            "ruta_mapa": _construir_ruta_mapa(
                vol_transporte,
                com_1["nombre"],
                com_1.get("lat"),
                com_1.get("lng"),
                dist_1,
                "Mesa Compartida",
            ),
            "solicitud_id": sol_relacionada["id"] if sol_relacionada else None,
        }
    ]

    if prob >= 0.72 and len(comercios) > 1:
        com_2 = comercios[1]
        vol_distribucion, dist_2 = _seleccionar_voluntario(
            voluntarios,
            ["distribucion_alimentos", "cocina_comunitaria", "compras"],
            excluir_ids=usados,
            target_lat=com_2.get("lat"),
            target_lng=com_2.get("lng"),
        )
        if vol_distribucion is not None:
            usados.add(vol_distribucion["id"])
            tarjetas.append(
                {
                    "id": f"act-mesa2-{uuid.uuid4().hex[:6]}",
                    "pilar": "Mesa Compartida",
                    "titulo": f"Distribución de frutas y verduras desde {com_2['nombre']}",
                    "alerta_natural": (
                        f"{com_2['nombre']} cierra a las {com_2['horario_cierre']} con {com_2['excedente_habitual']}. "
                        f"{vol_distribucion['nombre']} está a {dist_2} m."
                    ),
                    "prioridad": "media",
                    "probabilidad_origen": round(prob, 4),
                    "es_emergencia": False,
                    "requiere_aceptacion": True,
                    "estado_match": "sin_proponer",
                    "voluntario_asignado": _formatear_voluntario(vol_distribucion, dist_2),
                    "destinatario_o_comercio": {
                        "nombre": com_2["nombre"],
                        "detalle": f"Cierre {com_2['horario_cierre']} · {com_2['excedente_habitual']}",
                        "ubicacion": f"{com_2['direccion_ref']} → {com_2['destino_sugerido']}",
                        "lat": com_2.get("lat"),
                        "lng": com_2.get("lng"),
                    },
                    "justificacion_emparejamiento": (
                        f"{vol_distribucion['nombre']} coordina la red alimentaria a {dist_2} m exactos "
                        f"y tiene bolsas reutilizables listas para repartir."
                    ),
                    "mensaje_whatsapp": (
                        f"Hola {vol_distribucion['nombre']}, en {com_2['nombre']} (a {dist_2} m) quedan "
                        f"{com_2['excedente_habitual']} antes de las {com_2['horario_cierre']}. ¿Aceptas coordinarlo?"
                    ),
                    "canal_sugerido": "Match bilateral + WhatsApp Red Alimentaria",
                    "pasos_rapidos": [
                        f"Proponer match a {vol_distribucion['nombre']}.",
                        f"Distribuir cajones en {com_2['destino_sugerido']} tras aceptación.",
                    ],
                    "ruta_mapa": _construir_ruta_mapa(
                        vol_distribucion,
                        com_2["nombre"],
                        com_2.get("lat"),
                        com_2.get("lng"),
                        dist_2,
                        "Mesa Compartida",
                    ),
                    "solicitud_id": None,
                }
            )

    return tarjetas


def _construir_tarjetas_manos_barrio(
    prob: float,
    estado_comunidad: dict[str, Any],
    contexto: dict[str, Any],
    usados: set[str],
    radio_metros: int = 500,
    punto_referencia: dict[str, Any] | None = None,
    enfoque: str = "mixto",
    detalle_personalizado: str | None = None,
) -> list[dict[str, Any]]:
    """Construye recomendaciones de oficios, reparación preventiva, tutorías o préstamo."""
    voluntarios = estado_comunidad.get("voluntarios", [])
    solicitudes = estado_comunidad.get("solicitudes_activas", [])
    sol_relacionada = next(
        (s for s in solicitudes if s.get("estado") in ("abierta", "pendiente_aceptacion") and s.get("pilar") == "Manos del Barrio"),
        None,
    )

    if punto_referencia and punto_referencia.get("lat") is not None:
        dest_lat = float(punto_referencia["lat"])
        dest_lng = float(punto_referencia["lng"])
        dest_nombre = punto_referencia.get("solicitante") or "Hogar solicitante en el mapa"
        dest_ubicacion = punto_referencia.get("direccion_ref") or "Punto marcado en el mapa"
        dest_detalle = detalle_personalizado or "Requerimiento de oficio o herramienta"
    elif sol_relacionada:
        dest_lat = sol_relacionada.get("lat")
        dest_lng = sol_relacionada.get("lng")
        dest_nombre = sol_relacionada["solicitante"]
        dest_ubicacion = sol_relacionada.get("direccion_ref", "Pasaje Los Aromos")
        dest_detalle = sol_relacionada["descripcion"]
    else:
        centro = (estado_comunidad.get("barrio") or {}).get("centro") or {"lat": -33.4465, "lng": -70.6258}
        dest_lat = float(centro["lat"])
        dest_lng = float(centro["lng"])
        dest_nombre = "Hogares priorizados del barrio"
        dest_ubicacion = "Villa Esperanza Norte"
        dest_detalle = detalle_personalizado or "Mantención preventiva y préstamo de herramientas"

    lluvia = bool(contexto.get("lluvia", 0))
    dia_semana = int(contexto.get("dia_semana", 2))
    tarjetas: list[dict[str, Any]] = []

    if enfoque in ("reparacion", "mixto"):
        vol_oficio, dist_oficio = _seleccionar_voluntario(
            voluntarios,
            ["gasfiteria", "reparaciones_hogar", "sellado_techumbres", "electricidad", "carpinteria"],
            excluir_ids=usados,
            target_lat=dest_lat,
            target_lng=dest_lng,
        )
        if vol_oficio is None:
            return [
                _tarjeta_sin_cobertura(
                    "Manos del Barrio",
                    prob,
                    radio_metros,
                    dest_nombre,
                    dest_detalle,
                    dest_ubicacion,
                    dest_lat,
                    dest_lng,
                )
            ]
        usados.add(vol_oficio["id"])

        if detalle_personalizado:
            titulo = "Reparación domiciliaria / banco de oficios"
            alerta = (
                f"Necesidad de oficio detectada en {dest_ubicacion}: «{detalle_personalizado}». "
                f"{vol_oficio['nombre']} está a {dist_oficio} m exactos."
            )
            mensaje = (
                f"Hola {vol_oficio['nombre']}, un vecino en {dest_ubicacion} necesita apoyo con: "
                f"«{detalle_personalizado}». Estás a {dist_oficio} m. ¿Aceptas tomar este apoyo?"
            )
        elif lluvia:
            titulo = "Revisión preventiva de filtraciones y llaves por lluvia"
            alerta = (
                f"La lluvia incrementa fallas en techumbres y llaves. {vol_oficio['nombre']} está a "
                f"{dist_oficio} m de {dest_ubicacion} para revisión preventiva."
            )
            mensaje = (
                f"Hola {vol_oficio['nombre']}, por la lluvia de hoy proponemos match preventivo en {dest_ubicacion} "
                f"(a {dist_oficio} m de ti). ¿Confirmas disponibilidad de 30 min?"
            )
        else:
            titulo = "Arreglo domiciliario y préstamo de herramientas"
            alerta = (
                f"Alta actividad en el hogar: {vol_oficio['nombre']} (a {dist_oficio} m) puede resolver "
                f"reparaciones pendientes y prestar herramientas."
            )
            mensaje = (
                f"Hola {vol_oficio['nombre']}, tenemos solicitud abierta en Manos del Barrio en {dest_ubicacion} "
                f"(a {dist_oficio} m). ¿Aceptas agendar una hora esta mañana?"
            )

        tarjetas.append(
            {
                "id": f"act-manos-{uuid.uuid4().hex[:6]}",
                "pilar": "Manos del Barrio",
                "titulo": titulo,
                "alerta_natural": alerta,
                "prioridad": "alta" if prob >= 0.70 or detalle_personalizado else "media",
                "probabilidad_origen": round(prob, 4),
                "es_emergencia": False,
                "requiere_aceptacion": True,
                "estado_match": "sin_proponer",
                "voluntario_asignado": _formatear_voluntario(vol_oficio, dist_oficio),
                "destinatario_o_comercio": {
                    "nombre": dest_nombre,
                    "detalle": dest_detalle,
                    "ubicacion": dest_ubicacion,
                    "lat": dest_lat,
                    "lng": dest_lng,
                },
                "justificacion_emparejamiento": (
                    f"{vol_oficio['nombre']} domina {', '.join(vol_oficio['habilidades'][:3])}, "
                    f"vive a {dist_oficio} m exactos de {dest_ubicacion} y aporta {', '.join(vol_oficio['recursos'][:2])}."
                ),
                "mensaje_whatsapp": mensaje,
                "canal_sugerido": "Match bilateral + WhatsApp (Banco de Tiempo)",
                "pasos_rapidos": [
                    f"Proponer match a {vol_oficio['nombre']}.",
                    f"Confirmar horario con {dest_nombre} tras aceptación.",
                ],
                "ruta_mapa": _construir_ruta_mapa(
                    vol_oficio, dest_nombre, dest_lat, dest_lng, dist_oficio, "Manos del Barrio"
                ),
                "solicitud_id": sol_relacionada["id"] if sol_relacionada else None,
            }
        )

    if enfoque == "tutoria" or (dia_semana >= 5 and prob >= 0.60):
        sede_lat, sede_lng = dest_lat, dest_lng
        vol_tutor, dist_tutor = _seleccionar_voluntario(
            voluntarios,
            ["tutoria_escolar", "matematicas", "lectura", "apoyo_digital"],
            excluir_ids=usados,
            target_lat=sede_lat,
            target_lng=sede_lng,
        )
        if vol_tutor is not None:
            usados.add(vol_tutor["id"])
            tarjetas.append(
                {
                    "id": f"act-tutor-{uuid.uuid4().hex[:6]}",
                    "pilar": "Manos del Barrio",
                    "titulo": "Jornada de tutoría escolar y préstamo de herramientas",
                    "alerta_natural": (
                        f"El fin de semana concentra demanda de reforzamiento escolar y préstamo de herramientas. "
                        f"{vol_tutor['nombre']} está a {dist_tutor} m."
                    ),
                    "prioridad": "alta" if prob >= 0.70 else "media",
                    "probabilidad_origen": round(prob, 4),
                    "es_emergencia": False,
                    "requiere_aceptacion": True,
                    "estado_match": "sin_proponer",
                    "voluntario_asignado": _formatear_voluntario(vol_tutor, dist_tutor),
                    "destinatario_o_comercio": {
                        "nombre": "Estudiantes y familias de Villa Esperanza",
                        "detalle": "Reforzamiento escolar + banco de préstamo (taladro, silla de ruedas, muletas)",
                        "ubicacion": dest_ubicacion,
                        "lat": sede_lat,
                        "lng": sede_lng,
                    },
                    "justificacion_emparejamiento": (
                        f"{vol_tutor['nombre']} ({vol_tutor['rol']}) está disponible a {dist_tutor} m "
                        f"y cuenta con notebook, impresora y guías."
                    ),
                    "mensaje_whatsapp": (
                        f"Hola {vol_tutor['nombre']}, se propone bloque de tutoría escolar hoy en {dest_ubicacion} "
                        f"(a {dist_tutor} m). ¿Aceptas confirmar a las 11:30 hrs?"
                    ),
                    "canal_sugerido": "Match bilateral + WhatsApp comunitario",
                    "pasos_rapidos": [
                        f"Proponer match a {vol_tutor['nombre']}.",
                        "Confirmar asistencia de estudiantes tras aceptación.",
                    ],
                    "ruta_mapa": _construir_ruta_mapa(
                        vol_tutor,
                        "Estudiantes y familias de Villa Esperanza",
                        sede_lat,
                        sede_lng,
                        dist_tutor,
                        "Manos del Barrio",
                    ),
                    "solicitud_id": None,
                }
            )
        elif not tarjetas:
            tarjetas.append(
                _tarjeta_sin_cobertura(
                    "Manos del Barrio",
                    prob,
                    radio_metros,
                    dest_nombre,
                    dest_detalle,
                    dest_ubicacion,
                    dest_lat,
                    dest_lng,
                )
            )

    return tarjetas


def _construir_resumen_ejecutivo(
    prediccion: dict[str, Any],
    num_acciones: int,
    radio_metros: int = 500,
    voluntarios_en_radio: int | None = None,
) -> tuple[str, str]:
    """Genera un resumen ejecutivo cálido en lenguaje natural y nivel de urgencia."""
    dominante = prediccion["categoria_dominante"]
    indice = float(prediccion["indice_prioridad_global"])

    if indice >= 70:
        urgencia = "Alta — Acción inmediata recomendada"
    elif indice >= 45:
        urgencia = "Media — Coordinación preventiva sugerida"
    else:
        urgencia = "Baja — Monitoreo comunitario estable"

    cobertura_txt = (
        f" dentro de un radio de {radio_metros} m ({voluntarios_en_radio} voluntarios cercanos)."
        if voluntarios_en_radio is not None
        else f" dentro de un radio de {radio_metros} m."
    )
    resumen = (
        f"El motor predictivo detectó prioridad {urgencia.split(' — ')[0].lower()} "
        f"(índice {indice}/100) con foco principal en {dominante}. "
        f"Se proponen {num_acciones} matches bilaterales listos para confirmación{cobertura_txt}"
    )
    return resumen, urgencia
