"""Mide la huella del sitio y de la API: memoria, CPU y bytes que manda cada uno.

La evaluación del corte final pidió «comparar huella web y API con este SHA». Este informe pone
las dos piezas lado a lado, con los mismos números para las dos:

- **Memoria residente** en reposo y la máxima que alcanzó (`VmRSS`, `VmHWM`), que es lo que
  cuenta el límite de memoria de cada contenedor en `deploy/compose.lab.yaml`.
- **CPU** gastada mientras trabajan: un lote de hojas para la API y el worker; una ronda de
  primeras cargas del sitio para nginx.
- **Bytes por la red:** lo que baja el navegador en la primera carga del sitio (con y sin
  compresión) y lo que devuelven las respuestas de la API que el sitio pide.

El backend se arranca con `herramientas/sistema_local.py` (Redis, la API y el worker como
procesos). El sitio es la carpeta compilada que publica el CI en la rama `despliegue`, servida por
un nginx local con la configuración que se le indique: la de la imagen (`--nginx-conf` sin dar, que
reproduce la de `nginxinc/nginx-unprivileged`) o la del repositorio.

Uso, desde backend/
-------------------
    git -C .. archive origin/despliegue deploy/sitio/web | tar -x -C /tmp/sitio
    python -m herramientas.medir_huella --sitio /tmp/sitio/deploy/sitio/web --hojas 200
    python -m herramientas.medir_huella --sitio /tmp/sitio/deploy/sitio/web --solo-sitio \\
        --nginx-conf ../deploy/sitio/default.conf

Requiere `redis-server` y `nginx` en el PATH y el puerto 8010 libre. Corre en un directorio
temporal y no habla con ningún servidor fuera de esta máquina.
"""

import argparse
import gzip
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import yaml

from herramientas.rutas import ruta_en_el_repositorio
from herramientas.sistema_local import (
    SistemaLocal,
    cpu_del_proceso,
    hojas_escaneadas,
    memoria_del_proceso,
    puerto_libre,
)

REPOSITORIO = Path(__file__).resolve().parents[2]
COMPOSE = REPOSITORIO / "deploy" / "compose.lab.yaml"

# Lo que baja un navegador la primera vez que abre el sitio, en el orden en que lo pide. CanvasKit
# no está: el sitio compilado la pide a www.gstatic.com (`engineRevision` sin `useLocalCanvasKit`
# en flutter_bootstrap.js), así que no sale del servidor del laboratorio.
PRIMERA_CARGA = (
    "index.html",
    "flutter_bootstrap.js",
    "main.dart.js",
    "manifest.json",
    "assets/AssetManifest.bin.json",
    "assets/FontManifest.json",
    "assets/fonts/MaterialIcons-Regular.otf",
    "assets/assets/fuentes/PlusJakartaSans-Regular.ttf",
    "assets/assets/fuentes/PlusJakartaSans-Medium.ttf",
    "assets/assets/fuentes/PlusJakartaSans-SemiBold.ttf",
    "assets/assets/fuentes/PlusJakartaSans-Bold.ttf",
    "assets/assets/fuentes/JetBrainsMono-Regular.ttf",
)

# La configuración que trae `nginxinc/nginx-unprivileged:alpine`, la imagen del sitio, sin los
# registros: `worker_processes auto` y sin compresión.
NGINX_DE_LA_IMAGEN = """
server {
    listen       %(puerto)d;
    server_name  localhost;
    location / {
        root   %(raiz)s;
        index  index.html index.htm;
    }
}
"""

NGINX_PRINCIPAL = """
worker_processes  %(procesos)s;
pid        %(dir)s/nginx.pid;
error_log  %(dir)s/error.log notice;
events { worker_connections  1024; }
http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;
    access_log    off;
    sendfile      on;
    keepalive_timeout  65;
    client_body_temp_path %(dir)s/client_temp;
    proxy_temp_path       %(dir)s/proxy_temp;
    fastcgi_temp_path     %(dir)s/fastcgi_temp;
    uwsgi_temp_path       %(dir)s/uwsgi_temp;
    scgi_temp_path        %(dir)s/scgi_temp;
    include %(dir)s/sitio.conf;
}
"""


def limites_del_servidor() -> dict[str, dict[str, str]]:
    """El límite de CPU y memoria de cada servicio en `deploy/compose.lab.yaml`."""
    servicios = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    limites = {}
    for nombre, servicio in servicios.items():
        limite = (servicio.get("deploy") or {}).get("resources", {}).get("limits", {})
        limites[nombre] = {
            "cpus": str(limite.get("cpus", "")),
            "memoria": str(limite.get("memory", "")),
        }
    return limites


def _kib_a_mib(kib: int) -> float:
    return round(kib / 1024, 1)


def _memoria(pid: int) -> dict[str, float]:
    datos = memoria_del_proceso(pid)
    return {
        "rss_mib": _kib_a_mib(datos["VmRSS"]),
        "anonima_mib": _kib_a_mib(datos["RssAnon"]),
        "maxima_mib": _kib_a_mib(datos["VmHWM"]),
    }


class _Muestreo:
    """Mira la memoria de unos procesos cada cuarto de segundo mientras dura el lote y guarda la
    máxima anónima de cada uno, que `VmHWM` no da (solo da la máxima total)."""

    def __init__(self, pids: dict[str, int]) -> None:
        self.pids = pids
        self.maxima_anonima = dict.fromkeys(pids, 0)
        self._parar = threading.Event()
        self._hilo = threading.Thread(target=self._mirar, daemon=True)

    def _mirar(self) -> None:
        while not self._parar.wait(0.25):
            for nombre, pid in self.pids.items():
                try:
                    anonima = memoria_del_proceso(pid)["RssAnon"]
                except (OSError, KeyError):
                    continue
                self.maxima_anonima[nombre] = max(self.maxima_anonima[nombre], anonima)

    def __enter__(self) -> "_Muestreo":
        self._hilo.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._parar.set()
        self._hilo.join(timeout=2)


def medir_backend(hojas: int) -> dict[str, Any]:
    with SistemaLocal(reencolar_cada_segundos=60) as sistema:
        sistema.arrancar_todo()
        sistema.entrar()
        examen_id = sistema.examen_con_clave("Huella de la API")
        time.sleep(2)
        reposo = {
            "api": _memoria(sistema.pid("api")),
            "worker": _memoria(sistema.pid("worker")),
            "redis": _memoria(sistema.pid("redis")),
        }
        cpu_antes = {n: cpu_del_proceso(sistema.pid(n)) for n in ("api", "worker", "redis")}
        lote = hojas_escaneadas(hojas, semilla=7)
        with _Muestreo({n: sistema.pid(n) for n in ("api", "worker")}) as muestreo:
            respuesta, confirmacion_s = sistema.subir(examen_id, lote)
            ids = {hoja["hoja_id"] for hoja in respuesta["aceptadas"]}
            listas, espera_s = sistema.esperar_resultados(examen_id, ids, 30 * 60)
        cpu = {n: round(cpu_del_proceso(sistema.pid(n)) - cpu_antes[n], 1) for n in cpu_antes}
        despues = {
            "api": _memoria(sistema.pid("api")),
            "worker": _memoria(sistema.pid("worker")),
            "redis": _memoria(sistema.pid("redis")),
        }
        respuestas = {}
        with sistema.http() as cliente:
            for ruta in (
                "/health",
                "/examenes",
                f"/examenes/{examen_id}/resultados",
                f"/examenes/{examen_id}/panel",
                f"/examenes/{examen_id}/revision",
            ):
                # Los bytes que viajan, con y sin pedir compresión: httpx descomprime al leer,
                # pero cuenta lo que bajó.
                respuestas[ruta] = {
                    modo: cliente.get(
                        ruta, headers={"Accept-Encoding": codificacion}
                    ).num_bytes_downloaded
                    for modo, codificacion in (("sin_compresion", "identity"), ("con_gzip", "gzip"))
                }
    return {
        "hojas": hojas,
        "bytes_subidos": sum(len(hoja) for hoja in lote),
        "confirmacion_del_lote_s": round(confirmacion_s, 2),
        "hojas_con_resultado": len(listas),
        "tiempo_del_lote_s": round(espera_s, 1),
        "memoria_en_reposo": reposo,
        "memoria_despues_del_lote": despues,
        "memoria_anonima_maxima_durante_el_lote_mib": {
            n: _kib_a_mib(kib) for n, kib in muestreo.maxima_anonima.items()
        },
        "cpu_del_lote_s": cpu,
        "cpu_del_worker_por_hoja_s": round(cpu["worker"] / max(1, len(listas)), 2),
        "bytes_de_las_respuestas": respuestas,
    }


def tamanos_del_sitio(raiz: Path) -> dict[str, Any]:
    todos = [ruta for ruta in raiz.rglob("*") if ruta.is_file() and not ruta.name.endswith(".gz")]
    primera = []
    for nombre in PRIMERA_CARGA:
        contenido = (raiz / nombre).read_bytes()
        primera.append(
            {
                "archivo": nombre,
                "bytes": len(contenido),
                "bytes_con_gzip": len(gzip.compress(contenido, compresslevel=9)),
            }
        )
    return {
        "archivos": len(todos),
        "bytes_en_disco": sum(ruta.stat().st_size for ruta in todos),
        "primera_carga": primera,
        "primera_carga_bytes": sum(a["bytes"] for a in primera),
        "primera_carga_bytes_con_gzip": sum(a["bytes_con_gzip"] for a in primera),
        "canvaskit_desde": "www.gstatic.com (no sale del servidor)",
    }


def _procesos_de_nginx(pid_maestro: int) -> list[int]:
    hijos = subprocess.run(
        ["pgrep", "-P", str(pid_maestro)], capture_output=True, text=True
    ).stdout.split()
    return [pid_maestro, *map(int, hijos)]


def medir_nginx(raiz: Path, conf: Path | None, procesos: str, rondas: int) -> dict[str, Any]:
    if shutil.which("nginx") is None:
        raise SystemExit("Hace falta nginx en el PATH para medir el sitio.")
    directorio = Path(tempfile.mkdtemp(prefix="quantia-nginx-"))
    puerto = puerto_libre()
    try:
        servidor = (
            conf.read_text(encoding="utf-8")
            if conf
            else NGINX_DE_LA_IMAGEN % {"puerto": puerto, "raiz": raiz}
        )
        if conf:
            servidor = servidor.replace("listen       8080;", f"listen       {puerto};")
            servidor = servidor.replace("/usr/share/nginx/html", str(raiz))
        (directorio / "sitio.conf").write_text(servidor, encoding="utf-8")
        (directorio / "nginx.conf").write_text(
            NGINX_PRINCIPAL % {"procesos": procesos, "dir": directorio}, encoding="utf-8"
        )
        subprocess.run(["nginx", "-c", str(directorio / "nginx.conf")], check=True)
        time.sleep(0.5)
        maestro = int((directorio / "nginx.pid").read_text())
        pids = _procesos_de_nginx(maestro)
        reposo = sum(memoria_del_proceso(p)["VmRSS"] for p in pids)
        cpu_antes = sum(cpu_del_proceso(p) for p in pids)
        transferidos = {"sin_compresion": 0, "con_gzip": 0}
        base = f"http://127.0.0.1:{puerto}"
        with httpx.Client(base_url=base, timeout=30) as cliente:
            for ronda in range(rondas):
                for nombre in PRIMERA_CARGA:
                    for modo, encabezado in (("sin_compresion", "identity"), ("con_gzip", "gzip")):
                        respuesta = cliente.get(
                            f"/{nombre}", headers={"Accept-Encoding": encabezado}
                        )
                        respuesta.raise_for_status()
                        if ronda == 0:
                            # Lo que viajó por la red, comprimido o no: httpx descomprime al leer,
                            # pero cuenta los bytes que bajó.
                            transferidos[modo] += respuesta.num_bytes_downloaded
        cpu = sum(cpu_del_proceso(p) for p in pids) - cpu_antes
        maxima = sum(memoria_del_proceso(p)["VmHWM"] for p in pids)
        actual = sum(memoria_del_proceso(p)["VmRSS"] for p in pids)
        return {
            "configuracion": str(conf.relative_to(REPOSITORIO)) if conf else "la de la imagen",
            "worker_processes": procesos,
            "procesos": len(pids),
            "memoria_en_reposo_mib": _kib_a_mib(reposo),
            "memoria_despues_mib": _kib_a_mib(actual),
            "memoria_maxima_mib": _kib_a_mib(maxima),
            "primeras_cargas": rondas * 2,
            "cpu_s": round(cpu, 2),
            "bytes_de_una_primera_carga": transferidos,
        }
    finally:
        if (directorio / "nginx.pid").exists():
            subprocess.run(
                ["nginx", "-c", str(directorio / "nginx.conf"), "-s", "stop"], check=False
            )
            time.sleep(0.5)
        shutil.rmtree(directorio, ignore_errors=True)


def _revision_del_codigo() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "desconocida"


def principal() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--sitio", type=Path, help="La carpeta del sitio compilado.")
    parser.add_argument("--hojas", type=int, default=200, help="Hojas del lote del backend.")
    parser.add_argument(
        "--nginx-conf", type=Path, help="El server{} del sitio (por omisión, el de la imagen)."
    )
    parser.add_argument("--worker-processes", default="auto", help="Como en la imagen: auto.")
    parser.add_argument(
        "--rondas", type=int, default=25, help="Primeras cargas del sitio por modo."
    )
    parser.add_argument("--solo-sitio", action="store_true", help="No arrancar el backend.")
    parser.add_argument(
        "--salida", help="Archivo JSON dentro del repositorio (por omisión, stdout)."
    )
    argumentos = parser.parse_args()

    informe: dict[str, Any] = {
        "herramienta": "herramientas/medir_huella.py",
        "revision": _revision_del_codigo(),
        "inicio": datetime.now(timezone.utc).isoformat(),
        "entorno": "local: procesos de Linux sin topes de CPU ni de memoria",
        "limites_del_servidor": limites_del_servidor(),
    }
    if argumentos.sitio:
        raiz = argumentos.sitio.resolve()
        revision_del_sitio = raiz / "revision.txt"
        informe["sitio"] = {
            "revision_compilada": revision_del_sitio.read_text().strip()
            if revision_del_sitio.exists()
            else "desconocida",
            **tamanos_del_sitio(raiz),
            "nginx": medir_nginx(
                raiz,
                argumentos.nginx_conf.resolve() if argumentos.nginx_conf else None,
                argumentos.worker_processes,
                argumentos.rondas,
            ),
        }
    if not argumentos.solo_sitio:
        informe["backend"] = medir_backend(argumentos.hojas)

    texto = json.dumps(informe, ensure_ascii=False, indent=2)
    if argumentos.salida:
        with open(
            ruta_en_el_repositorio(argumentos.salida, "--salida"), "w", encoding="utf-8"
        ) as f:
            f.write(texto + "\n")
    print(texto)
    return 0


if __name__ == "__main__":
    sys.exit(principal())
