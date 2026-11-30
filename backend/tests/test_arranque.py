"""Prueba 1 (la de más peso para RNF-07): la aplicación FastAPI se importa sin error y su
endpoint de salud responde 200."""

import pytest
from fastapi.testclient import TestClient

import api.revision as modulo_revision
from api.main import app


@pytest.fixture(autouse=True)
def revision_sin_cache():
    modulo_revision.revision_servida.cache_clear()
    yield
    modulo_revision.revision_servida.cache_clear()


def test_endpoint_de_salud_responde_200(monkeypatch, tmp_path):
    monkeypatch.delenv("QUANTIA_REVISION", raising=False)
    monkeypatch.setattr(modulo_revision, "RUTA_DE_LA_REVISION", tmp_path / "no-existe.txt")
    cliente = TestClient(app)

    respuesta = cliente.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json() == {"status": "ok", "revision": "desconocida"}


def test_la_salud_dice_que_commit_sirve_la_api(monkeypatch, tmp_path):
    """La URL, la disponibilidad y el SHA servido son tres evidencias distintas (ADR-0033): el CI
    escribe el SHA en `api/revision.txt` y `/health` lo devuelve."""
    monkeypatch.delenv("QUANTIA_REVISION", raising=False)
    archivo = tmp_path / "revision.txt"
    archivo.write_text("e8de66ab21828bb4bca3fc5441231d5608cae864\n", encoding="utf-8")
    monkeypatch.setattr(modulo_revision, "RUTA_DE_LA_REVISION", archivo)

    respuesta = TestClient(app).get("/health")

    assert respuesta.json()["revision"] == "e8de66ab21828bb4bca3fc5441231d5608cae864"


def test_la_variable_de_entorno_manda_sobre_el_archivo(monkeypatch, tmp_path):
    archivo = tmp_path / "revision.txt"
    archivo.write_text("e8de66a", encoding="utf-8")
    monkeypatch.setattr(modulo_revision, "RUTA_DE_LA_REVISION", archivo)
    monkeypatch.setenv("QUANTIA_REVISION", "1BEA749")

    assert TestClient(app).get("/health").json()["revision"] == "1bea749"


@pytest.mark.parametrize(
    "contenido", ["", "main", "<script>alert(1)</script>", "e8de66a; rm -rf /", "a" * 41]
)
def test_lo_que_no_es_un_sha_no_llega_a_la_respuesta(monkeypatch, tmp_path, contenido):
    monkeypatch.delenv("QUANTIA_REVISION", raising=False)
    archivo = tmp_path / "revision.txt"
    archivo.write_text(contenido, encoding="utf-8")
    monkeypatch.setattr(modulo_revision, "RUTA_DE_LA_REVISION", archivo)

    assert TestClient(app).get("/health").json()["revision"] == "desconocida"


def test_endpoint_de_salud_responde_200_a_head():
    """El monitor externo que mantiene despierta la API desplegada (ADR-0009) la consulta con
    `HEAD`. Sin la ruta para ese método, la respuesta era 405 y el monitor la daba por caída."""
    cliente = TestClient(app)

    respuesta = cliente.head("/health")

    assert respuesta.status_code == 200
