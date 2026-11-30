# Ausencia de regresiones (entrega final)

Elemento 7 de la entrega: el pipeline en verde después de los cambios.

## El run del CI

**El enlace al run va aquí después del push:** `https://github.com/ISCOUTB/AS_202620_Sistema-de-calificacion-automatica/actions/runs/<id>`.

Los commits de esta entrega se prepararon y se probaron fuera de GitHub, sin hacer push al
repositorio, así que todavía no tienen un run. Al subirlos con `git push origin entrega-final:master`
(o con un PR desde `entrega-final`), los SHA son los mismos que enlaza la
[matriz](matriz-de-retroalimentacion.md), y GitHub Actions corre `ci.yml` sobre el último. Ese
run es la evidencia de este elemento: el enlace se pega arriba y en el índice. Para comparar, el
run del SHA evaluado (`e8de66a`) está en la evaluación del corte final:
[45198295412](https://github.com/ISCOUTB/AS_202620_Sistema-de-calificacion-automatica/actions/runs/45198295412),
que pasó.

## Lo que ya se corrió, con el mismo orden y los mismos comandos del CI

Sobre el código final de la entrega, sin los documentos de esta carpeta (que no tocan código), con un Redis 7 y un Postgres 16 locales en lugar de los servicios del job:

| Paso de `ci.yml` | Antes (`e8de66a`) | Después (código final) |
|---|---|---|
| `dependencias` (OSV-Scanner) | pasó en el run 45198295412 | **No cambió lo que analiza:** `backend/requirements.txt` y `frontend/pubspec.lock` son idénticos al SHA evaluado. No se pudo correr aquí: la sesión no llega a `api.osv.dev` |
| Prueba de contrato (OpenAPI) | — | 11 pasan, con el contrato 3.2.0 regenerado |
| Escenario del segundo corte (presupuesto del LLM) | — | 21 pasan |
| Modos de fallo de las integraciones (S11) | — | 62 pasan |
| Taller de mensajería | — | 23 pasan |
| **Recuperación ante una interrupción (corte final)**, paso nuevo | no existía | 14 pasan, con el Redis real y el worker como proceso |
| Suite completa del backend | **732 pasan, 2 se saltan** | **766 pasan, 2 se saltan** (34 pruebas nuevas, ninguna existente cambió de resultado) |
| **Prueba de humo de punta a punta**, paso nuevo | no existía | pasa: 8 de 8 pasos |
| `frontend-tests` (`flutter test`) | pasó en el run 45198295412 | **No cambió nada de `frontend/`.** No se pudo correr aquí: la sesión no puede instalar Flutter |
| `publicar-despliegue` | — | Solo corre en GitHub. Sus dos líneas nuevas (el commit de la API y los `.gz`) se probaron fuera: el `find … gzip` sobre el sitio compilado de `e8de66a` y `actionlint` sobre los dos workflows |

Las dos pruebas que se saltan, antes y después, son las mismas: `test_lectura_fotos_r05.py` necesita
las fotos del prototipo en `OMR_FOTOS_R05`, que no están en el repositorio.

La salida completa: [`regresiones/local-codigo-final.txt`](regresiones/local-codigo-final.txt); el código de commit de su primera línea es el de la rama de trabajo local donde se preparó la entrega. Se repite
con [`regresiones/correr-los-pasos-del-ci.sh`](regresiones/correr-los-pasos-del-ci.sh) desde la
raíz del repositorio, con Redis y Postgres levantados.

## Lo que se cambió en el pipeline, para no confundirlo con una regresión

- **Dos pasos nuevos** en `backend-tests`: «Recuperación ante una interrupción (corte final)» y
  «Prueba de humo de punta a punta». Si fallan, es una regresión de lo que esta entrega agregó.
- **`publicar-despliegue`** escribe además `backend/api/revision.txt` y deja los `.gz` de la
  primera carga del sitio.
- **Un workflow nuevo, `humo.yml`**, que solo corre a mano: no afecta el estado del push.

## Si el run sale en rojo

El primer sospechoso es el entorno del runner, no el código: las dos pruebas con procesos
(recuperación y humo) arrancan uvicorn en el puerto 8010 y el worker con `python -m worker.main`.
El log del paso dice cuál falló y por qué; las pruebas con dobles de la misma funcionalidad
(`test_reencolado.py`, `test_prueba_de_humo.py`) separan un defecto del código de uno del entorno.
