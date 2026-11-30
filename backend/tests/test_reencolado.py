"""El reencolado de lo pendiente en la bitácora (ADR-0032), con dobles: la cola y la bitácora en
memoria, el almacén en disco. La prueba con un Redis real y el worker como proceso está en
`test_recuperacion_ante_interrupcion.py`."""

import json
import time

import pytest
import redis
from fastapi.testclient import TestClient

from infraestructura.almacen import AlmacenEnDisco
from infraestructura.bitacora import BitacoraEnMemoria
from infraestructura.cola import ColaNoDisponible, leer_trabajo
from infraestructura.modelo import ArchivoCargado, EntradaDeBitacora
from ingesta import recibir_lote, reencolar_pendientes

JPG = b"\xff\xd8\xff" + b"\x00" * 32
EXAMEN = "000123"
COLA = "procesamiento"


class ColaFalsa:
    def __init__(self, caida: bool = False) -> None:
        self.caida = caida
        self.empujados: list[str] = []

    def rpush(self, cola: str, valor: str) -> int:
        if self.caida:
            raise ColaNoDisponible("Redis no responde")
        self.empujados.append(valor)
        return len(self.empujados)


class ClienteQueFalla:
    """Lo que ve `publicar` cuando Redis está caído: un error de redis-py al empujar."""

    def rpush(self, cola: str, valor: str) -> int:
        raise redis.exceptions.ConnectionError("Connection refused")


@pytest.fixture
def almacen(tmp_path):
    return AlmacenEnDisco(tmp_path)


def _lote_con_la_cola_caida(almacen, bitacora, hojas=3):
    archivos = [ArchivoCargado(nombre=f"h{n}.jpg", contenido=JPG) for n in range(hojas)]
    return recibir_lote(EXAMEN, archivos, almacen, ClienteQueFalla(), COLA, bitacora)


def test_lo_que_quedo_pendiente_con_la_cola_caida_se_publica_con_el_mismo_trabajo(almacen):
    bitacora = BitacoraEnMemoria()
    lote = _lote_con_la_cola_caida(almacen, bitacora)
    assert {hoja.estado for hoja in lote.aceptadas} == {"pendiente_de_encolar"}

    cola = ColaFalsa()
    hecho = reencolar_pendientes(bitacora, almacen, cola, COLA)

    assert hecho.reencoladas == 3 and hecho.pendientes == 3
    assert not hecho.sin_imagen and not hecho.cola_no_disponible
    publicados = [leer_trabajo(texto) for texto in cola.empujados]
    assert [t.id for t in publicados] == [hoja.trabajo_id for hoja in lote.aceptadas]
    assert [t.payload["hoja_id"] for t in publicados] == [h.hoja_id for h in lote.aceptadas]
    assert [t.payload["referencia"] for t in publicados] == [h.referencia for h in lote.aceptadas]
    assert bitacora.pendientes() == []


def test_una_segunda_pasada_no_vuelve_a_publicar_nada(almacen):
    bitacora = BitacoraEnMemoria()
    _lote_con_la_cola_caida(almacen, bitacora)
    cola = ColaFalsa()
    reencolar_pendientes(bitacora, almacen, cola, COLA)

    segunda = reencolar_pendientes(bitacora, almacen, cola, COLA)

    assert segunda.pendientes == 0 and segunda.reencoladas == 0
    assert len(cola.empujados) == 3


def test_con_la_cola_todavia_caida_se_corta_la_pasada_y_todo_sigue_pendiente(almacen):
    bitacora = BitacoraEnMemoria()
    _lote_con_la_cola_caida(almacen, bitacora)

    hecho = reencolar_pendientes(bitacora, almacen, ColaFalsa(caida=True), COLA)

    assert hecho.cola_no_disponible and hecho.reencoladas == 0
    assert len(bitacora.pendientes()) == 3


def test_una_hoja_sin_imagen_no_se_reencola_y_las_demas_si(almacen, tmp_path):
    bitacora = BitacoraEnMemoria()
    lote = _lote_con_la_cola_caida(almacen, bitacora)
    perdida = lote.aceptadas[1]
    (tmp_path / perdida.referencia).unlink()

    cola = ColaFalsa()
    hecho = reencolar_pendientes(bitacora, almacen, cola, COLA)

    assert hecho.sin_imagen == (perdida.trabajo_id,)
    assert hecho.reencoladas == 2
    assert [e.trabajo_id for e in bitacora.pendientes()] == [perdida.trabajo_id]


def test_una_referencia_que_el_almacen_no_pudo_dar_cuenta_como_sin_imagen(almacen):
    bitacora = BitacoraEnMemoria()
    bitacora.registrar(EntradaDeBitacora("t-1", EXAMEN, "../fuera/del/almacen.jpg", "h.jpg", "h-1"))

    hecho = reencolar_pendientes(bitacora, almacen, ColaFalsa(), COLA)

    assert hecho.sin_imagen == ("t-1",)


def test_el_limite_deja_lo_que_sobra_para_la_pasada_siguiente(almacen):
    bitacora = BitacoraEnMemoria()
    _lote_con_la_cola_caida(almacen, bitacora, hojas=5)
    cola = ColaFalsa()

    primera = reencolar_pendientes(bitacora, almacen, cola, COLA, limite=2)
    segunda = reencolar_pendientes(bitacora, almacen, cola, COLA, limite=2)

    assert (primera.pendientes, primera.reencoladas) == (5, 2)
    assert (segunda.pendientes, segunda.reencoladas) == (3, 2)
    assert len(bitacora.pendientes()) == 1


def test_publicar_de_nuevo_una_ya_encolada_sin_confirmar_lleva_el_mismo_trabajo(almacen):
    """Si la confirmación falló después de publicar, la entrada sigue pendiente y se vuelve a
    publicar. Llega con el mismo `trabajo_id`, que el worker procesa una sola vez (ADR-0016)."""

    class BitacoraQueNoConfirma(BitacoraEnMemoria):
        def __init__(self) -> None:
            super().__init__()
            self.fallar = True

        def confirmar_encolada(self, trabajo_id: str) -> None:
            if self.fallar:
                raise OSError("disco lleno")
            super().confirmar_encolada(trabajo_id)

    bitacora = BitacoraQueNoConfirma()
    cola = ColaFalsa()
    lote = recibir_lote(EXAMEN, [ArchivoCargado("h.jpg", JPG)], almacen, cola, COLA, bitacora)
    assert lote.aceptadas[0].estado == "encolada"
    bitacora.fallar = False

    reencolar_pendientes(bitacora, almacen, cola, COLA)

    ids = [json.loads(texto)["id"] for texto in cola.empujados]
    assert ids == [lote.aceptadas[0].trabajo_id] * 2
    assert bitacora.pendientes() == []


# --- La pasada de la API (ADR-0032) --------------------------------------------------------


@pytest.fixture
def api_con_dobles(monkeypatch, almacen):
    """La API con la bitácora, el almacén y la cola sustituidos, para probar la pasada de
    reencolado sin Redis ni disco del sistema."""
    import api.main as modulo_api

    bitacora = BitacoraEnMemoria()
    cola = ColaFalsa()
    monkeypatch.setattr(modulo_api, "obtener_bitacora", lambda: bitacora)
    monkeypatch.setattr(modulo_api, "obtener_almacen", lambda: almacen)
    monkeypatch.setattr(modulo_api, "obtener_cliente_cola", lambda: cola)
    return modulo_api, bitacora, cola


def test_la_pasada_de_la_api_reencola_lo_pendiente_y_lo_registra(api_con_dobles, almacen, caplog):
    modulo_api, bitacora, cola = api_con_dobles
    _lote_con_la_cola_caida(almacen, bitacora)

    with caplog.at_level("WARNING", logger="api"):
        modulo_api.una_pasada_de_reencolado(set())

    assert len(cola.empujados) == 3
    eventos = [r.evento for r in caplog.records if hasattr(r, "evento")]
    assert "pendientes_reencoladas" in eventos


def test_la_pasada_espera_si_hay_un_lote_en_curso(api_con_dobles, almacen):
    modulo_api, bitacora, cola = api_con_dobles
    _lote_con_la_cola_caida(almacen, bitacora)

    with modulo_api._lote_en_curso():
        modulo_api.una_pasada_de_reencolado(set())
    assert cola.empujados == []

    modulo_api.una_pasada_de_reencolado(set())
    assert len(cola.empujados) == 3


def test_una_hoja_sin_imagen_se_avisa_una_sola_vez(api_con_dobles, almacen, tmp_path, caplog):
    modulo_api, bitacora, _ = api_con_dobles
    lote = _lote_con_la_cola_caida(almacen, bitacora, hojas=1)
    (tmp_path / lote.aceptadas[0].referencia).unlink()
    avisadas: set[str] = set()

    with caplog.at_level("ERROR", logger="api"):
        modulo_api.una_pasada_de_reencolado(avisadas)
        modulo_api.una_pasada_de_reencolado(avisadas)

    avisos = [r for r in caplog.records if getattr(r, "evento", "") == "pendientes_sin_imagen"]
    assert len(avisos) == 1


def test_con_el_intervalo_configurado_la_api_reencola_sola_al_arrancar(
    api_con_dobles, almacen, monkeypatch
):
    modulo_api, bitacora, cola = api_con_dobles
    _lote_con_la_cola_caida(almacen, bitacora)
    monkeypatch.setattr(modulo_api, "REENCOLAR_PENDIENTES_CADA_SEGUNDOS", 0.05)

    with TestClient(modulo_api.app):
        limite = time.monotonic() + 5
        while len(cola.empujados) < 3 and time.monotonic() < limite:
            time.sleep(0.02)

    assert len(cola.empujados) == 3


def test_sin_intervalo_la_api_no_arranca_el_reencolado(api_con_dobles, almacen):
    modulo_api, bitacora, cola = api_con_dobles
    _lote_con_la_cola_caida(almacen, bitacora)

    with TestClient(modulo_api.app):
        time.sleep(0.2)

    assert cola.empujados == []
