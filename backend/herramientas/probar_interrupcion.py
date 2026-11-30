"""Prueba la recuperación ante una interrupción con el sistema corriendo en procesos.

Es la respuesta a la evaluación del corte final (25-nov): «probar recuperación ante una
interrupción [...] con este SHA; no se acredita el desafío asignado solo con el diagrama». Arranca
Redis, la API y el worker en esta máquina (`herramientas/sistema_local.py`), sube hojas por la API
como lo haría el sitio e interrumpe una pieza a la vez:

1. **El worker muere a mitad del lote** (`SIGKILL` después de las primeras hojas) y vuelve a
   arrancar. Lo que estaba en curso tiene que volver a la cola (ADR-0020).
2. **La cola está caída mientras el docente sube un lote.** El lote se confirma con las hojas
   `pendiente_de_encolar` (ADR-0006), y después Redis vuelve. Nada debería quedar sin calificar.
3. **Redis se cae de golpe con trabajos en la cola** (`SIGKILL`, sin guardar nada al salir), con
   el worker en pausa para que los trabajos sigan ahí. Redis vuelve sobre su AOF y el worker sigue.

De cada escenario dice cuántas hojas subió, cuántas terminaron con resultado, cuánto tardó en
recuperarse y qué quedó en la cola. Ninguna hoja perdida y ninguna repetida en lo que ve el docente
es el resultado esperado; cualquier otra cosa sale con código de error.

Uso, desde backend/
-------------------
    python -m herramientas.probar_interrupcion > resultado.json
    python -m herramientas.probar_interrupcion --hojas 40 --espera 120 \
        --salida ../docs/evidencia/recuperacion-ante-interrupcion/despues.json

Requiere `redis-server` en el PATH y el puerto 8010 libre. Corre todo en un directorio temporal.
"""

import argparse
import json
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any

from herramientas.rutas import ruta_en_el_repositorio
from herramientas.sistema_local import SistemaLocal, hojas_escaneadas
from infraestructura.consumo import clave_en_curso, clave_fallidos, clave_reintentos


def _revision_del_codigo() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "desconocida"


def _estado_de_la_cola(sistema: SistemaLocal) -> dict[str, int]:
    cliente = sistema.cliente_redis()
    return {
        "por_tomar": cliente.llen(sistema.cola),
        "en_curso": cliente.llen(clave_en_curso(sistema.cola)),
        "reintentos": cliente.zcard(clave_reintentos(sistema.cola)),
        "fallidos": cliente.llen(clave_fallidos(sistema.cola)),
    }


def _ids(respuesta: dict[str, Any]) -> set[str]:
    return {hoja["hoja_id"] for hoja in respuesta["aceptadas"]}


def worker_muere_a_mitad(sistema: SistemaLocal, cantidad: int, espera_s: float) -> dict[str, Any]:
    examen_id = sistema.examen_con_clave("Interrupción 1: el worker muere")
    respuesta, confirmacion_s = sistema.subir(examen_id, hojas_escaneadas(cantidad, semilla=1))
    hojas = _ids(respuesta)
    # El worker muere cuando ya leyó algunas hojas: a mitad del lote.
    limite = time.monotonic() + espera_s
    while len(sistema.hojas_con_resultado(examen_id) & hojas) < max(2, cantidad // 8):
        if time.monotonic() > limite:
            break
        time.sleep(0.2)
    leidas_al_matar = len(sistema.hojas_con_resultado(examen_id) & hojas)
    sistema.senal("worker", signal.SIGKILL)
    cola_al_matar = _estado_de_la_cola(sistema)
    sistema.arrancar_worker()
    listas, recuperacion_s = sistema.esperar_resultados(examen_id, hojas, espera_s)
    time.sleep(1)
    return {
        "hojas_subidas": len(hojas),
        "confirmacion_del_lote_s": round(confirmacion_s, 2),
        "hojas_con_resultado_al_matar": leidas_al_matar,
        "cola_al_matar": cola_al_matar,
        "hojas_con_resultado_al_final": len(listas),
        "tiempo_hasta_completar_tras_reiniciar_s": round(recuperacion_s, 1),
        "trabajos_recuperados_al_arrancar": sum(
            e.get("cantidad", 0) for e in sistema.eventos("worker", "trabajos_recuperados")
        ),
        "cola_al_final": _estado_de_la_cola(sistema),
        "cumple": listas == hojas,
    }


def cola_caida_durante_la_carga(
    sistema: SistemaLocal, cantidad: int, espera_s: float
) -> dict[str, Any]:
    examen_id = sistema.examen_con_clave("Interrupción 2: la cola caída")
    sistema.senal("redis", signal.SIGTERM)
    respuesta, confirmacion_s = sistema.subir(examen_id, hojas_escaneadas(cantidad, semilla=2))
    hojas = _ids(respuesta)
    estados: dict[str, int] = {}
    for hoja in respuesta["aceptadas"]:
        estados[hoja["estado"]] = estados.get(hoja["estado"], 0) + 1
    caida_s = 3.0
    time.sleep(caida_s)
    sistema.arrancar_redis()
    vuelta = time.monotonic()
    listas, espera = sistema.esperar_resultados(examen_id, hojas, espera_s)
    return {
        "hojas_subidas": len(hojas),
        "confirmacion_del_lote_s": round(confirmacion_s, 2),
        "estados_al_confirmar": estados,
        "redis_caido_s": caida_s,
        "hojas_con_resultado_al_final": len(listas),
        "espera_tras_volver_redis_s": round(espera, 1),
        "espera_maxima_s": espera_s,
        "reencoladas_por_la_api": sum(
            e.get("cantidad", 0) for e in sistema.eventos("api", "pendientes_reencoladas")
        ),
        "segundos_desde_que_volvio_redis": round(time.monotonic() - vuelta, 1),
        "cola_al_final": _estado_de_la_cola(sistema),
        "cumple": listas == hojas,
    }


def redis_muere_con_trabajos(
    sistema: SistemaLocal, cantidad: int, espera_s: float
) -> dict[str, Any]:
    examen_id = sistema.examen_con_clave("Interrupción 3: Redis muere")
    sistema.senal("worker", signal.SIGSTOP)
    respuesta, confirmacion_s = sistema.subir(examen_id, hojas_escaneadas(cantidad, semilla=3))
    hojas = _ids(respuesta)
    # appendfsync everysec: lo escrito hace más de un segundo ya está en el AOF.
    time.sleep(2)
    cola_antes = _estado_de_la_cola(sistema)
    sistema.senal("redis", signal.SIGKILL)
    sistema.arrancar_redis()
    cola_despues = _estado_de_la_cola(sistema)
    sistema.senal("worker", signal.SIGCONT)
    listas, espera = sistema.esperar_resultados(examen_id, hojas, espera_s)
    return {
        "hojas_subidas": len(hojas),
        "confirmacion_del_lote_s": round(confirmacion_s, 2),
        "cola_antes_de_matar_redis": cola_antes,
        "cola_al_volver_redis": cola_despues,
        "hojas_con_resultado_al_final": len(listas),
        "tiempo_hasta_completar_s": round(espera, 1),
        "cola_al_final": _estado_de_la_cola(sistema),
        "cumple": listas == hojas,
    }


def principal() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--hojas", type=int, default=24, help="Hojas del primer escenario.")
    parser.add_argument("--espera", type=float, default=90, help="Segundos máximos por escenario.")
    parser.add_argument(
        "--salida", help="Archivo JSON dentro del repositorio (por omisión, stdout)."
    )
    argumentos = parser.parse_args()

    inicio = datetime.now(timezone.utc)
    with SistemaLocal() as sistema:
        sistema.arrancar_todo()
        sistema.entrar()
        escenarios = {
            "worker_muere_a_mitad_del_lote": worker_muere_a_mitad(
                sistema, argumentos.hojas, argumentos.espera
            ),
            "cola_caida_durante_la_carga": cola_caida_durante_la_carga(
                sistema, max(4, argumentos.hojas // 2), argumentos.espera
            ),
            "redis_muere_con_trabajos_en_la_cola": redis_muere_con_trabajos(
                sistema, max(4, argumentos.hojas // 2), argumentos.espera
            ),
        }
    informe = {
        "herramienta": "herramientas/probar_interrupcion.py",
        "revision": _revision_del_codigo(),
        "inicio": inicio.isoformat(),
        "entorno": "local: redis-server, uvicorn y worker como procesos, sin topes de CPU",
        "escenarios": escenarios,
        "cumple_todos": all(e["cumple"] for e in escenarios.values()),
    }
    texto = json.dumps(informe, ensure_ascii=False, indent=2)
    if argumentos.salida:
        with open(
            ruta_en_el_repositorio(argumentos.salida, "--salida"), "w", encoding="utf-8"
        ) as f:
            f.write(texto + "\n")
    print(texto)
    return 0 if informe["cumple_todos"] else 1


if __name__ == "__main__":
    sys.exit(principal())
