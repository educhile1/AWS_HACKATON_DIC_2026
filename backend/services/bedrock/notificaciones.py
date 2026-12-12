"""Notificaciones inteligentes por proximidad para ofertas de alimentos."""

from __future__ import annotations

import os
import re
import unicodedata
import uuid
from datetime import datetime, timezone
from typing import Any

from services.repository import calcular_distancia_metros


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
