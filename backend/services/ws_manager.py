"""Gestor de conexiones WebSocket liviano para actualizaciones en tiempo real."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket


class ConnectionManager:
    """Administra clientes WebSocket conectados al canal comunitario `/ws/barrio`."""

    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        """Acepta y registra una nueva conexión WebSocket."""
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        """Elimina una conexión cerrada del registro activo."""
        self._connections.discard(websocket)

    async def broadcast(
        self,
        event: str,
        resumen: str,
        entidad_id: str | None = None,
        categoria_notif: str | None = None,
    ) -> None:
        """Difunde un aviso ligero (sin estado completo ni datos privados) a los clientes."""
        if not self._connections:
            return

        payload: dict[str, Any] = {
            "event": event,
            "resumen": resumen,
            "entidad_id": entidad_id,
            "categoria_notif": categoria_notif,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        muertas: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_json(payload)
            except Exception:
                muertas.append(ws)

        for ws in muertas:
            self._connections.discard(ws)
