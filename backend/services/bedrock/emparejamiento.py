"""Selección de voluntarios por afinidad y distancia Haversine."""

from __future__ import annotations

import os
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from services.repository import calcular_distancia_metros

from services.bedrock.comun import (
    HABILIDADES_POR_PILAR,
    _normalizar_texto,
)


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
            f"Aviso de BarrioVivo AI: necesitamos apoyo de {pilar} en {dest_ubicacion}. "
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
