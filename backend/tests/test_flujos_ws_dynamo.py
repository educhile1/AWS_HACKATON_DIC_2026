"""Pruebas de flujos completos (alimentos, matches, calificaciones, WS liviano, DynamoDB y reinicio)."""

from __future__ import annotations

from services.repository_dynamodb import ComunidadDynamoRepository


def test_flujo_alimento_match_calificacion_y_reinicio(client) -> None:
    """Ciclo completo: solicitar alimento -> aceptar -> finalizar -> calificar -> reiniciar demo."""
    r_al = client.get("/api/alimentos")
    assert r_al.status_code == 200
    oferta_id = r_al.json()["ofertas"][0]["id"]

    r_sol = client.post(
        f"/api/alimentos/{oferta_id}/solicitar",
        json={
            "solicitante_id": "usr-01",
            "solicitante_nombre": "Sra. Rosa Morales",
            "lat": -33.4458,
            "lng": -70.6244,
        },
    )
    assert r_sol.status_code == 200
    match_id = r_sol.json()["match"]["id"]

    r_acep = client.post(f"/api/matches/{match_id}/responder", json={"decision": "aceptar"})
    assert r_acep.status_code == 200
    assert r_acep.json()["match"]["estado"] == "aceptado"

    r_fin = client.post(f"/api/matches/{match_id}/finalizar")
    assert r_fin.status_code == 200
    assert r_fin.json()["match"]["estado"] == "finalizado"

    r_cal = client.post(
        "/api/calificaciones",
        json={
            "match_id": match_id,
            "rol_evaluador": "receptor",
            "evaluador_nombre": "Sra. Rosa Morales",
            "evaluado_id": "usr-02",
            "evaluado_nombre": "Carlos Riquelme",
            "estrellas": 5,
            "comentario": "Excelente comida y puntualidad",
        },
    )
    assert r_cal.status_code == 200
    assert r_cal.json()["usuario_actualizado"]["total_calificaciones"] == 15

    # Reiniciar demo devuelve estado limpio
    r_reset = client.post("/api/demo/reiniciar")
    assert r_reset.status_code == 200
    estado = r_reset.json()["estado_comunidad"]
    assert estado["matches"] == []
    assert estado["resumen"]["emergencias_activas"] == 1


def test_websocket_liviano_sin_estado_completo(client) -> None:
    """El canal `/ws/barrio` emite solo evento liviano sin volcar el JSON completo."""
    with client.websocket_connect("/ws/barrio") as ws:
        hello = ws.receive_json()
        assert hello["event"] == "connected"

        r_emg = client.post(
            "/api/emergencias",
            json={
                "tipo": "incendio",
                "descripcion": "Humo en bodega de Av. Italia",
                "lat": -33.4474,
                "lng": -70.6253,
            },
        )
        assert r_emg.status_code == 200
        assert len(r_emg.json()["adultos_mayores_en_zona"]) >= 3

        msg = ws.receive_json()
        assert msg["event"] == "emergencia_creada"
        assert msg["entidad_id"] == r_emg.json()["emergencia"]["id"]
        assert "estado_comunidad" not in msg


def test_repositorio_dynamodb_simulado(tmp_path) -> None:
    """ComunidadDynamoRepository lee y escribe correctamente sobre una tabla DynamoDB simulada."""

    class FakeDynamoTable:
        def __init__(self) -> None:
            self.items = {}

        def get_item(self, Key):
            item = self.items.get(Key["id"])
            return {"Item": item} if item else {}

        def put_item(self, Item):
            self.items[Item["id"]] = Item

    fake_table = FakeDynamoTable()
    repo_ddb = ComunidadDynamoRepository(table=fake_table)

    estado = repo_ddb.obtener_estado_publico()
    assert estado["resumen"]["total_usuarios"] == 5

    nueva_sol = repo_ddb.registrar_solicitud(
        {"pilar": "Manos del Barrio", "solicitante": "Test DDB", "descripcion": "Revisar enchufe"}
    )
    assert nueva_sol["id"].startswith("sol-")
    estado_2 = repo_ddb.obtener_estado_publico()
    assert estado_2["resumen"]["solicitudes_abiertas"] == 4
