"""Lo que espera al profesor en un examen (RF-08): cada hoja con preguntas en revisión, y en cada
pregunta lo que se midió en sus burbujas y lo que el profesor ya resolvió.

Es una proyección, como `dashboard.resultados`: se calcula en cada consulta a partir del registro de
resultados (el último hecho de cada hoja) y del de revisiones. Una hoja sigue apareciendo después de
resuelta, para que el profesor pueda cambiar de opinión.

**Sin la clave.** La ruta que la publica es pública hasta A-05 (AM-02): el profesor dice qué marcó
el estudiante y `calificacion` decide si es correcto, así que aquí no viaja la respuesta correcta.
Solo entran las hojas con nota: sin clave no hay nada que recalcular.

**Con el código del estudiante**, tal como se leyó (con `?` en los dígitos que no se leyeron): es
como el profesor reconoce de quién es la hoja. Mientras no exista A-05 la ruta es pública, así que
el riesgo se acepta con la misma condición que el resto de AM-02: ninguna hoja real antes.

**Con el nombre del archivo y la hora en que llegó**, que salen de la bitácora de recepción
(`LectorDeRecepciones`): el `hoja_id` no le dice nada al profesor, y los nombres se repiten de un
lote a otro (`hoja1.jpg`), así que hace falta la hora para distinguirlas. El nombre puede ser el del
estudiante si el docente los nombra así; el riesgo de publicarlo se acepta en las mismas
condiciones que el resto de la ruta (AM-02, arc42 §8.7).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from calificacion import recalcular, resoluciones_vigentes
from infraestructura.bitacora import LectorDeRecepciones, RecepcionDeHoja
from infraestructura.modelo import CODIGO_COMPLETO, POR_REVISAR, ResolucionDelProfesor
from infraestructura.resultados import LectorDeResultados, calificacion_del_hecho
from infraestructura.revisiones import LectorDeRevisiones

__all__ = [
    "BurbujaEnRevision",
    "PreguntaEnRevision",
    "HojaEnRevision",
    "RevisionDelExamen",
    "revision_del_examen",
    "referencia_del_recorte",
]


@dataclass(frozen=True)
class BurbujaEnRevision:
    """Lo que se midió en una burbuja: `tipo` es vacía, tenue, borrón o completa."""

    opcion: str
    tipo: str
    confianza: int


@dataclass(frozen=True)
class PreguntaEnRevision:
    """Una pregunta que la lectura no pudo decidir. `opcion_resuelta` es la que el profesor vio
    marcada, o None si dijo que ninguna vale; solo tiene sentido con `resuelta`.
    `opcion_sugerida` es la única intención que vio la lectura (ADR-0024), para preseleccionarla;
    None si vio dos o ninguna, o si la hoja se leyó antes del corte."""

    numero: int
    burbujas: tuple[BurbujaEnRevision, ...]
    con_recorte: bool
    resuelta: bool
    opcion_resuelta: str | None
    resuelta_por: str | None
    resuelta_en: datetime | None
    opcion_sugerida: str | None = None


@dataclass(frozen=True)
class HojaEnRevision:
    """Una hoja con preguntas en revisión y su nota vigente, con lo resuelto hasta ahora.
    `nombre_archivo` y `recibida_en` son None si la bitácora no tiene la línea de la hoja, y
    `codigo` si la lectura no lo trae."""

    hoja_id: str
    nota_en_decimas: int
    provisional: bool
    codigo_completo: bool
    preguntas: tuple[PreguntaEnRevision, ...]
    nombre_archivo: str | None = None
    recibida_en: datetime | None = None
    codigo: str | None = None


@dataclass(frozen=True)
class RevisionDelExamen:
    """Las hojas del examen que pasaron por revisión, en el orden en que se leyeron."""

    examen_id: str
    hojas: tuple[HojaEnRevision, ...]


def revision_del_examen(
    examen_id: str,
    lector: LectorDeResultados,
    revisiones: LectorDeRevisiones | None = None,
    recepciones: LectorDeRecepciones | None = None,
) -> RevisionDelExamen:
    """Las hojas con nota que tienen preguntas en revisión, cada una con lo resuelto encima. Una
    hoja sin nota (leída sin clave o ilegible) no entra: no hay veredicto que revisar."""
    resueltas = {} if revisiones is None else revisiones.resoluciones_del_examen(examen_id)
    llegadas = {} if recepciones is None else recepciones.recepciones_del_examen(examen_id)
    hojas = []
    for hoja_id, hecho in _ultimos_hechos(examen_id, lector).items():
        hoja = _hoja_en_revision(hoja_id, hecho, resueltas.get(hoja_id, ()), llegadas.get(hoja_id))
        if hoja is not None:
            hojas.append(hoja)
    return RevisionDelExamen(examen_id=examen_id, hojas=tuple(hojas))


def _hoja_en_revision(
    hoja_id: str,
    hecho: dict[str, Any],
    resoluciones: tuple[ResolucionDelProfesor, ...],
    llegada: RecepcionDeHoja | None,
) -> HojaEnRevision | None:
    """La hoja como la ve la pantalla de revisión, o None si no tiene nada que revisar."""
    calificacion = calificacion_del_hecho(hecho)
    if calificacion is None:
        return None
    en_revision = [r.numero for r in calificacion.preguntas if r.veredicto == POR_REVISAR]
    if not en_revision:
        return None
    vigentes = resoluciones_vigentes(calificacion, resoluciones)
    nota = recalcular(calificacion, vigentes) if vigentes else calificacion
    por_numero = {resolucion.numero: resolucion for resolucion in vigentes}
    lectura = hecho.get("lectura") or {}
    filas = {fila["numero"]: fila for fila in lectura.get("preguntas", ())}
    recortes = hecho.get("recortes") or {}
    codigo = lectura.get("codigo") or {}
    return HojaEnRevision(
        hoja_id=hoja_id,
        nota_en_decimas=nota.nota_en_decimas,
        provisional=nota.provisional,
        codigo_completo=codigo.get("estado") == CODIGO_COMPLETO,
        preguntas=tuple(
            _pregunta_en_revision(
                numero, filas.get(numero, {}), str(numero) in recortes, por_numero.get(numero)
            )
            for numero in en_revision
        ),
        nombre_archivo=None if llegada is None else llegada.nombre_archivo,
        recibida_en=None if llegada is None else llegada.recibida_en,
        codigo=codigo.get("valor"),
    )


def _pregunta_en_revision(
    numero: int,
    fila: dict[str, Any],
    con_recorte: bool,
    resolucion: ResolucionDelProfesor | None,
) -> PreguntaEnRevision:
    """Una pregunta en revisión: lo que vio la lectura y, si ya se resolvió, quién y qué."""
    return PreguntaEnRevision(
        numero=numero,
        burbujas=tuple(
            BurbujaEnRevision(b["opcion"], b["tipo"], b["confianza"])
            for b in fila.get("burbujas", ())
        ),
        con_recorte=con_recorte,
        resuelta=resolucion is not None,
        opcion_resuelta=None if resolucion is None else resolucion.opcion,
        resuelta_por=None if resolucion is None else resolucion.por,
        resuelta_en=None if resolucion is None else resolucion.en,
        opcion_sugerida=fila.get("opcion_sugerida"),
    )


def referencia_del_recorte(
    examen_id: str, hoja_id: str, numero: int, lector: LectorDeResultados
) -> str | None:
    """Dónde quedó en el almacén el recorte de una pregunta, según la última lectura de la hoja.
    La referencia sale del registro, nunca de quien pide el recorte."""
    hecho = _ultimos_hechos(examen_id, lector).get(hoja_id)
    if hecho is None:
        return None
    referencia = (hecho.get("recortes") or {}).get(str(numero))
    return referencia if isinstance(referencia, str) else None


def _ultimos_hechos(examen_id: str, lector: LectorDeResultados) -> dict[str, dict[str, Any]]:
    ultimos: dict[str, dict[str, Any]] = {}
    for hecho in lector.hechos_del_examen(examen_id):
        ultimos[hecho["hoja_id"]] = hecho
    return ultimos
