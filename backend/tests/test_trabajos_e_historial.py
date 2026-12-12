"""Pruebas de micro-trabajos vecinales con pago estimado e historial verificable por usuario."""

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


def test_trabajos_publicar_postular_roles_y_cuidado_ninos(client: TestClient) -> None:
    """Lista trabajos semilla, publica cuidado de niños y valida match bilateral por roles."""
    r_list = client.get("/api/trabajos")
    assert r_list.status_code == 200
    trabajos = r_list.json()["trabajos"]
    assert len(trabajos) == 3

    tok_rosa = _login_token(client, "rosa.morales@barrio.cl")
    tok_carlos = _login_token(client, "carlos.cocina@barrio.cl")

    # Publicar trabajo de cuidado de niños -> activa requiere_historial_verificado
    r_new = client.post(
        "/api/trabajos",
        json={
            "titulo": "Cuidado de niño 2 horas tarde viernes",
            "descripcion": "Leer cuentos y preparar once mientras hago trámite médico.",
            "categoria": "cuidado_ninos",
            "pago_estimado": 14000,
            "modalidad_pago": "monto_fijo",
        },
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_new.status_code == 200
    trab = r_new.json()["trabajo"]
    assert trab["requiere_historial_verificado"] is True
    assert trab["publicado_por_id"] == "usr-01"
    trab_id = trab["id"]

    # Auto-postulación bloqueada -> 400
    r_self = client.post(
        f"/api/trabajos/{trab_id}/postular",
        json={"mensaje_postulacion": "Intento propio"},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_self.status_code == 400

    # Carlos postula al trabajo de Rosa -> crea match pendiente de aprobación de Rosa
    r_post = client.post(
        f"/api/trabajos/{trab_id}/postular",
        json={"mensaje_postulacion": "Hola Sra. Rosa, tengo buenas referencias en el barrio"},
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_post.status_code == 200
    match = r_post.json()["match"]
    assert match["trabajo_id"] == trab_id
    assert match["voluntario_id"] == "usr-01"
    assert match["solicitante_id"] == "usr-02"
    match_id = match["id"]

    # Carlos no puede auto-aprobar su postulación -> 403
    r_forb = client.post(
        f"/api/matches/{match_id}/responder",
        json={"decision": "aceptar"},
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_forb.status_code == 403

    # Rosa revisa y aprueba -> 200
    r_ok = client.post(
        f"/api/matches/{match_id}/responder",
        json={"decision": "aceptar"},
        headers={"Authorization": f"Bearer {tok_rosa}"},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["match"]["estado"] == "aceptado"


def test_historial_usuario_privacidad_y_export_aws(tmp_path: Path, monkeypatch) -> None:
    """Devuelve reseñas y actividad sin filtrar datos privados; persiste en SQLite y exporta a AWS."""
    db_file = tmp_path / "trabajos_hist.db"
    repo_sql = ComunidadSQLiteRepository(db_path=db_file)
    monkeypatch.setattr(main, "repo", repo_sql)
    c = TestClient(main.app)

    tok_rosa = _login_token(c, "rosa.morales@barrio.cl")
    tok_carlos = _login_token(c, "carlos.cocina@barrio.cl")

    # Carlos postula a trab-01 (Limpieza de canaletas de Rosa), Rosa acepta y califica
    r_post = c.post(
        "/api/trabajos/trab-01/postular",
        json={"mensaje_postulacion": "Llevo mis guantes"},
        headers={"Authorization": f"Bearer {tok_carlos}"},
    )
    assert r_post.status_code == 200
    match_id = r_post.json()["match"]["id"]

    assert (
        c.post(
            f"/api/matches/{match_id}/responder",
            json={"decision": "aceptar"},
            headers={"Authorization": f"Bearer {tok_rosa}"},
        ).status_code
        == 200
    )
    assert (
        c.post(
            "/api/calificaciones",
            json={
                "match_id": match_id,
                "rol_evaluador": "entregador",
                "evaluador_nombre": "Sra. Rosa Morales",
                "evaluado_id": "usr-02",
                "evaluado_nombre": "Carlos Riquelme",
                "estrellas": 5,
                "comentario": "Canaletas impecables y muy respetuoso",
            },
            headers={"Authorization": f"Bearer {tok_rosa}"},
        ).status_code
        == 200
    )

    r_hist = c.get("/api/usuarios/usr-02/historial")
    assert r_hist.status_code == 200
    hist = r_hist.json()
    assert "pin_hash" not in hist["usuario"]
    assert "email" not in hist["usuario"]
    assert "***@" in hist["usuario"]["email_enmascarado"]
    assert len(hist["calificaciones_recibidas"]) >= 2
    assert any(
        "Canaletas impecables" in cal["comentario"] for cal in hist["calificaciones_recibidas"]
    )
    assert len(hist["actividad_reciente"]) >= 2

    integridad = repo_sql.verificar_integridad_relacional()
    assert integridad["integridad_fk_ok"] is True
    assert integridad["tablas"]["ofertas_trabajo"] == 3

    manifest = exportar_bundle_aws(repo_sql.obtener_estado_completo(), output_dir=tmp_path / "exp")
    assert manifest["tablas"]["ofertas_trabajo"] == 3
    rds_sql = Path(manifest["artefactos"]["rds_aurora_postgres_seed"]).read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS ofertas_trabajo" in rds_sql
    assert "Limpieza de canaletas" in rds_sql
    ddb = json.loads(
        Path(manifest["artefactos"]["dynamodb_batch_write"]).read_text(encoding="utf-8")
    )
    assert len(ddb["nexovecinal-trabajos-prod"]) == 3
