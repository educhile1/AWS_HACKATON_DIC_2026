"""Servicios de dominio y fábrica de repositorio para NexoVecinal AI."""

from __future__ import annotations

import os

from services.repository import ComunidadRepository


def get_repository() -> ComunidadRepository:
    """Devuelve el repositorio configurado (`REPO_BACKEND=json|dynamodb`)."""
    backend = os.getenv("REPO_BACKEND", "json").strip().lower()
    if backend == "dynamodb":
        from services.repository_dynamodb import ComunidadDynamoRepository

        return ComunidadDynamoRepository()
    return ComunidadRepository()
