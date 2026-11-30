"""El panel de un examen (RF-05): cómo le fue al grupo, calculado con lo que el sistema leyó y
calificó. Reemplaza los datos de ejemplo con los que nació la pantalla del panel (ADR-0028).

**De dónde sale cada cifra.**

- *Hojas recibidas*: las que registró la bitácora de recepción, se hayan leído o no.
- *Promedio, aprobación, distribución de notas*: las hojas con nota, también las provisionales.
  Una nota provisional es la tentativa de la pantalla de revisión: lo que espera al profesor suma
  cero hasta que lo resuelva, así que resolver solo puede subirla. Se cuentan con lo que el
  profesor ya resolvió aplicado encima, como en los resultados.
- *Revisión pendiente*: las preguntas que esperan al profesor, en las hojas con nota y en las
  leídas sin clave.
- *Cómo se marcaron las respuestas*: cada pregunta de la clave en cada hoja con nota, en una sola
  categoría según lo que vio la lectura. Una marca clara se divide en correcta o incorrecta; las
  dudosas (tenue, borrón), las dobles y las en blanco van aparte aunque el profesor ya las haya
  resuelto, porque lo que se describe es cómo se marcó la hoja.
- *Aciertos por pregunta*: con la respuesta vigente, la que resolvió el profesor si la resolvió.
  Una pregunta anulada no cuenta ni como acierto ni en el total.

**No lleva el código del estudiante ni el nombre de los archivos**: el panel habla del grupo.
"""

import math
from dataclasses import dataclass, field
from typing import Any

from calificacion import nota_vigente
from infraestructura.bitacora import LectorDeRecepciones
from infraestructura.modelo import (
    ANULADA,
    CORRECTA,
    DOBLE_MARCA,
    DUDOSA,
    ILEGIBLE,
    OPCIONES_DE_RESPUESTA,
    POR_REVISAR,
    SIN_MARCA,
    UNA_MARCA,
    ResolucionDelProfesor,
    ResultadoDePregunta,
)
from infraestructura.resultados import LectorDeResultados, calificacion_del_hecho
from infraestructura.revisiones import LectorDeRevisiones

__all__ = [
    "NOTA_APROBATORIA_EN_DECIMAS",
    "ResumenDelPanel",
    "MarcasDelExamen",
    "PreguntaDelPanel",
    "PanelDelExamen",
    "panel_del_examen",
]

# 3,0 en la escala de 0 a 5 de la UTB.
NOTA_APROBATORIA_EN_DECIMAS = 30


@dataclass(frozen=True)
class ResumenDelPanel:
    hojas_recibidas: int
    hojas_leidas: int
    hojas_con_nota: int
    hojas_sin_nota: int
    hojas_ilegibles: int
    hojas_en_revision: int
    preguntas_por_revisar: int
    aprobados: int
    promedio_en_decimas: float | None
    desviacion_en_decimas: float | None
    nota_aprobatoria_en_decimas: int = NOTA_APROBATORIA_EN_DECIMAS


@dataclass(frozen=True)
class MarcasDelExamen:
    """Cada pregunta de cada hoja con nota, en una sola de las cinco primeras categorías.
    `pendientes` cuenta, de las dudosas y las dobles, las que el profesor todavía no resolvió."""

    correctas: int
    incorrectas: int
    tenues_o_dudosas: int
    dobles: int
    en_blanco: int
    pendientes: int

    @property
    def total(self) -> int:
        return (
            self.correctas + self.incorrectas + self.tenues_o_dudosas + self.dobles + self.en_blanco
        )


@dataclass(frozen=True)
class PreguntaDelPanel:
    """Una pregunta de la clave en las hojas con nota. `hojas` no cuenta las que la anularon;
    `marcadas` dice cuántas veces quedó marcada cada opción, con lo resuelto por el profesor."""

    numero: int
    correcta: str
    aciertos: int
    hojas: int
    marcadas: dict[str, int]
    en_blanco: int
    dobles: int
    dudosas: int


@dataclass(frozen=True)
class PanelDelExamen:
    examen_id: str
    resumen: ResumenDelPanel
    marcas: MarcasDelExamen
    notas_en_decimas: tuple[int, ...]
    preguntas: tuple[PreguntaDelPanel, ...]


def panel_del_examen(
    examen_id: str,
    lector: LectorDeResultados,
    revisiones: LectorDeRevisiones,
    recepciones: LectorDeRecepciones,
) -> PanelDelExamen:
    """Las cifras del panel con el último hecho de cada hoja y lo que resolvió el profesor.

    Recorre las hojas una vez y deja la cuenta en `_Cuentas`: cada clase de hoja (ilegible, sin
    nota, con nota) y cada pregunta tienen su propio paso con nombre, para que la regla de cada
    cifra se lea en un solo lugar."""
    vigentes: dict[str, dict[str, Any]] = {}
    for hecho in lector.hechos_del_examen(examen_id):
        vigentes[hecho["hoja_id"]] = hecho
    resueltas = revisiones.resoluciones_del_examen(examen_id)

    cuentas = _Cuentas()
    for hoja_id, hecho in vigentes.items():
        cuentas.sumar_hoja(hecho, resueltas.get(hoja_id, ()))

    notas = cuentas.notas
    promedio, desviacion = _media_y_desviacion(notas)
    return PanelDelExamen(
        examen_id=examen_id,
        resumen=ResumenDelPanel(
            hojas_recibidas=len(recepciones.recepciones_del_examen(examen_id)),
            hojas_leidas=len(vigentes),
            hojas_con_nota=len(notas),
            hojas_sin_nota=cuentas.sin_nota,
            hojas_ilegibles=cuentas.ilegibles,
            hojas_en_revision=cuentas.en_revision,
            preguntas_por_revisar=cuentas.preguntas_por_revisar,
            aprobados=sum(1 for nota in notas if nota >= NOTA_APROBATORIA_EN_DECIMAS),
            promedio_en_decimas=promedio,
            desviacion_en_decimas=desviacion,
        ),
        marcas=MarcasDelExamen(
            correctas=cuentas.categorias["correctas"],
            incorrectas=cuentas.categorias["incorrectas"],
            tenues_o_dudosas=cuentas.categorias["dudosas"],
            dobles=cuentas.categorias["dobles"],
            en_blanco=cuentas.categorias["en_blanco"],
            pendientes=cuentas.pendientes,
        ),
        notas_en_decimas=tuple(sorted(notas)),
        preguntas=tuple(
            PreguntaDelPanel(numero=numero, **datos)
            for numero, datos in sorted(cuentas.por_pregunta.items())
        ),
    )


# Cómo se marcó una respuesta, según el estado que vio la lectura. Una marca clara se divide en
# correcta o incorrecta con el veredicto; las demás tienen su categoría fija.
_CATEGORIA_POR_ESTADO_LEIDO = {DUDOSA: "dudosas", DOBLE_MARCA: "dobles", SIN_MARCA: "en_blanco"}


@dataclass
class _Cuentas:
    """Lo que el panel va sumando hoja por hoja."""

    notas: list[int] = field(default_factory=list)
    ilegibles: int = 0
    sin_nota: int = 0
    en_revision: int = 0
    preguntas_por_revisar: int = 0
    pendientes: int = 0
    categorias: dict[str, int] = field(
        default_factory=lambda: {
            "correctas": 0,
            "incorrectas": 0,
            "dudosas": 0,
            "dobles": 0,
            "en_blanco": 0,
        }
    )
    por_pregunta: dict[int, dict[str, Any]] = field(default_factory=dict)

    def sumar_hoja(
        self, hecho: dict[str, Any], resoluciones: tuple[ResolucionDelProfesor, ...]
    ) -> None:
        if hecho.get("estado") == ILEGIBLE:
            self.ilegibles += 1
            return
        lectura = _lectura_por_numero(hecho)
        calificacion = calificacion_del_hecho(hecho)
        if calificacion is None:
            self._sumar_hoja_sin_nota(lectura)
            return
        calificacion = nota_vigente(calificacion, resoluciones)
        self.notas.append(calificacion.nota_en_decimas)
        esperan = sum(1 for p in calificacion.preguntas if p.veredicto == POR_REVISAR)
        self.preguntas_por_revisar += esperan
        self.en_revision += 1 if esperan else 0
        for pregunta in calificacion.preguntas:
            self._sumar_pregunta(pregunta, (lectura.get(pregunta.numero) or {}).get("estado"))

    def _sumar_hoja_sin_nota(self, lectura: dict[int, dict[str, Any]]) -> None:
        """Leída sin clave: no tiene nota, pero sus dudosas y dobles esperan al profesor."""
        self.sin_nota += 1
        dudosas = sum(1 for fila in lectura.values() if fila.get("estado") in (DUDOSA, DOBLE_MARCA))
        self.preguntas_por_revisar += dudosas
        self.en_revision += 1 if dudosas else 0

    def _sumar_pregunta(self, pregunta: ResultadoDePregunta, estado_leido: str | None) -> None:
        if estado_leido == UNA_MARCA:
            self.categorias["correctas" if pregunta.veredicto == CORRECTA else "incorrectas"] += 1
        elif estado_leido in _CATEGORIA_POR_ESTADO_LEIDO:
            self.categorias[_CATEGORIA_POR_ESTADO_LEIDO[estado_leido]] += 1
        if pregunta.veredicto == POR_REVISAR:
            self.pendientes += 1
        _sumar_a_la_pregunta(self._datos_de(pregunta), pregunta, estado_leido)

    def _datos_de(self, pregunta: ResultadoDePregunta) -> dict[str, Any]:
        return self.por_pregunta.setdefault(
            pregunta.numero,
            {
                "correcta": pregunta.correcta,
                "aciertos": 0,
                "hojas": 0,
                "marcadas": {opcion: 0 for opcion in OPCIONES_DE_RESPUESTA},
                "en_blanco": 0,
                "dobles": 0,
                "dudosas": 0,
            },
        )


def _lectura_por_numero(hecho: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """Las filas de la lectura de una hoja, por número de pregunta."""
    return {
        fila["numero"]: fila
        for fila in (hecho.get("lectura") or {}).get("preguntas", ())
        if isinstance(fila, dict) and "numero" in fila
    }


def _sumar_a_la_pregunta(
    datos: dict[str, Any], pregunta: ResultadoDePregunta, estado_leido: str | None
) -> None:
    """Una hoja más en los aciertos por pregunta. La anulada no cuenta ni como acierto ni en el
    total; lo marcado cuenta con lo que resolvió el profesor."""
    if pregunta.veredicto != ANULADA:
        datos["hojas"] += 1
        datos["aciertos"] += 1 if pregunta.veredicto == CORRECTA else 0
    if pregunta.marcada in datos["marcadas"]:
        datos["marcadas"][pregunta.marcada] += 1
    if estado_leido in _CATEGORIA_POR_ESTADO_LEIDO:
        datos[_CATEGORIA_POR_ESTADO_LEIDO[estado_leido]] += 1


def _media_y_desviacion(notas: list[int]) -> tuple[float | None, float | None]:
    """La media y la desviación estándar poblacional: el panel describe al grupo entero que
    presentó el examen, no una muestra de él. Sin notas, ninguna de las dos."""
    if not notas:
        return None, None
    media = sum(notas) / len(notas)
    varianza = sum((nota - media) ** 2 for nota in notas) / len(notas)
    return round(media, 2), round(math.sqrt(varianza), 2)
