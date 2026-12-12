"""Pruebas del modelo relacional SQLite (FKs), 2 usuarios demo y exportación AWS."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from fastapi.testclient import TestClient

import main
from scripts.export_to_aws import exportar_bundle_aws
from services.repository_sqlite import ComunidadSQLiteRepository


def test_sqlite_repositorio_integridad_relacional_y_crud(tmp_path: Path, monkeypatch) -> None:
    """Inicializa SQLite desde schema_aws.sql, valida FKs y ejecuta flujo completo."""
    db_file = tmp_path / "nexovecinal_test.db"
    repo_sql = ComunidadSQLiteRepository(db_path=db_file)

    integridad = repo_sql.verificar_integridad_relacional()
    assert integridad["integridad_fk_ok"] is True
    assert integridad["tablas"]["barrios"] == 1
    assert integridad["tablas"]["usuarios"] == 5
    assert integridad["tablas"]["voluntarios"] == 6
    assert integridad["tablas"]["adultos_mayores"] == 4
    assert integridad["tablas"]["comercios"] == 3
    assert integridad["tablas"]["ofertas_alimentos"] == 2
    assert integridad["tablas"]["solicitudes"] == 3
    assert integridad["tablas"]["emergencias"] == 1

    monkeypatch.setattr(main, "repo", repo_sql)
    c = TestClient(main.app)

    # Crear nuevo usuario, publicar alimento, solicitar, aceptar y calificar
    r_usr = c.post(
        "/api/usuarios",
        json={
            "nombre": "Test Vecino Relacional",
            "email": "relacional@barrio.cl",
            "pin": "5678",
            "necesidades": ["Alimentación"],
            "capacidades": ["Compartir / ofrecer alimentos"],
        },
    )
    assert r_usr.status_code == 200
    token_usr = r_usr.json()["token"]
    usr_id = r_usr.json()["usuario"]["id"]

    r_sol = c.post(
        "/api/alimentos/alim-01/solicitar",
        json={"solicitante_id": usr_id, "solicitante_nombre": "Test Vecino Relacional"},
        headers={"Authorization": f"Bearer {token_usr}"},
    )
    assert r_sol.status_code == 200
    match_id = r_sol.json()["match"]["id"]

    assert c.post(f"/api/matches/{match_id}/responder", json={"decision": "aceptar"}).status_code == 200
    assert (
        c.post(
            "/api/calificaciones",
            json={
                "match_id": match_id,
                "rol_evaluador": "receptor",
                "evaluador_nombre": "Test Vecino Relacional",
                "evaluado_id": "usr-02",
                "evaluado_nombre": "Carlos Riquelme",
                "estrellas": 5,
                "comentario": "Todo perfecto",
            },
        ).status_code
        == 200
    )

    integridad_post = repo_sql.verificar_integridad_relacional()
    assert integridad_post["integridad_fk_ok"] is True
    assert integridad_post["tablas"]["usuarios"] == 6
    assert integridad_post["tablas"]["matches"] == 1
    assert integridad_post["tablas"]["calificaciones"] == 3

    # Reinicio de demo limpia todo sin errores FK
    repo_sql.reiniciar_demo()
    integridad_reset = repo_sql.verificar_integridad_relacional()
    assert integridad_reset["integridad_fk_ok"] is True
    assert integridad_reset["tablas"]["usuarios"] == 5
    assert integridad_reset["tablas"]["matches"] == 0


def test_dos_usuarios_demo_login_y_me(client: TestClient) -> None:
    """GET /api/auth/demo-users entrega 2 cuentas demo operativas con /api/auth/login y /me."""
    r_demo = client.get("/api/auth/demo-users")
    assert r_demo.status_code == 200
    data = r_demo.json()
    assert data["demo_habilitado"] is True
    demos = data["usuarios_demo"]
    assert len(demos) == 2

    emails = {d["email"] for d in demos}
    assert emails == {"rosa.morales@barrio.cl", "carlos.cocina@barrio.cl"}

    for d in demos:
        r_login = client.post(
            "/api/auth/login",
            json={"email": d["email"], "pin": d["pin_demo"]},
        )
        assert r_login.status_code == 200
        token = r_login.json()["token"]

        r_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r_me.status_code == 200
        assert r_me.json()["autenticado"] is True
        assert r_me.json()["usuario"]["id"] == d["id"]


def test_exportador_aws_genera_artefactos_validos(client: TestClient, tmp_path: Path) -> None:
    """Genera SQL RDS/Aurora, DynamoDB batch-write JSON, Cognito CSV y manifiesto S3."""
    r_res = client.get("/api/export/aws-resumen")
    assert r_res.status_code == 200
    assert r_res.json()["integridad_fk_ok"] is True
    assert r_res.json()["tablas"]["usuarios"] == 5

    estado = main.repo.obtener_estado_completo()
    export_dir = tmp_path / "aws_exports"
    manifest = exportar_bundle_aws(estado, output_dir=export_dir)

    rds_sql = Path(manifest["artefactos"]["rds_aurora_postgres_seed"]).read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS usuarios" in rds_sql
    assert "INSERT INTO barrios" in rds_sql
    assert "rosa.morales@barrio.cl" in rds_sql

    ddb = json.loads(
        Path(manifest["artefactos"]["dynamodb_batch_write"]).read_text(encoding="utf-8")
    )
    assert len(ddb["nexovecinal-usuarios-prod"]) == 5
    assert len(ddb["nexovecinal-alimentos-prod"]) == 2

    with Path(manifest["artefactos"]["cognito_users_import"]).open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 5
    assert {r["email"] for r in rows} >= {"rosa.morales@barrio.cl", "carlos.cocina@barrio.cl"}

    s3_man = json.loads(
        Path(manifest["artefactos"]["s3_uploads_manifest"]).read_text(encoding="utf-8")
    )
    assert len(s3_man["archivos"]) >= 2

    r_ep = client.post("/api/export/aws-generar")
    assert r_ep.status_code == 200
    assert r_ep.json()["status"] == "ok"
