"""Adaptador generativo prescriptivo simulando Amazon Bedrock.

Transforma la salida numérica de `sagemaker_adapter.py` más el estado filtrado
geográficamente de `comunidad_db.json` en planes humanos cálidos, matches
bilaterales (necesidad <-> aceptación) y difusión general inmediata de emergencias.
"""

from __future__ import annotations

import os
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from services.repository import calcular_distancia_metros

BEDROCK_MODE = os.getenv("BEDROCK_MODE", "local").strip().lower()
BEDROCK_MODEL_ID = os.getenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20240620-v1:0")

CATALOGO_EMERGENCIAS: dict[str, dict[str, Any]] = {
    "incendio": {
        "tipo": "incendio",
        "etiqueta": "Incendio / Fuego",
        "titulo_base": "Alerta de incendio o fuga de gas en el sector",
        "recomendaciones": [
            "Llamar de inmediato a Bomberos (132) y despejar accesos del pasaje.",
            "Cortar suministro eléctrico y de gas si es seguro hacerlo.",
            "Alertar a vecinos colindantes y adultos mayores para evacuación preventiva.",
        ],
    },
    "robo": {
        "tipo": "robo",
        "etiqueta": "Robo / Seguridad",
        "titulo_base": "Alerta de robo o incidente de seguridad vecinal",
        "recomendaciones": [
            "Contactar a Carabineros (133) y Seguridad Municipal (1414).",
            "Compartir descripción o dirección exacta por el canal vecinal sin exponerse.",
            "Resguardar portones y revisar cámaras del pasaje si las hubiera.",
        ],
    },
    "nino_perdido": {
        "tipo": "nino_perdido",
        "etiqueta": "Niño o niña perdido/a",
        "titulo_base": "Alerta urgente: niño o niña extraviado/a en el barrio",
        "recomendaciones": [
            "Difundir características físicas, vestimenta y último punto visto a todo el barrio.",
            "Revisar plazas, esquinas comerciales y paraderos cercanos de forma coordinada.",
            "Dar aviso inmediato a Carabineros (133) si no aparece en los primeros minutos.",
        ],
    },
    "animal_perdido": {
        "tipo": "animal_perdido",
        "etiqueta": "Animal / Mascota perdida",
        "titulo_base": "Alerta vecinal: mascota extraviada en el sector",
        "recomendaciones": [
            "Compartir foto/descripción y sector exacto a toda la red vecinal.",
            "Revisar patios abiertos, entradas de edificios y plazas cercanas.",
            "Dejar punto de contacto para aviso directo en caso de avistamiento.",
        ],
    },
}

HABILIDADES_POR_PILAR: dict[str, list[str]] = {
    "Cuidado Mayor": ["acompanamiento", "enfermeria", "compras", "farmacia"],
    "Mesa Compartida": ["transporte_alimentos", "retiro_excedentes", "distribucion_alimentos", "logistica"],
    "Manos del Barrio": ["gasfiteria", "reparaciones_hogar", "electricidad", "tutoria_escolar", "carpinteria"],
}


def _normalizar_texto(texto: str) -> str:
    """Convierte a minúsculas y elimina tildes para clasificación robusta."""
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return sin_tildes.lower().strip()


def detectar_emergencia(texto: str) -> dict[str, Any] | None:
    """Detecta si un mensaje corresponde a una emergencia de difusión general inmediata."""
    norm = _normalizar_texto(texto)

    patrones = [
        ("incendio", ["incendio", "fuego", "humo", "llamas", "se quema", "quemando", "fuga de gas", "explosion"]),
        ("robo", ["robo", "robaron", "asalto", "asaltaron", "portonazo", "ladron", "entraron a robar", "hurto"]),
        (
            "nino_perdido",
            [
                "nino perdido", "nina perdida", "se perdio un nino", "se perdio una nina",
                "se perdio mi hijo", "se perdio mi hija", "menor extraviado", "bebe perdido",
                "nino extraviado", "nina extraviada", "perdida de nino", "perdida de ninos",
            ],
        ),
        (
            "animal_perdido",
            [
                "perro perdido", "perra perdida", "gato perdido", "gata perdida", "mascota perdida",
                "se perdio mi perro", "se perdio mi gato", "se escapo mi perro", "animal perdido",
                "perro extraviado", "mascota extraviada",
            ],
        ),
    ]

    for tipo, keywords in patrones:
        if any(kw in norm for kw in keywords):
            meta = CATALOGO_EMERGENCIAS[tipo]
            return {
                "tipo": meta["tipo"],
                "etiqueta": meta["etiqueta"],
                "titulo": meta["titulo_base"],
                "mensaje_difusion": (
                    f"[ALERTA GENERAL - {meta['etiqueta'].upper()}] {texto.strip()} "
                    f"Difundido a toda la red vecinal sin espera de confirmación."
                ),
                "recomendaciones_inmediatas": meta["recomendaciones"],
            }

    # Reglas compuestas adicionales para mayor cobertura en español coloquial
    tiene_perdida = any(w in norm for w in ("perdio", "extravi", "desaparec", "perdida"))
    if tiene_perdida and any(w in norm for w in ("nino", "nina", "hijo", "hija", "menor", "chiquit")):
        meta = CATALOGO_EMERGENCIAS["nino_perdido"]
        return {
            "tipo": meta["tipo"],
            "etiqueta": meta["etiqueta"],
            "titulo": meta["titulo_base"],
            "mensaje_difusion": f"[ALERTA GENERAL - {meta['etiqueta'].upper()}] {texto.strip()}",
            "recomendaciones_inmediatas": meta["recomendaciones"],
        }
    if tiene_perdida and any(w in norm for w in ("perro", "perrito", "gato", "gatito", "mascota", "animal")):
        meta = CATALOGO_EMERGENCIAS["animal_perdido"]
        return {
            "tipo": meta["tipo"],
            "etiqueta": meta["etiqueta"],
            "titulo": meta["titulo_base"],
            "mensaje_difusion": f"[ALERTA GENERAL - {meta['etiqueta'].upper()}] {texto.strip()}",
            "recomendaciones_inmediatas": meta["recomendaciones"],
        }

    return None


def _distancia_hacia(
    item: dict[str, Any],
    target_lat: float | None,
    target_lng: float | None,
) -> int:
    """Calcula la distancia Haversine exacta hacia un destino o usa la distancia al centro."""
    if (
        target_lat is not None
        and target_lng is not None
        and item.get("lat") is not None
        and item.get("lng") is not None
    ):
        return calcular_distancia_metros(
            float(item["lat"]),
            float(item["lng"]),
            float(target_lat),
            float(target_lng),
        )
    return int(item.get("distancia_metros", 999))


def _seleccionar_voluntario(
    voluntarios: list[dict[str, Any]],
    habilidades_preferidas: list[str],
    excluir_ids: set[str] | None = None,
    target_lat: float | None = None,
    target_lng: float | None = None,
    estricto_exclusion: bool = False,
) -> tuple[dict[str, Any] | None, int | None]:
    """Empareja al voluntario disponible con mayor afinidad y menor distancia real."""
    if not voluntarios:
        return None, None

    excluir = excluir_ids or set()
    candidatos = [v for v in voluntarios if v.get("disponible", True) and v.get("id") not in excluir]
    if not candidatos:
        if estricto_exclusion:
            return None, None
        candidatos = [v for v in voluntarios if v.get("disponible", True)] or voluntarios
    if not candidatos:
        return None, None

    def _puntaje(vol: dict[str, Any]) -> tuple[int, int]:
        habs = set(vol.get("habilidades", []))
        coincidencias = sum(1 for h in habilidades_preferidas if h in habs)
        dist = _distancia_hacia(vol, target_lat, target_lng)
        return (-coincidencias, dist)

    elegido = min(candidatos, key=_puntaje)
    dist_exacta = _distancia_hacia(elegido, target_lat, target_lng)
    return elegido, dist_exacta


def buscar_siguiente_voluntario(
    pilar: str,
    voluntarios_en_radio: list[dict[str, Any]],
    excluir_ids: set[str],
    target_lat: float | None = None,
    target_lng: float | None = None,
) -> tuple[dict[str, Any] | None, int | None]:
    """Busca el siguiente voluntario disponible para reasignar un match rechazado."""
    habilidades = HABILIDADES_POR_PILAR.get(pilar, ["acompanamiento", "compras"])
    return _seleccionar_voluntario(
        voluntarios_en_radio,
        habilidades,
        excluir_ids=excluir_ids,
        target_lat=target_lat,
        target_lng=target_lng,
        estricto_exclusion=True,
    )


def _seleccionar_adulto_mayor(
    adultos_mayores: list[dict[str, Any]],
    contexto: dict[str, Any],
) -> dict[str, Any] | None:
    """Elige al adulto mayor con mayor prioridad según lluvia, movilidad y días sin contacto."""
    if not adultos_mayores:
        return None

    lluvia = bool(contexto.get("lluvia", 0))

    def _prioridad(am: dict[str, Any]) -> tuple[int, int]:
        dias = int(am.get("dias_sin_contacto", 0))
        mov = _normalizar_texto(am.get("condicion_movilidad", ""))
        sensible_lluvia = 2 if (lluvia and ("lluvia" in mov or "andador" in mov or "baston" in mov)) else 0
        return (-(dias + sensible_lluvia), -int(am.get("edad", 70)))

    return min(adultos_mayores, key=_prioridad)


def _formatear_voluntario(
    vol: dict[str, Any],
    distancia_exacta: int | None = None,
) -> dict[str, Any]:
    """Proyecta los campos clave del voluntario incluyendo coordenadas exactas."""
    return {
        "id": vol["id"],
        "nombre": vol["nombre"],
        "rol": vol.get("rol", "Voluntario vecinal"),
        "distancia_metros": distancia_exacta if distancia_exacta is not None else vol.get("distancia_metros", 0),
        "lat": vol.get("lat"),
        "lng": vol.get("lng"),
        "telefono": vol.get("telefono", ""),
        "habilidades": vol.get("habilidades", []),
        "recursos": vol.get("recursos", []),
        "sector": vol.get("sector", ""),
    }


def _construir_ruta_mapa(
    vol: dict[str, Any] | None,
    dest_nombre: str,
    dest_lat: float | None,
    dest_lng: float | None,
    dist_exacta: int | None,
    pilar: str,
) -> dict[str, Any] | None:
    """Construye la estructura `ruta_mapa` para trazar la línea en Leaflet."""
    if (
        vol is None
        or vol.get("lat") is None
        or vol.get("lng") is None
        or dest_lat is None
        or dest_lng is None
    ):
        return None
    return {
        "origen": {
            "lat": float(vol["lat"]),
            "lng": float(vol["lng"]),
            "label": vol["nombre"],
        },
        "destino": {
            "lat": float(dest_lat),
            "lng": float(dest_lng),
            "label": dest_nombre,
        },
        "distancia_metros": int(dist_exacta if dist_exacta is not None else 0),
        "pilar": pilar,
    }


def _tarjeta_sin_cobertura(
    pilar: str,
    prob: float,
    radio_metros: int,
    dest_nombre: str,
    dest_detalle: str,
    dest_ubicacion: str,
    dest_lat: float | None,
    dest_lng: float | None,
) -> dict[str, Any]:
    """Retorna una tarjeta informativa segura cuando no existen voluntarios dentro del radio."""
    return {
        "id": f"act-nocov-{uuid.uuid4().hex[:6]}",
        "pilar": pilar,
        "titulo": f"Sin voluntarios disponibles dentro de {radio_metros} m",
        "alerta_natural": (
            f"No se encontraron voluntarios disponibles en un radio de {radio_metros} m alrededor del punto "
            f"seleccionado. Amplía el radio de búsqueda a 500 m o 1000 m para proponer un match cercano."
        ),
        "prioridad": "alta",
        "probabilidad_origen": round(prob, 4),
        "es_emergencia": False,
        "requiere_aceptacion": True,
        "estado_match": "sin_cobertura",
        "sin_cobertura": True,
        "voluntario_asignado": None,
        "destinatario_o_comercio": {
            "nombre": dest_nombre,
            "detalle": dest_detalle,
            "ubicacion": dest_ubicacion,
            "lat": dest_lat,
            "lng": dest_lng,
        },
        "justificacion_emparejamiento": (
            f"El filtrado Haversine estricto en {radio_metros} m excluyó voluntarios más alejados."
        ),
        "mensaje_whatsapp": (
            f"Aviso de NexoVecinal: necesitamos apoyo de {pilar} en {dest_ubicacion}. "
            f"Ampliando búsqueda a 1000 m para proponer match con un voluntario disponible."
        ),
        "canal_sugerido": "Ampliación de radio recomendada (500 m / 1000 m)",
        "pasos_rapidos": [
            "Seleccionar radio de 500 m o 1000 m en el mapa.",
            "Proponer match automático por cercanía.",
        ],
        "ruta_mapa": None,
        "solicitud_id": None,
    }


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
            f"Hola {dest_nombre}, le escribe {voluntario['nombre']} de NexoVecinal (a {dist_exacta} m). "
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

    motor = (
        "bedrock-local-prescriptivo-v1 (fallback automático)"
        if BEDROCK_MODE == "live"
        else "bedrock-local-prescriptivo-v1"
    )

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
        "abuel", "mayor", "ancian", "medic", "remedi", "farmac", "presion",
        "baston", "andador", "sola", "solo", "acompan", "consulta", "receta",
    ]
    keywords_mesa = [
        "pan", "verdur", "frut", "aliment", "comida", "excedent", "comedor",
        "olla", "cierre", "almacen", "yogur", "leche", "colacion", "sobr",
    ]
    keywords_manos = [
        "llave", "gote", "fuga", "gasfiter", "caneria", "agua",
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
        "motor": "bedrock-local-prescriptivo-v1 (NLU + Match Bilateral)",
        "modo": "local",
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


def generar_notificaciones_alimento(
    oferta: dict[str, Any],
    vecinos_alimentacion: list[dict[str, Any]],
    prediccion_sagemaker: dict[str, Any],
) -> list[dict[str, Any]]:
    """Genera notificaciones prioritarias para vecinos cercanos con necesidad 'Alimentación'."""
    modalidad_txt = (
        "GRATIS"
        if oferta.get("modalidad") == "gratis"
        else f"Bajo costo (${oferta.get('precio_simbolico', 0)})"
    )
    estado_txt = (
        "lista para servir"
        if oferta.get("estado_alimento") == "lista_para_servir"
        else "cruda / insumos para cocinar"
    )
    prob_mesa = float(prediccion_sagemaker.get("prob_excedente_alimentos", 0.5))

    notificaciones: list[dict[str, Any]] = []
    for vecino in vecinos_alimentacion:
        dist = int(vecino.get("distancia_metros", 0))
        mins = max(1, int(round(dist / 80.0)))
        notificaciones.append(
            {
                "id": f"notif-{uuid.uuid4().hex[:6]}",
                "usuario_id": vecino["id"],
                "usuario_nombre": vecino["nombre"],
                "alimento_id": oferta["id"],
                "distancia_metros": dist,
                "minutos_caminando": mins,
                "prioridad": "alta" if prob_mesa >= 0.45 or dist <= 400 else "media",
                "titulo": f"Nueva comida {modalidad_txt} a {dist} m ({mins} min caminando)",
                "mensaje": (
                    f"Hola {vecino['nombre']}, {oferta['ofertante_nombre']} publicó «{oferta['titulo']}» "
                    f"({estado_txt}, {oferta['raciones_disponibles']} porciones) a solo {dist} m de tu casa."
                ),
                "creada_en": datetime.now(timezone.utc).isoformat(),
            }
        )
    return notificaciones


def generar_protocolo_emergencia(
    emergencia: dict[str, Any],
    adultos_mayores_en_zona: list[dict[str, Any]],
) -> dict[str, Any]:
    """Genera protocolo claro de emergencia destacando adultos mayores en la zona afectada."""
    tipo = emergencia.get("tipo", "robo")
    meta = CATALOGO_EMERGENCIAS.get(tipo, CATALOGO_EMERGENCIAS["robo"])

    if adultos_mayores_en_zona:
        nombres = ", ".join(
            f"{am['nombre']} ({am['direccion_ref']}, {am.get('distancia_metros', '?')} m)"
            for am in adultos_mayores_en_zona[:3]
        )
        resguardo_texto = (
            f"ATENCIÓN PRIORITARIA: Se detectaron {len(adultos_mayores_en_zona)} adultos mayores "
            f"en la zona afectada: {nombres}. Priorizar contacto y resguardo inmediato."
        )
    else:
        resguardo_texto = (
            "No hay adultos mayores registrados dentro del radio crítico inmediato, "
            "mantener vigilancia preventiva en todo el barrio."
        )

    return {
        "titulo": f"Protocolo Bedrock — {meta['etiqueta']}",
        "resumen": (
            f"Alerta activa en {emergencia.get('direccion_ref', 'el barrio')}. "
            f"{resguardo_texto}"
        ),
        "pasos": meta["recomendaciones"],
        "adultos_mayores_priorizados": [
            {
                "id": am["id"],
                "nombre": am["nombre"],
                "direccion_ref": am["direccion_ref"],
                "condicion_movilidad": am.get("condicion_movilidad", ""),
                "distancia_metros": am.get("distancia_metros"),
            }
            for am in adultos_mayores_en_zona
        ],
    }
