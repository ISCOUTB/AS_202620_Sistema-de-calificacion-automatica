# Diagramas C4 — QuantIA

Este documento es la **fuente única de los diagramas C4** del proyecto. Los diagramas se
escriben como código (Mermaid) para que se revisen en el pull request junto al resto de los
cambios y no se desincronicen en silencio.

| | |
|---|---|
| **Sistema** | QuantIA, sistema de calificación de exámenes de opción múltiple mediante OMR ([ADR-0008](../adr/0008-renombrar-el-sistema-a-quantia.md)) |
| **Última actualización** | 2026-11-29 (entrega final: ADR-0031 a ADR-0034) |
| **Niveles completos** | Nivel 1 (Contexto), Nivel 2 (Contenedores) y Nivel 3 (Componentes) |
| **Notación** | C4 model — [c4model.com](https://c4model.com) · Renderizado con Mermaid `flowchart` |
| **Documentos relacionados** | [`../arc42/arc42-template-ES.md`](../arc42/arc42-template-ES.md) · [`../adr/`](../adr/) · [`../aspectos.md`](../aspectos.md) |
| **Componente generativo (S9)** | Proveedor de LLM: Groq, con `openai/gpt-oss-120b`, sistema externo ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)). En el [Nivel 2, relación 8](#relaciones-1): HTTPS · JSON, chat compatible con OpenAI, clave en `LLM_API_KEY`, 20 s de espera sin reintentos y 503 si falla. Costo: US$0 en la capa gratuita, sin tarjeta; US$0,0004 por solicitud al precio de pago ([evaluación](../evidencia/evaluacion-distractores.md)) |
| **Escenario del segundo corte** | Límite de costo ([EC-09](../arc42/arc42-template-ES.md#ec-09), [ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)): la relación 8 del Nivel 2 pasa por un presupuesto de 6 solicitudes por minuto y 150 por día, y lo que no cabe se responde con 429 sin salir a la red. En el Nivel 3, `GeneradorConPresupuesto` dentro de `autoria` y la ruta `GET /metricas` en `api` (relación 12) |
| **Taller de mensajería** | La relación 5 del Nivel 2 pasa a entregar al menos una vez: el worker toma con `BLMOVE` a una lista en curso y confirma al terminar, con reintentos y lista de fallidos en el mismo Redis ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)). El mensaje tiene contrato versionado ([`trabajo-v1.schema.json`](../contrato/trabajo-v1.schema.json)), y la relación 7 empieza a existir: el worker abre la imagen |
| **Consistencia y caché** | La relación 8 del Nivel 2 deja de ocurrir cuando la misma pregunta ya se pidió: la responde una caché de 24 h en la aplicación web ([ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md)). En el Nivel 3, `GeneradorConCache` dentro de `autoria` (relaciones 11 y 12), y `ingesta` acuña la identidad de cada hoja, distinta de la de su trabajo ([ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md), relación 3). Tabla de garantías en [`consistencia-y-cache.md`](../evidencia/consistencia-y-cache.md) |
| **Modelo de amenazas (S13)** | STRIDE sobre los elementos y las relaciones del Nivel 2 ([modelo de amenazas](../evidencia/modelo-de-amenazas.md)). La primera, AM-01, es la relación 1 llenando el almacén, en el disco que comparten los equipos del servidor: la cierra un presupuesto de carga de 250 hojas por lote y 256 MB por día, más un tope de 100 MB por petición, con 413 o 429 y sin que entre ninguna hoja ([ADR-0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md)). En el Nivel 3, `PresupuestoDeCarga` dentro de `ingesta` y el tope del cuerpo en `api` |
| **Entrega final (corte final)** | La relación 4 del Nivel 2 gana un camino de vuelta: la aplicación web reencola cada minuto lo que quedó `pendiente_de_encolar` en la bitácora ([ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md)); en el Nivel 3, relación 16. La relación 1 viaja comprimida en las dos direcciones que pesan, el sitio y las respuestas JSON ([ADR-0034](../adr/0034-comprimir-lo-que-mandan-el-sitio-y-la-api.md)), y `GET /health` dice qué commit sirve la aplicación web ([ADR-0033](../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md)). La recuperación de las relaciones 4 y 5 ante una interrupción está medida en [`recuperacion-ante-interrupcion.md`](../evidencia/recuperacion-ante-interrupcion.md), y la huella de la aplicación web, en [`huella-web-y-api.md`](../evidencia/huella-web-y-api.md) |
| **Lectura y calificación (A-02, A-03)** | La relación 7 del Nivel 2 queda construida: el worker lee la hoja con OpenCV, busca la clave del examen, la califica y guarda el resultado y los recortes en el almacén, por puertos de `infraestructura` ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). La relación 3 suma la lectura de las notas y la escritura de lo que resuelve el docente (RF-08). En el Nivel 3, `omr`, `calificacion` y `dashboard` pasan a componentes con código, y `calificacion` corre en los dos contenedores. La base de datos sigue prevista: hasta R-06 los resultados son un archivo en el almacén |

---

## Nivel 1 · Diagrama de Contexto del Sistema

**Tipo de diagrama:** C4 Nivel 1 — Contexto del Sistema
**Ámbito:** QuantIA
**Fecha:** 2026-08-29
**Audiencia:** cualquier persona, técnica o no

El diagrama representa QuantIA **como una caja negra**, junto a sus
usuarios y a los sistemas externos con los que interactúa. No muestra nada de su estructura
interna: eso corresponde al Nivel 2.

```mermaid
---
title: "C4 Nivel 1 · Contexto — QuantIA (2026-08-29)"
---
flowchart TB
    profesor["<b>Profesor / TA</b>
    [Persona]

    Gestión."]

    sistema["<b>QuantIA</b>
    [Sistema de software]

    Procesa las hojas escaneadas,
    califica contra la clave y presenta
    los resultados."]

    llm["<b>Proveedor de LLM · Groq</b>
    [Sistema externo]"]

    profesor -->|"Registra exámenes y sube escaneos
    <b>[HTTPS · Web UI]</b>"| sistema
    sistema -->|"Devuelve notas y alertas
    <b>[HTTPS · HTML/JSON]</b>"| profesor
    sistema -->|"Pide distractores (opcional)
    <b>[HTTPS · JSON]</b>"| llm

    classDef person fill:#08427B,stroke:#073B6F,color:#ffffff
    classDef system fill:#1168BD,stroke:#3379B7,color:#ffffff
    classDef external fill:#999999,stroke:#6B6B6B,color:#ffffff,stroke-dasharray: 5 5

    class profesor person
    class sistema system
    class llm external
```

### Leyenda

| Símbolo | Significado |
|---|---|
| Caja azul oscuro | **Persona.** Usuario humano del sistema. |
| Caja azul | **Sistema en alcance.** El sistema que estamos diseñando. |
| Caja gris con borde punteado | **Sistema externo.** Fuera de nuestro control; lo consumimos pero no lo construimos. |
| Flecha continua | Relación confirmada. La etiqueta indica **propósito** y, en negrita, **tecnología**. |
| Flecha punteada | Relación **prevista pero no confirmada**, sujeta a una decisión pendiente. |

### Elementos del contexto

| Elemento | Tipo | Descripción |
|---|---|---|
| **Profesor / TA** | Persona | Docente autorizado que registra los bancos de preguntas y la clave, sube los escaneos de las hojas de respuesta, resuelve las marcas ambiguas y consulta los resultados. Es el **único** usuario humano del sistema (restricción RNF-05). |
| **QuantIA** | Sistema en alcance | Recibe el banco de preguntas y la clave que registra el profesor, procesa las hojas escaneadas mediante reconocimiento óptico de marcas, calcula las calificaciones y las presenta en un dashboard interactivo. |
| **Proveedor de LLM** | Sistema externo *(opcional)* | Groq, con el modelo `openai/gpt-oss-120b` ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)). Servicio de modelo de lenguaje que el profesor puede invocar en la **fase de autoría** para que le proponga distractores diagnósticos (RF-11). No participa en la calificación, y el sistema opera completo sin invocarlo nunca. Su salida nunca se acepta sola: el profesor decide qué acepta y habilita el examen (RF-07). |

### Relaciones

| # | Origen → Destino | Propósito | Tecnología |
|---|---|---|---|
| 1 | Profesor / TA → Sistema | Registra el banco de preguntas y la clave, habilita el examen, sube las hojas escaneadas, gestiona sus cursos y resuelve las marcas ambiguas. | HTTPS · Web UI |
| 2 | Sistema → Profesor / TA | Presenta notas, estadísticas por pregunta y alertas de revisión manual. | HTTPS · HTML/JSON |
| 3 | Sistema → Proveedor de LLM *(opcional)* | Solicita distractores diagnósticos para una pregunta, a petición del profesor. | HTTPS · JSON, con el protocolo de chat compatible con OpenAI ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)) |

---

### Notas de modelado

Estas notas explican **por qué** ciertos elementos aparecen o no aparecen, que es donde se
concentran los errores más comunes de un diagrama de Nivel 1.

**Por qué la base de datos no está aquí.** Es interna al sistema: la operamos y desplegamos
nosotros, no tiene vida propia fuera del proyecto y nadie más la consume. Aparecerá como
contenedor en el Nivel 2, no como sistema externo en el Nivel 1.

**Por qué la hoja de respuestas física no está aquí.** Un documento en papel no es ni una
persona ni un sistema de software: es el **artefacto de entrada** que el docente digitaliza y
carga. Quien se comunica con el sistema es el docente; la hoja escaneada es el *contenido* de
esa comunicación, y por eso viaja en la etiqueta de la flecha 1, no en un nodo propio. El
escáner tampoco aparece: es una herramienta ofimática ajena al sistema, cuya salida el docente
sube manualmente.

**Por qué el estudiante no está aquí.** El estudiante rellena la hoja, pero no interactúa con
el sistema ni tiene cuenta en él (RNF-05). Es un stakeholder afectado —está registrado como
tal en la sección 1.3 del [arc42](../arc42/arc42-template-ES.md)— pero no un actor del diagrama de contexto.

**Por qué la flecha hacia el proveedor de LLM ya es continua.** Hasta la S9 iba punteada por
dos razones: su uso es opcional (RF-11) y no estaba decidido cómo se consume el modelo (riesgo
R-02). [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md) cerró la segunda: una API alojada, Groq, llamada desde `autoria` por un
adaptador propio. Con eso el nodo se confirma como sistema externo y la flecha 3 pasa a
continua, como esta misma nota anticipaba. Que el uso siga siendo opcional lo dice la etiqueta
de la flecha, y sus modos de fallo (20 s de espera, sin reintentos, 503 con el motivo) están en
ADR-0013.

Se dibuja en lugar de omitirlo porque el sistema sí ofrece esa capacidad, aunque no dependa de
ella: omitirlo daría a entender que la función no existe. Desde [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md)
el LLM ya no es un componente obligatorio de RNF-01, sino una capacidad de apoyo, y la palabra
«opcional» en la flecha 3 es lo que comunica esa diferencia.

**Por qué las etiquetas de las flechas son cortas.** Cada una nombra el propósito en unas pocas
palabras y la tecnología entre corchetes, que es lo que pide la notación. La descripción completa
de cada relación —incluida la revisión de marcas ambiguas, que la flecha 1 no alcanza a
nombrar— está en la tabla de relaciones de arriba. El diagrama se lee de un vistazo; la tabla se
lee cuando hace falta el detalle.

**Ausencia deliberada de otros sistemas externos.** No hay integración con el sistema académico
institucional ni con ningún servicio de autenticación externo: la autenticación es propia del
sistema (RF-09). Los actores y sistemas externos de este diagrama se corresponden uno a uno con
los socios de comunicación de la sección 3.1 del arc42.

**Qué no cruza la frontera hacia el LLM.** Por RNF-13, la flecha 3 transporta únicamente
especificaciones de preguntas matemáticas: ningún nombre, calificación ni hoja escaneada sale
hacia el proveedor externo. Es una restricción legal con forma de decisión de diseño, y este
diagrama es donde se hace visible. Si en el futuro se integrara la publicación automática de notas, ese sistema
académico entraría aquí como sistema externo con su propia flecha etiquetada.

---
---

## Nivel 2 · Diagrama de Contenedores

**Tipo de diagrama:** C4 Nivel 2 — Contenedores  
**Ámbito:** QuantIA  
**Fecha:** 2026-08-29  
**Audiencia:** equipo de desarrollo y personas con conocimiento técnico

El diagrama representa la estructura interna de **QuantIA** mediante sus principales contenedores. A diferencia del Nivel 1, donde QuantIA se representa como una caja negra, este nivel muestra las unidades principales que componen el sistema y las relaciones entre ellas.

El diseño está condicionado por [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md), que establece un procesamiento asíncrono. La aplicación web recibe las operaciones del profesor y coordina el procesamiento mediante una cola de trabajos. El procesamiento de las hojas escaneadas, el reconocimiento óptico de marcas y el cálculo de las calificaciones se ejecutan en un worker independiente.

Los contenedores son cinco: **aplicación web**, **worker de procesamiento**, **cola de trabajos**, **base de datos** y **almacén de imágenes**. Qué relaciones entre ellos están construidas y cuáles previstas lo dice la columna *Estado* de la tabla de relaciones.

```mermaid
---
title: "C4 Nivel 2 · Contenedores — QuantIA (2026-11-29)"
---
flowchart TB
    profesor["<b>Profesor / TA</b>
    [Persona]

    Gestión."]

    subgraph sistema_omr["<b>QuantIA</b>"]

        web["<b>Aplicación web</b>
        [Contenedor]

        Gestiona la autenticación, cursos,
        preguntas, exámenes, carga de escaneos
        y consulta de resultados."]

        cola["<b>Cola de trabajos</b>
        [Contenedor]

        Gestiona los trabajos pendientes
        de procesamiento asíncrono."]

        worker["<b>Worker de procesamiento</b>
        [Contenedor]

        Procesa los escaneos, realiza el OMR,
        calcula las calificaciones y genera
        alertas de revisión."]

        db["<b>Base de datos</b>
        [Contenedor]

        Almacena usuarios, cursos, preguntas,
        claves, exámenes y resultados."]

        imagenes["<b>Almacén de imágenes</b>
        [Contenedor]

        Almacena las hojas de respuesta
        escaneadas y archivos asociados."]
    end

    llm["<b>Proveedor de LLM · Groq</b>
    [Sistema externo]

    openai/gpt-oss-120b.
    US$0 en la capa gratuita."]

    profesor -->|"Gestiona y consulta
    <b>[HTTPS · JSON con gzip · multipart/form-data en la carga]</b>"| web

    web -->|"Escribe la bitácora, las revisiones
    y los exámenes; lee los resultados
    <b>[SQL · PostgreSQL]</b>"| db

    web -->|"Almacena escaneos y revisiones,
    lee notas y recortes
    <b>[Llamada en proceso · puertos del almacén]</b>"| imagenes

    web -->|"Crea trabajos de procesamiento;
    reencola lo pendiente cada 60 s
    <b>[Redis · RPUSH · JSON]</b>"| cola

    cola -->|"Entrega trabajos pendientes,
    al menos una vez
    <b>[Redis · BLMOVE a en-curso · JSON]</b>"| worker

    worker -->|"Escribe los resultados
    <b>[SQL · PostgreSQL]</b>"| db

    worker -->|"Lee la hoja y la clave,
    guarda el resultado y los recortes
    <b>[Llamada en proceso · puertos del almacén]</b>"| imagenes

    web -->|"Solicita distractores (opcional)
    <b>[HTTPS · JSON · chat compatible con OpenAI]</b>"| llm

    classDef person fill:#08427B,stroke:#073B6F,color:#ffffff
    classDef container fill:#1168BD,stroke:#3379B7,color:#ffffff
    classDef external fill:#999999,stroke:#6B6B6B,color:#ffffff,stroke-dasharray: 5 5

    class profesor person
    class web,cola,worker,db,imagenes container
    class llm external
```

### Leyenda

| Símbolo | Significado |
|---|---|
| Caja azul oscuro | **Persona.** Usuario humano del sistema. |
| Caja azul | **Contenedor.** Unidad principal de software o infraestructura que forma parte del sistema. |
| Caja gris con borde punteado | **Sistema externo.** Fuera de nuestro control; lo consumimos pero no lo construimos. |
| Flecha continua | Relación **construida**. La etiqueta indica **propósito** y, en negrita, **protocolo y formato**. |
| Flecha punteada | Relación **prevista**: o bien sujeta a una decisión pendiente, o bien decidida pero todavía no construida. La columna *Estado* de la tabla de Relaciones dice cuál de las dos y de qué depende. |

### Elementos del Nivel 2

| Elemento | Tipo | Descripción |
|---|---|---|
| **Aplicación web** | Contenedor | Interfaz principal de QuantIA para el profesor. Gestiona la autenticación, los cursos, los bancos de preguntas, los exámenes, la carga de hojas escaneadas y la consulta de resultados. También inicia los trabajos de procesamiento y, opcionalmente, solicita distractores al proveedor de LLM. |
| **Worker de procesamiento** | Contenedor | Ejecuta de forma asíncrona el procesamiento de las hojas escaneadas. Realiza el reconocimiento óptico de marcas (OMR), calcula las calificaciones y genera alertas para los casos que requieren revisión manual. |
| **Cola de trabajos** | Contenedor | Mantiene los trabajos de procesamiento pendientes y permite desacoplar la aplicación web del procesamiento OMR. |
| **Base de datos** | Contenedor | Almacena la información estructurada de QuantIA, incluyendo usuarios, cursos, preguntas, claves de respuesta, exámenes y resultados de las calificaciones. |
| **Almacén de imágenes** | Contenedor | Conserva las hojas de respuesta escaneadas y los archivos necesarios para su procesamiento. |
| **Proveedor de LLM** | Sistema externo *(opcional)* | Groq, con el modelo `openai/gpt-oss-120b` ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)). Servicio externo utilizado durante la fase de autoría para proponer distractores diagnósticos. No participa en el procesamiento OMR ni en el cálculo de las calificaciones. **Costo:** US$0 en la capa gratuita, sin tarjeta; US$0,0004 por solicitud al precio de pago ([evaluación](../evidencia/evaluacion-distractores.md)). |

### Relaciones

| # | Origen → Destino | Propósito | Protocolo y formato | Estado |
|---|---|---|---|---|
| 1 | Profesor / TA → Aplicación web | Gestiona cursos, bancos de preguntas, exámenes, escaneos y consulta resultados. | HTTPS · frontend Flutter compilado a web · respuestas en JSON; la carga de hojas viaja como `multipart/form-data`. Descrita campo por campo en [`../contrato/openapi.json`](../contrato/openapi.json). | **Construido**. Desde [ADR-0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md), un lote que no cabe en el presupuesto de carga, o una petición de más de 100 MB, se responde con 413 o 429 sin que entre ninguna hoja (amenaza AM-01). Desde [ADR-0034](../adr/0034-comprimir-lo-que-mandan-el-sitio-y-la-api.md), el sitio y las respuestas JSON de más de 1 KB viajan con gzip, y desde [ADR-0033](../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md), `GET /health` dice qué commit responde |
| 2 | Aplicación web → Base de datos | Consulta y persiste la información estructurada de QuantIA. | SQL sobre PostgreSQL | **Construido** desde [ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md): la bitácora de recepción y las revisiones se escriben ahí, y los resultados se leen de ahí. |
| 3 | Aplicación web → Almacén de imágenes | Almacena las hojas de respuesta escaneadas. Desde A-03, también lee el registro de resultados y los recortes, lista las claves y escribe lo que resuelve el docente. | Llamada en proceso al puerto `AlmacenDeImagenes`, no una API de objetos. El adaptador actual escribe los bytes en un volumen local. Desde A-03, también por `LectorDeResultados`, `CatalogoDeClaves` y el registro de revisiones, del que la aplicación web es el único escritor: archivos de solo agregado en el mismo volumen ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). | **Construido**, con adaptadores provisionales (riesgo R-06). |
| 4 | Aplicación web → Cola de trabajos | Crea los trabajos que deben ser procesados de forma asíncrona. | Redis · `RPUSH` sobre una lista · JSON con la forma `{"id": ..., "payload": {...}}`; desde la S11, la aplicación web espera a Redis 2 s para conectar y 2 s para responder, sin reintentos del cliente ([ADR-0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md)) | **Construido**. Si la cola no responde o responde tarde, la hoja queda `pendiente_de_encolar` en la bitácora (ADR-0006). **Desde [ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md)**, la aplicación web vuelve a publicar cada 60 s, con su mismo `trabajo_id`, lo que la bitácora tiene sin encolar: antes nadie lo hacía y esas hojas no se calificaban ([medición](../evidencia/recuperacion-ante-interrupcion.md)) |
| 5 | Cola de trabajos → Worker de procesamiento | Entrega los trabajos pendientes para su procesamiento. | Redis · `BLPOP`, bloqueante con timeout de 5 s · el mismo JSON; desde la S11, el worker espera 10 s al socket y procesa cada `id` una sola vez, con `SET trabajo-visto:<id> NX EX` ([ADR-0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md)). Desde el taller de mensajería, `BLMOVE` a `procesamiento:en-curso` con acuse (`LREM`) al terminar, reintentos en `procesamiento:reintentos` (5, 10 y 20 s) y `procesamiento:fallidos`; mensaje con contrato versionado, [`trabajo-v1.schema.json`](../contrato/trabajo-v1.schema.json) ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)) | **Construido**. Sin acuse de recibo: un worker que muere después del `BLPOP` pierde el trabajo (R-22). **Desde ADR-0020, al menos una vez**: lo que queda en curso vuelve a la cola al arrancar (R-22 cerrado) |
| 6 | Worker de procesamiento → Base de datos | Consulta información necesaria y persiste las calificaciones y resultados del procesamiento. | SQL sobre PostgreSQL | **Construido** desde ADR-0027: el worker guarda ahí cada resultado. Las imágenes y las claves siguen en el almacén (relación 7). |
| 7 | Worker de procesamiento → Almacén de imágenes | Recupera las hojas escaneadas que debe procesar. Desde A-02 y A-03, lee también la clave del examen y guarda el resultado de cada hoja y el recorte de cada pregunta dudosa. | Llamada en proceso: `AlmacenDeImagenes.leer` y `guardar` (los recortes, en PNG), `FuenteDeClaves` (un JSON por examen) y `RegistroDeResultados` (un archivo de solo agregado con `fsync` por línea, del que el worker es el único escritor) | **Construido.** Desde ADR-0020 el worker abre la imagen, y si no se puede leer, reintenta y termina en la lista de fallidos. Desde [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md) la lee y la califica: una hoja que no se puede leer queda `ILEGIBLE` con su motivo, sin reintento |
| 8 | Aplicación web → Proveedor de LLM *(opcional)* | Solicita distractores diagnósticos para una pregunta durante la autoría. | HTTPS · JSON · `POST /chat/completions` compatible con OpenAI; clave en la variable de entorno `LLM_API_KEY`; 20 s de espera, sin reintentos; a lo sumo 6 solicitudes por minuto y 150 por día ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)) | **Construido** ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)). Opcional: sin clave o con el proveedor caído, la ruta `/distractores` responde 503; sin cupo en el presupuesto, 429 sin llegar a esta relación. Desde [ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md), la misma pregunta pedida otra vez en menos de 24 horas sale de la caché de la aplicación web, y tampoco llega a esta relación |

---

### Notas de modelado

Estas notas explican **por qué** se han separado los diferentes contenedores y cómo se relacionan con las decisiones arquitectónicas establecidas para QuantIA.

**Por qué la aplicación web y el worker están separados.** El procesamiento de las hojas de respuesta puede requerir operaciones de reconocimiento de imágenes y cálculo que no deben bloquear la interacción del profesor. Por esta razón, la aplicación web recibe la solicitud y delega el procesamiento al worker mediante la cola de trabajos, siguiendo la decisión establecida en [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md).

**Por qué existe una cola de trabajos.** La cola permite implementar el procesamiento asíncrono. Cuando el profesor carga las hojas escaneadas, la aplicación web crea un trabajo y lo coloca en la cola. El worker toma posteriormente ese trabajo, lee la hoja y la califica. De esta manera, la aplicación web puede continuar atendiendo otras solicitudes mientras se procesa el examen.

**Por qué el almacén de imágenes está separado de la base de datos.** Las hojas de respuesta escaneadas son archivos binarios y no forman parte de la información estructurada de QuantIA. Por ello, se almacenan en un contenedor de almacenamiento independiente. La base de datos está prevista para conservar la información estructurada y las referencias necesarias para relacionar cada archivo con su examen correspondiente.

**Por qué la base de datos aparece como contenedor.** La base de datos forma parte de la infraestructura necesaria para operar QuantIA y está prevista para ser utilizada directamente por los contenedores de la aplicación web y del worker. Desde [ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md) tiene esquema y lo usan la aplicación web y el worker, detrás de los mismos puertos que antes escribían en el almacén. En el Nivel 1 permanece oculta porque es una parte interna del sistema; en este nivel se muestra para explicar cómo se persistirá la información.

**Por qué el profesor interactúa únicamente con la aplicación web.** El profesor es el único usuario humano de QuantIA (RNF-05). No interactúa directamente con la base de datos, la cola, el worker ni el almacén de imágenes. La aplicación web actúa como punto de entrada para sus operaciones.

**Por qué el worker accede directamente al almacén de imágenes.** El worker necesita recuperar las hojas escaneadas para realizar el procesamiento OMR. La aplicación web se encarga de registrar la carga y almacenar el archivo, mientras que el worker lo recupera cuando consume el trabajo correspondiente. Desde A-02 la relación está construida: el worker lee la hoja, busca la clave del examen en el mismo almacén y deja ahí el resultado y los recortes.

**Cómo el worker llegó a escribir en la base de datos.** Los resultados se guardaban en un registro de solo agregado en el almacén, detrás de un puerto, con el worker como único escritor ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). [ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md) agregó un adaptador de Postgres a ese mismo puerto, y con `DATABASE_URL` la relación 6 quedó construida sin cambiar el worker ni `calificacion`.

**Por qué los registros de resultados y de revisiones no son contenedores.** Son archivos en el volumen del almacén de imágenes, leídos y escritos por llamadas en proceso a puertos de `infraestructura`, igual que la bitácora de recepción: no se despliegan aparte ni tienen protocolo propio. Por eso aparecen en las relaciones 3 y 7 y no como cajas.

**Por qué el proveedor de LLM se conecta con la aplicación web.** El LLM únicamente participa en la fase de autoría, cuando el profesor solicita propuestas de distractores diagnósticos (RF-11). No participa en el flujo de procesamiento de las hojas ni en el cálculo de las calificaciones. Por ello, la interacción se realiza desde la aplicación web.

**Por qué la relación con el proveedor de LLM ya es continua.** [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md) decidió consumir una API alojada (Groq), así que el proveedor sigue siendo un sistema externo y la relación 8 está construida: la aplicación web lo llama desde el adaptador de `autoria`. Sigue siendo opcional (RF-11): sin clave, o con el proveedor caído o lento, la ruta responde 503 y el resto de la aplicación no se entera.

**Por qué el presupuesto no es un contenedor ni cambia la relación 8.** Desde el segundo corte, cada
solicitud al proveedor pasa antes por un presupuesto (ADR-0015), pero ese presupuesto es una parte
del código de la aplicación web, en la memoria de su proceso: no se despliega aparte, no tiene
protocolo propio y no guarda nada fuera del proceso. Por eso no aparece como contenedor, y la
relación 8 conserva su protocolo; lo que cambia es cuántas veces por minuto puede ocurrir, que se
anota en su columna de protocolo y formato. Se ve como componente en el Nivel 3.

**Por qué la caché de propuestas no es un contenedor ni cambia la relación 8.** Desde
[ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md), las propuestas que devuelve el proveedor se guardan 24 horas, por pregunta, en la
memoria del proceso de la aplicación web, igual que el presupuesto. No se despliega aparte ni tiene
protocolo propio, así que no es un contenedor. La relación 8 conserva su protocolo; lo que cambia
es que una pregunta repetida ya no la recorre. Si algún día la caché pasa a Redis (R-27), seguirá
sin ser un contenedor nuevo: sería un uso más del contenedor «Cola de trabajos», que entonces habría
que renombrar a algo como «Redis».

**Por qué la cola tiene dos esperas y una marca, y nada de eso es un contenedor.** Desde la S11
([ADR-0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md)), la aplicación web y el worker esperan a la cola tiempos distintos: la aplicación web, 2 s,
porque un lote de 200 hojas tiene que confirmarse en 10 s aunque Redis esté lento (EC-07); el
worker, 10 s, porque su `BLPOP` bloquea 5 s en el servidor. Y el worker deja en la misma cola una
marca por trabajo para no procesarlo dos veces. Las dos cosas son parámetros y claves de las
relaciones 4 y 5, no piezas desplegadas aparte, así que se anotan en su columna de protocolo. Los
modos de fallo de cada relación están en [`modos-de-fallo.md`](../evidencia/modos-de-fallo.md).

**Por qué las listas en curso, de reintentos y de fallidos tampoco son contenedores.** Desde el
taller de mensajería ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)) la cola son cuatro claves del mismo Redis:
`procesamiento`, `procesamiento:en-curso`, `procesamiento:reintentos` y `procesamiento:fallidos`.
Siguen siendo el contenedor «Cola de trabajos»: el mismo servicio, el mismo protocolo, la misma
relación 5. Lo que cambia es cómo se recorre esa relación, que pasa de «como mucho una vez» a «al
menos una vez», y eso se anota en su columna de protocolo. La alternativa de un broker aparte
(RabbitMQ o Kafka), que sí sería un contenedor nuevo, se descartó en el ADR.

**Qué información se envía al LLM.** De acuerdo con RNF-13, la interacción con el proveedor de LLM se limita a especificaciones de preguntas matemáticas necesarias para generar distractores. No deben enviarse nombres de estudiantes, calificaciones ni hojas escaneadas. Lo verifica [`test_proveedor_llm.py`](../../backend/tests/test_proveedor_llm.py), que compara el cuerpo entero de la solicitud.

**Por qué no aparece el sistema académico institucional.** Actualmente no existe una integración con el sistema académico institucional. QuantIA presenta los resultados directamente al profesor, por lo que no se incorpora un contenedor o sistema externo adicional en este nivel.

**Por qué no aparece el estudiante.** El estudiante no interactúa directamente con QuantIA ni dispone de una cuenta (RNF-05). Su participación consiste en completar la hoja física de respuestas, que posteriormente es escaneada y cargada por el profesor.

**Por qué no aparece el escáner.** El escáner es una herramienta externa utilizada para digitalizar la hoja física. Su resultado es un archivo que el profesor carga en QuantIA, por lo que no constituye un contenedor ni un sistema con el que QuantIA mantenga una integración propia.

**Procesamiento asíncrono.** El flujo principal es el siguiente. **Desde A-02 y A-03 están construidos todos los pasos**, con dos salvedades: en el paso 8 los resultados van al registro del almacén y no a la base de datos (R-06), y del paso 9 faltan las estadísticas del Panel.

1. El profesor carga las hojas escaneadas mediante la aplicación web.
2. La aplicación web almacena las hojas en el almacén de imágenes.
3. La aplicación web crea un trabajo de procesamiento.
4. La cola conserva el trabajo hasta que un worker pueda procesarlo.
5. El worker consume el trabajo y recupera las hojas escaneadas.
6. El worker realiza el reconocimiento óptico de marcas (OMR).
7. El worker calcula las calificaciones utilizando la clave registrada.
8. El worker almacena los resultados (hoy, en el registro de resultados del almacén).
9. El profesor consulta las notas y las alertas mediante la aplicación web.
10. Cuando corresponde, el profesor resuelve manualmente las marcas ambiguas desde la aplicación web.


## Nivel 3 · Diagrama de Componentes

**Tipo de diagrama:** C4 Nivel 3 · Componentes
**Ámbito:** interior de los contenedores Aplicación web y Worker de procesamiento
**Fecha:** 2026-09-22
**Audiencia:** equipo de desarrollo

Los componentes son los siete módulos del backend que fija
[ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md) (`autoria`, `ingesta`, `omr`,
`calificacion`, `dashboard`, `identidad` e `infraestructura`) más los dos puntos de entrada que no
son dominio: `api`, que traduce HTTP a llamadas de módulo, y `worker`, que consume la cola. Este
nivel se dibuja contra el código de hoy, con la misma convención del Nivel 2: flecha continua para
lo construido y punteada para lo previsto. La tabla de elementos dice el estado de cada componente.

Hoy tienen código el aspecto A-01, en `ingesta` e `infraestructura`; el A-06, en `autoria`, que
desde el segundo corte incluye el presupuesto del proveedor de LLM (ADR-0015); y desde el 6-nov,
A-02 y A-03, en `omr`, `calificacion` y `dashboard`
([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)).
Desde [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md), `identidad` tiene la autenticación: las contraseñas, el token
de la sesión y la lista de docentes. Los roles y el aislamiento por curso siguen sin código.

### Reparto de módulos por contenedor

| Contenedor | Componentes | Por qué |
|---|---|---|
| Aplicación web (servicio `api`) | `api`, `ingesta`, `autoria`, `dashboard`, `calificacion`, `identidad`, `infraestructura` | Atienden lo que el profesor pide y espera ver responder: la carga de hojas (RF-01), el banco y la habilitación (RF-06, RF-07), los resultados (RF-05), la revisión manual (RF-08) y el acceso (RF-09). |
| Worker de procesamiento (servicio `worker`) | `worker`, `omr`, `calificacion`, `identidad`, `infraestructura` | ADR-0002 decide que un pool de workers ejecuta `omr → calificacion` fuera de la petición HTTP (RF-02, RF-03, RF-04). |

`calificacion`, `identidad` e `infraestructura` aparecen en los dos contenedores porque los dos
procesos corren la misma imagen y el mismo código de `backend/`: no están duplicados.
`calificacion` califica en el worker y recalcula en la aplicación web cuando el docente resuelve
una pregunta (RF-08). `infraestructura` es la que los dos usan para el almacén y los registros.
`identidad` aparece en el worker porque `omr` y `calificacion` la declaran en su línea `Importa:`
([`omr/__init__.py`](../../backend/omr/__init__.py),
[`calificacion/__init__.py`](../../backend/calificacion/__init__.py)), aunque el worker no la llama:
la sesión se comprueba en la aplicación web.

```mermaid
---
title: "C4 Nivel 3 · Componentes · Aplicación web"
---
flowchart TB
    profesor["<b>Profesor / TA</b>
    [Persona]"]

    subgraph web["<b>Aplicación web</b>"]
        api["<b>api</b>
        [Componente]

        Traduce HTTP a llamadas
        de módulo y de vuelta."]

        ingesta["<b>ingesta</b>
        [Componente]

        Valida, almacena, registra
        y encola cada hoja."]

        autoria["<b>autoria</b>
        [Componente]

        Distractores, presupuesto, lista
        de exámenes y registro de la clave
        (construidos); banco (previsto)."]

        dashboard["<b>dashboard</b>
        [Componente]

        Notas por hoja y preguntas en
        revisión (construidas); agregaciones
        por pregunta y curso (previstas)."]

        calificacion_web["<b>calificacion</b>
        [Componente]

        Resuelve las preguntas en revisión
        y recalcula la nota (RF-08)."]

        identidad["<b>identidad</b>
        [Componente]

        Contraseñas, token de la
        sesión y lista de docentes
        (construidos); roles y cursos
        (previstos)."]

        infraestructura["<b>infraestructura</b>
        [Componente de soporte]

        Modelo compartido, puertos del
        almacén, la bitácora, las claves
        y los registros, y la cola."]
    end

    imagenes[("Almacén de imágenes
    [Contenedor]")]
    cola[("Cola de trabajos
    [Contenedor]")]
    db[("Base de datos
    [Contenedor]")]
    llm["Proveedor de LLM
    [Sistema externo]"]

    profesor -->|"Sube hojas
    <b>[HTTPS · multipart/form-data]</b>"| api
    profesor -->|"Consulta notas, resuelve revisiones
    <b>[HTTPS · JSON]</b>"| api
    profesor -.->|"Registra el banco
    <b>[HTTPS · JSON]</b>"| api
    profesor -->|"Registra y habilita la clave
    <b>[HTTPS · JSON]</b>"| api
    profesor -->|"Entra con correo y contraseña;
    manda el token en cada petición
    <b>[HTTPS · JSON · Bearer]</b>"| api

    api -->|"recibir_lote();
    reencolar_pendientes() cada 60 s"| ingesta
    api -->|"Construye almacén, bitácora,
    registros y cliente de cola"| infraestructura
    api -->|"proponer_distractores();
    estado del presupuesto;
    examenes_con_clave();
    registrar_clave(), habilitar_clave()"| autoria
    api -->|"resultados_del_examen();
    revision_del_examen()"| dashboard
    api -->|"resolver_preguntas()"| calificacion_web
    api -->|"docente_de_la_sesion():
    autenticar(), leer_sesion()"| identidad

    ingesta -->|"Puertos AlmacenDeImagenes
    y BitacoraDeRecepcion; publicar();
    pendientes()"| infraestructura
    dashboard -->|"nota_vigente()"| calificacion_web
    dashboard -->|"LectorDeResultados
    y LectorDeRevisiones"| infraestructura
    calificacion_web -->|"Registro de revisiones"| infraestructura
    autoria -->|"CatalogoDeClaves"| infraestructura
    ingesta -.->|"Verificará el curso"| identidad
    autoria -.->|"Verificará el curso"| identidad
    dashboard -.->|"Verificará el curso"| identidad

    infraestructura -->|"<b>[Lectura y escritura en volumen]</b>"| imagenes
    infraestructura -->|"<b>[Redis · RPUSH · JSON]</b>"| cola
    infraestructura -.->|"<b>[SQL]</b>"| db

    autoria -->|"<b>Capa anticorrupción</b>
    GeneradorConCache →
    GeneradorConPresupuesto →
    GeneradorCompatibleConOpenAI
    <b>[HTTPS · JSON]</b>"| llm

    classDef person fill:#08427B,stroke:#073B6F,color:#ffffff
    classDef component fill:#1168BD,stroke:#3379B7,color:#ffffff
    classDef previsto fill:#ffffff,stroke:#1168BD,color:#1168BD,stroke-dasharray: 5 5
    classDef soporte fill:#5B3A8E,stroke:#42295F,color:#ffffff
    classDef external fill:#999999,stroke:#6B6B6B,color:#ffffff,stroke-dasharray: 5 5

    class profesor person
    class api,ingesta,autoria,dashboard,calificacion_web,identidad component
    class infraestructura soporte
    class imagenes,cola,db,llm external
```

```mermaid
---
title: "C4 Nivel 3 · Componentes · Worker de procesamiento"
---
flowchart TB
    subgraph worker["<b>Worker de procesamiento</b>"]
        ciclo["<b>worker</b>
        [Componente]

        Ciclo de la cola con acuse;
        leer_y_calificar() por hoja."]

        omr["<b>omr</b>
        [Componente]

        Lee la hoja: cada burbuja con su
        confianza y cada pregunta con su
        estado; recorta las dudosas."]

        calificacion["<b>calificacion</b>
        [Componente]

        Compara contra la clave
        habilitada y calcula la nota."]

        identidad2["<b>identidad</b>
        [Componente · previsto]

        Autenticación y
        aislamiento por curso."]

        infraestructura2["<b>infraestructura</b>
        [Componente de soporte]

        Cliente de cola y puertos del
        almacén, las claves y el
        registro de resultados."]
    end

    cola2[("Cola de trabajos
    [Contenedor]")]
    imagenes2[("Almacén de imágenes
    [Contenedor]")]
    db2[("Base de datos
    [Contenedor]")]

    ciclo -->|"tomar(), confirmar()"| infraestructura2
    infraestructura2 -->|"<b>[Redis · BLMOVE · JSON]</b>"| cola2
    ciclo -->|"leer_hoja_con_recortes()"| omr
    ciclo -->|"calificar(lectura, clave)"| calificacion
    ciclo -->|"Abre la hoja, busca la clave,
    guarda el resultado y los recortes"| infraestructura2
    omr -.->|"Verifica acceso"| identidad2
    calificacion -.->|"Verifica acceso"| identidad2
    infraestructura2 -->|"<b>[Lectura y escritura en volumen]</b>"| imagenes2
    infraestructura2 -.->|"<b>[SQL]</b>"| db2

    classDef component fill:#1168BD,stroke:#3379B7,color:#ffffff
    classDef previsto fill:#ffffff,stroke:#1168BD,color:#1168BD,stroke-dasharray: 5 5
    classDef soporte fill:#5B3A8E,stroke:#42295F,color:#ffffff
    classDef external fill:#999999,stroke:#6B6B6B,color:#ffffff,stroke-dasharray: 5 5

    class ciclo,omr,calificacion component
    class identidad2 previsto
    class infraestructura2 soporte
    class cola2,imagenes2,db2 external
```

### Leyenda

| Símbolo | Significado |
|---|---|
| Caja azul oscuro | **Persona.** Usuario humano. |
| Caja azul | **Componente con código hoy.** |
| Caja blanca con borde azul punteado | **Componente previsto.** El paquete existe con su docstring, sin implementación. |
| Caja morada | **Componente de soporte.** `infraestructura`, como en el mapa de contextos de la sección 8.1 del arc42. |
| Cilindro o caja gris | **Elemento del Nivel 2** (contenedor o sistema externo), mostrado solo como destino de una llamada. |
| Flecha continua | Llamada construida, dentro del mismo proceso salvo donde la etiqueta indica protocolo. |
| Flecha punteada | Llamada prevista. |

### Elementos del Nivel 3

| Componente | Contenedor | Responsabilidad | Requisitos | Estado |
|---|---|---|---|---|
| `api` | Web | Entrada HTTP: `GET /health`, `POST /examenes/{examen_id}/hojas`, `POST /distractores` y `GET /metricas`; desde A-02 y A-03, `GET /examenes`, `GET /examenes/{examen_id}/resultados`, `GET /examenes/{examen_id}/revision`, `POST /examenes/{examen_id}/hojas/{hoja_id}/revision` y el recorte de cada pregunta en revisión. Desde ADR-0025, `POST /sesion`; desde ADR-0026, la clave (`GET` y `PUT /examenes/{examen_id}/clave` y su habilitación); y desde ADR-0028, `POST /examenes` y `GET /examenes/{examen_id}/panel`, y toda ruta de un examen comprueba que sea del docente de la sesión (`examen_de_la_sesion`); desde ADR-0029, `PUT` y `GET /distractores/guardados` y `DELETE /distractores/guardados/{llave}`; desde ADR-0030, `GET` y `POST /preguntas` y `DELETE /preguntas/{llave}`. Construye por petición el almacén, la bitácora, los registros y el cliente de cola; el presupuesto del proveedor lo crea una sola vez, al arrancar, porque tiene que recordar de una solicitud a la siguiente (ADR-0015). Publica el contrato ([`openapi.json`](../contrato/openapi.json), 3.2.0, diecisiete rutas). Desde el corte final, `GET /health` devuelve también el commit que sirve ([ADR-0033](../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md)), las respuestas JSON de más de 1 KB van con gzip ([ADR-0034](../adr/0034-comprimir-lo-que-mandan-el-sitio-y-la-api.md)) y un hilo reencola lo pendiente en la bitácora ([ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md)). La caché de propuestas también la crea una sola vez, por la misma razón (ADR-0019), y el presupuesto de carga (ADR-0022). Ningún cuerpo de petición pasa de 100 MB: lo corta un middleware por dentro de CORS (ADR-0022). | RF-01, RF-05, RF-08, RF-11 | Construido: [`backend/api/main.py`](../../backend/api/main.py) |
| `ingesta` | Web | Valida extensión y firma de bytes, almacena, acuña el trabajo, lo registra en la bitácora y lo publica ([ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md)). Acuña también la identidad de cada hoja, `hoja_id`, distinta de la de su trabajo ([ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md)). Antes de leer la primera hoja, el lote entero tiene que caber en el presupuesto de carga (`PresupuestoDeCarga`, [ADR-0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md)). Desde el corte final, reencola lo que la bitácora tiene sin encolar, con su mismo `trabajo_id` (`reencolar_pendientes`, [ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md)). | RF-01 | Construido: [`backend/ingesta/recepcion.py`](../../backend/ingesta/recepcion.py), [`backend/ingesta/reencolado.py`](../../backend/ingesta/reencolado.py) |
| `autoria` | Web | Banco de preguntas y clave, habilitación explícita del examen y, opcionalmente, distractores diagnósticos con apoyo de un LLM ([ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md), [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md), [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)). | RF-06, RF-07, RF-11 | Construido en parte: los distractores diagnósticos (A-06) en [`backend/autoria/distractores.py`](../../backend/autoria/distractores.py) y [`proveedor_llm.py`](../../backend/autoria/proveedor_llm.py), y el presupuesto del proveedor (segundo corte) en [`presupuesto.py`](../../backend/autoria/presupuesto.py); la clave y su habilitación desde ADR-0026 (A-04); el banco, previsto. La caché de propuestas, en [`cache.py`](../../backend/autoria/cache.py) (ADR-0019). Desde A-03, la lista de exámenes que tienen clave, sin las respuestas, en [`examenes.py`](../../backend/autoria/examenes.py); desde ADR-0028, cada examen con su dueño, en el mismo archivo; desde ADR-0029, los distractores que el docente aprueba, en [`distractores_guardados.py`](../../backend/autoria/distractores_guardados.py); desde ADR-0030, las preguntas que agrega, en [`preguntas_del_docente.py`](../../backend/autoria/preguntas_del_docente.py) |
| `dashboard` | Web | Resultados y agregaciones por curso, examen y pregunta; alertas de revisión. | RF-05, RF-08 | Construido en parte (A-03): la nota vigente de cada hoja, sin el código del estudiante, en [`resultados.py`](../../backend/dashboard/resultados.py), y las preguntas en revisión con su recorte, sin la respuesta correcta, en [`revision.py`](../../backend/dashboard/revision.py). Desde ADR-0028, las cifras de cada examen, en [`panel.py`](../../backend/dashboard/panel.py). Las agregaciones por curso, previstas |
| `identidad` | Web y Worker | Autenticación, roles y aislamiento de datos por curso. | RF-09, RF-10 | Construido en parte (A-05, ADR-0025): las contraseñas, el token y la lista de docentes, en [`identidad/`](../../backend/identidad/). Los roles y el aislamiento por curso, previstos |
| `worker` | Worker | Consume la cola en un ciclo y registra cada trabajo en su log; es el extremo del recorrido de A-01. Desde ADR-0020 consume con acuse, reintentos y lista de fallidos (`infraestructura/consumo.py`), y abre la imagen de cada hoja. Desde A-02 y A-03, `leer_y_calificar`: lee, califica y guarda el resultado y los recortes. | RF-01, RF-02, RF-04 | Construido: [`backend/worker/main.py`](../../backend/worker/main.py) |
| `omr` | Worker | Detección de marcas, nivel de confianza y clasificación de ambigüedad. | RF-02, RF-03 | Construido (A-02): [`backend/omr/`](../../backend/omr/), con OpenCV solo en `vision.py` y la lectura como función pura en `lectura.py` |
| `calificacion` | Web y Worker | Comparación contra la clave habilitada y cálculo de notas; recálculo tras revisión manual. | RF-04, RF-08 | Construido (A-03): [`nota.py`](../../backend/calificacion/nota.py) califica en el worker; [`revision.py`](../../backend/calificacion/revision.py) resuelve y recalcula en la aplicación web |
| `infraestructura` | Web y Worker | Modelo de datos compartido (`modelo.py`), puertos y adaptadores provisionales del almacén, de la bitácora, de las claves, de los exámenes con su dueño (ADR-0028), de los distractores guardados (ADR-0029), de las preguntas del docente (ADR-0030) y de los registros de resultados y de revisiones, y adaptador de la cola sobre Redis. | Transversal | Construido: archivos sin `DATABASE_URL` y Postgres con ella ([ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md)) |

### Relaciones

| # | Origen → Destino | Qué pasa | Tecnología | Estado |
|---|---|---|---|---|
| 1 | Profesor / TA → `api` | Sube las hojas de un examen | HTTPS · `multipart/form-data`; respuesta en JSON | Construido |
| 2 | `api` → `ingesta` | `recibir_lote()`, con el almacén, la bitácora y el cliente de cola ya construidos | Llamada en proceso | Construido |
| 3 | `ingesta` → `infraestructura` | Guarda la imagen por el puerto `AlmacenDeImagenes`, la registra por `BitacoraDeRecepcion`, acuña y publica el trabajo; la entrada de bitácora y el trabajo llevan el `hoja_id` de la hoja ([ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md)) | Llamada en proceso | Construido |
| 4 | `infraestructura` → Almacén de imágenes | Escribe el archivo y la bitácora | Escritura en el volumen `almacen_imagenes` | Construido, con adaptador provisional (R-06) |
| 5 | `infraestructura` → Cola de trabajos | Publica el trabajo | Redis · `RPUSH` · JSON; 2 s de espera y sin reintentos ([ADR-0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md)) | Construido |
| 6 | `worker` → `infraestructura` → Cola de trabajos | Retira el trabajo más antiguo y comprueba que sea la primera entrega | Redis · `BLPOP` (timeout 5 s) · JSON; `SET NX EX` por `id` ([ADR-0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md)); desde ADR-0020, `BLMOVE` a la lista en curso, `LREM` como acuse, `ZADD` para reintentar y `RPUSH` a fallidos, cada movimiento atómico, y la marca después de procesar; desde [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md), lo que vuelve de la lista en curso al arrancar suma un intento (R-36) | Construido |
| 7 | `worker` → `omr` y `calificacion` | Lee la hoja (`leer_hoja_con_recortes`) y, con la clave que buscó, calcula la nota (`calificar`). `calificacion` no importa `omr`: recibe la lectura como tipo de `modelo.py` | Llamada en proceso | Construido (A-02, A-03, [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)) |
| 8 | `ingesta`, `autoria`, `dashboard`, `omr`, `calificacion` → `identidad` | Verifican acceso y curso | Llamada en proceso | Previsto (A-05) |
| 9 | `infraestructura` → Base de datos | Persistencia estructurada | SQL sobre PostgreSQL | Construido desde ADR-0027 (`base_de_datos.py`), con `DATABASE_URL`; sin ella, los mismos puertos escriben en el almacén |
| 10 | `autoria` → Proveedor de LLM | Pide distractores diagnósticos a pedido del profesor, por el adaptador `GeneradorCompatibleConOpenAI` | HTTPS · JSON, compatible con OpenAI | Construido y opcional ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)) |
| 11 | `api` → `autoria` | `proponer_distractores()`, con el generador que `api` construye por petición, envuelto desde el segundo corte en `GeneradorConPresupuesto`, y desde [ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md) por fuera de él en `GeneradorConCache`, que responde la pregunta repetida sin llegar al presupuesto | Llamada en proceso | Construido |
| 12 | `api` → `autoria` | `PresupuestoDeSolicitudes.estado()`, que `GET /metricas` publica; y, si no hay cupo, `PresupuestoAgotado`, que `api` traduce a 429 con `Retry-After` | Llamada en proceso | Construido en el segundo corte ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)); desde ADR-0019, también `CacheDePropuestas.estado()`; desde A-03, `examenes_con_clave()` para `GET /examenes` |
| 13 | `worker` → `infraestructura` → Almacén de imágenes | Busca la clave del examen y guarda el resultado de la hoja y el recorte de cada pregunta dudosa | Llamada en proceso a `FuenteDeClaves`, `RegistroDeResultados` y `AlmacenDeImagenes`; lectura y escritura en el volumen | Construido (A-02, A-03) |
| 14 | `api` → `dashboard` → `calificacion` | Arma las notas por hoja y las preguntas en revisión, con la nota vigente que calcula `calificacion` | Llamada en proceso; `dashboard` lee por `LectorDeResultados` y `LectorDeRevisiones` | Construido (A-03) |
| 15 | `api` → `calificacion` → `infraestructura` | `resolver_preguntas()`: comprueba que cada pregunta siga por revisar, recalcula y registra cada resolución con el nombre y la hora | Llamada en proceso; escribe por el registro de revisiones, del que la aplicación web es el único escritor | Construido (RF-08) |
| 16 | `api` → `ingesta` → `infraestructura` | `reencolar_pendientes()`: en un hilo de la aplicación web, al arrancar y cada `REENCOLAR_PENDIENTES_CADA_SEGUNDOS` (60 en el servidor), lee de la bitácora las entradas sin encolar y publica el trabajo de cada una con su mismo `trabajo_id` (`publicar_y_confirmar`, el paso de la carga). Espera si hay un lote recibiéndose y deja pendiente la hoja cuya imagen ya no está | Llamada en proceso; `BitacoraDeRecepcion.pendientes()` y Redis · `RPUSH` | Construido ([ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md)) |

### Notas de modelado

**Por qué todo el acceso técnico pasa por `infraestructura`.** `ingesta` no conoce el disco ni
Redis: recibe los puertos y el cliente que `api` ya construyó y los usa a través de
`infraestructura`. Es la capa anticorrupción interna de la relación 6 del mapa de contextos
(sección 8.1 del arc42). El almacén es una llamada en proceso a un puerto, no una API de objetos:
el adaptador actual, `AlmacenEnDisco`, escribe en un volumen compartido, y si el ADR de
persistencia (R-06) elige almacenamiento de objetos, lo que cambia es ese adaptador.

**Por qué la identidad de la hoja la acuña `ingesta` y la del trabajo `infraestructura`.** Desde
[ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md) son dos identidades. La de la hoja es un dato de negocio y su dueño es `ingesta`
(arc42 §8.3), que decide cuándo una hoja quedó aceptada. La del trabajo es la del sobre con el que
el encargo viaja por la cola, y la acuña `infraestructura` en `preparar_trabajo`, sin interpretar lo
que lleva adentro. Por eso la relación 3 lleva el `hoja_id` dentro del trabajo y no al revés.

**Por qué `api` y `worker` aparecen aunque no sean módulos del dominio.** Son los puntos de
entrada de los dos procesos: sin ellos el diagrama no explica cómo llega una petición al dominio ni
quién consume la cola. No declaran `Importa:` en su docstring y la prueba de fronteras no los
recorre; esa es la violación V-1 de la
[sección 8.3 del arc42](../arc42/arc42-template-ES.md#83-propiedad-de-datos).

**Por qué `herramientas` no aparece.** No es parte del sistema en operación: son las herramientas
versionadas que miden EC-01 a EC-04, EC-07 y EC-08, generan las hojas sintéticas y exportan el contrato, y su docstring declara que nada de `backend/`
importa desde ellas.

**Cómo se recalcula una nota tras la revisión manual (RF-08).** Este nivel lo dejaba abierto: como
un trabajo nuevo en la cola o como una llamada directa. Se decidió al construir A-03, y es una
llamada directa desde la aplicación web (relación 15). Recalcular no vuelve a leer la imagen: aplica
la opción que eligió el docente a la calificación ya guardada, que lleva la respuesta de la clave en
cada pregunta, así que no necesita al worker ni a OpenCV, y el docente ve la nota nueva en la misma
respuesta. Por eso `calificacion` aparece en los dos contenedores.

**Por qué el recorte lo hace el worker y no la aplicación web.** El recorte sale de la hoja ya
enderezada, que solo existe mientras el worker la lee. Recortar después pediría volver a leer la
imagen en la aplicación web, con OpenCV y su memoria en el proceso que atiende al docente.

## Nivel 4 · Código

> **No se elaborará.** Es opcional según la guía del curso y, cuando se necesite, conviene
> generarlo desde el código en lugar de mantenerlo a mano, porque se desincroniza de inmediato.
