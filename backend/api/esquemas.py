"""Esquemas de la interfaz HTTP: la forma exacta del cuerpo que la API promete devolver.

Viven en `api` y no en `infraestructura/modelo.py` a proposito. Las dataclasses del modelo son
el vocabulario del dominio y solo dependen de la biblioteca estandar; estas clases son el
contrato de una puerta concreta, saben de Pydantic y de OpenAPI, y cambian cuando cambia la API
aunque el dominio no se mueva. Declararlas alla obligaria a `infraestructura` a importar
Pydantic y romperia su linea `Importa: ninguno`, que es lo que verifica `test_fronteras.py`.

Lo que gana el contrato al declararlas: sin `response_model`, `/openapi.json` describe cada
respuesta como un objeto vacio, porque las dos rutas estaban anotadas `-> dict`. Con estas
clases el documento dice campo por campo que devuelve cada ruta y de que tipo, que es lo que un
consumidor necesita para generar su cliente y lo que la prueba de contrato compara.
"""

from datetime import datetime
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field

from infraestructura.modelo import (
    CALIFICADA,
    EN_REVISION,
    ENCOLADA,
    ILEGIBLE,
    OPCIONES_DE_RESPUESTA,
    PENDIENTE_DE_ENCOLAR,
    SIN_CLAVE_HABILITADA,
)

# Version del contrato, no del proyecto. Se declara aqui, junto a los esquemas que versiona,
# para que cambiar uno sin tocar la otra sea visible en el mismo diff.
#
# 1.1.0 agrega la ruta de distractores (RF-11). Sube la version menor y no la mayor porque solo
# agrega: las dos rutas de 1.0.0 y sus esquemas siguen identicos, asi que nadie que ya consuma la
# API tiene que cambiar nada.
#
# 1.2.0 agrega `GET /metricas` y el 429 de la ruta de distractores (escenario del segundo corte,
# EC-09, ADR-0015). Vuelve a subir la menor y no la mayor por la misma razón: las rutas y los
# esquemas de 1.1.0 siguen identicos. Un cliente que ya consume `/distractores` puede recibir
# ahora un 429, pero ese codigo no reemplaza a ninguno de los que ya conocia: solo aparece cuando
# antes la solicitud habria agotado la cuota del proveedor.
#
# 1.3.0 agrega `hoja_id` a cada hoja aceptada (ADR-0018): la identidad de la hoja, separada de la
# de su trabajo. Solo agrega un campo a una respuesta, así que vuelve a subir la menor: un cliente
# que ya lee `trabajo_id` lo sigue recibiendo igual.
#
# 1.4.0 agrega la cache de propuestas (ADR-0019): el campo opcional `otras` en la solicitud de
# distractores, `desde_la_cache` en su respuesta y el estado de la cache en `GET /metricas`. Todo
# agrega; un cliente que no manda `otras` recibe lo mismo que antes, ahora quiza sin gastar cupo.
#
# 1.5.0 agrega el presupuesto de carga (S13, ADR-0022): el 413 y el 429 de la ruta de carga y su
# estado en `GET /metricas`. Vuelve a subir la menor: un lote que cabe recibe la misma respuesta
# que antes, y los dos codigos nuevos solo aparecen donde antes el lote habria entrado sin tope.
#
# 1.6.0 agrega `GET /examenes/{examen_id}/resultados`, como quedo cada hoja leida (A-02 y A-03,
# ADR-0023). Solo agrega una ruta: las demas siguen identicas.
#
# 1.7.0 agrega `GET /examenes`, los examenes con clave registrada, para que la pantalla de carga
# los ofrezca en una lista. Solo agrega una ruta, sin las respuestas de la clave.
#
# 1.8.0 agrega la revision manual (RF-08): las preguntas que esperan al profesor, su recorte y la
# ruta que guarda lo que resolvio, mas el campo `revisada` en el resultado de cada hoja. Todo
# agrega; un cliente que no conoce `revisada` recibe lo mismo de antes.
#
# 2.0.0 agrega el inicio de sesion (A-05, ADR-0025): `POST /sesion` da un token, y todas las rutas
# salvo `/health`, `/metricas` y la de entrar lo piden en `Authorization: Bearer`. Sube la mayor
# porque un cliente de 1.8.0 recibe 401 donde antes recibia 200. La solicitud de revision ya no
# lleva `por`: quien resuelve es el docente de la sesion, y un `por` que llegue se ignora.
#
# 2.1.0 agrega la clave de un examen (A-04, ADR-0026): leerla, registrarla y habilitarla. Solo
# agrega rutas, asi que sube la menor.
#
# 3.0.0 da a cada examen un dueño y un identificador propio, distinto de su nombre (ADR-0028):
# `POST /examenes` lo crea con un nombre y devuelve su identificador (`000001`), y todas las rutas
# de un examen responden 404 si el examen no existe o es de otro docente. `GET /examenes` lista solo
# los del docente de la sesión y agrega `nombre`. `GET /examenes/{examen_id}/panel` da las cifras
# del panel. Sube la mayor porque registrar la clave de un examen que no se creó antes con
# `POST /examenes` ahora responde 404, donde antes respondía 200.
#
# 3.1.0 guarda los distractores que el docente aprueba (ADR-0029): `PUT /distractores/guardados`
# los guarda para una pregunta, `GET` los lista y `DELETE /distractores/guardados/{llave}` los
# quita. Y guarda las preguntas que el docente agrega (ADR-0030): `GET` y `POST /preguntas`, y
# `DELETE /preguntas/{llave}`. Solo agrega rutas, así que sube la menor.
#
# 3.2.0 agrega `revision` a la respuesta de `GET /health`: el commit que está sirviendo la API
# (ADR-0033). Un campo nuevo en una respuesta no rompe a quien la lee, así que sube la menor.
VERSION_DEL_CONTRATO = "3.2.0"

EstadoDeHoja = Literal["encolada", "pendiente_de_encolar"]

# `Literal` exige literales, asi que el tipo de arriba no puede construirse desde las constantes
# del dominio. Se comprueba aqui que no se separen: si alguien renombra un estado en
# `modelo.py`, esto falla al importar en vez de publicar un contrato que miente sobre los
# valores que el docente va a recibir.
if set(get_args(EstadoDeHoja)) != {ENCOLADA, PENDIENTE_DE_ENCOLAR}:
    raise RuntimeError(
        "Los estados declarados en el contrato HTTP no coinciden con los de "
        "infraestructura/modelo.py. Actualiza EstadoDeHoja y la version del contrato."
    )


EstadoDeLectura = Literal["calificada", "en_revision", "sin_clave_habilitada", "ilegible"]

if set(get_args(EstadoDeLectura)) != {CALIFICADA, EN_REVISION, SIN_CLAVE_HABILITADA, ILEGIBLE}:
    raise RuntimeError(
        "Los estados de lectura declarados en el contrato HTTP no coinciden con los de "
        "infraestructura/modelo.py. Actualiza EstadoDeLectura y la version del contrato."
    )


OpcionDeRespuesta = Literal["A", "B", "C", "D"]

if get_args(OpcionDeRespuesta) != OPCIONES_DE_RESPUESTA:
    raise RuntimeError(
        "Las opciones declaradas en el contrato HTTP no coinciden con las que imprime la hoja "
        "(infraestructura/modelo.py). Actualiza OpcionDeRespuesta y la version del contrato."
    )


class RespuestaDeSalud(BaseModel):
    """Lo que devuelve la sonda de vida. `status` tiene un unico valor posible y el esquema lo dice
    asi: declararlo como texto libre prometeria una variedad que la ruta no tiene. `revision` dice
    que commit esta respondiendo (ADR-0033)."""

    status: Literal["ok"] = Field(description="Unico valor posible mientras la API responde.")
    revision: str = Field(
        description=(
            "El SHA del commit de master que sirve esta API, el mismo que el sitio publica en "
            "/revision.txt, o «desconocida» si la imagen se construyo fuera de la rama despliegue."
        ),
        examples=["e8de66ab21828bb4bca3fc5441231d5608cae864"],
    )


class HojaAceptadaEnRespuesta(BaseModel):
    """Una hoja que paso la validacion y quedo almacenada.

    No lleva `examen_id` porque ya viaja una sola vez en la raiz de la respuesta, y repetirlo
    por hoja invitaria a un consumidor a suponer que un lote puede mezclar examenes. La
    dataclass del dominio si lo trae, y `model_validate` lo descarta al construir esta."""

    model_config = ConfigDict(from_attributes=True)

    nombre_archivo: str = Field(description="Nombre con el que el docente envio el archivo.")
    referencia: str = Field(
        description=(
            "Ubicacion que devolvio el almacen. Opaca a proposito: el consumidor no debe "
            "suponer que es una ruta de disco, porque el ADR de persistencia (R-06) puede "
            "convertirla en una clave de objeto sin que este contrato cambie."
        )
    )
    hoja_id: str = Field(
        description=(
            "Identidad de la hoja, acunada una sola vez al aceptarla (ADR-0018). Es la que "
            "referencia todo lo que se sepa de la hoja despues; una hoja puede tener mas de un "
            "trabajo, y todos llevan este mismo valor."
        )
    )
    trabajo_id: str = Field(
        description=(
            "Identificador del trabajo de procesamiento. Se acuna antes de tocar la cola, asi "
            "que existe tambien cuando el estado es pendiente_de_encolar."
        )
    )
    recibida_en: datetime = Field(description="Momento en que el sistema acepto la hoja.")
    estado: EstadoDeHoja = Field(
        description=(
            "encolada: su trabajo llego a la cola. pendiente_de_encolar: la hoja esta "
            "almacenada y registrada en la bitacora, pero su trabajo no llego a la cola y el "
            "sistema debe reintentarlo (ADR-0006)."
        )
    )


class ArchivoRechazadoEnRespuesta(BaseModel):
    """Un archivo que no se admitio, con el motivo en texto legible para el docente.

    El motivo es obligatorio: EC-07 exige que ningun archivo desaparezca sin dejar traza, y un
    rechazo sin explicacion es indistinguible de una perdida desde el lado del usuario."""

    model_config = ConfigDict(from_attributes=True)

    nombre_archivo: str = Field(description="Nombre con el que el docente envio el archivo.")
    motivo: str = Field(description="Por que no se admitio, redactado para el docente.")


class RespuestaDeCarga(BaseModel):
    """Lo que responde la carga de hojas: que entro y que no.

    La invariante que promete es la de EC-07: `total_procesados` es igual al numero de
    elementos de `aceptadas` mas los de `rechazados`, y ese numero es el de archivos que el
    docente envio. Ningun archivo se pierde en silencio."""

    examen_id: str = Field(description="Examen al que se cargaron las hojas.")
    total_procesados: int = Field(
        description="Aceptadas mas rechazados. Igual al numero de archivos enviados (EC-07)."
    )
    aceptadas: list[HojaAceptadaEnRespuesta]
    rechazados: list[ArchivoRechazadoEnRespuesta]


class ResultadoDeHojaEnRespuesta(BaseModel):
    """Como quedo una hoja despues de leerla y calificarla.

    **No lleva el codigo del estudiante.** La pantalla de carga no lo necesita: queda en el
    registro del servidor y en la revision, que es donde el profesor lo usa."""

    model_config = ConfigDict(from_attributes=True)

    hoja_id: str = Field(
        description="La identidad que devolvio la carga al recibir la hoja (ADR-0018)."
    )
    estado: EstadoDeLectura = Field(
        description=(
            "calificada: tiene nota y nada espera al profesor. en_revision: tiene nota "
            "provisional, con preguntas por revisar. sin_clave_habilitada: se leyo, pero el "
            "examen no tiene una clave habilitada. ilegible: no se pudo leer, y hay que volver "
            "a tomar la foto."
        )
    )
    motivo: str | None = Field(
        description=(
            "Por que no tiene nota (sin_clave, clave_sin_habilitar, clave_mal_escrita) o por que "
            "no se pudo leer (por ejemplo imagen_ilegible o marcas_de_registro_no_encontradas)."
        )
    )
    nota_en_decimas: int | None = Field(
        description="La nota de 0 a 50 (42 es 4,2). Nula sin clave o si la hoja es ilegible.",
        ge=0,
        le=50,
    )
    provisional: bool = Field(description="Verdadero mientras haya preguntas por revisar.")
    preguntas_por_revisar: list[int] = Field(
        description="Los numeros de las preguntas que esperan al profesor."
    )
    codigo_completo: bool | None = Field(
        description=(
            "Si el codigo del estudiante se leyo en sus ocho columnas. Nulo si la hoja es "
            "ilegible. El codigo mismo no viaja."
        )
    )
    momento: datetime = Field(description="Cuando quedo este resultado.")
    revisada: bool = Field(
        description=(
            "Si la nota incluye lo que resolvio el profesor en las preguntas en revision (RF-08). "
            "Distingue una nota corregida a mano de una automatica (RNF-15)."
        )
    )


class ResultadosDelExamenEnRespuesta(BaseModel):
    """Las hojas leidas de un examen, cada una con su ultimo resultado. Una hoja recibida que
    todavia no aparece esta en la cola o leyendose."""

    examen_id: str
    hojas: list[ResultadoDeHojaEnRespuesta]


class BurbujaEnRespuesta(BaseModel):
    """Lo que se midio en una burbuja de una pregunta en revision."""

    model_config = ConfigDict(from_attributes=True)

    opcion: OpcionDeRespuesta
    tipo: str = Field(description="vacia, tenue, borron o completa.")
    confianza: int = Field(
        ge=0, le=100, description="Que tan probable es que la marca sea intencional."
    )


class PreguntaEnRevisionEnRespuesta(BaseModel):
    """Una pregunta que la lectura no pudo decidir. **No lleva la respuesta correcta**: el profesor
    dice que marco el estudiante y el sistema decide si es correcto."""

    model_config = ConfigDict(from_attributes=True)

    numero: int
    burbujas: list[BurbujaEnRespuesta]
    con_recorte: bool = Field(
        description="Si hay un recorte de la fila para mostrar en `.../preguntas/{numero}/recorte`."
    )
    resuelta: bool
    opcion_resuelta: OpcionDeRespuesta | None = Field(
        description="La opcion que el profesor vio marcada, o nula si dijo que ninguna vale."
    )
    resuelta_por: str | None = Field(
        description=(
            "Quien la resolvio: el correo de su sesion desde ADR-0025; en las resueltas antes, el"
            " nombre que escribio a mano, sin verificar."
        )
    )
    resuelta_en: datetime | None
    opcion_sugerida: OpcionDeRespuesta | None = Field(
        default=None,
        description=(
            "La unica opcion que la lectura vio marcada, para preseleccionarla; nula si vio dos o"
            " ninguna. No es la respuesta correcta y no cuenta en la nota hasta que se guarda."
        ),
    )


class HojaEnRevisionEnRespuesta(BaseModel):
    """Una hoja con preguntas en revision, con su nota vigente y el codigo del estudiante."""

    model_config = ConfigDict(from_attributes=True)

    hoja_id: str
    nota_en_decimas: int = Field(ge=0, le=50)
    provisional: bool
    codigo_completo: bool
    preguntas: list[PreguntaEnRevisionEnRespuesta]
    nombre_archivo: str | None = Field(
        default=None,
        description="Nombre con el que el docente envio el archivo; nulo si no quedo registrado.",
    )
    recibida_en: datetime | None = Field(
        default=None, description="Cuando quedo registrada la hoja, en UTC; nulo si no se sabe."
    )
    codigo: str | None = Field(
        default=None,
        description=(
            "El codigo del estudiante tal como se leyo: la T y ocho digitos, con ? en los que no se"
            " leyeron. Nulo si la lectura no lo trae. Es un dato personal: la ruta pide sesion"
            " (ADR-0025), pero sin cursos todavia cualquier docente con cuenta ve todas las hojas"
            " (EC-06)."
        ),
    )


class RevisionDelExamenEnRespuesta(BaseModel):
    """Las hojas de un examen que tienen o tuvieron preguntas en revision."""

    examen_id: str
    hojas: list[HojaEnRevisionEnRespuesta]


class ResolucionEnSolicitud(BaseModel):
    """Lo que el profesor vio marcado en una pregunta: una opcion, o nula si ninguna vale (en
    blanco o con dos marcas)."""

    numero: int = Field(ge=1)
    opcion: OpcionDeRespuesta | None


class SolicitudDeRevision(BaseModel):
    """Lo que el profesor resolvio en una hoja, todo junto. Quien lo resolvio no viaja aqui: es el
    docente de la sesion, y queda registrado con cada resolucion (RF-10, ADR-0025)."""

    resoluciones: list[ResolucionEnSolicitud] = Field(min_length=1, max_length=100)


class ExamenEnRespuesta(BaseModel):
    """Un examen del docente con clave registrada. **No lleva las respuestas**: para elegir el examen
    basta con su identificador y su nombre, y la clave no sale del servidor."""

    model_config = ConfigDict(from_attributes=True)

    examen_id: str = Field(description="El identificador que acuña el sistema, como `000001`.")
    nombre: str = Field(description="El nombre que le dio el docente, como «Parcial 1».")
    habilitada: bool = Field(
        description="Si la clave ya esta habilitada. Sin habilitar, las hojas se leen sin nota."
    )


class ExamenesEnRespuesta(BaseModel):
    """Los exámenes del docente de la sesión que tienen clave, ordenados por identificador."""

    examenes: list[ExamenEnRespuesta]


class SolicitudDeExamen(BaseModel):
    """El nombre del examen que se quiere crear (ADR-0028). Lo normaliza y lo limita `autoria`;
    aquí solo se acota lo que puede llegar."""

    nombre: str = Field(min_length=1, max_length=200, description="Como «Parcial 1».")


class ExamenCreadoEnRespuesta(BaseModel):
    """El examen del docente con ese nombre: recién creado (201) o el que ya tenía (200)."""

    model_config = ConfigDict(from_attributes=True)

    examen_id: str
    nombre: str


class ResumenDelPanelEnRespuesta(BaseModel):
    """Las cifras de cabecera del panel. Las notas van en décimas, como en el resto del contrato:
    37 es 3,7."""

    model_config = ConfigDict(from_attributes=True)

    hojas_recibidas: int = Field(description="Las que registró la recepción, leídas o no.")
    hojas_leidas: int
    hojas_con_nota: int = Field(description="También las de nota provisional.")
    hojas_sin_nota: int = Field(description="Leídas sin clave habilitada.")
    hojas_ilegibles: int
    hojas_en_revision: int = Field(description="Con alguna pregunta que espera al profesor.")
    preguntas_por_revisar: int
    aprobados: int
    promedio_en_decimas: float | None = Field(description="None si ninguna hoja tiene nota.")
    desviacion_en_decimas: float | None = Field(
        description="Desviación estándar poblacional de las notas. None si ninguna tiene nota."
    )
    nota_aprobatoria_en_decimas: int


class MarcasDelExamenEnRespuesta(BaseModel):
    """Cada pregunta de cada hoja con nota, en una sola categoría según lo que vio la lectura."""

    model_config = ConfigDict(from_attributes=True)

    correctas: int
    incorrectas: int
    tenues_o_dudosas: int
    dobles: int
    en_blanco: int
    pendientes: int = Field(description="De las dudosas y las dobles, las que esperan al profesor.")


class PreguntaDelPanelEnRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    numero: int
    correcta: str
    aciertos: int
    hojas: int = Field(description="Hojas con nota que no la anularon.")
    marcadas: dict[str, int] = Field(description="Cuántas veces quedó marcada cada opción.")
    en_blanco: int
    dobles: int
    dudosas: int


class PanelEnRespuesta(BaseModel):
    """El panel de un examen (RF-05). **Sin códigos de estudiante ni nombres de archivo**."""

    model_config = ConfigDict(from_attributes=True)

    examen_id: str
    nombre: str
    resumen: ResumenDelPanelEnRespuesta
    marcas: MarcasDelExamenEnRespuesta
    notas_en_decimas: list[int] = Field(description="La nota de cada hoja con nota, de menor a mayor.")
    preguntas: list[PreguntaDelPanelEnRespuesta]


class SolicitudDeDistractores(BaseModel):
    """Lo que el profesor envia para pedir distractores diagnosticos (RF-11).

    Son los mismos tres campos de `PreguntaParaDistractores` y ninguno mas: es lo unico que puede
    llegar al proveedor de LLM, y por eso RNF-13 se cumple desde la puerta. Los limites de largo
    acotan lo que cuesta cada solicitud en tokens."""

    enunciado: str = Field(
        min_length=1, max_length=1000, description="Enunciado de la pregunta, en texto plano."
    )
    respuesta_correcta: str = Field(
        min_length=1, max_length=300, description="La respuesta correcta de la clave."
    )
    cantidad: int = Field(
        default=3, ge=1, le=5, description="Cuantos distractores se piden. Entre 1 y 5."
    )
    # No viaja al proveedor: decide si se lee la cache (ADR-0019). RNF-13 sigue cumpliendose,
    # porque lo que llega al proveedor sigue siendo `PreguntaParaDistractores`.
    otras: bool = Field(
        default=False,
        description=(
            "true para pedir propuestas nuevas: no se leen las guardadas para esta misma pregunta, "
            "se piden al proveedor y reemplazan a las guardadas (ADR-0019). Gasta cupo."
        ),
    )


class DistractorEnRespuesta(BaseModel):
    """Una opcion incorrecta propuesta, con el error de procedimiento que representa. Es una
    propuesta: no entra a ningun examen hasta que el profesor la acepte y lo habilite (RF-07)."""

    model_config = ConfigDict(from_attributes=True)

    expresion: str = Field(description="La opcion incorrecta, en texto plano.")
    error: str = Field(description="El error de procedimiento que la produce.")


class DescartadoEnRespuesta(BaseModel):
    """Una propuesta del modelo que no llego al profesor, con el motivo."""

    model_config = ConfigDict(from_attributes=True)

    expresion: str = Field(description="Lo que propuso el modelo.")
    motivo: str = Field(description="Por que no se muestra, redactado para el profesor.")


class RespuestaDeDistractores(BaseModel):
    """Lo que responde la solicitud de distractores: lo que paso la regla y lo que no.

    Ninguna propuesta de `distractores` repite la respuesta correcta (medida M1 de EC-08). Las
    descartadas se devuelven con su motivo para que el profesor sepa por que recibio menos de lo
    que pidio."""

    distractores: list[DistractorEnRespuesta]
    descartados: list[DescartadoEnRespuesta]
    desde_la_cache: bool = Field(
        description=(
            "true si las propuestas salieron de una solicitud anterior igual, guardada hace menos "
            "de 24 horas, sin llamar al proveedor ni gastar cupo (ADR-0019). La regla se aplico "
            "otra vez sobre ellas."
        )
    )



class DistractorParaGuardar(BaseModel):
    """Un distractor que el docente aprobó, con el error de procedimiento que representa."""

    expresion: str = Field(min_length=1, max_length=300, description="La opción incorrecta.")
    error: str = Field(min_length=1, max_length=500, description="El error que la produce.")


_LLAVE = (
    "Cómo reconoce la API la pregunta: el enunciado y la respuesta correcta sin espacios de más. "
    "Con ella se quita."
)


class PreguntaDeLosDistractores(BaseModel):
    """La pregunta, como la escribió el docente: el enunciado y la respuesta correcta (ADR-0029).
    Los espacios de más no cuentan."""

    enunciado: str = Field(min_length=1, max_length=1000, description="Enunciado de la pregunta.")
    respuesta_correcta: str = Field(
        min_length=1, max_length=300, description="La respuesta correcta de la clave."
    )


class SolicitudDeGuardarDistractores(PreguntaDeLosDistractores):
    """Los distractores que el docente aprobó para una pregunta. Reemplazan a los que tuviera
    guardados para esa misma pregunta."""

    distractores: list[DistractorParaGuardar] = Field(
        min_length=1,
        max_length=10,
        description="De 1 a 3: la hoja tiene cuatro opciones y una es la correcta.",
    )


class DistractoresGuardadosEnRespuesta(BaseModel):
    """Los distractores que el docente de la sesión guardó para una pregunta."""

    llave: str = Field(description=_LLAVE)
    enunciado: str
    respuesta_correcta: str
    distractores: list[DistractorEnRespuesta]
    guardado_en: datetime = Field(description="Cuándo se guardaron, en UTC.")


class SolicitudDeAgregarPregunta(PreguntaDeLosDistractores):
    """Una pregunta que el docente agrega a su lista en Pauta (ADR-0030)."""


class PreguntaEnRespuesta(BaseModel):
    """Una pregunta que el docente agregó (ADR-0030), con los espacios normalizados."""

    llave: str = Field(description=_LLAVE)
    enunciado: str
    respuesta_correcta: str
    agregada_en: datetime = Field(description="Cuándo la agregó, en UTC.")


class ProveedorNoDisponibleEnRespuesta(BaseModel):
    """Cuerpo del 503: el proveedor no esta configurado, no respondio a tiempo o fallo.

    Usa el campo `detail` de los errores de FastAPI para que un cliente lea igual este error y
    los demas."""

    detail: str = Field(description="Que paso, redactado para el profesor.")


class PresupuestoAgotadoEnRespuesta(BaseModel):
    """Cuerpo del 429: la solicitud no cabe en el presupuesto y no se envio al proveedor (ADR-0015).

    La respuesta lleva ademas la cabecera `Retry-After` con los segundos que faltan para que haya
    cupo. Usa `detail`, como el 503, para que un cliente lea los dos errores igual."""

    detail: str = Field(
        description="Que paso y cuando volver a pedirlo, redactado para el profesor."
    )


class EstadoDelPresupuestoEnRespuesta(BaseModel):
    """Cuanto del presupuesto de solicitudes al proveedor de LLM se ha usado.

    Las dos ventanas deslizantes son las que deciden si una solicitud cabe. Los contadores
    `desde_el_arranque` son observabilidad y vuelven a cero cuando el proceso se reinicia."""

    model_config = ConfigDict(from_attributes=True)

    limite_por_minuto: int = Field(description="Solicitudes al proveedor admitidas por minuto.")
    limite_por_dia: int = Field(description="Solicitudes al proveedor admitidas en 24 horas.")
    usadas_en_el_ultimo_minuto: int = Field(description="Enviadas en los ultimos 60 s.")
    usadas_en_las_ultimas_24_horas: int = Field(description="Enviadas en las ultimas 24 horas.")
    enviadas_desde_el_arranque: int = Field(
        description="Solicitudes que salieron hacia el proveedor desde que arranco el proceso."
    )
    rechazadas_desde_el_arranque: int = Field(
        description=(
            "Solicitudes cortadas con 429, sin salir a la red, desde que arranco el proceso."
        )
    )
    arrancado_en: datetime = Field(description="Momento en que arranco el proceso de la API.")


class EstadoDeLaCacheEnRespuesta(BaseModel):
    """Cuanto se ha usado la cache de propuestas de distractores (ADR-0019).

    Son cuentas desde el arranque del proceso: la cache vive en su memoria y se vacia con cada
    reinicio."""

    model_config = ConfigDict(from_attributes=True)

    capacidad: int = Field(description="Cuantas preguntas caben como mucho.")
    vigencia_segundos: int = Field(description="Cuanto vale una entrada desde que se guardo.")
    entradas: int = Field(description="Preguntas guardadas ahora.")
    aciertos: int = Field(description="Solicitudes respondidas desde la cache, sin gastar cupo.")
    fallos: int = Field(description="Lecturas sin una entrada vigente, que salieron al proveedor.")
    guardadas: int = Field(description="Respuestas del proveedor guardadas o reemplazadas.")
    vencidas: int = Field(description="Entradas descartadas por pasar de su vigencia.")
    expulsadas: int = Field(description="Entradas que salieron porque la cache estaba llena.")


class LoteFueraDePresupuestoEnRespuesta(BaseModel):
    """Cuerpo del 413 y del 429 de la ruta de carga: el lote no cabe en el presupuesto de carga y
    no entro ninguna de sus hojas (ADR-0022).

    El 429 lleva ademas la cabecera `Retry-After` con los segundos que faltan para que el lote
    quepa. Usa `detail`, como los demas errores, para que un cliente los lea igual."""

    detail: str = Field(description="Que paso y que hacer, redactado para el docente.")


class EstadoDelPresupuestoDeCargaEnRespuesta(BaseModel):
    """Cuanto del presupuesto de carga se ha usado (ADR-0022).

    La ventana de 24 horas es la que decide si un lote cabe. Los contadores `desde_el_arranque`
    son observabilidad y vuelven a cero cuando el proceso se reinicia."""

    model_config = ConfigDict(from_attributes=True)

    limite_de_hojas_por_lote: int = Field(description="Hojas que admite un lote como mucho.")
    limite_de_bytes_por_dia: int = Field(description="Bytes de hojas admitidos en 24 horas.")
    bytes_en_las_ultimas_24_horas: int = Field(
        description="Bytes de los lotes que entraron en las ultimas 24 horas."
    )
    lotes_admitidos_desde_el_arranque: int = Field(
        description="Lotes que cupieron en el presupuesto desde que arranco el proceso."
    )
    lotes_rechazados_desde_el_arranque: int = Field(
        description="Lotes cortados con 413 o 429, sin leer sus hojas, desde que arranco el proceso."
    )
    arrancado_en: datetime = Field(description="Momento en que arranco el proceso de la API.")


class RespuestaDeMetricas(BaseModel):
    """Lo que devuelve `GET /metricas`: el estado del presupuesto del proveedor de LLM.

    Es la metrica de EC-09 consultable en vivo, como `lote_confirmado` en el registro lo es de
    EC-07. Desde la S13 publica tambien el presupuesto de carga (ADR-0022). Solo publica cuentas:
    ningun dato de un profesor, de una pregunta ni de una hoja."""

    presupuesto_de_distractores: EstadoDelPresupuestoEnRespuesta
    cache_de_distractores: EstadoDeLaCacheEnRespuesta
    presupuesto_de_carga: EstadoDelPresupuestoDeCargaEnRespuesta


class SolicitudDeSesion(BaseModel):
    """El correo y la contrasena de un docente de la lista (ADR-0025)."""

    correo: str = Field(min_length=3, max_length=254)
    contrasena: str = Field(min_length=1, max_length=200)


class SesionEnRespuesta(BaseModel):
    """Una sesion abierta: el token que va en `Authorization: Bearer` y hasta cuando vale."""

    token: str
    correo: str = Field(description="El correo con el que quedo la sesion, en minusculas.")
    vence: datetime = Field(description="Desde este momento, en UTC, el token deja de valer.")


class SolicitudDeClave(BaseModel):
    """Las respuestas correctas del examen, la de la pregunta 1 primero. Que quepan en la hoja (de 1
    a 40, cada una entre A y D) lo decide `autoria`, con un mensaje para el docente."""

    respuestas: list[str] = Field(max_length=100)


class ClaveEnRespuesta(BaseModel):
    """La clave de un examen, para el docente que la registra (ADR-0026). Las rutas de la clave
    piden sesion; la revision y la lista de examenes siguen sin las respuestas."""

    examen_id: str
    respuestas: list[str] = Field(description="La respuesta correcta de cada pregunta, desde la 1.")
    habilitada_por: str | None = Field(
        description="El correo del docente que la habilito; nulo mientras no este habilitada."
    )
    habilitada_en: datetime | None = Field(description="Cuando se habilito, en UTC.")
    se_puede_cambiar: bool = Field(
        description="Falso si ya hay hojas del examen calificadas con ella (409 al cambiarla)."
    )
