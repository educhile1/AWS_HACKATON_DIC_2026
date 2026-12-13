"""Script ejecutable para poblar NexoVecinal AI con datos dummy dinámicos según la hora actual.

Soporta dos motores usando el mismo esquema relacional (`backend/data/schema_aws.sql`):
1. Local SQLite 3 (`backend/data/nexovecinal.db`): ejecuta `backend/data/seed_dummy_sqlite.sql`,
   valida integridad referencial (`PRAGMA foreign_key_check`) y opcionalmente sincroniza JSON/AWS.
2. Amazon RDS / Aurora PostgreSQL (`--postgres-url`): instala y ejecuta los procedimientos
   almacenados de `backend/data/seed_dummy_procedures_postgres.sql` (`CALL sp_poblar_demo_nexovecinal(...)`).

Uso:
    .\\backend\\.venv\\Scripts\\python.exe backend\\scripts\\seed_dummy_db.py
    .\\backend\\.venv\\Scripts\\python.exe backend\\scripts\\seed_dummy_db.py --sync-json --export-aws
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BACKEND_DIR / "data"
SCHEMA_SQL_PATH = DATA_DIR / "schema_aws.sql"
SQLITE_SEED_SQL_PATH = DATA_DIR / "seed_dummy_sqlite.sql"
POSTGRES_PROC_SQL_PATH = DATA_DIR / "seed_dummy_procedures_postgres.sql"
DEFAULT_SQLITE_DB = DATA_DIR / "nexovecinal.db"
DEFAULT_JSON_DB = DATA_DIR / "comunidad_db.json"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

TABLAS_MODELO = (
    "barrios",
    "usuarios",
    "voluntarios",
    "adultos_mayores",
    "comercios",
    "ofertas_alimentos",
    "ofertas_trabajo",
    "solicitudes",
    "matches",
    "mensajes_match",
    "calificaciones",
    "emergencias",
    "emergencia_confirmaciones",
    "notificaciones",
    "acciones_coordinadas",
)


def poblar_sqlite_dummy(
    db_path: Path | str = DEFAULT_SQLITE_DB,
    schema_path: Path | str = SCHEMA_SQL_PATH,
    seed_sql_path: Path | str = SQLITE_SEED_SQL_PATH,
    sync_json_path: Path | str | None = None,
) -> dict[str, Any]:
    """Aplica `schema_aws.sql` + `seed_dummy_sqlite.sql` y valida integridad FK en SQLite."""
    target_db = Path(db_path)
    target_db.parent.mkdir(parents=True, exist_ok=True)

    schema_sql = Path(schema_path).read_text(encoding="utf-8")
    seed_sql = Path(seed_sql_path).read_text(encoding="utf-8")

    with sqlite3.connect(str(target_db)) as conn:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)

        # Garantizar columnas agregadas por migración si existía una BD previa
        cols_alim = {r["name"] for r in conn.execute("PRAGMA table_info(ofertas_alimentos);").fetchall()}
        if "moderacion_estado" not in cols_alim:
            conn.execute(
                "ALTER TABLE ofertas_alimentos ADD COLUMN moderacion_estado TEXT NOT NULL DEFAULT 'aprobada_local';"
            )
        cols_emg = {r["name"] for r in conn.execute("PRAGMA table_info(emergencias);").fetchall()}
        if "vecinos_a_salvo_json" not in cols_emg:
            conn.execute(
                "ALTER TABLE emergencias ADD COLUMN vecinos_a_salvo_json TEXT NOT NULL DEFAULT '[]';"
            )
        cols_usr = {r["name"] for r in conn.execute("PRAGMA table_info(usuarios);").fetchall()}
        if "preferencias_notificaciones_json" not in cols_usr:
            conn.execute(
                "ALTER TABLE usuarios ADD COLUMN preferencias_notificaciones_json TEXT NOT NULL "
                "DEFAULT '{\"alimentos\":true,\"trabajos\":true,\"cuidado_mayor\":true,\"manos_barrio\":true,\"emergencias\":true,\"radio_aviso_metros\":1000}';"
            )

        conn.executescript(seed_sql)

        errores_fk = [dict(r) for r in conn.execute("PRAGMA foreign_key_check;").fetchall()]
        conteos = {
            tabla: int(conn.execute(f"SELECT COUNT(*) FROM {tabla};").fetchone()[0])
            for tabla in TABLAS_MODELO
        }
        alimentos = [
            {
                "id": r["id"],
                "titulo": r["titulo"],
                "raciones_disponibles": int(r["raciones_disponibles"]),
                "disponible_hasta": r["disponible_hasta"],
                "moderacion_estado": r["moderacion_estado"],
            }
            for r in conn.execute(
                "SELECT id, titulo, raciones_disponibles, disponible_hasta, moderacion_estado "
                "FROM ofertas_alimentos ORDER BY id;"
            ).fetchall()
        ]
        hora_local = conn.execute(
            "SELECT strftime('%Y-%m-%d %H:%M:%S', 'now', 'localtime');"
        ).fetchone()[0]

    if errores_fk:
        raise RuntimeError(f"Errores de integridad FK detectados tras el poblado: {errores_fk}")

    if sync_json_path is not None:
        from services.repository_sqlite import ComunidadSQLiteRepository

        repo_sql = ComunidadSQLiteRepository(db_path=target_db)
        estado = repo_sql.obtener_estado_completo()
        Path(sync_json_path).write_text(
            json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    return {
        "motor": "sqlite",
        "archivo_bd": str(target_db),
        "hora_ejecucion_local": hora_local,
        "integridad_fk_ok": True,
        "tablas": conteos,
        "total_registros": sum(conteos.values()),
        "ofertas_alimentos": alimentos,
    }


def poblar_postgres_con_procedimientos(
    database_url: str,
    timezone_name: str = "America/Santiago",
    limpiar: bool = True,
) -> dict[str, Any]:
    """Ejecuta `schema_aws.sql` y los procedimientos PL/pgSQL en Amazon RDS / Aurora PostgreSQL."""
    try:
        import psycopg  # type: ignore

        driver = "psycopg"
    except ImportError:
        try:
            import psycopg2 as psycopg  # type: ignore

            driver = "psycopg2"
        except ImportError as exc:
            raise RuntimeError(
                "Instala `psycopg[binary]` o ejecuta con `psql`: "
                'psql "$DATABASE_URL" -f backend/data/schema_aws.sql '
                "-f backend/data/seed_dummy_procedures_postgres.sql"
            ) from exc

    schema_sql = SCHEMA_SQL_PATH.read_text(encoding="utf-8")
    proc_sql = POSTGRES_PROC_SQL_PATH.read_text(encoding="utf-8")

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cur:
            cur.execute(schema_sql)
            cur.execute(proc_sql)
            cur.execute(
                "CALL sp_poblar_demo_nexovecinal(%s, %s);",
                (timezone_name, limpiar),
            )
            conteos: dict[str, int] = {}
            for tabla in TABLAS_MODELO:
                cur.execute(f"SELECT COUNT(*) FROM {tabla};")
                conteos[tabla] = int(cur.fetchone()[0])
        conn.commit()

    return {
        "motor": f"postgresql ({driver})",
        "timezone": timezone_name,
        "integridad_fk_ok": True,
        "tablas": conteos,
        "total_registros": sum(conteos.values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Poblar NexoVecinal AI con datos dummy dinámicos dependientes de la hora actual."
    )
    parser.add_argument(
        "--db-path",
        default=str(DEFAULT_SQLITE_DB),
        help="Ruta del archivo SQLite local (por defecto backend/data/nexovecinal.db).",
    )
    parser.add_argument(
        "--sync-json",
        action="store_true",
        help="Sincroniza además backend/data/comunidad_db.json para REPO_BACKEND=json.",
    )
    parser.add_argument(
        "--export-aws",
        action="store_true",
        help="Regenera el paquete de migración AWS en infra/exports/ tras poblar la BD.",
    )
    parser.add_argument(
        "--postgres-url",
        default="",
        help="DSN PostgreSQL (Amazon RDS/Aurora) para instalar y ejecutar sp_poblar_demo_nexovecinal.",
    )
    parser.add_argument(
        "--timezone",
        default="America/Santiago",
        help="Zona horaria para el procedimiento PostgreSQL (por defecto America/Santiago).",
    )
    args = parser.parse_args()

    if args.postgres_url:
        resumen = poblar_postgres_con_procedimientos(
            args.postgres_url, timezone_name=args.timezone
        )
    else:
        resumen = poblar_sqlite_dummy(
            db_path=Path(args.db_path),
            sync_json_path=DEFAULT_JSON_DB if args.sync_json else None,
        )
        if args.export_aws:
            from scripts.export_to_aws import exportar_bundle_aws
            from services.repository_sqlite import ComunidadSQLiteRepository

            repo_sql = ComunidadSQLiteRepository(db_path=Path(args.db_path))
            manifest = exportar_bundle_aws(repo_sql.obtener_estado_completo())
            resumen["export_aws"] = manifest["directorio_salida"]

    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
