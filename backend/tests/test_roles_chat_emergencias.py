"""Pruebas de roles en match bilateral, chat interno sin teléfonos y confirmación <= 2 m de emergencias."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

import main
from scripts.export_to_aws import exportar_bundle_aws
from services.repository_sqlite import ComunidadSQLiteRepository


def _login_token(client: TestClient, email: str, pin: str = "1234") -> str:
    resp = client.post("/api/auth/login", json={"email": email, "pin": pin})
    assert resp.status_code == 200
    return resp.json()["token"]


def test_roles_match_bilateral_y_chat_interno_sin_telefono(client: TestClient) -> None:
    """Solo el ofertante/voluntario asignado acepta el match; ambos chatean sin exponer teléfonos."""
    tok_rosa = _login_token(client, "rosa.morales@barrio.cl")
    tok_carlos = _login_token(client, "carlos.cocina@barrio.cl")

    # Rosa solicita almuerzo de Carlos (alim-01)
    r_sol = client.post(
        "/api/alimentos/alim-01/solicitar",
        json={"solicitante_id": "usr-01", "solicitante_nombre": "Sra. Rosa Morales"},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_sol.status_code == 200
    match_id = r_sol.json()["match"]["id"]

    # Rosa (solicitante) intenta aceptar -> 403
    r_forb = client.post(
        f"/api/matches/{match_id}/responder",
        json={"decision": "aceptar"},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_forb.status_code == 403

    # Carlos (ofertante asignado) acepta -> 200
    r_ok = client.post(
        f"/api/matches/{match_id}/responder",
        json={"decision": "aceptar"},
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["match"]["estado"] == "aceptado"

    # Ningún match público expone teléfono
    estado_pub = client.get("/api/estado-comunidad").json()
    for m in estado_pub["matches"]:
        assert "voluntario_telefono" not in m

    # Chat interno bidireccional
    r_m1 = client.post(
        f"/api/matches/{match_id}/mensajes",
        json={"texto": "Hola Carlos, ya salgo al portón"},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_m1.status_code == 200
    assert r_m1.json()["mensaje_enviado"]["rol_remitente"] == "receptor"

    r_m2 = client.post(
        f"/api/matches/{match_id}/mensajes",
        json={"texto": "Perfecto Sra. Rosa, llego en 2 minutos"},
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_m2.status_code == 200
    assert r_m2.json()["mensaje_enviado"]["rol_remitente"] == "entregador"

    r_list = client.get(f"/api/matches/{match_id}/mensajes")
    assert r_list.status_code == 200
    msgs = r_list.json()["mensajes"]
    assert len(msgs) == 2
    assert msgs[0]["remitente_nombre"] == "Sra. Rosa Morales"
    assert msgs[1]["remitente_nombre"] == "Carlos Riquelme"


def test_confirmacion_emergencia_estricta_2_metros(client: TestClient) -> None:
    """Rechaza si está a > 2 m; cierra la emergencia cuando 2 vecinos distintos confirman <= 2 m."""
    tok_rosa = _login_token(client, "rosa.morales@barrio.cl")
    tok_carlos = _login_token(client, "carlos.cocina@barrio.cl")

    # emg-01 está en lat=-33.4469, lng=-70.6261
    # 1. A ~50 metros -> 403
    r_lejos = client.post(
        "/api/emergencias/emg-01/confirmar-control",
        json={"lat": -33.4473, "lng": -70.6264},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_lejos.status_code == 403
    assert "2 metros o menos" in r_lejos.json()["detail"]

    # 2. Rosa confirma a <= 2 m (misma coordenada) -> 1/2, sigue activa
    r_c1 = client.post(
        "/api/emergencias/emg-01/confirmar-control",
        json={"lat": -33.4469, "lng": -70.6261},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_c1.status_code == 200
    assert r_c1.json()["resuelta"] is False
    assert r_c1.json()["total_confirmaciones"] == 1
    assert r_c1.json()["distancia_metros"] <= 2.0

    # 3. Rosa intenta duplicar confirmación -> 400
    r_dup = client.post(
        "/api/emergencias/emg-01/confirmar-control",
        json={"lat": -33.4469, "lng": -70.6261},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_dup.status_code == 400

    # 4. Carlos confirma a ~1 metro de distancia -> 2/2, se resuelve
    r_c2 = client.post(
        "/api/emergencias/emg-01/confirmar-control",
        json={"lat": -33.446909, "lng": -70.6261},
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_c2.status_code == 200
    assert r_c2.json()["resuelta"] is True
    assert r_c2.json()["total_confirmaciones"] == 2
    assert r_c2.json()["emergencia"]["estado"] == "resuelta"


def test_sqlite_y_export_incluyen_chat_y_confirmaciones(tmp_path: Path, monkeypatch) -> None:
    """Persiste mensajes_match y emergencia_confirmaciones en SQLite con FK OK y los exporta."""
    db_file = tmp_path / "chat_emg.db"
    repo_sql = ComunidadSQLiteRepository(db_path=db_file)
    monkeypatch.setattr(main, "repo", repo_sql)
    c = TestClient(main.app)

    tok_rosa = _login_token(c, "rosa.morales@barrio.cl")
    r_sol = c.post(
        "/api/alimentos/alim-01/solicitar",
        json={"solicitante_id": "usr-01", "solicitante_nombre": "Sra. Rosa Morales"},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    match_id = r_sol.json()["match"]["id"]
    assert (
        c.post(
            f"/api/matches/{match_id}/mensajes",
            json={"texto": "Mensaje persistido en SQLite"},
            headers={"Authorization": f"Bearer {tok_rosa}"},
        ).status_code
        == 200
    )
    assert (
        c.post(
            "/api/emergencias/emg-01/confirmar-control",
            json={"lat": -33.4469, "lng": -70.6261},
            headers={"Authorization": f"Bearer {tok_rosa}"},
        ).status_code
        == 200
    )

    integridad = repo_sql.verificar_integridad_relacional()
    assert integridad["integridad_fk_ok"] is True
    assert integridad["tablas"]["mensajes_match"] == 1
    assert integridad["tablas"]["emergencia_confirmaciones"] == 1

    manifest = exportar_bundle_aws(repo_sql.obtener_estado_completo(), output_dir=tmp_path / "exp")
    assert manifest["tablas"]["mensajes_match"] == 1
    assert manifest["tablas"]["emergencia_confirmaciones"] == 1
    ddb = json.loads(
        Path(manifest["artefactos"]["dynamodb_batch_write"]).read_text(encoding="utf-8")
    )
    assert len(ddb["nexovecinal-mensajes-prod"]) == 1


def test_porciones_disponibles_hora_limite_y_estoy_a_salvo(client: TestClient) -> None:
    """Descuenta porciones hasta agotarse y contabiliza vecinos a salvo sin duplicar."""
    tok_carlos = _login_token(client, "carlos.cocina@barrio.cl")
    tok_rosa = _login_token(client, "rosa.morales@barrio.cl")

    r_pub = client.post(
        "/api/alimentos",
        data={
            "titulo": "Pan amasado recién horneado",
            "porciones_disponibles": "2",
            "hora_limite_retiro": "Todo el día",
            "modalidad": "gratis",
        },
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_pub.status_code == 200
    oferta = r_pub.json()["oferta"]
    assert oferta["porciones_disponibles"] == 2
    assert oferta["hora_limite_retiro"] == "Todo el día"
    alim_id = oferta["id"]

    # Solicitar 2 veces -> pasa a 1 (últimas porciones) y luego a 0 (agotada)
    r_s1 = client.post(
        f"/api/alimentos/{alim_id}/solicitar",
        json={"solicitante_id": "usr-01", "solicitante_nombre": "Sra. Rosa Morales"},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_s1.status_code == 200
    assert r_s1.json()["oferta"]["porciones_disponibles"] == 1

    r_s2 = client.post(
        f"/api/alimentos/{alim_id}/solicitar",
        json={"solicitante_id": "usr-01", "solicitante_nombre": "Sra. Rosa Morales"},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_s2.status_code == 200
    assert r_s2.json()["oferta"]["porciones_disponibles"] == 0
    assert r_s2.json()["oferta"]["estado"] == "agotada"

    # Botón "Estoy a salvo" sin duplicar por usuario
    r_salvo1 = client.post(
        "/api/emergencias/emg-01/estoy-a-salvo",
        json={},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_salvo1.status_code == 200
    assert r_salvo1.json()["total_vecinos_a_salvo"] == 1

    r_salvo_dup = client.post(
        "/api/emergencias/emg-01/estoy-a-salvo",
        json={},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_salvo_dup.status_code == 200
    assert r_salvo_dup.json()["total_vecinos_a_salvo"] == 1

    r_salvo2 = client.post(
        "/api/emergencias/emg-01/estoy-a-salvo",
        json={},
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_salvo2.status_code == 200
    assert r_salvo2.json()["total_vecinos_a_salvo"] == 2


def test_emergencia_nueva_aparece_primero_sin_cache_y_con_distancia(
    tmp_path: Path, monkeypatch
) -> None:
    """Una nueva alerta de incendio debe quedar primero en /api/emergencias y /api/estado-comunidad (SQLite)."""
    repo_sql = ComunidadSQLiteRepository(db_path=tmp_path / "emg_orden.db")
    monkeypatch.setattr(main, "repo", repo_sql)
    c = TestClient(main.app)

    tok_carlos = _login_token(c, "carlos.cocina@barrio.cl")
    lat_foco, lng_foco = -33.4465, -70.6258
    r_new = c.post(
        "/api/emergencias",
        json={
            "tipo": "incendio",
            "descripcion": "Humo denso en bodega vecinal",
            "direccion_ref": "Pasaje Los Aromos #42",
            "lat": lat_foco,
            "lng": lng_foco,
        },
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_new.status_code == 200
    emg_id = r_new.json()["emergencia"]["id"]

    # Otro dispositivo en la misma ubicación consulta /api/emergencias
    r_list = c.get(f"/api/emergencias?lat={lat_foco}&lng={lng_foco}")
    assert r_list.status_code == 200
    assert "no-store" in r_list.headers.get("cache-control", "")
    activas = r_list.json()["emergencias_activas"]
    assert len(activas) >= 2
    assert activas[0]["id"] == emg_id
    assert activas[0]["tipo"] == "incendio"
    assert activas[0]["distancia_metros"] == 0

    # También en /api/estado-comunidad la nueva alerta aparece en índice 0
    r_estado = c.get("/api/estado-comunidad")
    assert r_estado.status_code == 200
    assert r_estado.json()["emergencias_activas"][0]["id"] == emg_id


