"""El sistema entero en esta máquina, como procesos de verdad, para probarlo y medirlo.

Lo usan `probar_interrupcion` (la recuperación ante una interrupción) y `medir_huella` (cuánta
memoria y CPU gasta cada pieza), que la evaluación del corte final pidió con el SHA evaluado. Las
pruebas con `TestClient` no sirven para eso: ahí la API, el worker y la cola viven en un solo
proceso, y lo que se quiere ver es qué pasa cuando uno de ellos muere o cuánto ocupa cada uno.

Arranca, cada uno en su proceso y todo en un directorio temporal:

- **Redis**, con la misma persistencia que en el servidor (`deploy/compose.lab.yaml`): AOF con
  `appendfsync everysec`, 32 MB y `noeviction`. Se puede detener y volver a arrancar sobre los
  mismos archivos, que es como se prueba que la cola sobrevive.
- **La API**, con `uvicorn api.main:app`, en el puerto 8010: uno de los que aceptan las
  herramientas (`herramientas/rutas.py`). Con un docente de prueba y un secreto de sesión al azar.
- **El worker**, con `python -m worker.main`.

Los registros (bitácora, resultados, revisiones, exámenes, claves) quedan en disco dentro del
directorio temporal; con `DATABASE_URL` van a esa base, como en el servidor.

Requiere `redis-server` en el PATH. No toca nada fuera de su directorio temporal ni habla con
otra API que la que arranca.
"""

import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import redis

from herramientas.hojas_sinteticas import patron
from herramientas.medir_lectura import generar_hoja
from herramientas.medir_procesamiento import ESCANEO
from identidad.contrasenas import cifrar

BACKEND = Path(__file__).resolve().parents[1]
PUERTO_DE_LA_API = 8010
URL_DE_LA_API = f"http://127.0.0.1:{PUERTO_DE_LA_API}"
CORREO_DE_PRUEBA = "prueba@quantia.local"
PREGUNTAS = 40


def puerto_libre() -> int:
    with socket.socket() as conexion:
        conexion.bind(("127.0.0.1", 0))
        return conexion.getsockname()[1]


def hojas_escaneadas(cantidad: int, semilla: int = 20261129) -> list[bytes]:
    """Hojas marcadas al azar como un escaneo a 200 DPI, las mismas de EC-03 y EC-04."""
    azar = np.random.default_rng(semilla)
    return [generar_hoja(azar, ESCANEO)[0] for _ in range(cantidad)]


def memoria_del_proceso(pid: int) -> dict[str, int]:
    """La memoria residente actual (`VmRSS`), la máxima que alcanzó (`VmHWM`) y la parte anónima
    (`RssAnon`) y de archivos (`RssFile`) de la actual, en KiB, de `/proc/<pid>/status`.

    `RssAnon` es la que no se puede devolver al disco: la que hace que el kernel mate el proceso
    cuando pasa el límite de memoria del contenedor. `RssFile` son sobre todo las bibliotecas
    (OpenCV, NumPy) mapeadas en memoria; el contenedor las carga, pero el kernel las puede soltar
    bajo presión."""
    datos: dict[str, int] = {}
    for linea in Path(f"/proc/{pid}/status").read_text().splitlines():
        nombre, _, valor = linea.partition(":")
        if nombre in ("VmRSS", "VmHWM", "RssAnon", "RssFile"):
            datos[nombre] = int(valor.split()[0])
    return datos


def cpu_del_proceso(pid: int) -> float:
    """Segundos de CPU (usuario + sistema) que lleva gastados el proceso."""
    campos = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return (int(campos[11]) + int(campos[12])) / os.sysconf("SC_CLK_TCK")


class SistemaLocal:
    """El sistema arrancado en procesos. Se usa como contexto: al salir los detiene a todos y
    borra el directorio, salvo `conservar=True`."""

    def __init__(
        self,
        *,
        reencolar_cada_segundos: int = 5,
        database_url: str = "",
        conservar: bool = False,
        redis_url: str = "",
        revision: str = "",
    ) -> None:
        # Con `redis_url`, usa ese Redis (el del CI, por ejemplo) y no arranca uno propio: sirve
        # para probar de punta a punta, no para interrumpir la cola.
        self.redis_propio = not redis_url
        if self.redis_propio and shutil.which("redis-server") is None:
            raise SystemExit("Hace falta redis-server en el PATH para arrancar la cola.")
        self.raiz = Path(tempfile.mkdtemp(prefix="quantia-local-"))
        self.conservar = conservar
        self.puerto_redis = puerto_libre()
        self.redis_url = redis_url or f"redis://127.0.0.1:{self.puerto_redis}/0"
        # Una cola con nombre propio, para no mezclarse con otra que use el mismo Redis.
        self.cola = f"quantia-local-{secrets.token_hex(4)}"
        self.correo = CORREO_DE_PRUEBA
        self.contrasena = secrets.token_urlsafe(16)
        self.entorno = {
            **os.environ,
            "REDIS_URL": self.redis_url,
            "RUTA_ALMACEN": str(self.raiz / "almacen"),
            "RUTA_BITACORA": str(self.raiz / "almacen" / "bitacora-de-recepcion.jsonl"),
            "RUTA_RESULTADOS": str(self.raiz / "almacen" / "resultados-de-lectura.jsonl"),
            "RUTA_REVISIONES": str(self.raiz / "almacen" / "revisiones-del-profesor.jsonl"),
            "RUTA_CLAVES": str(self.raiz / "claves"),
            "RUTA_EXAMENES": str(self.raiz / "almacen" / "examenes.json"),
            "SESION_SECRETO": secrets.token_urlsafe(32),
            "DOCENTES": f"{CORREO_DE_PRUEBA}={cifrar(self.contrasena)}",
            "REENCOLAR_PENDIENTES_CADA_SEGUNDOS": str(reencolar_cada_segundos),
            "DATABASE_URL": database_url,
            "NOMBRE_COLA": self.cola,
            "QUANTIA_REVISION": revision,
            "PYTHONUNBUFFERED": "1",
        }
        (self.raiz / "almacen").mkdir()
        (self.raiz / "claves").mkdir()
        (self.raiz / "redis").mkdir()
        self.procesos: dict[str, subprocess.Popen] = {}
        self.registros: dict[str, list[Path]] = {}
        self.token = ""

    # -- procesos ---------------------------------------------------------------------------

    def _arrancar(self, nombre: str, orden: list[str]) -> subprocess.Popen:
        corridas = self.registros.setdefault(nombre, [])
        registro = self.raiz / f"{nombre}-{len(corridas) + 1}.log"
        corridas.append(registro)
        proceso = subprocess.Popen(
            orden,
            cwd=BACKEND,
            env=self.entorno,
            stdout=registro.open("w"),
            stderr=subprocess.STDOUT,
        )
        self.procesos[nombre] = proceso
        return proceso

    def arrancar_redis(self) -> None:
        if not self.redis_propio:
            self.cliente_redis().ping()
            return
        self._arrancar(
            "redis",
            [
                "redis-server",
                "--port",
                str(self.puerto_redis),
                "--bind",
                "127.0.0.1",
                "--dir",
                str(self.raiz / "redis"),
                "--appendonly",
                "yes",
                "--appendfsync",
                "everysec",
                "--save",
                "",
                "--maxmemory",
                "32mb",
                "--maxmemory-policy",
                "noeviction",
            ],
        )
        cliente = self.cliente_redis()
        limite = time.monotonic() + 10
        while time.monotonic() < limite:
            try:
                cliente.ping()
                return
            except redis.exceptions.ConnectionError:
                time.sleep(0.1)
        raise RuntimeError("Redis no arrancó")

    def arrancar_api(self) -> None:
        self._arrancar(
            "api",
            [
                sys.executable,
                "-m",
                "uvicorn",
                "api.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(PUERTO_DE_LA_API),
            ],
        )
        limite = time.monotonic() + 30
        while time.monotonic() < limite:
            try:
                if httpx.get(f"{URL_DE_LA_API}/health", timeout=1).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.2)
        raise RuntimeError("La API no respondió /health en 30 s")

    def arrancar_worker(self) -> None:
        self._arrancar("worker", [sys.executable, "-m", "worker.main"])

    def arrancar_todo(self) -> None:
        self.arrancar_redis()
        self.arrancar_api()
        self.arrancar_worker()

    def senal(self, nombre: str, senal: int) -> None:
        """Le manda la señal al proceso. Con SIGKILL o SIGTERM, espera a que termine."""
        proceso = self.procesos[nombre]
        proceso.send_signal(senal)
        if senal in (signal.SIGKILL, signal.SIGTERM):
            proceso.wait(timeout=30)
            del self.procesos[nombre]

    def pid(self, nombre: str) -> int:
        return self.procesos[nombre].pid

    def cliente_redis(self) -> redis.Redis:
        return redis.Redis.from_url(self.redis_url, socket_connect_timeout=1, decode_responses=True)

    # -- la API -----------------------------------------------------------------------------

    def http(self) -> httpx.Client:
        encabezados = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        return httpx.Client(base_url=URL_DE_LA_API, timeout=180, headers=encabezados)

    def entrar(self) -> None:
        with self.http() as cliente:
            respuesta = cliente.post(
                "/sesion", json={"correo": CORREO_DE_PRUEBA, "contrasena": self.contrasena}
            )
            respuesta.raise_for_status()
            self.token = respuesta.json()["token"]

    def examen_con_clave(self, nombre: str) -> str:
        """Crea el examen, registra una clave de 40 preguntas y la habilita. Devuelve su id."""
        with self.http() as cliente:
            respuesta = cliente.post("/examenes", json={"nombre": nombre})
            respuesta.raise_for_status()
            examen_id = respuesta.json()["examen_id"]
            clave = [patron(numero) for numero in range(1, PREGUNTAS + 1)]
            cliente.put(
                f"/examenes/{examen_id}/clave", json={"respuestas": clave}
            ).raise_for_status()
            cliente.post(f"/examenes/{examen_id}/clave/habilitacion").raise_for_status()
        return examen_id

    def subir(self, examen_id: str, hojas: list[bytes]) -> tuple[dict[str, Any], float]:
        """Sube las hojas en un lote. Devuelve la respuesta y cuánto tardó en confirmarse."""
        archivos = [
            ("archivos", (f"hoja-{numero:03d}.jpg", contenido, "image/jpeg"))
            for numero, contenido in enumerate(hojas, start=1)
        ]
        inicio = time.monotonic()
        with self.http() as cliente:
            respuesta = cliente.post(f"/examenes/{examen_id}/hojas", files=archivos)
        respuesta.raise_for_status()
        return respuesta.json(), time.monotonic() - inicio

    def hojas_con_resultado(self, examen_id: str) -> set[str]:
        with self.http() as cliente:
            respuesta = cliente.get(f"/examenes/{examen_id}/resultados")
        respuesta.raise_for_status()
        return {hoja["hoja_id"] for hoja in respuesta.json()["hojas"]}

    def esperar_resultados(
        self, examen_id: str, hojas: set[str], espera_maxima_s: float
    ) -> tuple[set[str], float]:
        """Espera a que todas `hojas` tengan resultado o a que pase la espera. Devuelve las que
        lo tienen y cuánto se esperó."""
        inicio = time.monotonic()
        listas: set[str] = set()
        while time.monotonic() - inicio < espera_maxima_s:
            listas = self.hojas_con_resultado(examen_id) & hojas
            if listas == hojas:
                break
            time.sleep(0.5)
        return listas, time.monotonic() - inicio

    def eventos(self, nombre: str, evento: str) -> list[dict[str, Any]]:
        """Los eventos con ese nombre en los registros de un proceso, de todas sus corridas."""
        encontrados = []
        for registro in self.registros.get(nombre, []):
            for linea in registro.read_text(encoding="utf-8", errors="replace").splitlines():
                inicio = linea.find("{")
                if inicio < 0:
                    continue
                try:
                    dato = json.loads(linea[inicio:])
                except ValueError:
                    continue
                if isinstance(dato, dict) and dato.get("evento") == evento:
                    encontrados.append(dato)
        return encontrados

    # -- contexto ---------------------------------------------------------------------------

    def __enter__(self) -> "SistemaLocal":
        return self

    def __exit__(self, *_: object) -> None:
        for nombre in ("worker", "api", "redis"):
            proceso = self.procesos.pop(nombre, None)
            if proceso is None:
                continue
            if proceso.poll() is None:
                proceso.send_signal(signal.SIGCONT)
                proceso.terminate()
                try:
                    proceso.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proceso.kill()
        if not self.conservar:
            shutil.rmtree(self.raiz, ignore_errors=True)
