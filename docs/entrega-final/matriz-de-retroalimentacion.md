# Matriz de retroalimentación (entrega final)

Cada recomendación recibida, con su origen, su clasificación, el motivo de cada rechazo o
aplazamiento, los commits de cada cambio aceptado y los ADR que la registran. Cubre los elementos 1
a 5 de la entrega; el [índice](README.md) enlaza los otros tres.

## De dónde salen las recomendaciones

| Origen | Qué se recibió |
|---|---|
| **Profesor · evaluación técnica del corte final** (definitiva al 25-nov-2026, sobre `e8de66a`) | Las recomendaciones P-01 a P-06, citadas con sus palabras. Las notas de C2, C3 y C4 se apoyan en ellas; C5 (sustentación) quedó con el docente y no trae una recomendación |
| **Revisión entre pares** | **Ninguna por escrito.** En la S14 no hubo clases (arc42 §11.2) y en la entrega final no llegó ningún señalamiento de pares al repositorio. No se inventa lo que nadie dijo; si el equipo recibió comentarios orales en la sustentación, entran aquí como filas S-nn con quién los hizo |
| **El equipo, con criterio propio** | Las filas E-nn: riesgos que la arquitectura ya tenía abiertos (arc42 §11) y lo que encontraron las propias mediciones de esta entrega |

Todas las rutas y los commits son de la rama de esta entrega, sobre `e8de66a`.

## Matriz

| ID | Origen | Recomendación | Clasificación | Qué se hizo, o por qué no | Commits | ADR | Evidencia |
|---|---|---|---|---|---|---|---|
| **P-01** | Profesor, C2 y C4 | «Probar recuperación ante una interrupción [...] con este SHA» | **Aceptada** | Una prueba con procesos de verdad interrumpe una pieza a la vez: el worker con `SIGKILL` a mitad del lote, la cola caída durante la carga y Redis con `SIGKILL` con trabajos. **Encontró un defecto:** las hojas `pendiente_de_encolar` no se calificaban nunca (0 de 12 a los 60 s). Se corrigió: la API las reencola sola cada minuto, con su mismo `trabajo_id` (12 de 12 en 7,8 s). La prueba corre en cada push con nombre propio | [Josué], [Susana] | [ADR-0032] (nuevo); [ADR-0006], consecuencia «el reintento sigue siendo manual» **reemplazada** | [Recuperación ante una interrupción](../evidencia/recuperacion-ante-interrupcion.md) |
| **P-02** | Profesor, C2 y C4 | «[...] comparar huella web y API con este SHA» | **Aceptada** | El sitio compilado de `e8de66a` y la API medidos con los mismos números: memoria (anónima y residente), CPU y bytes por la red. En memoria y CPU caben con margen; **en la red, ninguno de los dos comprimía**. Se corrigió: el CI deja los `.gz` y nginx los sirve; la API comprime las respuestas JSON de más de 1 KB. La primera carga baja de 3,82 a 1,26 MB y los resultados que la pantalla de carga pide cada 3 s, de 49 a 7,7 KB | [María] | [ADR-0034] (nuevo) | [Huella del sitio y de la API](../evidencia/huella-web-y-api.md) |
| **P-03** | Profesor, C2 y C4 | «[...] no se acredita el desafío asignado solo con el diagrama» | **Aceptada** | P-01 y P-02 son mediciones con el SHA, no diagramas. Además, el C4 Nivel 2 tenía tres flechas que el código ya no cumplía (Postgres como «previsto» desde ADR-0027 y `BLPOP` desde ADR-0020): se corrigieron, y C4 y arc42 enlazan las mediciones | [Susana] | — | [C4](../c4/doc-c4.md) · [arc42 §6.13 y §11.4](../arc42/arc42-template-ES.md) |
| **P-04** | Profesor, C1 y C3 | «No se verificó un inventario completo de hallazgos abiertos de severidad alta o superior ni su clasificación individual» | **Aceptada** | Inventario de los diez hallazgos de severidad alta del backend (complejidad cognitiva > 15, la regla `python:S3776`, y bandit), cada uno clasificado. Las cuatro funciones de producción bajan del umbral sin cambiar lo que calculan (`panel_del_examen` de 44 a 2) y el punto caliente B608 se cierra; cinco se rechazan (fila E-05). **Límite:** el tablero de SonarCloud no se pudo leer desde el entorno de trabajo, así que el inventario se hizo en local con las mismas reglas; falta pegar la exportación del tablero | [Sebastián] | [ADR-0031] (nuevo) | [Inventario de hallazgos](../evidencia/inventario-de-hallazgos.md) |
| **P-05** | Profesor, C1 y C3 | «La URL, la disponibilidad medida y el SHA servido son evidencias distintas» | **Aceptada** | `GET /health` devuelve `revision`, el commit que sirve la API; el CI lo escribe en la rama `despliegue`, como ya hacía con el `revision.txt` del sitio. Contrato 3.2.0 | [Sebastián] | [ADR-0033] (nuevo) | [Prueba de humo](../evidencia/prueba-de-humo.md) |
| **P-06** | Profesor, C1 y C3 | «No se acreditó aquí la ejecución funcional de punta a punta de este SHA»; y en la rúbrica, «C1 requiere confirmar el escenario funcional» | **Aceptada** | Prueba de humo del flujo del docente (entrar, crear el examen, registrar y habilitar la clave, subir tres hojas de respuesta conocida, exigir las notas 5,0, 2,5 y 0,0 y el panel), que comprueba también el SHA servido. Corre en cada push contra la API y el worker de ese commit; contra el servidor, a mano, con `humo.yml`. **Pendiente del equipo:** correrla contra el servidor después del push, con una cuenta dedicada | [Josué] | [ADR-0033] | [Prueba de humo](../evidencia/prueba-de-humo.md) |
| **E-01** | Equipo: R-32 (arc42 §11) | Reintentar automáticamente las hojas pendientes de la bitácora | **Aceptada** | Es el defecto que encontró P-01; el mismo cambio lo cubre. R-32 queda mitigado | [Susana] | [ADR-0032] | arc42 R-32 |
| **E-02** | Equipo: R-24 | Detectar una hoja subida dos veces | **Aplazada** | Tres dependencias técnicas que no caben en esta entrega sin riesgo: (1) un estado nuevo `ya_recibida` en la respuesta de la carga, un cambio del contrato que el sitio Flutter tiene que mostrar, y el sitio no se puede compilar ni probar desde el entorno de trabajo; (2) una columna nueva con la huella en `bitacora_de_recepcion`, una tabla de solo agregado que ya tiene datos en producción, con su migración; (3) antes de construirlo hay que medir si el sitio produce los mismos bytes al subir dos veces la misma foto: si no, la huella no detecta el caso que importa y el cambio no sirve. **Se retoma** con esa medición y el contrato 3.3.0 | — | — (el diseño está en la [tabla de modos de fallo](../evidencia/modos-de-fallo.md), sección 4) | arc42 R-24 |
| **E-03** | Equipo: R-37 | Medir EC-03 y EC-04 en el servidor desplegado | **Aplazada** | La condición de EC-04 es la CPU y la memoria **del servidor** durante el lote, y eso solo se ve en el panel de Dokploy, no desde la API. La parte de tiempos ya se puede medir desde fuera con `medir_procesamiento` y una cuenta, pero hacerlo antes del push mediría el código viejo. **Se retoma** después del push y de la prueba de humo contra el servidor | — | — | arc42 R-37 |
| **E-04** | Equipo: R-34 (dueño: Josué, «antes del proyecto final») | Escanear las imágenes base en el pipeline | **Aplazada** | Las imágenes las construye Dokploy en el servidor desde el compose (ADR-0021), no el CI. Una imagen construida y escaneada en el CI no es la que corre: tendría la capa base del día en que se construyó. Escanear la de verdad pide que el CI construya y publique la imagen en un registro del que Dokploy la tome, y eso cambia ADR-0021. **Se retoma** con un ADR que lo decida | — | — | arc42 R-34 |
| **E-05** | Equipo: el inventario de P-04 | Bajar del umbral las cinco funciones restantes: dos herramientas de una sola corrida y tres ayudantes de prueba | **Rechazada** | `medir` produjo las cifras publicadas de EC-01 a EC-04: reescribirla sin volver a medir deja una cifra que ya no sale de su código. `migrar` ya corrió en producción y es un guion de transacción en un solo bloque. Los tres ayudantes son el oráculo de su prueba y partirlos obliga a seguir el criterio por varias funciones para saber si la prueba está bien | — | [ADR-0031] | [Inventario](../evidencia/inventario-de-hallazgos.md) |
| **E-06** | Equipo: la medición de P-02 | Fijar `worker_processes 1` en el nginx del sitio | **Aplazada** | La imagen arranca un worker por CPU del servidor (unos 3 MiB cada uno). Fijarlo es reemplazar la configuración principal de `nginx-unprivileged`, con sus rutas sin privilegios, y eso no se puede probar sin la imagen ni el servidor (el entorno de trabajo no llega a Docker Hub). Con 8,3 MiB de 32 hoy, el margen alcanza hasta unas diez CPUs. **Se retoma** si el panel muestra el contenedor cerca del límite | — | [ADR-0034] (Consecuencias) | arc42 R-41 |
| **E-07** | Equipo: la prueba de P-01 | Recuperar un trabajo que la bitácora da por encolado y que se pierde dentro de Redis | **Aplazada** | Pasa solo si Redis muere en el segundo que todavía no llegó al AOF. Recuperarlo pide conciliar la bitácora con los resultados y con las cuatro listas de la cola, con un plazo para decidir que un trabajo se perdió: un diseño con sus propias fuerzas (falsos positivos con un lote largo en curso), que merece su ADR. La idempotencia por `trabajo_id` ya lo permite | — | [ADR-0032] (Consecuencias) | arc42 R-42 |
| **E-08** | Equipo: R-01 y R-04 | Medir EC-01 y calibrar el umbral con hojas escaneadas de verdad | **Aplazada** | No es código: pide 300 hojas impresas, llenadas a mano con casos variados y etiquetadas una por una. Con hojas de estudiantes, además, pide su consentimiento (Ley 1581, RNF-12), y el servidor borra los volúmenes el 30-nov. Lo medido sigue siendo con hojas sintéticas, y así lo dice cada cifra | — | — | arc42 R-01, R-04 |

## Los ADR de esta entrega

| ADR | Qué decide | Estado | Filas |
|---|---|---|---|
| [ADR-0031] | Las funciones de producción bajo el umbral; las herramientas y las pruebas, con su motivo | Nuevo, aceptado | P-04, E-05 |
| [ADR-0032] | Reencolar desde la API lo pendiente en la bitácora | Nuevo, aceptado; **reemplaza** una consecuencia de [ADR-0006] | P-01, E-01, E-07 |
| [ADR-0033] | Publicar en `/health` el commit que sirve la API | Nuevo, aceptado | P-05, P-06 |
| [ADR-0034] | Comprimir lo que mandan el sitio y la API | Nuevo, aceptado | P-02, E-06 |
| [ADR-0006] | Registrar la recepción en una bitácora antes de encolar | Aceptado; su consecuencia «el reintento sigue siendo manual», tachada y marcada como reemplazada por ADR-0032 | P-01 |

## Todos los commits de la entrega

Un commit por integrante, en el orden en que se apoyan unos en otros: primero la calidad del
código y el commit servido, después las pruebas con procesos, después la huella y al final el
reencolado y los documentos que resumen todo. En la columna «Commits» de la matriz, cada nombre
enlaza al commit de esa persona.

| # | Autor | Commit | Recomendaciones |
|---|---|---|---|
| 1 | Sebastián | [La complejidad bajo el umbral y `/health` con el commit servido; ADR-0031 y ADR-0033][Sebastián] | P-04, P-05, E-05 |
| 2 | Josué | [La recuperación ante una interrupción con procesos de verdad y la prueba de humo de punta a punta][Josué] | P-01, P-05, P-06 |
| 3 | María | [La huella del sitio y de la API, y la compresión de los dos; ADR-0034][María] | P-02 |
| 4 | Susana | [El reencolado de lo pendiente, C4 y arc42 al día y los documentos de la entrega; ADR-0032][Susana] | P-01, P-03, E-01 y el índice de la entrega |

[ADR-0006]: ../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md
[ADR-0031]: ../adr/0031-dejar-la-complejidad-de-las-herramientas-y-de-las-pruebas-fuera-del-umbral.md
[ADR-0032]: ../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md
[ADR-0033]: ../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md
[ADR-0034]: ../adr/0034-comprimir-lo-que-mandan-el-sitio-y-la-api.md
[Sebastián]: #todos-los-commits-de-la-entrega "Cambiar por el enlace al commit de Sebastián"
[Josué]: #todos-los-commits-de-la-entrega "Cambiar por el enlace al commit de Josué"
[María]: #todos-los-commits-de-la-entrega "Cambiar por el enlace al commit de María"
[Susana]: #todos-los-commits-de-la-entrega "Cambiar por el enlace al commit de Susana"
