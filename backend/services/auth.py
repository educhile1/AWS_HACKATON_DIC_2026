"""Autenticación ligera por PIN + token firmado (HMAC) para NexoVecinal AI.

En AWS este módulo se reemplaza por Amazon Cognito + authorizer JWT en API Gateway.
La verificación es opcional: solo se exige con `NEXO_REQUIRE_AUTH=true`.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import time
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_DEV_SECRET = "nexovecinal-dev-secret-cambiar-en-produccion"
TOKEN_TTL_SECONDS = 12 * 60 * 60
PBKDF2_ITERATIONS = 60_000
PBKDF2_SALT = b"nexovecinal-pin-salt"
_WARNED_DEFAULT_SECRET = False


def _get_secret() -> bytes:
    """Lee `NEXO_SECRET` dinámicamente; alerta en logs si se exige auth con el secreto dev."""
    global _WARNED_DEFAULT_SECRET
    raw = os.getenv("NEXO_SECRET", "").strip()
    if not raw:
        if (
            not _WARNED_DEFAULT_SECRET
            and os.getenv("NEXO_REQUIRE_AUTH", "false").strip().lower() == "true"
        ):
            logger.warning(
                "NEXO_REQUIRE_AUTH=true sin NEXO_SECRET configurado; define NEXO_SECRET en producción."
            )
            _WARNED_DEFAULT_SECRET = True
        return DEFAULT_DEV_SECRET.encode("utf-8")
    return raw.encode("utf-8")


def hash_pin(pin: str) -> str:
    """Devuelve el hash PBKDF2-HMAC-SHA256 del PIN en hexadecimal."""
    return hashlib.pbkdf2_hmac(
        "sha256", pin.encode("utf-8"), PBKDF2_SALT, PBKDF2_ITERATIONS
    ).hex()


def verificar_pin(pin: str, pin_hash: str | None) -> bool:
    """Compara en tiempo constante el PIN recibido contra el hash almacenado."""
    if not pin_hash:
        return False
    return hmac.compare_digest(hash_pin(pin), pin_hash)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def crear_token(usuario_id: str, ttl: int = TOKEN_TTL_SECONDS) -> str:
    """Crea un token firmado `payload.firma` con expiración."""
    payload = json.dumps(
        {"sub": usuario_id, "exp": int(time.time()) + ttl}, separators=(",", ":")
    ).encode("utf-8")
    firma = hmac.new(_get_secret(), payload, hashlib.sha256).digest()
    return f"{_b64(payload)}.{_b64(firma)}"


def verificar_token(token: str | None) -> dict[str, Any] | None:
    """Retorna el payload si el token es válido y no ha expirado; si no, `None`."""
    if not token or "." not in token:
        return None
    try:
        payload_b64, firma_b64 = token.split(".", 1)
        payload = _unb64(payload_b64)
        firma = _unb64(firma_b64)
        esperada = hmac.new(_get_secret(), payload, hashlib.sha256).digest()
        if not hmac.compare_digest(firma, esperada):
            return None
        data = json.loads(payload.decode("utf-8"))
        if int(data.get("exp", 0)) < int(time.time()):
            return None
        return data
    except Exception:
        return None


def extraer_bearer(authorization: str | None) -> str | None:
    """Extrae el token de una cabecera `Authorization: Bearer <token>`."""
    if not authorization:
        return None
    partes = authorization.split(" ", 1)
    if len(partes) == 2 and partes[0].lower() == "bearer":
        return partes[1].strip()
    return None
