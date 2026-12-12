"""Servicios de dominio y fábrica de repositorio para NexoVecinal AI."""

from __future__ import annotations

import os

from services.repository import ComunidadRepository


def get_repository() -> ComunidadRepository:
    """Devuelve el repositorio configurado (`REPO_BACKEND=sqlite|json|dynamodb`)."""
    backend = os.getenv("REPO_BACKEND", "sqlite").strip().lower()
    if backend == "dynamodb":
        from services.repository_dynamodb import ComunidadDynamoRepository

        return ComunidadDynamoRepository()
    if backend == "json":
        return ComunidadRepository()
    from services.repository_sqlite import ComunidadSQLiteRepository

    return ComunidadSQLiteRepository()
