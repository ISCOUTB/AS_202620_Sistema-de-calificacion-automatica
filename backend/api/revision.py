"""Qué commit de `master` está sirviendo esta API (ADR-0033).

La evaluación del corte final separó tres evidencias que el equipo daba por una sola: la URL
publicada, la disponibilidad medida y **el SHA servido**. Que `/health` responda dice que hay una
API arriba, no cuál. El sitio ya lo decía en `revision.txt` desde ADR-0021; la API no lo decía en
ninguna parte.

El CI escribe el SHA en `api/revision.txt` al publicar la rama `despliegue`, la imagen lo copia con
el resto de `api/`, y `/health` lo devuelve. Fuera de esa rama el archivo no existe (está en
`.gitignore`) y la revisión es «desconocida», que es la verdad: una API corrida en local no es un
commit publicado. `QUANTIA_REVISION` lo sobrescribe, para quien construya la imagen de otra forma.

Solo se acepta un SHA de git (de 7 a 40 caracteres hexadecimales): lo que no lo sea no llega a una
respuesta pública.
"""

import functools
import os
import re
from pathlib import Path

__all__ = ["DESCONOCIDA", "RUTA_DE_LA_REVISION", "revision_servida"]

DESCONOCIDA = "desconocida"
RUTA_DE_LA_REVISION = Path(__file__).with_name("revision.txt")
_UN_SHA = re.compile(r"[0-9a-f]{7,40}")


@functools.lru_cache(maxsize=1)
def revision_servida() -> str:
    """El SHA que corre, de `QUANTIA_REVISION` o de `api/revision.txt`, o «desconocida». Se lee
    una vez por proceso: no cambia sin volver a desplegar."""
    candidatos = [os.environ.get("QUANTIA_REVISION", "")]
    try:
        candidatos.append(RUTA_DE_LA_REVISION.read_text(encoding="utf-8"))
    except OSError:
        pass
    for candidato in candidatos:
        limpio = candidato.strip().lower()
        if _UN_SHA.fullmatch(limpio):
            return limpio
    return DESCONOCIDA
