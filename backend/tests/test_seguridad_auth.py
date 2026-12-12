"""Pruebas de seguridad de imágenes, privacidad de datos públicos, CORS y autenticación."""

from __future__ import annotations

import io
import json

import pytest


def test_subida_rechaza_svg_y_archivos_grandes(client) -> None:
    """Rechaza SVG (XSS) y archivos > 5 MB; acepta PNG válido."""
    svg_bytes = io.BytesIO(b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>')
    r_svg = client.post(
        "/api/alimentos",
        data={"titulo": "Intento XSS"},
        files={"imagen": ("malicioso.svg", svg_bytes, "image/svg+xml")},
    )
    assert r_svg.status_code == 400

    txt_bytes = io.BytesIO(b"no es imagen")
    r_txt = client.post(
        "/api/alimentos",
        data={"titulo": "Texto plano"},
        files={"imagen": ("archivo.txt", txt_bytes, "text/plain")},
    )
    assert r_txt.status_code == 400

    huge_png = io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"A" * (5 * 1024 * 1024 + 64))
    r_huge = client.post(
        "/api/alimentos",
        data={"titulo": "Muy grande"},
        files={"imagen": ("grande.png", huge_png, "image/png")},
    )
    assert r_huge.status_code == 400

    valid_png = io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01")
    r_ok = client.post(
        "/api/alimentos",
        data={"titulo": "Pan amasado", "disponible_hasta": "21:00"},
        files={"imagen": ("pan.png", valid_png, "image/png")},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["oferta"]["disponible_hasta"] == "21:00"


def test_uploads_devuelve_cabeceras_seguridad(client) -> None:
    """Las respuestas de `/uploads/*` incluyen nosniff y Content-Security-Policy."""
    resp = client.get("/uploads/alimentos/almuerzo_casero.svg")
    assert resp.status_code == 200
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert "default-src 'none'" in (resp.headers.get("content-security-policy") or "")


def test_estado_publico_oculta_datos_sensibles(client) -> None:
    """La vista pública no expone teléfonos, salud, pin_hash ni correos completos."""
    resp = client.get("/api/estado-comunidad")
    assert resp.status_code == 200
    data = resp.json()

    for vol in data["voluntarios"]:
        assert "telefono" not in vol
    for com in data["comercios"]:
        assert "telefono" not in com
    for am in data["adultos_mayores"]:
        assert "condicion_salud" not in am
        assert "preferencia_contacto" not in am
    for usr in data["usuarios"]:
        assert "pin_hash" not in usr
        assert "email" not in usr
        assert "***@" in usr["email_enmascarado"]

    raw_text = json.dumps(data, ensure_ascii=False)
    assert "+56 9" not in raw_text
    assert "rosa.morales@barrio.cl" not in raw_text


def test_login_y_modo_auth_obligatorio(client, monkeypatch: pytest.MonkeyPatch) -> None:
    """Valida PIN 1234, rechaza PIN erróneo y exige token cuando NEXO_REQUIRE_AUTH=true."""
    r_bad = client.post(
        "/api/auth/login",
        json={"email": "rosa.morales@barrio.cl", "pin": "9999"},
    )
    assert r_bad.status_code == 401

    r_ok = client.post(
        "/api/auth/login",
        json={"email": "rosa.morales@barrio.cl", "pin": "1234"},
    )
    assert r_ok.status_code == 200
    token = r_ok.json()["token"]
    assert token

    monkeypatch.setenv("NEXO_REQUIRE_AUTH", "true")

    r_unauth = client.post(
        "/api/emergencias",
        json={"tipo": "robo", "descripcion": "Intento sin token en modo seguro"},
    )
    assert r_unauth.status_code == 401

    r_auth = client.post(
        "/api/emergencias",
        json={"tipo": "robo", "descripcion": "Reporte autenticado válido"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r_auth.status_code == 200
    assert r_auth.json()["emergencia"]["reportado_por"] == "Sra. Rosa Morales"
