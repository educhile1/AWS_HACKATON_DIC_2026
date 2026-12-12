"""Implementación de ComunidadRepository sobre Amazon DynamoDB.

Almacena el estado comunitario serializado en JSON dentro de un ítem con clave
`{"id": "comunidad"}` en la tabla `COMUNIDAD_TABLE` (evita fricciones de tipos
`float`/`Decimal` en DynamoDB). Nota de diseño: DynamoDB limita un ítem a 400 KB;
al crecer la comunidad, la evolución natural es particionar por entidad en las
tablas dedicadas (`UsuariosTable`, `AlimentosTable`, `MatchesTable`, `EmergenciasTable`).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from services.repository import ComunidadRepository, SEED_DB_PATH

ITEM_KEY = {"id": "comunidad"}


class ComunidadDynamoRepository(ComunidadRepository):
    """Repositorio intercambiable que persiste la comunidad en Amazon DynamoDB."""

    def __init__(
        self,
        table: Any = None,
        table_name: str | None = None,
        seed_path: Path | str | None = None,
    ) -> None:
        self._table_override = table
        self.table_name = table_name or os.getenv("COMUNIDAD_TABLE", "nexovecinal-comunidad-prod")
        super().__init__(db_path=None, seed_path=seed_path or SEED_DB_PATH)

    def _table(self) -> Any:
        if self._table_override is not None:
            return self._table_override
        import boto3  # noqa: WPS433

        ddb = boto3.resource("dynamodb", region_name=os.getenv("AWS_REGION", "us-east-1"))
        self._table_override = ddb.Table(self.table_name)
        return self._table_override

    def _asegurar_db(self) -> None:
        """No crea archivos locales: si la tabla está vacía, se inicializa al leer."""
        return None

    def _read_db(self) -> dict[str, Any]:
        resp = self._table().get_item(Key=ITEM_KEY)
        item = resp.get("Item")
        if not item or "payload_json" not in item:
            with self.seed_path.open("r", encoding="utf-8") as fh:
                seed_data = json.load(fh)
            self._write_db(seed_data)
            return seed_data
        return json.loads(item["payload_json"])

    def _write_db(self, data: dict[str, Any]) -> None:
        self._table().put_item(
            Item={
                **ITEM_KEY,
                "payload_json": json.dumps(data, ensure_ascii=False),
            }
        )

    def reiniciar_demo(self) -> None:
        """Restaura el ítem de DynamoDB a partir del seed local."""
        with self._lock:
            with self.seed_path.open("r", encoding="utf-8") as fh:
                seed_data = json.load(fh)
            self._write_db(seed_data)
