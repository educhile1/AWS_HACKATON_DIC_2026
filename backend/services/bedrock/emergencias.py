"""Detección de emergencias vecinales y protocolo de actuación."""

from __future__ import annotations

import os
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from services.repository import calcular_distancia_metros

from services.bedrock.comun import (
    CATALOGO_EMERGENCIAS,
    _normalizar_texto,
    coincide,
)


def detectar_emergencia(texto: str) -> dict[str, Any] | None:
    """Detecta si un mensaje corresponde a una emergencia de difusión general inmediata."""
    norm = _normalizar_texto(texto)

    patrones = [
        ("incendio", ["incendio", "fuego", "humo$", "llamas", "se quema", "quemando", "fuga de gas", "explosion"]),
        ("robo", ["robo$", "robaron", "asalto", "asaltaron", "portonazo", "ladron", "entraron a robar", "hurto"]),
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
        if any(coincide(norm, kw) for kw in keywords):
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
    tiene_perdida = any(coincide(norm, w) for w in ("perdio", "extravi", "desaparec", "perdida"))
    if tiene_perdida and any(coincide(norm, w) for w in ("nino", "nina", "hijo", "hija", "menor", "chiquit")):
        meta = CATALOGO_EMERGENCIAS["nino_perdido"]
        return {
            "tipo": meta["tipo"],
            "etiqueta": meta["etiqueta"],
            "titulo": meta["titulo_base"],
            "mensaje_difusion": f"[ALERTA GENERAL - {meta['etiqueta'].upper()}] {texto.strip()}",
            "recomendaciones_inmediatas": meta["recomendaciones"],
        }
    if tiene_perdida and any(coincide(norm, w) for w in ("perro", "perrito", "gato", "gatito", "mascota", "animal")):
        meta = CATALOGO_EMERGENCIAS["animal_perdido"]
        return {
            "tipo": meta["tipo"],
            "etiqueta": meta["etiqueta"],
            "titulo": meta["titulo_base"],
            "mensaje_difusion": f"[ALERTA GENERAL - {meta['etiqueta'].upper()}] {texto.strip()}",
            "recomendaciones_inmediatas": meta["recomendaciones"],
        }

    return None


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
