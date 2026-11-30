"""La recuperación ante una interrupción, con procesos de verdad (evaluación del corte final).

La evaluación del 25-nov pidió «probar recuperación ante una interrupción» con el SHA evaluado: un
diagrama o una prueba con dobles no acreditan lo que pasa cuando un proceso muere de verdad. Aquí
el worker es un proceso aparte (`python -m worker.main`), la cola es un Redis real y la
interrupción es un `SIGKILL`: el worker no alcanza a limpiar nada, como cuando el contenedor se
reinicia por memoria o por un despliegue.

Lo que se comprueba es la promesa de ADR-0020 y ADR-0023, de punta a punta:

- **Ninguna hoja se pierde:** todas terminan con un resultado.
- **Ninguna hoja se califica dos veces en lo que ve el docente:** las vistas toman el último hecho
  de cada hoja. El registro puede tener un hecho de más, el del trabajo que el worker estaba
  terminando cuando murió (al menos una vez), y la prueba lo cuenta y lo acota: como mucho uno.
- **Nada queda colgado:** la cola, la lista en curso, los reintentos y los fallidos quedan vacíos.

Necesita un Redis real en `REDIS_URL`, como el del CI; sin él se salta. Cada prueba usa una cola
con nombre propio y borra sus claves al terminar, así que no estorba a las demás.
"""

import json
import os
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

import numpy as np
import pytest
import redis

from herramientas.medir_procesamiento import ESCANEO, clave
from herramientas.medir_lectura import generar_hoja
from infraestructura.almacen import AlmacenEnDisco, directorio_del_examen
from infraestructura.bitacora import BitacoraEnDisco
from infraestructura.consumo import clave_en_curso, clave_fallidos, clave_reintentos
from infraestructura.modelo import ArchivoCargado
from infraestructura.resultados import ResultadosEnDisco
from ingesta import recibir_lote, reencolar_pendientes

BACKEND = Path(__file__).resolve().parents[1]
HOJAS = 8
ESPERA_MAXIMA_SEGUNDOS = 180


def _redis_real() -> redis.Redis | None:
    url = os.environ.get("REDIS_URL")
    if not url:
        return None
    cliente = redis.Redis.from_url(url, socket_connect_timeout=2, decode_responses=True)
    try:
        cliente.ping()
    except redis.exceptions.RedisError:
        return None
    return cliente


pytestmark = pytest.mark.skipif(
    _redis_real() is None, reason="Necesita un Redis real en REDIS_URL (en el CI lo hay)."
)


class Entorno:
    """Un sistema mínimo en un directorio temporal: almacén, bitácora, claves y resultados en
    disco, una cola propia en el Redis real y el worker como proceso aparte."""

    def __init__(self, raiz: Path, cliente: redis.Redis) -> None:
        self.raiz = raiz
        self.cliente = cliente
        self.cola = f"prueba-recuperacion-{uuid.uuid4().hex[:8]}"
        self.examen_id = "000901"
        self.almacen = AlmacenEnDisco(raiz / "almacen")
        self.bitacora = BitacoraEnDisco(raiz / "bitacora.jsonl")
        self.ruta_resultados = raiz / "resultados.jsonl"
        self.ruta_claves = raiz / "claves"
        self.ruta_claves.mkdir()
        (self.ruta_claves / f"{directorio_del_examen(self.examen_id)}.json").write_text(
            json.dumps(clave(self.examen_id)), encoding="utf-8"
        )
        self.worker: subprocess.Popen | None = None
        self.registros: list[Path] = []
        self.trabajos: list[str] = []

    def hojas(self, cantidad: int) -> list[ArchivoCargado]:
        azar = np.random.default_rng(20261129)
        return [
            ArchivoCargado(nombre=f"hoja-{n:03d}.jpg", contenido=generar_hoja(azar, ESCANEO)[0])
            for n in range(1, cantidad + 1)
        ]

    def arrancar_worker(self) -> None:
        registro = self.raiz / f"worker-{len(self.registros) + 1}.log"
        self.registros.append(registro)
        entorno = {
            **os.environ,
            "NOMBRE_COLA": self.cola,
            "RUTA_ALMACEN": str(self.raiz / "almacen"),
            "RUTA_CLAVES": str(self.ruta_claves),
            "RUTA_RESULTADOS": str(self.ruta_resultados),
            "DATABASE_URL": "",
        }
        self.worker = subprocess.Popen(
            [sys.executable, "-m", "worker.main"],
            cwd=BACKEND,
            env=entorno,
            stdout=registro.open("w"),
            stderr=subprocess.STDOUT,
        )

    def matar_worker(self) -> None:
        """`SIGKILL`: el worker no confirma, no reintenta y no limpia nada."""
        assert self.worker is not None
        self.worker.send_signal(signal.SIGKILL)
        self.worker.wait(timeout=10)
        self.worker = None

    def hechos_por_hoja(self) -> dict[str, int]:
        cuenta: dict[str, int] = {}
        for hecho in ResultadosEnDisco(self.ruta_resultados).hechos_del_examen(self.examen_id):
            cuenta[hecho["hoja_id"]] = cuenta.get(hecho["hoja_id"], 0) + 1
        return cuenta

    def esperar_hojas(self, cantidad: int) -> dict[str, int]:
        limite = time.monotonic() + ESPERA_MAXIMA_SEGUNDOS
        while time.monotonic() < limite:
            hechos = self.hechos_por_hoja()
            if len(hechos) >= cantidad:
                return hechos
            assert self.worker is None or self.worker.poll() is None, self.registro_del_worker()
            time.sleep(0.2)
        pytest.fail(f"Pasaron {ESPERA_MAXIMA_SEGUNDOS} s sin {cantidad} hojas con resultado")

    def esperar_cola_vacia(self) -> None:
        limite = time.monotonic() + 30
        while time.monotonic() < limite:
            if not self.cliente.llen(self.cola) and not self.cliente.llen(clave_en_curso(self.cola)):
                return
            time.sleep(0.2)

    def sin_terminar(self) -> int:
        return self.cliente.llen(self.cola) + self.cliente.llen(clave_en_curso(self.cola))

    def registro_del_worker(self) -> str:
        return "\n".join(r.read_text(encoding="utf-8")[-2000:] for r in self.registros)

    def eventos(self, evento: str) -> list[dict]:
        encontrados = []
        for registro in self.registros:
            for linea in registro.read_text(encoding="utf-8").splitlines():
                try:
                    dato = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                if dato.get("evento") == evento:
                    encontrados.append(dato)
        return encontrados

    def limpiar(self) -> None:
        if self.worker is not None:
            self.worker.kill()
            self.worker.wait(timeout=10)
        claves = [self.cola, clave_en_curso(self.cola), clave_reintentos(self.cola)]
        claves += [clave_fallidos(self.cola)]
        claves += [f"trabajo-visto:{trabajo}" for trabajo in self.trabajos]
        self.cliente.delete(*claves)


@pytest.fixture
def entorno(tmp_path):
    cliente = _redis_real()
    assert cliente is not None
    sistema = Entorno(tmp_path, cliente)
    yield sistema
    sistema.limpiar()


def test_matar_el_worker_a_mitad_del_lote_no_pierde_ni_duplica_ninguna_hoja(entorno):
    resultado = recibir_lote(
        entorno.examen_id,
        entorno.hojas(HOJAS),
        entorno.almacen,
        entorno.cliente,
        entorno.cola,
        entorno.bitacora,
    )
    entorno.trabajos = [hoja.trabajo_id for hoja in resultado.aceptadas]
    assert {hoja.estado for hoja in resultado.aceptadas} == {"encolada"}

    entorno.arrancar_worker()
    entorno.esperar_hojas(2)
    entorno.matar_worker()
    # La interrupción fue a mitad del lote: quedaron trabajos por tomar o en la mano del worker.
    sin_terminar = entorno.sin_terminar()
    assert sin_terminar > 0, "El worker terminó el lote antes de matarlo: la prueba no prueba nada"

    entorno.arrancar_worker()
    hechos = entorno.esperar_hojas(HOJAS)
    entorno.esperar_cola_vacia()

    hojas_del_lote = {hoja.hoja_id for hoja in resultado.aceptadas}
    assert set(hechos) == hojas_del_lote, "Alguna hoja del lote se perdió"
    repetidas = [hoja for hoja, cuantos in hechos.items() if cuantos > 1]
    assert len(repetidas) <= 1, f"Más de un hecho repetido: {repetidas}"
    assert all(cuantos <= 2 for cuantos in hechos.values())
    assert entorno.cliente.llen(entorno.cola) == 0
    assert entorno.cliente.llen(clave_en_curso(entorno.cola)) == 0
    assert entorno.cliente.zcard(clave_reintentos(entorno.cola)) == 0
    assert entorno.cliente.llen(clave_fallidos(entorno.cola)) == 0


def test_lo_que_entro_con_la_cola_caida_se_califica_cuando_la_cola_vuelve(entorno):
    """La cola está caída mientras se sube el lote: las hojas se confirman pendientes (ADR-0006).
    Antes de ADR-0032 nadie las volvía a publicar y no se calificaban nunca; ahora la pasada de
    reencolado de la API las publica con su mismo trabajo, y el worker las califica."""
    caida = redis.Redis.from_url("redis://127.0.0.1:1/0", socket_connect_timeout=0.2)
    resultado = recibir_lote(
        entorno.examen_id,
        entorno.hojas(4),
        entorno.almacen,
        caida,
        entorno.cola,
        entorno.bitacora,
    )
    entorno.trabajos = [hoja.trabajo_id for hoja in resultado.aceptadas]
    assert {hoja.estado for hoja in resultado.aceptadas} == {"pendiente_de_encolar"}

    entorno.arrancar_worker()
    hecho = reencolar_pendientes(entorno.bitacora, entorno.almacen, entorno.cliente, entorno.cola)
    assert hecho.reencoladas == 4 and not hecho.cola_no_disponible

    hechos = entorno.esperar_hojas(4)
    assert set(hechos) == {hoja.hoja_id for hoja in resultado.aceptadas}
    assert all(cuantos == 1 for cuantos in hechos.values())
    assert entorno.bitacora.pendientes() == []
    # Una segunda pasada no vuelve a publicar nada.
    assert reencolar_pendientes(
        entorno.bitacora, entorno.almacen, entorno.cliente, entorno.cola
    ).reencoladas == 0
