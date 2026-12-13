"""Pruebas críticas de despliegue AWS Serverless (Lambda, S3 Presigned URLs, Bedrock, SageMaker, Auth)."""

from __future__ import annotations

import io
import logging
import sys

import pytest
from fastapi.testclient import TestClient

from services import sagemaker_adapter
from services.bedrock import live as bedrock_live


def test_sagemaker_fallback_heuristico_en_lambda_sin_joblib(monkeypatch: pytest.MonkeyPatch) -> None:
    """En entorno read-only (Lambda) sin artefacto/librerías ML, usa heurística pura."""
    monkeypatch.setenv("SAGEMAKER_ENDPOINT_NAME", "endpoint-demo-inexistente")
    monkeypatch.setattr(sagemaker_adapter, "_invocar_endpoint_real", lambda *a, **kw: None)
    monkeypatch.setattr(sagemaker_adapter, "_cargar_modelo_local", lambda: None)

    res = sagemaker_adapter.predecir_necesidades_barrio(
        {
            "temperatura": 8.0,
            "lluvia": 1,
            "hora_del_dia": 19,
            "dia_semana": 2,
            "dias_sin_contacto_mayor": 5,
            "cierre_comercio_proximo": 1,
            "solicitudes_abiertas": 4,
        }
    )
    assert res["modo_ml"] == "live-fallback-heuristico"
    assert res["modelo"] == "HeuristicFallbackPython"
    assert 0.01 <= res["prob_asistencia_mayor"] <= 0.99
    assert 0.01 <= res["prob_excedente_alimentos"] <= 0.99
    assert 0.01 <= res["prob_demanda_oficios"] <= 0.99
    assert res["categoria_dominante"] in ("Cuidado Mayor", "Mesa Compartida", "Manos del Barrio")


def test_bedrock_modelo_inference_profile_y_logging_error(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Usa Inference Profile Nova Lite por defecto y registra logger.exception ante fallo."""
    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    assert bedrock_live._modelo() == "us.amazon.nova-lite-v1:0"

    class FailingBedrockClient:
        def converse(self, **kwargs):
            raise RuntimeError("AccessDeniedException simulada")

    with caplog.at_level(logging.ERROR):
        plan_res = bedrock_live.refinar_plan(
            {"prob_asistencia_mayor": 0.9},
            [{"id": "a1", "pilar": "Cuidado Mayor", "titulo": "T"}],
            "Resumen",
            cliente=FailingBedrockClient(),
        )
        cls_res = bedrock_live.clasificar_pilares(
            "Ayuda con farmacia", cliente=FailingBedrockClient()
        )

    assert plan_res is None
    assert cls_res is None
    assert "AccessDeniedException simulada" in caplog.text


def test_s3_presigned_get_urls_para_bucket_privado(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Al subir imagen con UPLOADS_BUCKET, guarda URI interna y sirve Presigned GET URL."""
    monkeypatch.setenv("UPLOADS_BUCKET", "nexovecinal-privado-test")
    monkeypatch.setenv("AWS_REGION", "us-east-1")

    subidos: list[dict] = []

    class FakeS3Client:
        def put_object(self, **kwargs):
            subidos.append(kwargs)

        def generate_presigned_url(self, ClientMethod, Params, ExpiresIn):
            assert ClientMethod == "get_object"
            assert ExpiresIn == 3600
            return (
                f"https://{Params['Bucket']}.s3.us-east-1.amazonaws.com/"
                f"{Params['Key']}?X-Amz-Signature=fake123"
            )

    class FakeBoto3:
        @staticmethod
        def client(service_name, region_name=None):
            assert service_name == "s3"
            return FakeS3Client()

    monkeypatch.setitem(sys.modules, "boto3", FakeBoto3)

    valid_png = io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01")
    r_post = client.post(
        "/api/alimentos",
        data={"titulo": "Empanadas de horno", "disponible_hasta": "21:30"},
        files={"imagen": ("empanadas.png", valid_png, "image/png")},
    )
    assert r_post.status_code == 200
    assert len(subidos) == 1
    assert subidos[0]["Bucket"] == "nexovecinal-privado-test"
    assert "X-Amz-Signature=fake123" in r_post.json()["oferta"]["imagen_url"]

    r_get = client.get("/api/alimentos")
    assert r_get.status_code == 200
    urls = [o["imagen_url"] for o in r_get.json()["ofertas"]]
    assert any("X-Amz-Signature=fake123" in u for u in urls)


def test_auth_obligatorio_no_bloquea_login_demo_ni_me(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Con NEXO_REQUIRE_AUTH=true, /api/auth/me, /demo-users, /estado-comunidad y /login operan sin 401."""
    monkeypatch.setenv("NEXO_REQUIRE_AUTH", "true")

    r_me_unauth = client.get("/api/auth/me")
    assert r_me_unauth.status_code == 200
    assert r_me_unauth.json() == {"autenticado": False, "usuario": None}

    r_demos = client.get("/api/auth/demo-users")
    assert r_demos.status_code == 200
    assert len(r_demos.json()["usuarios_demo"]) == 2

    r_estado = client.get("/api/estado-comunidad")
    assert r_estado.status_code == 200

    r_login = client.post(
        "/api/auth/login",
        json={"email": "carlos.cocina@barrio.cl", "pin": "1234"},
    )
    assert r_login.status_code == 200
    token = r_login.json()["token"]

    r_me_auth = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r_me_auth.status_code == 200
    assert r_me_auth.json()["autenticado"] is True
    assert r_me_auth.json()["usuario"]["id"] == "usr-02"


def test_moderacion_rekognition_aprobacion_y_rechazo(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """En local marca `aprobada_local`; en AWS usa Rekognition y rechaza si detecta etiquetas."""
    valid_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"

    # 1. Local sin Rekognition
    monkeypatch.delenv("REKOGNITION_ENABLED", raising=False)
    monkeypatch.delenv("UPLOADS_BUCKET", raising=False)
    r_loc = client.post(
        "/api/alimentos",
        data={"titulo": "Sopaipillas caseras"},
        files={"imagen": ("sopaipillas.png", io.BytesIO(valid_png), "image/png")},
    )
    assert r_loc.status_code == 200
    assert r_loc.json()["oferta"]["moderacion_estado"] == "aprobada_local"

    # 2. AWS Rekognition aprobada y rechazada
    monkeypatch.setenv("REKOGNITION_ENABLED", "true")
    labels_to_return: list[dict] = []

    class FakeRekognitionClient:
        def detect_moderation_labels(self, **kwargs):
            return {"ModerationLabels": list(labels_to_return)}

    class FakeBoto3Rek:
        @staticmethod
        def client(service_name, region_name=None):
            assert service_name == "rekognition"
            return FakeRekognitionClient()

    monkeypatch.setitem(sys.modules, "boto3", FakeBoto3Rek)

    r_ok = client.post(
        "/api/alimentos",
        data={"titulo": "Queque de naranja"},
        files={"imagen": ("queque.png", io.BytesIO(valid_png), "image/png")},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["oferta"]["moderacion_estado"] == "aprobada_rekognition"

    labels_to_return = [{"Name": "Explicit Nudity", "Confidence": 98.5}]
    r_bad = client.post(
        "/api/alimentos",
        data={"titulo": "Imagen inapropiada"},
        files={"imagen": ("bad.png", io.BytesIO(valid_png), "image/png")},
    )
    assert r_bad.status_code == 400
    assert "rekognition" in r_bad.json()["detail"].lower()


def test_presigned_urls_en_endpoints_mutantes_y_sin_s3_crudo(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ningún endpoint mutante devuelve `s3://...` crudo cuando `UPLOADS_BUCKET` está activo."""
    monkeypatch.setenv("UPLOADS_BUCKET", "nexovecinal-privado-mut")
    monkeypatch.setenv("AWS_REGION", "us-east-1")

    class FakeS3Client:
        def put_object(self, **kwargs):
            return {"ETag": "fake"}

        def generate_presigned_url(self, ClientMethod, Params, ExpiresIn):
            return (
                f"https://{Params['Bucket']}.s3.us-east-1.amazonaws.com/"
                f"{Params['Key']}?X-Amz-Signature=presigned-ok"
            )

    class FakeRekClient:
        def detect_moderation_labels(self, **kwargs):
            return {"ModerationLabels": []}

    class FakeBoto3:
        @staticmethod
        def client(service_name, region_name=None):
            if service_name == "s3":
                return FakeS3Client()
            if service_name == "rekognition":
                return FakeRekClient()
            raise AssertionError(f"Servicio inesperado: {service_name}")

    monkeypatch.setitem(sys.modules, "boto3", FakeBoto3)

    valid_png = io.BytesIO(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01")
    r_pub = client.post(
        "/api/alimentos",
        data={"titulo": "Pan de campo S3", "disponible_hasta": "22:00"},
        files={"imagen": ("pan.png", valid_png, "image/png")},
    )
    assert r_pub.status_code == 200
    oferta_id = r_pub.json()["oferta"]["id"]
    assert r_pub.json()["oferta"]["moderacion_estado"] == "aprobada_rekognition"

    # Al solicitar el alimento o reportar emergencia, el estado devuelto debe resolver s3:// -> https://
    r_sol = client.post(
        f"/api/alimentos/{oferta_id}/solicitar",
        json={"solicitante_id": "usr-01", "solicitante_nombre": "Sra. Rosa Morales"},
    )
    assert r_sol.status_code == 200
    assert "X-Amz-Signature=presigned-ok" in r_sol.json()["oferta"]["imagen_url"]
    ofertas_estado = r_sol.json()["estado_comunidad"]["ofertas_alimentos"]
    assert all(not (o.get("imagen_url") or "").startswith("s3://") for o in ofertas_estado)
    assert any("X-Amz-Signature=presigned-ok" in (o.get("imagen_url") or "") for o in ofertas_estado)

    r_emg = client.post(
        "/api/emergencias",
        json={"tipo": "robo", "descripcion": "Verificación de estado resuelto"},
    )
    assert r_emg.status_code == 200
    ofertas_emg = r_emg.json()["estado_comunidad"]["ofertas_alimentos"]
    assert all(not (o.get("imagen_url") or "").startswith("s3://") for o in ofertas_emg)


def test_nexo_secret_dinamico_y_proteccion_endpoints_administrativos(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`NEXO_SECRET` firma dinámicamente y protege reiniciar/export/resolver/coordinar con 401."""
    monkeypatch.setenv("NEXO_REQUIRE_AUTH", "true")
    monkeypatch.setenv("NEXO_SECRET", "secreto-prod-super-seguro-de-prueba-32chars")

    # Sin token, los 4 endpoints mutantes deben rechazar con 401
    assert client.post("/api/demo/reiniciar").status_code == 401
    assert client.post("/api/export/aws-generar").status_code == 401
    assert client.post("/api/emergencias/emg-01/resolver").status_code == 401
    assert (
        client.post(
            "/api/coordinar-accion",
            json={
                "accion_id": "acc-1",
                "pilar": "Cuidado Mayor",
                "titulo": "Visita",
                "voluntario_nombre": "Camila Rojas",
                "destinatario": "Sra. Rosa",
                "mensaje_enviado": "Hola",
            },
        ).status_code
        == 401
    )

    # Con login válido bajo el NEXO_SECRET dinámico
    r_login = client.post(
        "/api/auth/login",
        json={"email": "carlos.cocina@barrio.cl", "pin": "1234"},
    )
    assert r_login.status_code == 200
    token = r_login.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert client.post("/api/emergencias/emg-01/resolver", headers=headers).status_code == 200
    assert (
        client.post(
            "/api/coordinar-accion",
            json={
                "accion_id": "acc-1",
                "pilar": "Cuidado Mayor",
                "titulo": "Visita",
                "voluntario_nombre": "Camila Rojas",
                "destinatario": "Sra. Rosa",
                "mensaje_enviado": "Hola",
            },
            headers=headers,
        ).status_code
        == 200
    )

    # Si rota NEXO_SECRET, el token firmado con el secreto anterior deja de ser válido
    monkeypatch.setenv("NEXO_SECRET", "otro-secreto-distinto-rotado-32chars")
    assert client.post("/api/demo/reiniciar", headers=headers).status_code == 401


def test_artefactos_despliegue_sam_y_amplify_presentes() -> None:
    """Verifica `.samignore`, `amplify.yml` y endurecimiento de `infra/template.yaml`."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    samignore = (root / "backend" / ".samignore").read_text(encoding="utf-8")
    assert ".venv/" in samignore
    assert "modelo_comunitario.joblib" in samignore
    assert "nexovecinal.db" in samignore
    assert "tests/" in samignore

    amplify = (root / "amplify.yml").read_text(encoding="utf-8")
    assert "appRoot: frontend" in amplify
    assert "baseDirectory: dist" in amplify

    template = (root / "infra" / "template.yaml").read_text(encoding="utf-8")
    assert "NexoSecret:" in template
    assert "NEXO_SECRET: !Ref NexoSecret" in template
    assert "REKOGNITION_ENABLED: 'true'" in template
    assert "AllowedOrigins: ['*']" not in template


