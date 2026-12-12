"""Gestor de conexiones WebSocket para actualizaciones en tiempo real del barrio."""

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
        estado_comunidad: dict[str, Any] | None = None,
    ) -> None:
        """Difunde un evento JSON a todos los navegadores conectados."""
        if not self._connections:
            return

        payload: dict[str, Any] = {
            "event": event,
            "resumen": resumen,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if estado_comunidad is not None:
            payload["estado_comunidad"] = estado_comunidad

        muertas: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_json(payload)
            except Exception:
                muertas.append(ws)

        for ws in muertas:
            self._connections.discard(ws)
