"""Prueba de humo: el flujo del docente de punta a punta, contra una API que está corriendo.

La evaluación del corte final dijo que «la URL, la disponibilidad medida y el SHA servido son
evidencias distintas» y que no se acreditó «la ejecución funcional de punta a punta de este SHA».
Esta herramienta hace las dos cosas en una corrida, y sale con código de error si algo no pasa:

1. **El SHA servido:** `GET /health` responde y su `revision` (ADR-0033) es la esperada; si se da
   el sitio, su `/revision.txt` dice lo mismo.
2. **El flujo del docente:** entra, crea un examen, registra y habilita su clave, sube tres hojas
   con respuestas conocidas (todas bien, la mitad bien, ninguna bien), espera a que el worker las
   califique y comprueba que las notas sean 5,0, 2,5 y 0,0 y que el panel cuente las tres.

Contra el servidor del laboratorio se usa una cuenta de docente dedicada a esto: el examen de la
prueba («Prueba de humo …») queda en esa cuenta, como cualquier otro. La cuenta va en
`QUANTIA_CORREO` y `QUANTIA_CONTRASENA`, o un token en `QUANTIA_TOKEN`, nunca en un argumento.

Con `--local` no habla con ningún servidor: arranca la API y el worker en esta máquina
(`herramientas/sistema_local.py`), con `QUANTIA_REVISION` igual al commit actual, y corre contra
ellos. Es lo que corre el CI en cada push.

Uso, desde backend/
-------------------
    python -m herramientas.prueba_de_humo --local
    python -m herramientas.prueba_de_humo --local --redis-del-entorno     # el Redis de REDIS_URL
    QUANTIA_CORREO=... QUANTIA_CONTRASENA=... python -m herramientas.prueba_de_humo \\
        --url https://api-calificacion.iscoutb.dev --sitio https://calificacion.iscoutb.dev \\
        --revision e8de66ab21828bb4bca3fc5441231d5608cae864
"""

import argparse
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

import httpx

from herramientas.hojas_sinteticas import Foto, fotografiar, hoja_marcada, patron
from herramientas.rutas import ruta_en_el_repositorio, url_de_la_api, url_del_sitio

PREGUNTAS = 40
ESCANEO = Foto(escala=0.72, ruido=2.0, calidad_jpeg=80)


def _otra(letra: str) -> str:
    return "ABCD"[("ABCD".index(letra) + 1) % 4]


def hojas_conocidas() -> list[tuple[str, bytes, int]]:
    """Tres hojas con marcas completas y la nota que deben sacar, en décimas: todas bien (50), la
    primera mitad bien (25) y ninguna bien (0)."""
    clave = {n: patron(n) for n in range(1, PREGUNTAS + 1)}
    mitad = {n: (letra if n <= PREGUNTAS // 2 else _otra(letra)) for n, letra in clave.items()}
    ninguna = {n: _otra(letra) for n, letra in clave.items()}
    return [
        (nombre, fotografiar(hoja_marcada(respuestas, codigo=codigo), ESCANEO), nota)
        for nombre, respuestas, codigo, nota in (
            ("humo-todas-bien.jpg", clave, "20261129", 50),
            ("humo-mitad-bien.jpg", mitad, "20261130", 25),
            ("humo-ninguna-bien.jpg", ninguna, "20261201", 0),
        )
    ]


class Prueba:
    """Los pasos de la prueba, cada uno con su resultado, para el informe."""

    def __init__(self) -> None:
        self.pasos: list[dict[str, Any]] = []

    def paso(self, nombre: str, funcion: Callable[[], Any]) -> Any:
        inicio = time.monotonic()
        try:
            detalle = funcion()
        except Exception as error:  # noqa: BLE001 — cualquier fallo es un paso que no pasó
            self.pasos.append(
                {"paso": nombre, "ok": False, "detalle": f"{type(error).__name__}: {error}"}
            )
            raise
        self.pasos.append(
            {
                "paso": nombre,
                "ok": True,
                "ms": round((time.monotonic() - inicio) * 1000),
                "detalle": detalle,
            }
        )
        return detalle


class FalloDeLaPrueba(AssertionError):
    pass


def _exigir(condicion: bool, mensaje: str) -> None:
    if not condicion:
        raise FalloDeLaPrueba(mensaje)


def probar(
    cliente_api: httpx.Client,
    cliente_sitio: httpx.Client | None,
    revision_esperada: str | None,
    credenciales: tuple[str, str] | None,
    espera_s: float,
) -> dict[str, Any]:
    """Corre los pasos contra la API (y el sitio, si se da). Devuelve el informe; `ok` dice si
    pasaron todos."""
    prueba = Prueba()
    try:
        _probar(prueba, cliente_api, cliente_sitio, revision_esperada, credenciales, espera_s)
    except Exception:  # noqa: BLE001 — el paso que falló ya quedó en el informe
        pass
    return {"ok": bool(prueba.pasos) and all(p["ok"] for p in prueba.pasos), "pasos": prueba.pasos}


def _probar(prueba, cliente_api, cliente_sitio, revision_esperada, credenciales, espera_s):
    def salud() -> dict[str, Any]:
        respuesta = cliente_api.get("/health")
        _exigir(respuesta.status_code == 200, f"/health respondió {respuesta.status_code}")
        cuerpo = respuesta.json()
        _exigir(cuerpo.get("status") == "ok", f"/health dijo {cuerpo!r}")
        revision = cuerpo.get("revision", "sin el campo revision")
        if revision_esperada:
            _exigir(
                revision == revision_esperada,
                f"la API sirve {revision}, no {revision_esperada}",
            )
        return {"revision": revision}

    servida = prueba.paso("La API responde y dice qué commit sirve", salud)["revision"]

    if cliente_sitio is not None:

        def sitio() -> dict[str, Any]:
            respuesta = cliente_sitio.get("/revision.txt")
            _exigir(
                respuesta.status_code == 200, f"/revision.txt respondió {respuesta.status_code}"
            )
            revision = respuesta.text.strip()
            _exigir(revision == servida, f"el sitio sirve {revision} y la API {servida}")
            return {"revision": revision}

        prueba.paso("El sitio sirve el mismo commit que la API", sitio)

    if credenciales is not None:

        def entrar() -> dict[str, Any]:
            correo, contrasena = credenciales
            respuesta = cliente_api.post(
                "/sesion", json={"correo": correo, "contrasena": contrasena}
            )
            _exigir(respuesta.status_code == 200, f"POST /sesion respondió {respuesta.status_code}")
            cliente_api.headers["Authorization"] = f"Bearer {respuesta.json()['token']}"
            return {"vence": respuesta.json()["vence"]}

        prueba.paso("El docente entra", entrar)

    nombre = f"Prueba de humo {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S}"

    def examen() -> dict[str, Any]:
        respuesta = cliente_api.post("/examenes", json={"nombre": nombre})
        _exigir(respuesta.status_code in (200, 201), f"POST /examenes: {respuesta.status_code}")
        return {"examen_id": respuesta.json()["examen_id"], "nombre": nombre}

    examen_id = prueba.paso("Crea un examen", examen)["examen_id"]

    def clave() -> dict[str, Any]:
        letras = [patron(n) for n in range(1, PREGUNTAS + 1)]
        respuesta = cliente_api.put(f"/examenes/{examen_id}/clave", json={"respuestas": letras})
        _exigir(respuesta.status_code == 200, f"PUT clave: {respuesta.status_code}")
        respuesta = cliente_api.post(f"/examenes/{examen_id}/clave/habilitacion")
        _exigir(respuesta.status_code == 200, f"habilitar la clave: {respuesta.status_code}")
        return {"preguntas": PREGUNTAS}

    prueba.paso("Registra y habilita la clave", clave)

    hojas = hojas_conocidas()

    def subir() -> dict[str, Any]:
        archivos = [("archivos", (n, contenido, "image/jpeg")) for n, contenido, _ in hojas]
        respuesta = cliente_api.post(f"/examenes/{examen_id}/hojas", files=archivos)
        _exigir(respuesta.status_code == 200, f"la carga respondió {respuesta.status_code}")
        cuerpo = respuesta.json()
        _exigir(not cuerpo["rechazados"], f"rechazó {cuerpo['rechazados']}")
        return {h["nombre_archivo"]: h["hoja_id"] for h in cuerpo["aceptadas"]}

    por_archivo = prueba.paso("Sube tres hojas", subir)

    def notas() -> dict[str, Any]:
        limite = time.monotonic() + espera_s
        while True:
            respuesta = cliente_api.get(f"/examenes/{examen_id}/resultados")
            _exigir(respuesta.status_code == 200, f"resultados: {respuesta.status_code}")
            por_hoja = {h["hoja_id"]: h for h in respuesta.json()["hojas"]}
            if all(hoja_id in por_hoja for hoja_id in por_archivo.values()):
                break
            _exigir(time.monotonic() < limite, f"a los {espera_s} s faltaban hojas por calificar")
            time.sleep(1)
        obtenidas = {}
        for archivo, _, esperada in hojas:
            hoja = por_hoja[por_archivo[archivo]]
            estado, nota = hoja["estado"], hoja["nota_en_decimas"]
            obtenidas[archivo] = nota
            _exigir(
                estado == "calificada" and nota == esperada,
                f"{archivo}: {estado} con {nota}, se esperaba {esperada}",
            )
        return obtenidas

    prueba.paso("El worker las califica con la nota esperada", notas)

    def panel() -> dict[str, Any]:
        respuesta = cliente_api.get(f"/examenes/{examen_id}/panel")
        _exigir(respuesta.status_code == 200, f"panel: {respuesta.status_code}")
        resumen = respuesta.json()["resumen"]
        _exigir(resumen["hojas_con_nota"] == 3, f"el panel cuenta {resumen['hojas_con_nota']}")
        return {k: resumen[k] for k in ("hojas_recibidas", "hojas_con_nota", "aprobados")}

    prueba.paso("El panel cuenta las tres", panel)


def _revision_del_codigo() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def _contra_el_sistema_local(redis_del_entorno: bool, espera_s: float) -> dict[str, Any]:
    from herramientas.sistema_local import URL_DE_LA_API, SistemaLocal

    revision = _revision_del_codigo()
    redis_url = os.environ.get("REDIS_URL", "") if redis_del_entorno else ""
    with SistemaLocal(redis_url=redis_url, revision=revision) as sistema:
        sistema.arrancar_todo()
        with httpx.Client(base_url=URL_DE_LA_API, timeout=120) as cliente:
            informe = probar(
                cliente, None, revision or None, (sistema.correo, sistema.contrasena), espera_s
            )
    return {"contra": "sistema local (API y worker como procesos)", **informe}


def principal() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--local", action="store_true", help="Arrancar la API aquí y probarla.")
    parser.add_argument("--redis-del-entorno", action="store_true", help="Con --local: REDIS_URL.")
    parser.add_argument("--url", help="La API (de herramientas/rutas.py).")
    parser.add_argument("--sitio", help="El sitio (de herramientas/rutas.py).")
    parser.add_argument("--revision", help="El SHA que deben servir la API y el sitio.")
    parser.add_argument("--espera", type=float, default=180, help="Segundos para calificar.")
    parser.add_argument("--salida", help="Archivo JSON dentro del repositorio.")
    argumentos = parser.parse_args()

    inicio = datetime.now(timezone.utc).isoformat()
    if argumentos.local:
        informe = _contra_el_sistema_local(argumentos.redis_del_entorno, argumentos.espera)
    else:
        if not argumentos.url:
            parser.error("--url o --local")
        correo = os.environ.get("QUANTIA_CORREO", "")
        contrasena = os.environ.get("QUANTIA_CONTRASENA", "")
        token = os.environ.get("QUANTIA_TOKEN", "")
        encabezados = {"Authorization": f"Bearer {token}"} if token else {}
        sitio = (
            httpx.Client(base_url=url_del_sitio(argumentos.sitio), timeout=30)
            if argumentos.sitio
            else None
        )
        with httpx.Client(
            base_url=url_de_la_api(argumentos.url), timeout=120, headers=encabezados
        ) as cliente:
            informe = {
                "contra": cliente.base_url.host,
                **probar(
                    cliente,
                    sitio,
                    argumentos.revision,
                    (correo, contrasena) if correo and contrasena else None,
                    argumentos.espera,
                ),
            }
        if sitio is not None:
            sitio.close()
    informe = {"herramienta": "herramientas/prueba_de_humo.py", "inicio": inicio, **informe}
    texto = json.dumps(informe, ensure_ascii=False, indent=2)
    if argumentos.salida:
        with open(
            ruta_en_el_repositorio(argumentos.salida, "--salida"), "w", encoding="utf-8"
        ) as f:
            f.write(texto + "\n")
    print(texto)
    return 0 if informe["ok"] else 1


if __name__ == "__main__":
    sys.exit(principal())
