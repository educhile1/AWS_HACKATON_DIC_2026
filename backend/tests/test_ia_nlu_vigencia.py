"""Pruebas de NLU por límites de palabra, fallbacks de Bedrock/SageMaker y vigencia."""

from __future__ import annotations

import pytest

from services import sagemaker_adapter
from services.bedrock import live as bedrock_live


def test_clasificador_limites_de_palabra(client) -> None:
    """Evita falsos positivos por subcadenas ('pantalla' != 'pan', 'solamente' != 'sola')."""
    r_pantalla = client.post(
        "/api/pedido-libre",
        json={"texto": "Necesito arreglar una pantalla que no enciende", "registrar_en_bd": False},
    )
    assert r_pantalla.status_code == 200
    assert "Mesa Compartida" not in r_pantalla.json()["pilares_detectados"]

    r_solamente = client.post(
        "/api/pedido-libre",
        json={"texto": "Solamente busco un taladro prestado para hoy", "registrar_en_bd": False},
    )
    assert r_solamente.status_code == 200
    assert "Cuidado Mayor" not in r_solamente.json()["pilares_detectados"]
    assert "Manos del Barrio" in r_solamente.json()["pilares_detectados"]

    r_multi = client.post(
        "/api/pedido-libre",
        json={
            "texto": "Mi abuela necesita ayuda con una llave que gotea y no puede ir a la farmacia",
            "registrar_en_bd": False,
        },
    )
    assert r_multi.status_code == 200
    pilares = r_multi.json()["pilares_detectados"]
    assert "Cuidado Mayor" in pilares
    assert "Manos del Barrio" in pilares


def test_bedrock_live_exito_y_fallback(client, monkeypatch: pytest.MonkeyPatch) -> None:
    """En BEDROCK_MODE=live usa Converse si el JSON es válido, o cae al modo local si falla."""
    monkeypatch.setenv("BEDROCK_MODE", "live")

    # 1. Caso éxito simulando cliente boto3
    class FakeClientOk:
        def converse(self, **kwargs):
            prompt = kwargs["messages"][0]["content"][0]["text"]
            if "Clasifica este pedido" in prompt:
                return {
                    "output": {
                        "message": {"content": [{"text": '{"pilares": ["Cuidado Mayor"]}'}]}
                    }
                }
            # Extraer primer id de acción del prompt
            import json
            start = prompt.find('[{"id": "')
            arr = json.loads(prompt[start : prompt.find("]", start) + 1])
            aid = arr[0]["id"]
            resp_json = json.dumps(
                {
                    "resumen_ejecutivo": "Resumen cálido redactado por Bedrock live.",
                    "mensajes": {aid: "Hola vecino, mensaje redactado por Bedrock."},
                }
            )
            return {"output": {"message": {"content": [{"text": resp_json}]}}}

    monkeypatch.setattr(bedrock_live, "_cliente", lambda: FakeClientOk())

    r_sim = client.post("/api/simular-copiloto", json={"temperatura": 9, "lluvia": 1})
    assert r_sim.status_code == 200
    plan = r_sim.json()["bedrock_plan"]
    assert plan["modo"] == "live"
    assert plan["resumen_ejecutivo"] == "Resumen cálido redactado por Bedrock live."

    # 2. Caso JSON inválido -> fallback limpio al motor local
    class FakeClientBadJson:
        def converse(self, **kwargs):
            return {"output": {"message": {"content": [{"text": "esto no es json"}]}}}

    monkeypatch.setattr(bedrock_live, "_cliente", lambda: FakeClientBadJson())
    r_fb = client.post("/api/simular-copiloto", json={"temperatura": 9, "lluvia": 1})
    assert r_fb.status_code == 200
    assert r_fb.json()["bedrock_plan"]["modo"] == "live-fallback-local"


def test_sagemaker_datos_sinteticos_y_fallback(client, monkeypatch: pytest.MonkeyPatch) -> None:
    """Expone marca `datos_sinteticos: True` y cae al modelo local si el endpoint falla."""
    monkeypatch.setenv("SAGEMAKER_ENDPOINT_NAME", "endpoint-inexistente")
    monkeypatch.setattr(sagemaker_adapter, "_invocar_endpoint_real", lambda *a, **kw: None)

    resp = client.post("/api/simular-copiloto", json={"temperatura": 19, "cierre_comercio_proximo": 1})
    assert resp.status_code == 200
    sm = resp.json()["sagemaker_raw"]
    assert sm["datos_sinteticos"] is True
    assert sm["modo_ml"] == "live-fallback-local"
    assert sm["categoria_dominante"] == "Mesa Compartida"


def test_vigencia_alimentos(client, monkeypatch: pytest.MonkeyPatch) -> None:
    """Marca ofertas como vencidas pasada `disponible_hasta` y rechaza solicitarlas."""
    monkeypatch.setenv("NEXO_HORA_DEMO", "19:00")
    r_vigente = client.get("/api/alimentos")
    assert r_vigente.status_code == 200
    assert all(o["vigente"] is True for o in r_vigente.json()["ofertas"])

    monkeypatch.setenv("NEXO_HORA_DEMO", "22:00")
    r_vencido = client.get("/api/alimentos")
    assert r_vencido.status_code == 200
    ofertas = r_vencido.json()["ofertas"]
    assert all(o["vigente"] is False for o in ofertas)

    r_sol = client.post(
        f"/api/alimentos/{ofertas[0]['id']}/solicitar",
        json={"solicitante_nombre": "Vecino tarde"},
    )
    assert r_sol.status_code == 400
    assert "finalizó" in r_sol.json()["detail"].lower()
