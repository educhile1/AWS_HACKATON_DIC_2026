"""Fixtures compartidas para aislar cada prueba contra una copia temporal de la BD."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main  # noqa: E402
from services.repository import ComunidadRepository  # noqa: E402


@pytest.fixture(autouse=True)
def _reloj_determinista_tests(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fija reloj determinista (18:00) para que las pruebas no dependan de la hora UTC/local."""
    monkeypatch.setenv("NEXO_HORA_DEMO", "18:00")


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Provee un TestClient aislado con copia temporal del seed y carpeta temporal de uploads."""
    seed_src = BACKEND_DIR / "data" / "comunidad_db.seed.json"
    tmp_db = tmp_path / "comunidad_db.json"
    tmp_seed = tmp_path / "comunidad_db.seed.json"
    tmp_uploads = tmp_path / "uploads" / "alimentos"
    tmp_uploads.mkdir(parents=True, exist_ok=True)

    shutil.copyfile(seed_src, tmp_db)
    shutil.copyfile(seed_src, tmp_seed)

    # Copia los SVG de muestra para no mutar la carpeta real del repo
    for svg in (BACKEND_DIR / "uploads" / "alimentos").glob("*.svg"):
        shutil.copyfile(svg, tmp_uploads / svg.name)

    repo_tmp = ComunidadRepository(db_path=tmp_db, seed_path=tmp_seed)
    monkeypatch.setattr(main, "repo", repo_tmp)
    monkeypatch.setattr(main, "ALIMENTOS_UPLOADS_DIR", tmp_uploads)

    for var in ("NEXO_REQUIRE_AUTH", "BEDROCK_MODE", "SAGEMAKER_ENDPOINT_NAME", "UPLOADS_BUCKET"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("NEXO_HORA_DEMO", "18:00")

    return TestClient(main.app)
