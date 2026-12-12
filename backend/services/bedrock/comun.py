"""Constantes compartidas y utilidades de texto del adaptador Bedrock."""

from __future__ import annotations

import os
import re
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


def bedrock_live_activo() -> bool:
    """Indica si `BEDROCK_MODE=live` está activo (se lee en cada llamada, útil para pruebas)."""
    return os.getenv("BEDROCK_MODE", "local").strip().lower() == "live"


def coincide(norm: str, termino: str) -> bool:
    """Coincidencia por palabra sobre texto ya normalizado.

    - `"abuel"`   -> raíz: coincide con palabras que *comienzan* así (abuela, abuelo...).
    - `"pan$"`    -> palabra exacta: coincide con "pan" pero no con "pantalla".
    """
    if termino.endswith("$"):
        patron = r"\b" + re.escape(termino[:-1]) + r"\b"
    else:
        patron = r"\b" + re.escape(termino)
    return re.search(patron, norm) is not None


def contar_coincidencias(norm: str, terminos: list[str] | tuple[str, ...]) -> int:
    """Cuenta cuántos términos de una lista aparecen en el texto normalizado."""
    return sum(1 for t in terminos if coincide(norm, t))
