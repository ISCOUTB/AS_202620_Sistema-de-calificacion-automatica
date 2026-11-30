# 0032 · Reencolar desde la API lo que quedó pendiente en la bitácora

- **Estado:** aceptado
- **Fecha:** 2026-11-29
- **Decide:** Susana Rosales Castellar, Josué Ortega De Arco
- **Origen:** la evaluación del corte final (25-nov), apartado C2 y C4: «probar recuperación ante una interrupción [...] con este SHA; no se acredita el desafío asignado solo con el diagrama». La prueba que se escribió para responderla encontró el defecto que este ADR corrige
- **Escenario de calidad relacionado:** [EC-07](../arc42/arc42-template-ES.md#ec-07) (0 % de pérdida silenciosa) y [EC-02](../arc42/arc42-template-ES.md#ec-02)
- **Riesgos:** cierra R-32. No cubre el último segundo de la cola que R-28 acepta perder con `appendfsync everysec` (ver Consecuencias)
- **Relación con otros ADR:** **reemplaza** la consecuencia «el reintento sigue siendo manual» de [ADR-0006](0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md), sin cambiar su decisión (la bitácora va antes de la cola). Se apoya en la idempotencia por `trabajo_id` de [ADR-0016](0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md) y en el único escritor de cada registro de [ADR-0027](0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md)

**La decisión, en una frase:** la API vuelve a publicar cada minuto, con su mismo `trabajo_id`,
las hojas que la bitácora tiene anotadas y sin encolar, y deja la pasada para después si hay un
lote recibiéndose.

---

## Contexto

Desde ADR-0006, una hoja que llega con la cola caída se guarda, se anota en la bitácora y se le
confirma al docente como `pendiente_de_encolar`. El lote no se pierde: EC-07 se cumple. Pero
ADR-0006 dejó escrito que «el reintento sigue siendo manual», R-32 lo repetía («nada republica las
hojas pendientes») y ningún commit posterior lo cerró.

Para responder la evaluación del corte final se escribió `herramientas/probar_interrupcion.py`, que
arranca Redis, la API y el worker como procesos y los interrumpe uno a la vez. Sobre el código
evaluado, dos de los tres escenarios se recuperaron solos, y el tercero no:

| Escenario | Hojas | Con resultado | Tiempo |
|---|---|---|---|
| El worker muere a mitad del lote (`SIGKILL`) | 24 | 24 | 5,1 s después de reiniciarlo |
| **La cola está caída mientras se sube el lote** | 12 | **0** | **ninguna a los 60 s** de volver Redis |
| Redis muere de golpe con trabajos en la cola | 12 | 12 | 2,9 s |

Las 12 hojas quedaron guardadas, en la bitácora y confirmadas al docente, y no se iban a calificar
nunca. El docente las veía en la pantalla de carga como pendientes sin que nada cambiara.

## Alternativas consideradas

1. **Que el worker drene la bitácora.** El worker ya tiene un bucle y acceso a la cola. Pero la
   bitácora tiene un solo escritor, la API (ADR-0027): confirmar una entrada desde el worker son dos
   procesos escribiendo el mismo registro de solo agregado, justo lo que ese ADR evita.
2. **Reintentar dentro del propio lote** cuando la cola vuelve. ADR-0006 lo descartó con números:
   insistir contra una cola caída lleva un lote de 200 a más de veinte minutos, y EC-07 pide 10 s.
3. **Un botón para el docente** que reintente lo pendiente. Deja el arreglo en manos de quien no
   sabe que la cola se cayó, y la hoja sigue sin calificar hasta que alguien lo note.
4. **Un hilo en la API que reencola lo pendiente cada cierto tiempo (elegida).**

## Decisión

1. **`ingesta.reencolar_pendientes`** recorre las entradas de la bitácora sin confirmar, en el
   orden en que llegaron, y publica el trabajo de cada una con **su mismo `trabajo_id` y su misma
   hoja**, con el mismo paso que usa la carga (`publicar_y_confirmar`). Como mucho un lote por
   pasada (200).
2. **Corre en la API**, en un hilo que arranca con ella si `REENCOLAR_PENDIENTES_CADA_SEGUNDOS` es
   mayor que cero: una pasada al arrancar (lo que dejó una caída) y otra en cada intervalo. En el
   servidor, 60 s (`deploy/compose.lab.yaml`). Las pruebas lo dejan apagado.
3. **No corre mientras se recibe un lote.** Las hojas de un lote pasan un momento por «anotada y
   sin publicar»; una pasada que las viera las publicaría a la vez que el lote. Se cuentan los
   lotes en curso y la pasada espera a que no haya ninguno. Contar, y no cerrar con un candado,
   deja que dos lotes se reciban a la vez como hasta ahora.
4. **El primer fallo de la cola corta la pasada.** La siguiente vuelve a intentar.
5. **No reencola una hoja cuya imagen ya no se puede leer** del almacén: el worker la mandaría a
   fallidos en cada pasada. La deja pendiente y lo avisa una sola vez en el registro
   (`pendientes_sin_imagen`), para que una persona decida.

## Consecuencias

- **Una hoja que entra con la cola caída se califica sola** cuando la cola vuelve, como mucho un
  intervalo después (60 s en el servidor) más lo que tarde el worker. Medido con un intervalo de
  5 s: las 12 hojas, 7,8 s después de volver Redis.
- **El primer despliegue recorre todo lo pendiente que la bitácora acumuló** desde ADR-0006, de
  a 200 por minuto. Lo que tenga imagen se califica (o queda `sin_clave_habilitada` si su examen no
  tiene clave); lo que no, queda pendiente con un aviso en el registro (`pendientes_sin_imagen`).
  Conviene mirar ese aviso en el panel después del primer despliegue.
- **Publicar dos veces no califica dos veces.** Si la entrada se había publicado y lo que falló fue
  la confirmación, el trabajo llega con un `trabajo_id` que el worker ya conoce y lo confirma como
  repetido (ADR-0016). La marca dura 7 días.
- **Cuesta una lectura de la bitácora por minuto.** En Postgres es una consulta de las entradas sin
  confirmar, que usa el índice por `trabajo_id` que ya existe; con la bitácora en disco, recorrer el
  archivo (R-26). Con el volumen del curso no se nota.
- **Lo que no cubre:** una hoja confirmada como encolada cuyo trabajo se pierde dentro de Redis (un
  `SIGKILL` de Redis en el segundo que todavía no llegó al AOF, el que R-28 acepta). La bitácora dice «encolada» y
  esta pasada no la ve. Cerrarlo es conciliar la bitácora con los resultados (encoladas hace más de
  N minutos, sin resultado y sin estar en ninguna lista de la cola), que es otro ADR.

## Cómo se comprobó

- `tests/test_reencolado.py`: el reencolado con dobles (mismo trabajo, segunda pasada vacía, cola
  todavía caída, hoja sin imagen, límite por pasada, confirmación que falló) y la pasada de la API
  (espera al lote en curso, avisa una vez, arranca sola con el intervalo y no arranca sin él).
- `tests/test_recuperacion_ante_interrupcion.py`: con el Redis real y el worker como proceso, las
  hojas que entran con la cola caída se califican una vez después de la pasada.
- `herramientas/probar_interrupcion.py`, antes y después, en
  [`docs/evidencia/recuperacion-ante-interrupcion.md`](../evidencia/recuperacion-ante-interrupcion.md).

## Reversión

`REENCOLAR_PENDIENTES_CADA_SEGUNDOS: "0"` en el compose la apaga sin desplegar código nuevo; las
hojas pendientes vuelven a quedarse como estaban, guardadas y anotadas. Quitarla del todo es
revertir el commit de la API; `ingesta.reencolar_pendientes` no tiene otros usuarios.

## Trazabilidad

- Código: [`ingesta/reencolado.py`](../../backend/ingesta/reencolado.py),
  [`ingesta/recepcion.py`](../../backend/ingesta/recepcion.py) (`publicar_y_confirmar`),
  [`api/main.py`](../../backend/api/main.py) (`una_pasada_de_reencolado`, `_ciclo_de_vida`).
- Configuración: [`deploy/compose.lab.yaml`](../../deploy/compose.lab.yaml),
  [`docker-compose.yml`](../../docker-compose.yml).
- Matriz de retroalimentación: [`docs/entrega-final/matriz-de-retroalimentacion.md`](../entrega-final/matriz-de-retroalimentacion.md), filas P-01 y E-01.
