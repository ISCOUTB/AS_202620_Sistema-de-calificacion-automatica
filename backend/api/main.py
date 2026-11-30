"""Entrada HTTP del sistema. No es dominio: traduce peticiones a llamadas de módulo y de
vuelta, y ese es todo su trabajo. La validación, el almacenamiento y el encolado viven en
`ingesta` e `infraestructura`, igual que el presupuesto de carga; la regla de los distractores y
el presupuesto del proveedor, en `autoria`."""

import functools
import logging
import threading
import time
from collections.abc import Iterator
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, Response, UploadFile
from fastapi import Path as EnLaRuta
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from api.esquemas import (
    VERSION_DEL_CONTRATO,
    ArchivoRechazadoEnRespuesta,
    DescartadoEnRespuesta,
    DistractorEnRespuesta,
    DistractoresGuardadosEnRespuesta,
    EstadoDeLaCacheEnRespuesta,
    EstadoDelPresupuestoDeCargaEnRespuesta,
    EstadoDelPresupuestoEnRespuesta,
    ExamenCreadoEnRespuesta,
    ExamenEnRespuesta,
    ExamenesEnRespuesta,
    HojaAceptadaEnRespuesta,
    HojaEnRevisionEnRespuesta,
    LoteFueraDePresupuestoEnRespuesta,
    PanelEnRespuesta,
    PreguntaEnRespuesta,
    PresupuestoAgotadoEnRespuesta,
    ProveedorNoDisponibleEnRespuesta,
    RespuestaDeCarga,
    RespuestaDeDistractores,
    RespuestaDeMetricas,
    RespuestaDeSalud,
    ResultadoDeHojaEnRespuesta,
    ResultadosDelExamenEnRespuesta,
    RevisionDelExamenEnRespuesta,
    ClaveEnRespuesta,
    SesionEnRespuesta,
    SolicitudDeAgregarPregunta,
    SolicitudDeClave,
    SolicitudDeDistractores,
    SolicitudDeExamen,
    SolicitudDeGuardarDistractores,
    SolicitudDeRevision,
    SolicitudDeSesion,
)
from api.limite_del_cuerpo import LimiteDelCuerpo
from api.revision import revision_servida
from api.settings import (
    ALLOWED_ORIGIN,
    CARGA_HOJAS_POR_LOTE,
    CARGA_MB_POR_DIA,
    DOCENTE_DE_LOS_EXAMENES_ANTERIORES,
    DOCENTES,
    RUTA_DISTRACTORES_GUARDADOS,
    RUTA_PREGUNTAS_DEL_DOCENTE,
    LLM_API_KEY,
    LLM_MODELO,
    LLM_SOLICITUDES_POR_DIA,
    LLM_SOLICITUDES_POR_MINUTO,
    LLM_URL_BASE,
    NOMBRE_COLA,
    REDIS_URL,
    RUTA_ALMACEN,
    DATABASE_URL,
    RUTA_BITACORA,
    RUTA_CLAVES,
    RUTA_EXAMENES,
    RUTA_RESULTADOS,
    RUTA_REVISIONES,
    REENCOLAR_PENDIENTES_CADA_SEGUNDOS,
    SESION_HORAS,
    SESION_SECRETO,
)
from autoria import (
    HUELLA_DE_LAS_INSTRUCCIONES,
    CacheDePropuestas,
    ClaveInvalida,
    ClaveYaUsada,
    DistractoresInvalidos,
    ExamenNoEncontrado,
    ExamenSinClave,
    GeneradorCompatibleConOpenAI,
    GeneradorConCache,
    GeneradorConPresupuesto,
    GeneradorDeDistractores,
    NombreDeExamenInvalido,
    PreguntaInvalida,
    PreguntaParaDistractores,
    PreguntaRepetida,
    PresupuestoAgotado,
    PresupuestoDeSolicitudes,
    ProveedorNoDisponible,
    adoptar_examenes_sin_dueno,
    agregar_pregunta,
    clave_se_puede_cambiar,
    crear_examen,
    examen_del_docente,
    examenes_del_docente,
    guardar_distractores,
    habilitar_clave,
    llave_de_la_pregunta,
    proponer_distractores,
    registrar_clave,
)
from calificacion import HojaSinNotaQueRevisar, resolver_preguntas
from dashboard import (
    panel_del_examen,
    referencia_del_recorte,
    resultados_del_examen,
    revision_del_examen,
)
from identidad import (
    ConfiguracionDeDocentesInvalida,
    autenticar,
    emitir_sesion,
    leer_docentes,
    leer_sesion,
)
from infraestructura.almacen import AlmacenDeImagenes, AlmacenEnDisco
from infraestructura.base_de_datos import (
    BitacoraEnPostgres,
    DistractoresEnPostgres,
    ExamenesEnPostgres,
    PreguntasEnPostgres,
    ResultadosEnPostgres,
    RevisionesEnPostgres,
)
from infraestructura.bitacora import BitacoraDeRecepcion, BitacoraEnDisco, LectorDeRecepciones
from infraestructura.claves import ClaveMalEscrita, ClavesEnDisco
from infraestructura.distractores_guardados import DistractoresEnDisco, RegistroDeDistractores
from infraestructura.preguntas_del_docente import PreguntasEnDisco, RegistroDePreguntas
from infraestructura.examenes import ExamenesEnDisco, RegistroDeExamenes
from infraestructura.modelo import (
    ClaveDeRespuestas,
    DistractorGuardado,
    DistractoresGuardados,
    Examen,
    PreguntaDelDocente,
)
from infraestructura.cola import ESPERA_AL_PUBLICAR_SEGUNDOS, cliente_redis
from infraestructura.modelo import PENDIENTE_DE_ENCOLAR, ArchivoCargado
from infraestructura.registro import configurar_registro
from infraestructura.resultados import LectorDeResultados, ResultadosEnDisco
from infraestructura.revisiones import RevisionesDelProfesor, RevisionesEnDisco
from ingesta import (
    TAMANO_MAXIMO_DE_UNA_HOJA_BYTES,
    CargaDiariaAgotada,
    LoteDemasiadoGrande,
    PresupuestoDeCarga,
    recibir_lote,
    reencolar_pendientes,
)

configurar_registro()
logger = logging.getLogger("api")

@asynccontextmanager
async def _ciclo_de_vida(_app: FastAPI):
    """Lo que corre mientras la API está arriba: el reencolado de lo pendiente (ADR-0032), si
    `REENCOLAR_PENDIENTES_CADA_SEGUNDOS` es mayor que cero. Corre en un hilo aparte para no frenar
    las peticiones, y se detiene al apagar la API."""
    parar = threading.Event()
    hilo = None
    if REENCOLAR_PENDIENTES_CADA_SEGUNDOS > 0:
        hilo = threading.Thread(
            target=_reencolar_en_segundo_plano,
            args=(REENCOLAR_PENDIENTES_CADA_SEGUNDOS, parar),
            name="reencolado-de-pendientes",
            daemon=True,
        )
        hilo.start()
    try:
        yield
    finally:
        parar.set()
        if hilo is not None:
            hilo.join(timeout=5)


app = FastAPI(
    title="QuantIA",
    lifespan=_ciclo_de_vida,
    # Sin `version`, FastAPI publica «0.1.0» por omisión y el documento no dice nada: un
    # consumidor no puede distinguir un contrato estable de uno recién generado. El número lo
    # fija `api/esquemas.py`, junto a los esquemas que versiona.
    version=VERSION_DEL_CONTRATO,
    description=(
        "Interfaz HTTP de QuantIA, sistema de calificación de exámenes de opción múltiple. "
        "Hoy cubre el aspecto A-01 (carga de hojas escaneadas para calificación) y el A-06 "
        "(propuesta opcional de distractores diagnósticos), con el presupuesto que protege la "
        "cuota del proveedor de LLM y su métrica en `GET /metricas` (EC-09). Desde la S13, un "
        "presupuesto de carga limita las hojas por lote y los bytes por día (ADR-0022). Desde "
        "ADR-0025, todas las rutas salvo `/health`, `/metricas` y `POST /sesion` piden el token "
        "de una sesión en `Authorization: Bearer`."
    ),
)

# El tope del cuerpo de la petición (ADR-0022) se agrega antes que CORS para quedar por dentro: así
# su 413 sale con las cabeceras de CORS y el sitio lo puede leer.
app.add_middleware(LimiteDelCuerpo)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
    # El navegador solo deja leer las cabeceras de respuesta que CORS declara, y `Retry-After`
    # no está entre las que se leen por omisión: sin esta línea, el sitio recibe el 429 del
    # presupuesto (ADR-0015) pero no sabe cuánto tiene que esperar el docente.
    expose_headers=["Retry-After"],
)

# Las respuestas JSON de más de 1 KB van comprimidas a quien acepta gzip (ADR-0034). La pantalla de
# carga pide los resultados cada 3 s mientras espera notas, y la revisión de un lote de 200 pesa
# 300 KB sin comprimir. Las imágenes (los recortes en PNG) no se comprimen: Starlette las excluye.
# Va después de CORS para quedar por fuera de todo y comprimir también sus respuestas.
app.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=6)


def obtener_almacen() -> AlmacenDeImagenes:
    """Dependencia del almacén. Se construye por petición y no al importar el módulo, para que
    levantar la app no exija que el volumen exista —así `test_arranque` sigue sin tocar disco—
    y para que las pruebas puedan sustituirla con `app.dependency_overrides`."""
    return AlmacenEnDisco(Path(RUTA_ALMACEN))


def obtener_bitacora() -> BitacoraDeRecepcion:
    """Dependencia de la bitácora de recepción (ADR-0006). Por petición y sustituible, por las
    mismas dos razones que el almacén. Con `DATABASE_URL`, en Postgres (ADR-0027)."""
    if DATABASE_URL:
        return BitacoraEnPostgres(DATABASE_URL)
    return BitacoraEnDisco(Path(RUTA_BITACORA))


def obtener_lector_de_recepciones() -> LectorDeRecepciones:
    """La misma bitácora, vista solo para leer cómo llegó cada hoja (la revisión la usa para el
    nombre del archivo y la hora). Por petición y sustituible, como las demás."""
    if DATABASE_URL:
        return BitacoraEnPostgres(DATABASE_URL)
    return BitacoraEnDisco(Path(RUTA_BITACORA))


def obtener_lector_de_resultados() -> LectorDeResultados:
    """Dependencia del registro de resultados que escribe el worker (ADR-0023). Por petición y
    sustituible, como el almacén y la bitácora. Con `DATABASE_URL`, en Postgres (ADR-0027)."""
    if DATABASE_URL:
        return ResultadosEnPostgres(DATABASE_URL)
    return ResultadosEnDisco(Path(RUTA_RESULTADOS))


def obtener_revisiones() -> RevisionesDelProfesor:
    """Dependencia del registro de lo que resuelve el profesor (RF-08). Solo la API lo escribe.
    Por petición y sustituible, como los otros registros. Con `DATABASE_URL`, en Postgres."""
    if DATABASE_URL:
        return RevisionesEnPostgres(DATABASE_URL)
    return RevisionesEnDisco(Path(RUTA_REVISIONES))


def obtener_catalogo_de_claves() -> ClavesEnDisco:
    """Dependencia del catálogo de claves, el mismo directorio que lee el worker. Por petición y
    sustituible, como el almacén y la bitácora."""
    return ClavesEnDisco(Path(RUTA_CLAVES))


def obtener_registro_de_claves() -> ClavesEnDisco:
    """Las claves para leerlas y escribirlas desde la aplicación (ADR-0026): el mismo directorio que
    lee el worker. Por petición y sustituible, como las demás."""
    return ClavesEnDisco(Path(RUTA_CLAVES))


def _registro_de_examenes() -> RegistroDeExamenes:
    if DATABASE_URL:
        return ExamenesEnPostgres(DATABASE_URL)
    return ExamenesEnDisco(Path(RUTA_EXAMENES))


# La adopción de los exámenes anteriores a ADR-0028 corre una sola vez por proceso, la primera vez
# que se pide el registro. Si falla (la base no responde, por ejemplo), se vuelve a intentar en la
# siguiente petición; la petición en curso sigue, porque los exámenes nuevos no dependen de ella.
_ADOPCION_HECHA = threading.Event()
_CANDADO_DE_ADOPCION = threading.Lock()


def _docente_de_los_examenes_anteriores() -> str | None:
    docentes = obtener_docentes()
    elegido = DOCENTE_DE_LOS_EXAMENES_ANTERIORES.strip().lower()
    if elegido:
        return elegido if elegido in docentes else None
    return next(iter(docentes), None)


def _adoptar_examenes_anteriores(registro: RegistroDeExamenes) -> None:
    if _ADOPCION_HECHA.is_set():
        return
    with _CANDADO_DE_ADOPCION:
        if _ADOPCION_HECHA.is_set():
            return
        docente = _docente_de_los_examenes_anteriores()
        if docente is None:
            # Sin docentes nadie entra; con un correo que no está en la lista, los exámenes
            # quedarían a nombre de nadie. Se avisa y se espera a que se corrija la configuración.
            logger.warning(
                "No se adoptaron los exámenes anteriores",
                extra={"evento": "adopcion_sin_docente"},
            )
            return
        try:
            claves = ClavesEnDisco(Path(RUTA_CLAVES)).claves_registradas()
            mencionados = {clave.examen_id for clave in claves}
            mencionados |= obtener_bitacora().examenes_mencionados()
            # Desde ADR-0026 la habilitación guarda el correo de la sesión: quien habilitó la clave
            # es el dueño más probable, si sigue en la lista de docentes.
            con_cuenta = obtener_docentes()
            probables = {
                clave.examen_id: clave.habilitacion.por.strip().lower()
                for clave in claves
                if clave.habilitacion is not None
                and clave.habilitacion.por.strip().lower() in con_cuenta
            }
            adoptados = adoptar_examenes_sin_dueno(
                mencionados, docente, datetime.now(timezone.utc), registro, probables
            )
        except (OSError, ValueError) as error:
            logger.warning(
                "No se pudieron adoptar los exámenes anteriores",
                extra={"evento": "adopcion_fallida", "motivo": str(error)},
            )
            return
        _ADOPCION_HECHA.set()
        # Sin el correo: el registro no guarda quién es el docente.
        logger.info(
            "Exámenes anteriores adoptados",
            extra={"evento": "examenes_adoptados", "examenes": len(adoptados)},
        )


def obtener_registro_de_distractores() -> RegistroDeDistractores:
    """Los distractores que cada docente aprobó (ADR-0029): Postgres con `DATABASE_URL`, un JSON en
    el volumen sin ella. Por petición y sustituible, como los demás registros."""
    if DATABASE_URL:
        return DistractoresEnPostgres(DATABASE_URL)
    return DistractoresEnDisco(Path(RUTA_DISTRACTORES_GUARDADOS))


def obtener_registro_de_preguntas() -> RegistroDePreguntas:
    """Las preguntas que cada docente agrega en Pauta (ADR-0030): Postgres con `DATABASE_URL`, un
    JSON en el volumen sin ella."""
    if DATABASE_URL:
        return PreguntasEnPostgres(DATABASE_URL)
    return PreguntasEnDisco(Path(RUTA_PREGUNTAS_DEL_DOCENTE))


def obtener_registro_de_examenes() -> RegistroDeExamenes:
    """El registro de exámenes con su dueño (ADR-0028). Por petición y sustituible, como los demás.
    La primera vez en cada proceso asigna los exámenes anteriores que no tienen dueño."""
    registro = _registro_de_examenes()
    _adoptar_examenes_anteriores(registro)
    return registro


@functools.lru_cache(maxsize=4)
def _cliente_cola_para(url: str):
    return cliente_redis(url, espera_segundos=ESPERA_AL_PUBLICAR_SEGUNDOS)


def obtener_cliente_cola():
    """Dependencia de la cola. Misma razón que arriba: si el cliente se creara al importar,
    ninguna prueba de la API podría correr sin un Redis levantado.

    La API solo publica, así que usa la espera corta (ADR-0016): un Redis que acepta la conexión
    y no contesta cuesta 2 s al lote y no los 10 s que necesita el worker para su `BLPOP`.

    **El cliente se crea la primera vez y después se reusa**, uno por URL. Crear uno por
    petición abría una conexión nueva en cada lote y repetía el saludo inicial de redis-py (un
    `HELLO` y dos `CLIENT SETINFO`), cada paso con su propia espera, antes de la primera hoja. El
    cliente de redis-py es seguro entre hilos, que es como lo usan los lotes desde que se
    confirman fuera del event loop. Crearlo no toca la red: conecta con el primer comando."""
    return _cliente_cola_para(REDIS_URL)


# El reencolado de lo pendiente en la bitácora (ADR-0032). Corre en la API porque la bitácora tiene
# un solo escritor, este proceso (ADR-0027). Mientras se recibe un lote, sus hojas pasan un momento
# por «anotada y todavía sin publicar», y una pasada que las viera en ese momento las publicaría a
# la vez que el lote: el worker procesaría una sola vez (mismo `trabajo_id`), pero sobra. Por eso la
# pasada espera a que no haya ningún lote en curso. Contar lotes, y no cerrar con un candado, deja
# que dos docentes sigan subiendo a la vez como antes.
_lotes_en_curso = 0
_cerrojo_de_lotes = threading.Lock()


@contextmanager
def _lote_en_curso() -> Iterator[None]:
    global _lotes_en_curso
    with _cerrojo_de_lotes:
        _lotes_en_curso += 1
    try:
        yield
    finally:
        with _cerrojo_de_lotes:
            _lotes_en_curso -= 1


def _hay_lotes_en_curso() -> bool:
    with _cerrojo_de_lotes:
        return _lotes_en_curso > 0


def _recibir_lote_contado(**argumentos):
    """`recibir_lote`, contado como lote en curso mientras dura."""
    with _lote_en_curso():
        return recibir_lote(**argumentos)


def una_pasada_de_reencolado(avisadas: set[str]) -> None:
    """Reencola lo pendiente una vez, si no hay un lote en curso, y deja constancia en el
    registro. `avisadas` guarda las hojas sin imagen ya reportadas, para no repetir el aviso en
    cada pasada."""
    if _hay_lotes_en_curso():
        return
    hecho = reencolar_pendientes(
        obtener_bitacora(), obtener_almacen(), obtener_cliente_cola(), NOMBRE_COLA
    )
    if hecho.reencoladas:
        logger.warning(
            "Hojas pendientes de encolar, reencoladas",
            extra={
                "evento": "pendientes_reencoladas",
                "cola": NOMBRE_COLA,
                "cantidad": hecho.reencoladas,
                "quedan": hecho.pendientes - hecho.reencoladas,
            },
        )
    if hecho.cola_no_disponible:
        logger.warning(
            "La cola sigue sin responder: lo pendiente espera a la pasada siguiente",
            extra={"evento": "reencolado_sin_cola", "pendientes": hecho.pendientes},
        )
    nuevas = set(hecho.sin_imagen) - avisadas
    if nuevas:
        logger.error(
            "Hojas pendientes cuya imagen no está en el almacén: no se reencolan",
            extra={"evento": "pendientes_sin_imagen", "cantidad": len(nuevas)},
        )
        avisadas |= nuevas


def _reencolar_en_segundo_plano(cada_segundos: float, parar: threading.Event) -> None:
    """Una pasada al arrancar, para lo que dejó una caída, y otra cada `cada_segundos`."""
    avisadas: set[str] = set()
    while not parar.is_set():
        try:
            una_pasada_de_reencolado(avisadas)
        except Exception as error:  # noqa: BLE001 — el hilo no puede morir por una pasada fallida
            # Una base o un disco que no responde corta esta pasada, no las siguientes.
            logger.warning(
                "Una pasada de reencolado falló",
                extra={"evento": "reencolado_fallido", "error": str(error)},
            )
        parar.wait(cada_segundos)


# El presupuesto del proveedor de LLM (ADR-0015). A diferencia del almacén y la cola, se crea una
# sola vez al importar y no por petición: lo que cuenta tiene que sobrevivir de una solicitud a la
# siguiente. Vive en la memoria de este proceso, que es correcto con la única instancia y el único
# proceso de uvicorn que corren hoy (`arrancar-api-y-worker.sh`), y se vacía con cada reinicio
# (R-18). Crearlo no toca la red ni el disco, así que `test_arranque` sigue igual.
PRESUPUESTO_DE_DISTRACTORES = PresupuestoDeSolicitudes(
    por_minuto=LLM_SOLICITUDES_POR_MINUTO, por_dia=LLM_SOLICITUDES_POR_DIA
)


def obtener_presupuesto() -> PresupuestoDeSolicitudes:
    """Dependencia del presupuesto. Sustituible, como las otras: cada prueba recibe uno nuevo y
    ninguna gasta el cupo de la siguiente."""
    return PRESUPUESTO_DE_DISTRACTORES


# El presupuesto de carga (S13, ADR-0022). Una sola vez al importar, como el del proveedor y por la
# misma razón: lo que cuenta tiene que sobrevivir de un lote al siguiente. También vive en la
# memoria de este proceso y se vacía con cada reinicio y cada despliegue.
PRESUPUESTO_DE_CARGA = PresupuestoDeCarga(
    hojas_por_lote=CARGA_HOJAS_POR_LOTE, mb_por_dia=CARGA_MB_POR_DIA
)


def obtener_presupuesto_de_carga() -> PresupuestoDeCarga:
    """Dependencia del presupuesto de carga. Sustituible: una prueba que lo agota recibe uno
    propio y no le quita el cupo a las demás."""
    return PRESUPUESTO_DE_CARGA


def _tamano(archivo: UploadFile) -> int:
    """Bytes de un archivo subido. Starlette los cuenta mientras guarda el temporal; si no los
    contó, se miden yendo al final del temporal, que ya está completo, y se vuelve al principio."""
    if archivo.size is not None:
        return archivo.size
    archivo.file.seek(0, 2)
    tamano = archivo.file.tell()
    archivo.file.seek(0)
    return tamano


# La caché de propuestas (ADR-0019). Como el presupuesto, una sola, creada al importar, en la
# memoria de este proceso: lo guardado tiene que sobrevivir de una solicitud a la siguiente, y se
# vacía con cada reinicio. Crearla no toca la red ni el disco.
CACHE_DE_PROPUESTAS = CacheDePropuestas()


def obtener_cache() -> CacheDePropuestas:
    """Dependencia de la caché. Sustituible: cada prueba que la necesita recibe una nueva."""
    return CACHE_DE_PROPUESTAS


def obtener_version_de_las_propuestas() -> str:
    """Lo que hace que una propuesta guardada siga valiendo: el modelo y las instrucciones que la
    produjeron. Va en la clave de la caché, así que cambiar cualquiera de los dos la invalida sin
    tocarla (ADR-0019). Sustituible, para que una prueba simule el cambio de modelo."""
    return f"{LLM_MODELO}:{HUELLA_DE_LAS_INSTRUCCIONES}"


def obtener_generador() -> GeneradorDeDistractores | None:
    """Dependencia del proveedor de LLM (ADR-0013). Devuelve `None` si no hay clave configurada:
    la ruta de distractores responde 503 y nada más se entera, porque RF-11 es opcional. Por
    petición y sustituible, como las otras, para que ninguna prueba salga a la red."""
    if not LLM_API_KEY:
        return None
    return GeneradorCompatibleConOpenAI(LLM_URL_BASE, LLM_MODELO, LLM_API_KEY)


def obtener_secreto_de_sesion() -> str:
    """El secreto que firma los tokens (ADR-0025). Sustituible, para que las pruebas usen uno
    propio; vacío, nadie entra."""
    return SESION_SECRETO


@functools.lru_cache(maxsize=1)
def _docentes_de(texto: str) -> dict[str, str]:
    """La lista leída una sola vez por texto. Mal escrita, queda vacía, y el motivo va al registro
    (sin correos ni cifradas): nadie entra hasta corregirla, en vez de entrar solo una parte."""
    try:
        return leer_docentes(texto)
    except ConfiguracionDeDocentesInvalida as error:
        logger.error(
            "La lista de docentes está mal escrita",
            extra={"evento": "docentes_mal_escritos", "motivo": str(error)},
        )
        return {}


def obtener_docentes() -> dict[str, str]:
    """Quién puede entrar, de la variable `DOCENTES` (ADR-0025). Sustituible, como las otras."""
    return _docentes_de(DOCENTES)


_PORTADOR = HTTPBearer(auto_error=False, description="El token que devuelve `POST /sesion`.")

# Lo que responde una ruta protegida sin sesión, para que el contrato lo publique en cada una.
_PIDE_SESION: dict[int | str, dict] = {
    401: {"description": "Sin sesión, o con un token vencido o que ya no vale (ADR-0025)."}
}


def docente_de_la_sesion(
    credenciales: HTTPAuthorizationCredentials | None = Depends(_PORTADOR),
    secreto: str = Depends(obtener_secreto_de_sesion),
    docentes: dict[str, str] = Depends(obtener_docentes),
) -> str:
    """El correo del docente que hace la petición, o 401 (A-05, ADR-0025).

    Pide un token bien firmado, sin vencer y de un correo que **siga** en la lista: el token no se
    puede revocar, pero quitar a alguien de `DOCENTES` y desplegar le cierra la puerta en la
    siguiente petición. No dice por qué no vale: vencido, alterado o sin token se ven igual."""
    sesion = (
        None
        if credenciales is None
        else leer_sesion(credenciales.credentials, datetime.now(timezone.utc), secreto)
    )
    if sesion is None or sesion.correo not in docentes:
        raise HTTPException(
            status_code=401,
            detail="Inicia sesión para continuar.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return sesion.correo


def examen_de_la_sesion(
    examen_id: str,
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDeExamenes = Depends(obtener_registro_de_examenes),
) -> Examen:
    """El examen de la ruta, si es del docente de la sesión (ADR-0028). Si no existe o es de otro
    docente, 404 con el mismo mensaje: nadie puede averiguar qué exámenes tienen los demás. Sin
    sesión, el 401 de `docente_de_la_sesion` llega antes."""
    try:
        return examen_del_docente(examen_id, docente, registro)
    except ExamenNoEncontrado as error:
        raise HTTPException(status_code=404, detail="Ese examen no existe en su cuenta.") from error


# El 404 que agrega `examen_de_la_sesion` a toda ruta de un examen.
_EXAMEN_SUYO: dict[int | str, dict] = {
    404: {"description": "El examen no existe o no es del docente de la sesión."}
}


@app.get("/health", summary="Sonda de vida", response_description="La API responde.")
def salud() -> RespuestaDeSalud:
    """Responde mientras la API está arriba, sin sesión, y dice qué commit está sirviendo: la URL,
    la disponibilidad y el SHA servido son tres evidencias distintas (ADR-0033)."""
    return RespuestaDeSalud(status="ok", revision=revision_servida())


# La misma sonda para `HEAD`, que es el método con el que la consulta el monitor externo que
# mantiene despierta la API desplegada (ADR-0009): sin esta ruta respondía 405 y el monitor la
# daba por caída aunque estuviera atendiendo. Queda fuera del contrato publicado a propósito: es
# una conveniencia de operación, no una operación nueva de la API, y `test_contrato.py` sigue
# comparando las mismas dos rutas.
@app.head("/health", include_in_schema=False)
def salud_para_monitores() -> Response:
    return Response(status_code=200)


@app.post(
    "/sesion",
    summary="Entrar con correo y contraseña",
    response_description="El token de la sesión y hasta cuándo vale.",
    responses={
        401: {"description": "El correo o la contraseña no coinciden. No dice cuál de los dos."},
        503: {
            "description": (
                "El servidor no tiene configurado el inicio de sesión: falta el secreto o la "
                "lista de docentes. Nadie puede entrar hasta configurarlo."
            )
        },
    },
)
def iniciar_sesion(
    solicitud: SolicitudDeSesion,
    secreto: str = Depends(obtener_secreto_de_sesion),
    docentes: dict[str, str] = Depends(obtener_docentes),
) -> SesionEnRespuesta:
    """Abre una sesión para un docente de la lista (A-05, ADR-0025). El token que devuelve va en
    `Authorization: Bearer` en todas las demás rutas, salvo `/health` y `/metricas`.

    Un correo sin cuenta y una contraseña equivocada responden igual y tardan lo mismo, para que
    la respuesta no diga quién tiene cuenta. Es una ruta `def` y no `async def`: verificar la
    contraseña con scrypt bloquea unos 50 ms, y así no detiene a las demás peticiones."""
    if not secreto or not docentes:
        raise HTTPException(
            status_code=503, detail="El inicio de sesión no está configurado en este servidor."
        )
    correo = autenticar(solicitud.correo, solicitud.contrasena, docentes)
    if correo is None:
        # Sin el correo que se intentó: el registro lo lee cualquiera con acceso al panel.
        logger.warning("Entrada rechazada", extra={"evento": "entrada_rechazada"})
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos.")
    token, sesion = emitir_sesion(
        correo, datetime.now(timezone.utc), timedelta(hours=SESION_HORAS), secreto
    )
    logger.info(
        "Sesión iniciada", extra={"evento": "sesion_iniciada", "vence": sesion.vence.isoformat()}
    )
    return SesionEnRespuesta(token=token, correo=sesion.correo, vence=sesion.vence)


def _registrar_lote_fuera_de_presupuesto(
    evento: str, examen_id: str, hojas: int, presupuesto: PresupuestoDeCarga
) -> None:
    """La métrica de la mitigación en el registro: cada lote cortado deja un evento, con lo usado
    en ese momento, igual que `presupuesto_agotado` en la ruta de distractores."""
    estado = presupuesto.estado()
    logger.warning(
        "Lote fuera del presupuesto de carga",
        extra={
            "evento": evento,
            "examen": examen_id,
            "hojas": hojas,
            "bytes_en_las_ultimas_24_horas": estado.bytes_en_las_ultimas_24_horas,
            "lotes_rechazados_desde_el_arranque": estado.lotes_rechazados_desde_el_arranque,
        },
    )


@app.post(
    "/examenes/{examen_id}/hojas",
    summary="Cargar hojas escaneadas de un examen",
    response_description="Qué entró y qué no, archivo por archivo.",
    dependencies=[Depends(examen_de_la_sesion)],
    responses={
        **_PIDE_SESION,
        **_EXAMEN_SUYO,
        413: {
            "model": LoteFueraDePresupuestoEnRespuesta,
            "description": (
                "El lote trae más hojas de las que admite uno, pesa más que el cupo de un día, o "
                "la petición pasa de 100 MB (ADR-0022). No entró ninguna hoja; hay que dividirlo."
            ),
        },
        429: {
            "model": LoteFueraDePresupuestoEnRespuesta,
            "description": (
                "El lote no cabe en lo que queda del cupo de bytes de las últimas 24 horas "
                "(ADR-0022). No entró ninguna hoja. La cabecera `Retry-After` dice en cuántos "
                "segundos cabrá."
            ),
        },
    },
)
async def cargar_hojas(
    examen_id: str,
    archivos: list[UploadFile] = File(...),
    almacen: AlmacenDeImagenes = Depends(obtener_almacen),
    cliente_cola=Depends(obtener_cliente_cola),
    bitacora: BitacoraDeRecepcion = Depends(obtener_bitacora),
    presupuesto_de_carga: PresupuestoDeCarga = Depends(obtener_presupuesto_de_carga),
) -> RespuestaDeCarga:
    """Recibe una o varias hojas escaneadas de un examen y confirma qué entró y qué no (RF-01).

    **Responde 200 aunque haya archivos rechazados, y eso es deliberado.** La petición se
    atendió por completo: el 200 confirma que el sistema procesó el lote entero, y el cuerpo
    dice archivo por archivo qué pasó. Devolver un error por un rechazo obligaría al cliente a
    reenviar el lote completo, que es justo lo que EC-07 quiere evitar.

    **Una hoja puede volver como aceptada y todavía pendiente de encolar.** Desde ADR-0006 el
    campo `estado` de cada aceptada vale `encolada` o `pendiente_de_encolar`: la segunda es una
    hoja almacenada y registrada en la bitácora cuyo trabajo no llegó a la cola. Se reporta en
    vez de omitirse porque EC-07 exige que ningún archivo cargado desaparezca sin traza, y
    reintentarla es asunto del sistema, no del docente: el archivo ya está adentro.

    **Solo en un examen del docente de la sesión** (ADR-0028): si el examen no existe o es de otro
    docente, responde 404 y no entra ninguna hoja.

    **Un lote que no cabe en el presupuesto de carga no entra entero** (ADR-0022). Responde 413
    si trae más hojas de las que admite un lote o pesa más que el cupo de un día, y 429 con
    `Retry-After` si ya no cabe en lo que queda del cupo de las últimas 24 horas. En los dos
    casos no se lee ninguna hoja, así que no hay nada que revisar antes de volver a subirlo.
    """
    inicio = time.perf_counter()

    # El presupuesto va antes de leer la primera hoja: lo que no cabe no llega al almacén, que es
    # el disco que comparten los equipos del servidor. Se reserva el lote entero, con lo que pesó
    # al subir, también lo que la validación rechace después.
    try:
        presupuesto_de_carga.reservar(
            hojas=len(archivos), bytes_del_lote=sum(_tamano(archivo) for archivo in archivos)
        )
    except LoteDemasiadoGrande as grande:
        _registrar_lote_fuera_de_presupuesto(
            "lote_demasiado_grande", examen_id, len(archivos), presupuesto_de_carga
        )
        raise HTTPException(status_code=413, detail=grande.motivo) from grande
    except CargaDiariaAgotada as agotada:
        _registrar_lote_fuera_de_presupuesto(
            "carga_diaria_agotada", examen_id, len(archivos), presupuesto_de_carga
        )
        raise HTTPException(
            status_code=429,
            detail=agotada.motivo,
            headers={"Retry-After": str(agotada.reintentar_en_segundos)},
        ) from agotada

    # Las hojas se leen de a una, cuando `recibir_lote` llega a cada una, y no todas antes de
    # empezar: leer el lote entero a una lista eran 200 escaneos a la vez en la memoria de una
    # instancia de 512 MB. Starlette ya dejó cada archivo subido en un temporal (en disco pasado
    # 1 MB), así que en memoria queda solo la hoja en curso. Y de cada una se lee como máximo un
    # byte más que el tope de `ingesta`: alcanza para que la regla la rechace sin cargarla entera.
    def leer_de_a_una() -> Iterator[ArchivoCargado]:
        for archivo in archivos:
            yield ArchivoCargado(
                nombre=archivo.filename or "sin-nombre",
                contenido=archivo.file.read(TAMANO_MAXIMO_DE_UNA_HOJA_BYTES + 1),
            )

    # El lote se confirma en un hilo aparte, no en el que atiende las peticiones, y ahí también
    # se leen las hojas. `recibir_lote` bloquea: escribe con `fsync` dos veces por hoja y espera
    # a Redis hasta 2 s por publicación. Llamarla aquí directamente congelaba el único proceso de
    # uvicorn durante todo el lote, y con él `GET` y `HEAD /health` (el chequeo de Render y el del
    # monitor), `/distractores` y el lote de cualquier otro docente: era el riesgo R-21. (Va en un
    # comentario y no en el docstring porque el docstring se publica en el contrato, y esto no
    # cambia nada de lo que ve quien llama a la ruta.)
    resultado = await run_in_threadpool(
        _recibir_lote_contado,
        examen_id=examen_id,
        archivos=leer_de_a_una(),
        almacen=almacen,
        cliente_cola=cliente_cola,
        nombre_cola=NOMBRE_COLA,
        bitacora=bitacora,
    )

    # La métrica de EC-07 («confirmación del lote en <= 10 s, 0 % de pérdida silenciosa»),
    # registrada en cada lote real y no solo en la medición del corte 1. Cuenta desde que el
    # endpoint tiene los archivos hasta la confirmación, así que no incluye la subida por la red
    # del docente. Aceptadas y rechazadas suman los archivos cargados, que es la invariante de
    # `ResultadoRecepcion`, y las pendientes son las aceptadas que quedaron en la bitácora sin
    # llegar a la cola (ADR-0006).
    logger.info(
        "Lote confirmado",
        extra={
            "evento": "lote_confirmado",
            "examen": resultado.examen_id,
            "hojas_aceptadas": len(resultado.aceptadas),
            "hojas_pendientes_de_encolar": sum(
                1 for hoja in resultado.aceptadas if hoja.estado == PENDIENTE_DE_ENCOLAR
            ),
            "hojas_rechazadas": len(resultado.rechazados),
            "duracion_confirmacion_ms": round((time.perf_counter() - inicio) * 1000, 1),
        },
    )

    # La raíz se construye campo por campo porque los dos que lleva son decisiones del contrato:
    # `examen_id` viaja una sola vez en vez de repetirse por hoja, y `total_procesados` es una
    # propiedad calculada del dominio que aquí pasa a ser un campo publicado.
    #
    # Las hojas y los rechazos se validan desde los atributos de la dataclass, cuyos nombres ya
    # coinciden uno a uno. Eso hace dos cosas que el diccionario anterior no hacía: descarta el
    # `examen_id` de cada hoja de forma explícita, y comprueba `estado` contra los dos valores
    # que el contrato declara, así que una hoja con un estado nuevo falla aquí en vez de salir
    # publicada en una respuesta que el esquema dice que no puede existir.
    return RespuestaDeCarga(
        examen_id=resultado.examen_id,
        total_procesados=resultado.total_procesados,
        aceptadas=[
            HojaAceptadaEnRespuesta.model_validate(hoja) for hoja in resultado.aceptadas
        ],
        rechazados=[
            ArchivoRechazadoEnRespuesta.model_validate(rechazado)
            for rechazado in resultado.rechazados
        ],
    )


@app.post(
    "/distractores",
    summary="Proponer distractores diagnósticos para una pregunta",
    response_description="Las propuestas que pasaron la regla y las que no, con su motivo.",
    dependencies=[Depends(docente_de_la_sesion)],
    responses={
        **_PIDE_SESION,
        429: {
            "model": PresupuestoAgotadoEnRespuesta,
            "description": (
                "La solicitud no cabe en el presupuesto del proveedor de LLM y no se envió "
                "(ADR-0015). La cabecera `Retry-After` dice en cuántos segundos habrá cupo."
            ),
        },
        503: {
            "model": ProveedorNoDisponibleEnRespuesta,
            "description": (
                "El proveedor de LLM no está configurado, no respondió a tiempo o falló. El "
                "profesor puede volver a pedirlo o escribir los distractores a mano."
            ),
        }
    },
)
def proponer_distractores_para_una_pregunta(
    solicitud: SolicitudDeDistractores,
    generador: GeneradorDeDistractores | None = Depends(obtener_generador),
    presupuesto: PresupuestoDeSolicitudes = Depends(obtener_presupuesto),
    cache: CacheDePropuestas = Depends(obtener_cache),
    version: str = Depends(obtener_version_de_las_propuestas),
) -> RespuestaDeDistractores:
    """Pide al proveedor de LLM distractores diagnósticos para una pregunta (RF-11, EC-08).

    **Es opcional y se degrada sin arrastrar a nadie.** Si el proveedor no está configurado,
    tarda más de lo que el adaptador espera o falla, la respuesta es 503 con el motivo, y el
    resto de la API sigue igual: la calificación no usa el LLM (ADR-0005) y el registro manual
    de preguntas no depende de él (ADR-0013).

    **Ninguna propuesta que repita la respuesta correcta llega al profesor** (M1 de EC-08). Lo
    que la regla descarta vuelve en `descartados`, con su motivo.

    **Ninguna solicitud sale al proveedor sin cupo en el presupuesto** (EC-09, ADR-0015). Si no
    cabe, la respuesta es 429 con `Retry-After`, sin tocar la red. Una solicitud sin proveedor
    configurado responde 503 antes de reservar, así que no gasta cupo.

    **La misma pregunta, pedida otra vez en menos de 24 horas, sale de la caché** (ADR-0019): sin
    llamar al proveedor ni gastar cupo, con la regla aplicada otra vez, y `desde_la_cache` en
    true. Con `otras: true` no se lee la caché: se piden propuestas nuevas, que reemplazan a las
    guardadas.

    Es una ruta `def` y no `async def` a propósito: la llamada al proveedor bloquea mientras
    espera, y FastAPI corre estas rutas en su grupo de hilos, así que la espera no detiene a las
    demás peticiones.
    """
    if generador is None:
        raise HTTPException(
            status_code=503,
            detail=(
                "El proveedor de LLM no está configurado en este entorno. Los distractores se "
                "pueden escribir a mano."
            ),
        )
    # La caché va por fuera del presupuesto: lo que sale de ella no gasta cupo.
    con_cache = GeneradorConCache(
        GeneradorConPresupuesto(generador, presupuesto),
        cache,
        version,
        leer=not solicitud.otras,
    )
    try:
        resultado = proponer_distractores(
            PreguntaParaDistractores(
                enunciado=solicitud.enunciado,
                respuesta_correcta=solicitud.respuesta_correcta,
                cantidad=solicitud.cantidad,
            ),
            con_cache,
        )
    except PresupuestoAgotado as agotado:
        # La métrica de EC-09 en el registro: cada solicitud cortada deja un evento, con la
        # ventana que la cortó y lo usado en ese momento.
        estado = presupuesto.estado()
        logger.warning(
            "Presupuesto agotado",
            extra={
                "evento": "presupuesto_agotado",
                "ventana": agotado.ventana,
                "reintentar_en_segundos": agotado.reintentar_en_segundos,
                "usadas_en_el_ultimo_minuto": estado.usadas_en_el_ultimo_minuto,
                "usadas_en_las_ultimas_24_horas": estado.usadas_en_las_ultimas_24_horas,
                "rechazadas_desde_el_arranque": estado.rechazadas_desde_el_arranque,
            },
        )
        raise HTTPException(
            status_code=429,
            detail=agotado.motivo,
            headers={"Retry-After": str(agotado.reintentar_en_segundos)},
        ) from agotado
    except ProveedorNoDisponible as falla:
        raise HTTPException(status_code=503, detail=falla.motivo) from falla

    return RespuestaDeDistractores(
        distractores=[
            DistractorEnRespuesta.model_validate(propuesto) for propuesto in resultado.propuestos
        ],
        descartados=[
            DescartadoEnRespuesta.model_validate(descartado)
            for descartado in resultado.descartados
        ],
        desde_la_cache=con_cache.desde_la_cache,
    )


# La llave de una pregunta en la ruta: el sha256 que calcula `llave_de_la_pregunta`.
LlaveDeLaPregunta = Annotated[
    str,
    EnLaRuta(
        pattern=r"^[0-9a-f]{64}$",
        description="La llave de la pregunta, como la devuelven las listas.",
    ),
]


def _guardados_en_respuesta(
    llave: str, guardados: DistractoresGuardados
) -> DistractoresGuardadosEnRespuesta:
    return DistractoresGuardadosEnRespuesta(
        llave=llave,
        enunciado=guardados.enunciado,
        respuesta_correcta=guardados.respuesta_correcta,
        distractores=[DistractorEnRespuesta.model_validate(d) for d in guardados.distractores],
        guardado_en=guardados.guardado_en,
    )


@app.put(
    "/distractores/guardados",
    summary="Guardar los distractores que el docente aprobó para una pregunta",
    response_description="Lo que quedó guardado para la pregunta.",
    responses={
        **_PIDE_SESION,
        422: {"description": "Ninguno, más de tres, uno repetido o la respuesta correcta."},
    },
)
def guardar_los_distractores(
    solicitud: SolicitudDeGuardarDistractores,
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDeDistractores = Depends(obtener_registro_de_distractores),
) -> DistractoresGuardadosEnRespuesta:
    """Guarda, a nombre del docente de la sesión, los distractores que eligió para una pregunta
    (ADR-0029). Reemplaza los que tuviera guardados para esa misma pregunta.

    **La regla es la de las propuestas** (RF-11): ninguno repite la respuesta correcta ni a otro, y
    cada uno dice qué error representa. Caben hasta tres, porque la hoja tiene cuatro opciones. Si
    alguno no cumple, 422 con el motivo y no se toca lo que había."""
    try:
        guardados = guardar_distractores(
            docente,
            solicitud.enunciado,
            solicitud.respuesta_correcta,
            [DistractorGuardado(d.expresion, d.error) for d in solicitud.distractores],
            datetime.now(timezone.utc),
            registro,
        )
    except DistractoresInvalidos as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    logger.info("Distractores guardados", extra={"evento": "distractores_guardados",
                                                 "cantidad": len(guardados.distractores)})
    return _guardados_en_respuesta(
        llave_de_la_pregunta(solicitud.enunciado, solicitud.respuesta_correcta), guardados
    )


@app.get(
    "/distractores/guardados",
    summary="Los distractores que el docente guardó, pregunta por pregunta",
    response_description="Lo guardado, de lo más antiguo a lo más reciente.",
    responses=_PIDE_SESION,
)
def listar_los_distractores_guardados(
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDeDistractores = Depends(obtener_registro_de_distractores),
) -> list[DistractoresGuardadosEnRespuesta]:
    """Lo que el docente de la sesión guardó, con la pregunta de cada grupo (ADR-0029). Pauta lo
    pone al final de su lista de preguntas, lo último de último. Lo de otro docente no aparece."""
    return [_guardados_en_respuesta(llave, g) for llave, g in registro.del_docente(docente)]


@app.delete(
    "/distractores/guardados/{llave}",
    status_code=204,
    summary="Quitar los distractores guardados para una pregunta",
    response_description="Se quitaron.",
    responses={
        **_PIDE_SESION,
        404: {"description": "El docente no tiene distractores guardados para esa pregunta."},
    },
)
def quitar_los_distractores_guardados(
    llave: LlaveDeLaPregunta,
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDeDistractores = Depends(obtener_registro_de_distractores),
) -> Response:
    """Quita lo que el docente de la sesión guardó para la pregunta de `llave` (ADR-0029). Lo de
    otro docente responde 404, como lo que no existe."""
    if not registro.eliminar(docente, llave):
        raise HTTPException(status_code=404, detail="Esa pregunta no tiene distractores guardados.")
    logger.info("Distractores quitados", extra={"evento": "distractores_quitados"})
    return Response(status_code=204)


def _pregunta_en_respuesta(llave: str, pregunta: PreguntaDelDocente) -> PreguntaEnRespuesta:
    return PreguntaEnRespuesta(
        llave=llave,
        enunciado=pregunta.enunciado,
        respuesta_correcta=pregunta.respuesta_correcta,
        agregada_en=pregunta.agregada_en,
    )


@app.get(
    "/preguntas",
    summary="Las preguntas que el docente agregó en Pauta",
    response_description="Las preguntas, de la más reciente a la más antigua.",
    responses=_PIDE_SESION,
)
def listar_las_preguntas(
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDePreguntas = Depends(obtener_registro_de_preguntas),
) -> list[PreguntaEnRespuesta]:
    """Las preguntas del docente de la sesión (ADR-0030), el comienzo del banco (RF-06). Las de
    otro docente no aparecen."""
    return [_pregunta_en_respuesta(llave, p) for llave, p in registro.del_docente(docente)]


@app.post(
    "/preguntas",
    status_code=201,
    summary="Agregar una pregunta a la lista del docente",
    response_description="La pregunta agregada, con su llave.",
    responses={
        **_PIDE_SESION,
        409: {"description": "El docente ya tiene esa pregunta, aunque sea con otros espacios."},
        422: {"description": "Falta el enunciado o la respuesta correcta."},
    },
)
def agregar_una_pregunta(
    solicitud: SolicitudDeAgregarPregunta,
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDePreguntas = Depends(obtener_registro_de_preguntas),
) -> PreguntaEnRespuesta:
    """Agrega la pregunta a las del docente de la sesión (ADR-0030), con los espacios
    normalizados."""
    try:
        llave, pregunta = agregar_pregunta(
            docente,
            solicitud.enunciado,
            solicitud.respuesta_correcta,
            datetime.now(timezone.utc),
            registro,
        )
    except PreguntaInvalida as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except PreguntaRepetida as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    logger.info("Pregunta agregada", extra={"evento": "pregunta_agregada"})
    return _pregunta_en_respuesta(llave, pregunta)


@app.delete(
    "/preguntas/{llave}",
    status_code=204,
    summary="Eliminar una pregunta de la lista del docente",
    response_description="Se eliminó.",
    responses={
        **_PIDE_SESION,
        404: {"description": "El docente no tiene esa pregunta."},
    },
)
def eliminar_una_pregunta(
    llave: LlaveDeLaPregunta,
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDePreguntas = Depends(obtener_registro_de_preguntas),
) -> Response:
    """Elimina la pregunta de `llave` de las del docente de la sesión (ADR-0030). Los distractores
    guardados para ella no se tocan: se quitan aparte. La de otro docente responde 404."""
    if not registro.eliminar(docente, llave):
        raise HTTPException(status_code=404, detail="Esa pregunta no está en su lista.")
    logger.info("Pregunta eliminada", extra={"evento": "pregunta_eliminada"})
    return Response(status_code=204)


@app.get(
    "/examenes",
    summary="Los exámenes del docente con clave registrada",
    response_description="Cada examen suyo con clave, sin sus respuestas, por identificador.",
    responses=_PIDE_SESION,
)
def examenes(
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDeExamenes = Depends(obtener_registro_de_examenes),
    claves: ClavesEnDisco = Depends(obtener_catalogo_de_claves),
) -> ExamenesEnRespuesta:
    """Los exámenes que tienen una clave registrada, para que la pantalla de carga los ofrezca en
    una lista y el docente no tenga que escribir el identificador de memoria: una letra mal
    escrita mandaba las hojas a un examen sin clave, y nadie lo notaba hasta ver «Sin nota».

    **No devuelve las respuestas de la clave**: para elegir el examen basta con su identificador.
    Una clave mal escrita no aparece, y una sin habilitar sí, marcada, porque sus hojas se leen sin
    nota.

    **Solo los del docente de la sesión** (ADR-0028), cada uno con su nombre y el identificador que
    le dio el sistema."""
    return ExamenesEnRespuesta(
        examenes=[
            ExamenEnRespuesta.model_validate(examen)
            for examen in examenes_del_docente(docente, registro, claves)
        ]
    )


@app.post(
    "/examenes",
    summary="Crear un examen con su nombre",
    response_description="El examen del docente con ese nombre y su identificador.",
    status_code=201,
    responses={
        **_PIDE_SESION,
        200: {"model": ExamenCreadoEnRespuesta, "description": "Ya tenía un examen con ese nombre."},
        422: {"description": "El nombre está vacío, es muy largo o no se puede leer."},
    },
)
def crear_un_examen(
    solicitud: SolicitudDeExamen,
    respuesta: Response,
    docente: str = Depends(docente_de_la_sesion),
    registro: RegistroDeExamenes = Depends(obtener_registro_de_examenes),
) -> ExamenCreadoEnRespuesta:
    """Crea un examen a nombre del docente de la sesión y le da un identificador propio, como
    `000001` (ADR-0028). El identificador es el que se usa en las demás rutas del examen.

    Dos docentes pueden usar el mismo nombre: cada uno recibe su examen. Si el docente ya tiene uno
    con ese nombre (sin distinguir mayúsculas ni espacios de más), responde 200 con ese y no crea
    otro."""
    try:
        examen, creado = crear_examen(
            solicitud.nombre, docente, datetime.now(timezone.utc), registro
        )
    except NombreDeExamenInvalido as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if creado:
        logger.info(
            "Examen creado", extra={"evento": "examen_creado", "examen": examen.examen_id}
        )
    else:
        respuesta.status_code = 200
    return ExamenCreadoEnRespuesta.model_validate(examen)


@app.get(
    "/examenes/{examen_id}/resultados",
    summary="Cómo quedó cada hoja leída de un examen",
    response_description="El último resultado de cada hoja leída, sin el código del estudiante.",
    dependencies=[Depends(examen_de_la_sesion)],
    responses={**_PIDE_SESION, **_EXAMEN_SUYO},
)
def resultados(
    examen_id: str,
    lector: LectorDeResultados = Depends(obtener_lector_de_resultados),
    revisiones: RevisionesDelProfesor = Depends(obtener_revisiones),
) -> ResultadosDelExamenEnRespuesta:
    """Las hojas del examen que el worker ya leyó, con su estado, su nota y las preguntas que
    esperan al profesor (A-02 y A-03). La pantalla de carga la consulta después de subir un lote y
    une cada resultado con su archivo por el `hoja_id`.

    Una hoja recibida que todavía no aparece sigue en la cola o leyéndose. **No devuelve el código
    del estudiante**: la pantalla de carga no lo necesita. Lee el registro en disco en un hilo
    aparte, para no frenar a las demás peticiones mientras recorre el archivo."""
    proyeccion = resultados_del_examen(examen_id, lector, revisiones)
    return ResultadosDelExamenEnRespuesta(
        examen_id=proyeccion.examen_id,
        hojas=[ResultadoDeHojaEnRespuesta.model_validate(hoja) for hoja in proyeccion.hojas],
    )


@app.get(
    "/examenes/{examen_id}/revision",
    summary="Las preguntas que esperan al profesor en un examen",
    response_description="Cada hoja en revisión, con el código del estudiante y sin la clave.",
    dependencies=[Depends(examen_de_la_sesion)],
    responses={**_PIDE_SESION, **_EXAMEN_SUYO},
)
def revision(
    examen_id: str,
    lector: LectorDeResultados = Depends(obtener_lector_de_resultados),
    revisiones: RevisionesDelProfesor = Depends(obtener_revisiones),
    recepciones: LectorDeRecepciones = Depends(obtener_lector_de_recepciones),
) -> RevisionDelExamenEnRespuesta:
    """Las hojas con preguntas que la lectura no pudo decidir, y en cada pregunta lo que se midió
    en sus burbujas y lo que el profesor ya resolvió (RF-08). Una hoja sigue apareciendo después de
    resuelta, para poder cambiar una decisión. Cada hoja lleva el nombre con que se subió y la hora
    en que llegó, para que el profesor sepa cuál es.

    **No lleva la respuesta correcta**: el profesor dice qué marcó el estudiante y el sistema decide
    si es correcto. **Sí lleva el código del estudiante**, para que el profesor sepa de quién es la
    hoja, y el nombre del archivo, que puede ser el del estudiante. Solo el docente dueño del
    examen la ve (ADR-0028)."""
    proyeccion = revision_del_examen(examen_id, lector, revisiones, recepciones)
    return RevisionDelExamenEnRespuesta(
        examen_id=proyeccion.examen_id,
        hojas=[HojaEnRevisionEnRespuesta.model_validate(hoja) for hoja in proyeccion.hojas],
    )


@app.post(
    "/examenes/{examen_id}/hojas/{hoja_id}/revision",
    summary="Guardar lo que el profesor resolvió en una hoja",
    response_description="El resultado de la hoja con la nota recalculada.",
    dependencies=[Depends(examen_de_la_sesion)],
    responses={
        **_PIDE_SESION,
        404: {
            "description": (
                "El examen no es del docente, o la hoja no está en el examen o no tiene una nota "
                "que revisar."
            )
        },
        422: {"description": "Una pregunta no estaba en revisión o viene dos veces."},
    },
)
def resolver_revision(
    examen_id: str,
    hoja_id: str,
    solicitud: SolicitudDeRevision,
    docente: str = Depends(docente_de_la_sesion),
    lector: LectorDeResultados = Depends(obtener_lector_de_resultados),
    revisiones: RevisionesDelProfesor = Depends(obtener_revisiones),
) -> ResultadoDeHojaEnRespuesta:
    """Registra lo que el profesor vio marcado en cada pregunta, con su nombre y la hora (RF-08,
    RF-10), y devuelve la hoja con la nota recalculada. La nota automática no se borra: queda en
    el registro de resultados, y esta solo se agrega encima (ADR-0018).

    Quien resolvió es el docente de la sesión (ADR-0025), no un nombre escrito a mano. Si algo no
    cuadra (una pregunta que no estaba en revisión, por ejemplo), no se guarda nada."""
    opciones: dict[int, str | None] = {}
    for resolucion in solicitud.resoluciones:
        if resolucion.numero in opciones:
            raise HTTPException(
                status_code=422, detail=f"La pregunta {resolucion.numero} viene dos veces."
            )
        opciones[resolucion.numero] = resolucion.opcion
    try:
        resolver_preguntas(
            examen_id,
            hoja_id,
            opciones,
            docente,
            datetime.now(timezone.utc),
            lector,
            revisiones,
        )
    except HojaSinNotaQueRevisar as falta:
        raise HTTPException(status_code=404, detail=str(falta)) from falta
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    hoja = next(
        hoja
        for hoja in resultados_del_examen(examen_id, lector, revisiones).hojas
        if hoja.hoja_id == hoja_id
    )
    # Sin el correo de quien resolvió: queda en el registro de revisiones, no en el log.
    logger.info(
        "Revisión guardada",
        extra={
            "evento": "revision_guardada",
            "examen": examen_id,
            "hoja": hoja_id,
            "preguntas": len(opciones),
            "nota_en_decimas": hoja.nota_en_decimas,
            "provisional": hoja.provisional,
        },
    )
    return ResultadoDeHojaEnRespuesta.model_validate(hoja)


@app.get(
    "/examenes/{examen_id}/hojas/{hoja_id}/preguntas/{numero}/recorte",
    summary="El recorte de una pregunta en revisión",
    response_class=Response,
    dependencies=[Depends(examen_de_la_sesion)],
    responses={
        **_PIDE_SESION,
        200: {"content": {"image/png": {}}, "description": "La fila de burbujas, en PNG."},
        404: {"description": "El examen no es del docente, o la pregunta no tiene recorte."},
    },
)
def recorte(
    examen_id: str,
    hoja_id: str,
    numero: int,
    lector: LectorDeResultados = Depends(obtener_lector_de_resultados),
    almacen: AlmacenDeImagenes = Depends(obtener_almacen),
) -> Response:
    """La fila de burbujas de una pregunta en revisión, recortada de la hoja al leerla. Muestra la
    fila y su número, no el código del estudiante. La ubicación sale del registro de resultados,
    nunca de la petición."""
    referencia = referencia_del_recorte(examen_id, hoja_id, numero, lector)
    if referencia is None:
        raise HTTPException(status_code=404, detail="La pregunta no tiene recorte.")
    try:
        contenido = almacen.leer(referencia)
    except (OSError, ValueError) as error:
        raise HTTPException(status_code=404, detail="La pregunta no tiene recorte.") from error
    return Response(
        content=contenido,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=300"},
    )


@app.get(
    "/examenes/{examen_id}/panel",
    summary="Las cifras del panel de un examen",
    response_description="Promedio, aprobación, marcas, notas y aciertos por pregunta.",
    responses={**_PIDE_SESION, **_EXAMEN_SUYO},
)
def panel(
    examen: Examen = Depends(examen_de_la_sesion),
    lector: LectorDeResultados = Depends(obtener_lector_de_resultados),
    revisiones: RevisionesDelProfesor = Depends(obtener_revisiones),
    recepciones: LectorDeRecepciones = Depends(obtener_lector_de_recepciones),
) -> PanelEnRespuesta:
    """Cómo le fue al grupo en el examen (RF-05), calculado con las hojas que el sistema leyó y lo
    que el profesor resolvió (ADR-0028). Las notas van en décimas. **No lleva códigos de estudiante
    ni nombres de archivo.** Un examen sin hojas leídas responde con todo en cero y sin promedio."""
    cifras = panel_del_examen(examen.examen_id, lector, revisiones, recepciones)
    return PanelEnRespuesta.model_validate(
        {
            "examen_id": examen.examen_id,
            "nombre": examen.nombre,
            "resumen": cifras.resumen,
            "marcas": cifras.marcas,
            "notas_en_decimas": list(cifras.notas_en_decimas),
            "preguntas": list(cifras.preguntas),
        },
        from_attributes=True,
    )


def _clave_en_respuesta(clave: ClaveDeRespuestas, se_puede_cambiar: bool) -> ClaveEnRespuesta:
    habilitacion = clave.habilitacion
    return ClaveEnRespuesta(
        examen_id=clave.examen_id,
        respuestas=[p.correcta for p in sorted(clave.preguntas, key=lambda p: p.numero)],
        habilitada_por=None if habilitacion is None else habilitacion.por,
        habilitada_en=None if habilitacion is None else habilitacion.en,
        se_puede_cambiar=se_puede_cambiar,
    )


def _clave_guardada(examen_id: str, claves: ClavesEnDisco) -> ClaveDeRespuestas:
    try:
        clave = claves.clave_del_examen(examen_id)
    except ClaveMalEscrita as error:
        raise HTTPException(
            status_code=404,
            detail="La clave guardada no se puede leer: vuelva a registrarla.",
        ) from error
    if clave is None:
        raise HTTPException(status_code=404, detail=f"{examen_id} no tiene una clave registrada.")
    return clave


@app.get(
    "/examenes/{examen_id}/clave",
    summary="La clave de un examen",
    response_description="Las respuestas, quién la habilitó y si todavía se puede cambiar.",
    dependencies=[Depends(examen_de_la_sesion)],
    responses={
        **_PIDE_SESION,
        404: {"description": "El examen no es del docente o no tiene una clave registrada."},
    },
)
def clave(
    examen_id: str,
    claves: ClavesEnDisco = Depends(obtener_registro_de_claves),
    lector: LectorDeResultados = Depends(obtener_lector_de_resultados),
) -> ClaveEnRespuesta:
    """La clave de un examen para el docente que la registra (A-04, ADR-0026). Pide sesión: es la
    única ruta que publica las respuestas correctas, y solo a quien entró."""
    return _clave_en_respuesta(
        _clave_guardada(examen_id, claves), clave_se_puede_cambiar(examen_id, lector)
    )


@app.put(
    "/examenes/{examen_id}/clave",
    summary="Registrar la clave de un examen",
    response_description="La clave guardada, sin habilitar.",
    dependencies=[Depends(examen_de_la_sesion)],
    responses={
        **_PIDE_SESION,
        **_EXAMEN_SUYO,
        409: {"description": "Ya hay hojas del examen calificadas con la clave: no se cambia."},
        422: {"description": "La clave no cabe en la hoja o el identificador no sirve."},
    },
)
def registrar_la_clave(
    examen_id: str,
    solicitud: SolicitudDeClave,
    claves: ClavesEnDisco = Depends(obtener_registro_de_claves),
    lector: LectorDeResultados = Depends(obtener_lector_de_resultados),
) -> ClaveEnRespuesta:
    """Guarda las respuestas correctas del examen (A-04, ADR-0026), de 1 a 40, cada una entre A y
    D, todas con peso 1. Queda **sin habilitar**, también si reemplaza a una habilitada: la
    habilitación certifica unas respuestas concretas (RF-07).

    Se puede cambiar mientras ninguna hoja del examen tenga nota. Después responde 409: las notas
    no se recalculan solas, y quedarían hojas calificadas con dos claves distintas."""
    try:
        guardada = registrar_clave(examen_id, solicitud.respuestas, claves, lector)
    except ClaveInvalida as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ClaveYaUsada as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    logger.info(
        "Clave registrada",
        extra={
            "evento": "clave_registrada",
            "examen": examen_id,
            "preguntas": len(guardada.preguntas),
        },
    )
    return _clave_en_respuesta(guardada, se_puede_cambiar=True)


@app.post(
    "/examenes/{examen_id}/clave/habilitacion",
    summary="Habilitar la clave de un examen",
    response_description="La clave habilitada, con quién y cuándo.",
    dependencies=[Depends(examen_de_la_sesion)],
    responses={
        **_PIDE_SESION,
        404: {"description": "El examen no es del docente o no tiene una clave registrada."},
    },
)
def habilitar_la_clave(
    examen_id: str,
    docente: str = Depends(docente_de_la_sesion),
    claves: ClavesEnDisco = Depends(obtener_registro_de_claves),
    lector: LectorDeResultados = Depends(obtener_lector_de_resultados),
) -> ClaveEnRespuesta:
    """Habilita la clave a nombre del docente de la sesión y con la hora (RF-07, ADR-0026). Desde
    ahí, las hojas que se lean del examen reciben nota; las que se leyeron antes, no. Si ya estaba
    habilitada, queda como estaba."""
    _clave_guardada(examen_id, claves)
    try:
        habilitada = habilitar_clave(examen_id, docente, datetime.now(timezone.utc), claves)
    except ExamenSinClave as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    # Sin el correo de quien la habilitó: queda en la clave, no en el log.
    logger.info("Clave habilitada", extra={"evento": "clave_habilitada", "examen": examen_id})
    return _clave_en_respuesta(habilitada, clave_se_puede_cambiar(examen_id, lector))


@app.get(
    "/metricas",
    summary="Estado de los presupuestos del proveedor de LLM y de carga, y de la caché",
    response_description="Lo usado en cada ventana y lo admitido y cortado desde el arranque.",
)
def metricas(
    presupuesto: PresupuestoDeSolicitudes = Depends(obtener_presupuesto),
    cache: CacheDePropuestas = Depends(obtener_cache),
    presupuesto_de_carga: PresupuestoDeCarga = Depends(obtener_presupuesto_de_carga),
) -> RespuestaDeMetricas:
    """La métrica de EC-09 consultable en vivo (ADR-0015).

    Dice cuántas solicitudes al proveedor caben todavía y cuántas se cortaron con 429, sin
    revisar el registro. Solo publica cuentas, ningún dato de un profesor ni de una pregunta, y no
    toca la red ni el disco, así que responde aunque el proveedor esté caído. Desde ADR-0019
    publica también los aciertos, fallos y entradas de la caché de propuestas, y desde ADR-0022,
    los bytes cargados en las últimas 24 horas y los lotes admitidos y cortados."""
    return RespuestaDeMetricas(
        presupuesto_de_distractores=EstadoDelPresupuestoEnRespuesta.model_validate(
            presupuesto.estado()
        ),
        cache_de_distractores=EstadoDeLaCacheEnRespuesta.model_validate(cache.estado()),
        presupuesto_de_carga=EstadoDelPresupuestoDeCargaEnRespuesta.model_validate(
            presupuesto_de_carga.estado()
        ),
    )
