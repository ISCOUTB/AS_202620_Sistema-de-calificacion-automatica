# 0033 · Publicar en `/health` el commit que sirve la API

- **Estado:** aceptado
- **Fecha:** 2026-11-29
- **Decide:** Sebastián Cañas Plata, Josué Ortega De Arco
- **Origen:** la evaluación del corte final (25-nov), apartado C1 y C3: «La URL, la disponibilidad medida y el SHA servido son evidencias distintas. No se acreditó aquí la ejecución funcional de punta a punta de este SHA»
- **Relación con otros ADR:** precisa [ADR-0021](0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md), que ya publicaba el commit del sitio en `revision.txt`, sin reemplazarlo. La ejecución de punta a punta la cubre la prueba de humo (`herramientas/prueba_de_humo.py`), que lee lo que este ADR publica

**La decisión, en una frase:** el CI escribe el SHA de `master` en `backend/api/revision.txt` al
publicar la rama `despliegue`, la imagen lo copia y `GET /health` lo devuelve en `revision`, de
modo que el sitio y la API dicen, cada uno, qué commit sirven.

---

## Contexto

La evaluación del corte final no aceptó como una sola evidencia lo que el equipo presentaba junto:
que la URL existe, que responde y que corre el commit evaluado. La tercera no la podía comprobar
nadie desde fuera:

- **El sitio** sí decía su commit: desde ADR-0021, el CI escribe `revision.txt` junto al sitio
  compilado, y `https://calificacion.iscoutb.dev/revision.txt` lo devuelve.
- **La API** no lo decía en ninguna parte. `/health` respondía `{"status": "ok"}` con cualquier
  versión. Dokploy construye la imagen desde la rama `despliegue`, que sale del CI, así que debería
  ser el mismo commit que el sitio; pero «debería» es justo lo que la evaluación no acepta.

## Alternativas consideradas

1. **Una ruta nueva, `GET /version`.** Una ruta más en el contrato y en la lista de rutas abiertas
   (ADR-0025) para un solo dato. `/health` ya es la ruta que miran el monitor y quien evalúa.
2. **Un argumento de construcción (`ARG`) en el Dockerfile.** Dokploy construye desde el compose,
   y pasar el SHA como argumento exige configurarlo en el panel en cada despliegue: un paso a mano
   que se olvida.
3. **Leer el SHA de `.git` dentro del contenedor.** La imagen copia carpetas sueltas de `backend/`
   y no lleva `.git`, a propósito.
4. **Que el CI escriba un archivo en la rama `despliegue`, como ya hace con el sitio (elegida).**

## Decisión

1. **El CI** escribe `$GITHUB_SHA` en `backend/api/revision.txt` en el mismo paso donde escribe el
   del sitio, y lo agrega al commit de la rama `despliegue`. En `master` el archivo no existe
   (`.gitignore`).
2. **La imagen** lo copia con el resto de `api/`; no hace falta tocar el Dockerfile.
3. **`GET /health`** devuelve `{"status": "ok", "revision": "<sha>"}`. Sin el archivo, la revisión
   es `desconocida`, que es lo cierto en local. `QUANTIA_REVISION` lo sobrescribe para quien
   construya la imagen de otra forma.
4. **Solo un SHA pasa:** de 7 a 40 caracteres hexadecimales. Un archivo con otra cosa responde
   `desconocida`: una ruta pública sin sesión no repite texto que no se controla.
5. **El contrato sube a 3.2.0:** un campo nuevo en una respuesta no rompe a quien la lee.

## Consecuencias

- **Quien evalúa puede comprobar el SHA servido sin entrar a ningún panel:** comparar
  `revision.txt` del sitio, `revision` de `/health` y el commit evaluado. La prueba de humo lo hace
  sola y falla si no coinciden.
- **Una ruta abierta dice qué versión corre.** Es información que ayuda a un atacante a elegir una
  vulnerabilidad conocida. Se acepta porque el repositorio es público (el SHA no revela nada que no
  esté en GitHub) y porque es lo mismo que ya publicaba el sitio desde ADR-0021.
- **El primer despliegue después de este cambio es el primero que lo muestra.** Hasta entonces
  `/health` no tiene el campo.

## Cómo se comprobó

- `tests/test_arranque.py`: sin archivo, `desconocida`; con el archivo, su SHA; la variable manda
  sobre el archivo; y lo que no es un SHA (vacío, una rama, HTML, un comando, 41 caracteres) no
  llega a la respuesta.
- `tests/test_contrato.py`: el contrato regenerado coincide con la aplicación.
- La prueba de humo contra la API local compara la revisión con la esperada
  ([`docs/evidencia/prueba-de-humo.md`](../evidencia/prueba-de-humo.md)).

## Reversión

Quitar las dos líneas del CI deja la respuesta en `desconocida` sin romper a nadie. Quitar el
campo es un cambio mayor del contrato (4.0.0).

## Trazabilidad

- Código: [`api/revision.py`](../../backend/api/revision.py),
  [`api/main.py`](../../backend/api/main.py) (`salud`),
  [`api/esquemas.py`](../../backend/api/esquemas.py) (`RespuestaDeSalud`).
- CI: [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), job `publicar-despliegue`.
- Contrato: [`docs/contrato/openapi.json`](../contrato/openapi.json), 3.2.0.
- Matriz de retroalimentación: [`docs/entrega-final/matriz-de-retroalimentacion.md`](../entrega-final/matriz-de-retroalimentacion.md), fila P-05.
