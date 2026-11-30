"""Reencolar lo que quedó pendiente en la bitácora de recepción (ADR-0032).

**Qué problema resuelve.** Desde ADR-0006, una hoja que llega con la cola caída (o cuando vence el
plazo del lote) se guarda, se anota en la bitácora y se le confirma al docente como
`pendiente_de_encolar`. La bitácora deja el dato listo para reintentarla sin pedir el archivo otra
vez, pero hasta ahora nadie lo hacía: ADR-0006 lo dejó escrito («el reintento sigue siendo
manual») y R-32 lo tenía abierto. La prueba de interrupción del corte final lo midió: con la cola
caída durante la carga, ninguna de las 12 hojas se calificaba después de que Redis volvía.

**Qué hace.** Recorre las entradas de la bitácora sin confirmar y publica el trabajo de cada una
con su **mismo `trabajo_id` y su misma hoja** (`publicar_y_confirmar`, el paso que usa la carga).
Si la entrada ya se había publicado y lo que falló fue la confirmación, el worker recibe un trabajo
que ya conoce y lo procesa una sola vez (ADR-0016): reencolar de más no califica dos veces.

**Lo que no hace.**

- **No escribe en la bitácora desde otro proceso.** La bitácora tiene un solo escritor, la API
  (ADR-0027), y por eso esto corre dentro de la API, no en el worker.
- **No insiste con la cola caída.** El primer `ColaNoDisponible` corta la pasada; la siguiente lo
  vuelve a intentar.
- **No reencola una hoja cuya imagen ya no está** (un almacén que se borró, como el de Render):
  el worker la mandaría a fallidos en cada pasada. La deja pendiente y la reporta, para que una
  persona decida.
"""

from dataclasses import dataclass

from infraestructura.almacen import AlmacenDeImagenes
from infraestructura.bitacora import BitacoraDeRecepcion
from infraestructura.cola import ColaNoDisponible
from infraestructura.modelo import EntradaDeBitacora
from ingesta.recepcion import publicar_y_confirmar

__all__ = ["Reencolado", "reencolar_pendientes", "PENDIENTES_POR_PASADA"]

# Cuántas entradas se reencolan como mucho en una pasada: un lote, el tope de la carga
# (ingesta.presupuesto.HOJAS_POR_LOTE). Lo que sobre queda para la pasada siguiente, así una
# bitácora con miles de pendientes no ocupa la API de un solo golpe.
PENDIENTES_POR_PASADA = 200


@dataclass(frozen=True)
class Reencolado:
    """Lo que hizo una pasada. `sin_imagen` son los `trabajo_id` que siguen pendientes porque su
    imagen no se pudo leer; `cola_no_disponible` dice si la pasada se cortó por la cola."""

    pendientes: int
    reencoladas: int
    sin_imagen: tuple[str, ...]
    cola_no_disponible: bool


def reencolar_pendientes(
    bitacora: BitacoraDeRecepcion,
    almacen: AlmacenDeImagenes,
    cliente_cola,
    nombre_cola: str,
    limite: int = PENDIENTES_POR_PASADA,
) -> Reencolado:
    """Publica el trabajo de cada entrada pendiente, en el orden en que llegaron, hasta `limite`."""
    pendientes = bitacora.pendientes()
    reencoladas = 0
    sin_imagen: list[str] = []
    for entrada in pendientes[:limite]:
        if not _imagen_disponible(almacen, entrada):
            sin_imagen.append(entrada.trabajo_id)
            continue
        try:
            publicar_y_confirmar(cliente_cola, nombre_cola, entrada, bitacora)
        except ColaNoDisponible:
            return Reencolado(len(pendientes), reencoladas, tuple(sin_imagen), True)
        reencoladas += 1
    return Reencolado(len(pendientes), reencoladas, tuple(sin_imagen), False)


def _imagen_disponible(almacen: AlmacenDeImagenes, entrada: EntradaDeBitacora) -> bool:
    try:
        almacen.leer(entrada.referencia)
    except (OSError, ValueError):
        return False
    return True
