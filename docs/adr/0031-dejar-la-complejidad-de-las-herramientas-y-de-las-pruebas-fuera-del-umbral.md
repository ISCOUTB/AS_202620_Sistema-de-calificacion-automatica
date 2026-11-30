# 0031 · Dejar la complejidad de las herramientas y de las pruebas fuera del umbral

- **Estado:** aceptado
- **Fecha:** 2026-11-29
- **Decide:** Sebastián Cañas Plata, Josué Ortega De Arco
- **Origen:** la evaluación del corte final (25-nov), apartado C1 y C3: el Quality Gate de SonarQube aprobó, pero «no se verificó un inventario completo de hallazgos abiertos de severidad alta o superior ni su clasificación individual»
- **Relación con otros ADR:** ninguno lo reemplaza ni lo precisa. Registra por qué cinco funciones quedan por encima del umbral de complejidad después de bajar las de producción, para que el rechazo no dependa de la memoria de nadie

**La decisión, en una frase:** ninguna función del código que corre en producción pasa de
complejidad cognitiva 15; las dos herramientas de una sola corrida y los tres ayudantes de prueba
que pasan de 15 se quedan así, con el motivo escrito aquí.

---

## Contexto

La evaluación del corte final dejó la calidad sin bonificación: el Quality Gate de SonarQube
aprobó con 46 incidencias nuevas, pero nadie había hecho el inventario de los hallazgos de
severidad alta ni los había clasificado uno por uno.

El tablero de SonarCloud no se pudo leer desde el entorno donde se preparó esta entrega. Para no
esperar a tenerlo, el inventario se hizo en local con las dos reglas que pesan en un proyecto de
Python como este:

- **Complejidad cognitiva** (`python:S3776`, umbral 15, severidad alta en mantenibilidad), medida
  con `complexipy`, que cuenta con el mismo método que SonarQube.
- **Seguridad**, con `bandit` en severidad media o más, que es la que SonarQube trata como punto
  caliente de seguridad.

Al SHA evaluado (`e8de66a`), nueve funciones pasaban de 15 y había un punto caliente (B608):

| Función | Archivo | Complejidad | Dónde corre |
|---|---|---|---|
| `panel_del_examen` | `dashboard/panel.py` | 44 | Producción, en cada consulta del panel |
| `medir` | `herramientas/medir_lectura.py` | 29 | Herramienta de medición, a mano |
| `revision_del_examen` | `dashboard/revision.py` | 27 | Producción, en cada consulta de la revisión |
| `migrar` | `herramientas/migrar_a_postgres.py` | 22 | Migración de una sola vez (ADR-0027) |
| `tamano_del_encabezado` | `omr/vision.py` | 22 | Producción, en cada hoja que lee el worker |
| `recibir_lote` | `ingesta/recepcion.py` | 21 | Producción, en cada carga |
| `_cumple_el_esquema` | `tests/test_mensajeria.py` | 18 | Prueba |
| `_diferencias` | `tests/test_contrato.py` | 17 | Prueba |
| `_imports_reales` | `tests/test_fronteras.py` | 17 | Prueba |

El inventario completo, con el antes y el después, está en
[`docs/evidencia/inventario-de-hallazgos.md`](../evidencia/inventario-de-hallazgos.md).

## Alternativas consideradas

1. **Bajar las nueve.** Deja el inventario en cero, pero cambia código que no corre en producción
   y que ya cumplió su función, y se pierde el vínculo con lo que se publicó (ver Decisión).
2. **Excluir del análisis `herramientas/` y `tests/`.** Silencia la regla en vez de responderla, y
   esconde también lo que esas carpetas tengan de verdad mal en el futuro.
3. **Bajar las cuatro de producción y dejar las otras cinco con su motivo escrito (elegida).**

## Decisión

1. **Las cuatro de producción bajan del umbral, sin cambiar lo que calculan:** `panel_del_examen`
   (de 44 a 2), `revision_del_examen` (de 27 a 5), `recibir_lote` (de 21 a 14) y
   `tamano_del_encabezado` (de 22 a 3), que se parte en un paso para PNG y otro para JPEG (14). Las pruebas de cada
   una pasan sin tocarlas.
2. **El punto caliente B608 se cierra:** la migración arma el nombre de la tabla con
   `psycopg.sql.Identifier`, no pegándolo al texto de la consulta.
3. **`herramientas/medir_lectura.py::medir` (29) se rechaza: no se toca.** Es el código que
   produjo las cifras publicadas de EC-01 a EC-04 (`medicion-lectura-ec01-ec02.json`,
   `medicion-s14.md`). Reescribirlo sin volver a correr las tres mediciones deja una cifra
   publicada que ya no sale del código que la acompaña, y volver a correrlas no cambia nada para
   el docente. Mientras esas cifras sean la línea base, la función se queda como las produjo.
4. **`herramientas/migrar_a_postgres.py::migrar` (22) se rechaza: no se toca más allá del punto
   2.** Corrió una vez en el servidor, cuando se aplicó ADR-0027, y su único otro uso es el arranque de la
   API con `--si-hace-falta`, que sale en la primera consulta porque la bitácora ya tiene datos. Es
   un guion de transacción: abre la conexión, revisa, inserta las tres tablas y confirma en un
   solo bloque. Partirlo reparte la transacción en funciones que se pasan la conexión, sin que la
   regla de cada paso se lea mejor.
5. **Los tres ayudantes de prueba se rechazan: no se tocan.** Cada uno es el oráculo de su prueba:
   `_imports_reales` decide qué cuenta como import para `test_fronteras`, `_diferencias` qué
   cuenta como cambio del contrato y `_cumple_el_esquema` qué mensaje cumple el contrato de la
   cola. Si se parten, quien revisa una falla tiene que seguir el criterio por varias funciones
   para saber si la prueba está bien, y la prueba deja de leerse de una vez.

## Consecuencias

- **Lo que corre en cada petición o en cada hoja queda por debajo del umbral**, y el inventario
  local sale en cero para producción.
- **El tablero de SonarCloud va a seguir mostrando las cinco funciones rechazadas.** Se marcan allí
  como «aceptadas» con un enlace a este ADR, para que el número del tablero y este registro digan
  lo mismo.
- **El inventario local no es el de SonarCloud.** Las 46 incidencias nuevas del check incluyen
  reglas de menor severidad y el código Dart, que este inventario no cubre. Exportar la lista del
  tablero (Issues, filtro *Severity: High, Blocker*) y pegarla en la evidencia cierra esa
  diferencia; no cambia ninguna de las decisiones de arriba, que son por función.

## Cómo se comprobó

- `complexipy . --max-complexity-allowed 15` en `backend/`, antes (nueve funciones) y después
  (cinco, todas de este ADR).
- `bandit -r . -x ./tests -ll`, antes (B608 en `migrar_a_postgres.py`) y después (sin hallazgos).
- La suite completa del backend pasa sin cambiar ninguna prueba existente.

## Reversión

Las refactorizaciones del punto 1 son de forma: se revierten con su commit sin tocar datos ni el
contrato. Si las cifras de EC-01 a EC-04 se vuelven a medir (por ejemplo, con hojas escaneadas,
R-01), `medir` se puede bajar del umbral en el mismo cambio, porque entonces la cifra nueva sale
del código nuevo.

## Trazabilidad

- Código: [`dashboard/panel.py`](../../backend/dashboard/panel.py),
  [`dashboard/revision.py`](../../backend/dashboard/revision.py),
  [`ingesta/recepcion.py`](../../backend/ingesta/recepcion.py),
  [`omr/vision.py`](../../backend/omr/vision.py),
  [`herramientas/migrar_a_postgres.py`](../../backend/herramientas/migrar_a_postgres.py).
- Evidencia: [`inventario-de-hallazgos.md`](../evidencia/inventario-de-hallazgos.md).
- Matriz de retroalimentación: [`docs/entrega-final/matriz-de-retroalimentacion.md`](../entrega-final/matriz-de-retroalimentacion.md), filas P-04 y E-05.
