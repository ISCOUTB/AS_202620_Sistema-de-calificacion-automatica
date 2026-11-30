"""La compresión de las respuestas de la API (ADR-0034).

La medición de la huella del corte final encontró que ni el sitio ni la API comprimían: la
revisión de un lote de 200 hojas pesaba 300 KB y viajaba entera aunque el navegador pidiera gzip.
Estas pruebas usan `/openapi.json`, una respuesta JSON grande que la app sirve sin sesión y sin
datos, para no agregarle rutas de prueba a la aplicación.
"""

from fastapi.testclient import TestClient

from api.main import app


def test_una_respuesta_grande_va_comprimida_a_quien_acepta_gzip():
    sin = TestClient(app).get("/openapi.json", headers={"Accept-Encoding": "identity"})
    con = TestClient(app).get("/openapi.json", headers={"Accept-Encoding": "gzip"})

    assert con.headers.get("content-encoding") == "gzip"
    assert con.json() == sin.json()
    assert con.num_bytes_downloaded < sin.num_bytes_downloaded // 4


def test_sin_pedirla_la_respuesta_va_sin_comprimir():
    respuesta = TestClient(app).get("/openapi.json", headers={"Accept-Encoding": "identity"})

    assert "content-encoding" not in respuesta.headers


def test_una_respuesta_chica_no_se_comprime():
    respuesta = TestClient(app).get("/health", headers={"Accept-Encoding": "gzip"})

    assert "content-encoding" not in respuesta.headers


def test_cors_sigue_en_la_respuesta_comprimida():
    respuesta = TestClient(app).get(
        "/openapi.json",
        headers={"Accept-Encoding": "gzip", "Origin": "http://localhost:8080"},
    )

    assert respuesta.headers.get("content-encoding") == "gzip"
    assert respuesta.headers.get("access-control-allow-origin") == "http://localhost:8080"
