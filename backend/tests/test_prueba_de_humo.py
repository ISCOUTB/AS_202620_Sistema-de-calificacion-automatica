"""La prueba de humo (corte final): que detecte lo que tiene que detectar. Corre contra una API
falsa (`httpx.MockTransport`); contra la API de verdad corre en el CI con `--local`."""

import json

import httpx
import pytest

from herramientas.prueba_de_humo import hojas_conocidas, probar
from herramientas.rutas import url_del_sitio

REVISION = "e8de66ab21828bb4bca3fc5441231d5608cae864"


class ApiFalsa:
    """Lo mínimo de la API para el flujo de la prueba. `notas` dice qué nota da a cada archivo."""

    def __init__(self, revision=REVISION, notas=None):
        self.revision = revision
        self.notas = notas or {
            "humo-todas-bien.jpg": 50,
            "humo-mitad-bien.jpg": 25,
            "humo-ninguna-bien.jpg": 0,
        }
        self.hojas: dict[str, str] = {}

    def __call__(self, peticion: httpx.Request) -> httpx.Response:
        ruta, metodo = peticion.url.path, peticion.method
        if ruta == "/health":
            return httpx.Response(200, json={"status": "ok", "revision": self.revision})
        if ruta == "/sesion":
            return httpx.Response(200, json={"token": "t", "vence": "2026-11-30T12:00:00Z"})
        if ruta == "/examenes" and metodo == "POST":
            return httpx.Response(201, json={"examen_id": "000007", "nombre": "x"})
        if ruta.endswith("/clave") or ruta.endswith("/habilitacion"):
            return httpx.Response(200, json={})
        if ruta.endswith("/hojas"):
            nombres = [n for n in self.notas]
            self.hojas = {n: f"h-{i}" for i, n in enumerate(nombres)}
            return httpx.Response(
                200,
                json={
                    "rechazados": [],
                    "aceptadas": [
                        {"nombre_archivo": n, "hoja_id": h} for n, h in self.hojas.items()
                    ],
                },
            )
        if ruta.endswith("/resultados"):
            return httpx.Response(
                200,
                json={
                    "hojas": [
                        {"hoja_id": h, "estado": "calificada", "nota_en_decimas": self.notas[n]}
                        for n, h in self.hojas.items()
                    ]
                },
            )
        if ruta.endswith("/panel"):
            return httpx.Response(
                200, json={"resumen": {"hojas_recibidas": 3, "hojas_con_nota": 3, "aprobados": 1}}
            )
        return httpx.Response(404)


def _cliente(manejador, base="http://127.0.0.1:8010"):
    return httpx.Client(base_url=base, transport=httpx.MockTransport(manejador))


def _sitio(revision):
    return _cliente(lambda _: httpx.Response(200, text=revision + "\n"), "http://127.0.0.1:8080")


def test_con_todo_bien_pasan_todos_los_pasos():
    informe = probar(_cliente(ApiFalsa()), _sitio(REVISION), REVISION, ("a@b.co", "x"), 5)

    assert informe["ok"], json.dumps(informe, indent=1)
    assert len(informe["pasos"]) == 8


def test_una_api_que_sirve_otro_commit_falla_en_el_primer_paso():
    informe = probar(_cliente(ApiFalsa(revision="1234567")), None, REVISION, None, 5)

    assert not informe["ok"]
    assert len(informe["pasos"]) == 1
    assert "1234567" in informe["pasos"][0]["detalle"]


def test_un_sitio_que_sirve_otro_commit_que_la_api_falla():
    informe = probar(_cliente(ApiFalsa()), _sitio("1234567"), None, None, 5)

    assert not informe["ok"]
    assert informe["pasos"][-1]["paso"] == "El sitio sirve el mismo commit que la API"


def test_una_nota_equivocada_falla():
    notas = {"humo-todas-bien.jpg": 50, "humo-mitad-bien.jpg": 30, "humo-ninguna-bien.jpg": 0}

    informe = probar(_cliente(ApiFalsa(notas=notas)), None, None, None, 5)

    assert not informe["ok"]
    assert "humo-mitad-bien.jpg" in informe["pasos"][-1]["detalle"]


def test_las_hojas_conocidas_son_tres_jpeg_con_su_nota():
    hojas = hojas_conocidas()

    assert [nota for _, _, nota in hojas] == [50, 25, 0]
    assert all(contenido.startswith(b"\xff\xd8") for _, contenido, _ in hojas)


@pytest.mark.parametrize("url", ["https://calificacion.iscoutb.dev", "http://localhost:8080/"])
def test_el_sitio_sale_de_la_lista(url):
    assert url_del_sitio(url) == url.rstrip("/")


@pytest.mark.parametrize(
    "url", ["https://calificacion.iscoutb.dev.otro.example", "http://169.254.169.254"]
)
def test_un_sitio_fuera_de_la_lista_no_se_acepta(url):
    with pytest.raises(SystemExit):
        url_del_sitio(url)
