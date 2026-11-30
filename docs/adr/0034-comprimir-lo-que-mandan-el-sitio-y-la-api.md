# 0034 · Comprimir lo que mandan el sitio y la API

- **Estado:** aceptado
- **Fecha:** 2026-11-29
- **Decide:** María Restrepo Licona
- **Origen:** la evaluación del corte final (25-nov), apartado C2 y C4: «comparar huella web y API con este SHA». La comparación, medida con `herramientas/medir_huella.py`, encontró lo que este ADR corrige
- **Relación con otros ADR:** precisa [ADR-0021](0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md) (el sitio en `nginx-unprivileged` y su rama `despliegue`) sin reemplazarlo; no cambia el contrato de la API

**La decisión, en una frase:** el sitio se sirve con la compresión que la configuración de la
imagen no trae, con los archivos ya comprimidos por el CI, y la API comprime sus respuestas JSON de
más de 1 KB.

---

## Contexto

La evaluación pidió comparar la huella del sitio y la de la API con el SHA evaluado. Se midieron
las dos con los mismos números (memoria, CPU y bytes por la red), con el sitio que el CI compiló de
`e8de66a` y la API corriendo un lote de 200 hojas
([evidencia](../evidencia/huella-web-y-api.md)). En memoria y CPU las dos piezas caben con margen
en sus límites. En la red, ninguna de las dos comprimía nada:

| Qué viaja | Sin comprimir | Si se comprimiera | Cada cuánto |
|---|---|---|---|
| La primera carga del sitio (sin CanvasKit, que viene de gstatic) | 3,82 MB | 1,26 MB | Cada vez que un docente abre el sitio sin caché |
| `GET /examenes/{id}/resultados` de un lote de 200 | 49 KB | 7,7 KB | Cada 3 s mientras la pantalla de carga espera notas |
| `GET /examenes/{id}/revision` de un lote de 200 | 310 KB | 15 KB | Cada vez que se abre la revisión |

El navegador pedía gzip en cada petición y recibía el archivo entero. La causa del sitio es la
configuración por omisión de `nginxinc/nginx-unprivileged`, que trae `#gzip on;` comentado; la de
la API, que FastAPI no comprime si no se le agrega el middleware.

## Alternativas consideradas

1. **Dejarlo así.** El servidor del laboratorio no cobra por tráfico. Pero el docente abre el
   sitio desde su casa o con datos móviles (R-30), y la pantalla de carga consulta cada 3 s durante
   todo el lote.
2. **Comprimir al servir, en nginx (`gzip on`) para todo.** Funciona, pero comprime los 3 MB de
   `main.dart.js` en cada primera carga con el cuarto de CPU del contenedor del sitio.
3. **Compilar el sitio con el renderizador HTML o partir `main.dart.js`.** Baja el tamaño de
   verdad, pero cambia cómo se ve y se prueba el sitio, y no cabe en un cambio de configuración.
4. **Comprimir una vez en el CI y servir el `.gz` (`gzip_static`), y comprimir la API con el
   middleware de Starlette (elegida).**

## Decisión

1. **El CI** deja, junto a cada archivo de la primera carga (`.js`, `.json`, `.html`, `.ttf`,
   `.otf` de más de 1 KB), su versión `.gz` con `gzip -k -9 -n`, antes de publicar la rama
   `despliegue`. No toca `canvaskit/`, que el sitio pide a gstatic.
2. **El sitio** tiene su propio `deploy/sitio/default.conf`, que reemplaza el de la imagen: el
   mismo puerto 8080 y la misma carpeta, con `gzip_static on` (manda el `.gz` sin gastar CPU),
   `gzip on` para lo de texto que no traiga su `.gz`, y `gzip_vary on`.
3. **La API** agrega `GZipMiddleware` con `minimum_size=1024`: lo que pesa menos de 1 KB
   (`/health`, la mayoría de los errores) va igual que antes, y las imágenes (los recortes en PNG)
   quedan fuera, como trae Starlette por omisión.

## Consecuencias

- **La primera carga del sitio baja de 3,82 MB a 1,26 MB** (−67 %), sin CPU de más en nginx:
  0,07 s para 50 primeras cargas, contra 0,10 s antes.
- **La consulta que repite la pantalla de carga baja de 49 KB a 7,7 KB** (−84 %), y la revisión de
  un lote, de 310 KB a 15 KB (−95 %). La API gastó 3,7 s de CPU en el lote de 200, contra 3,5 s
  antes: la diferencia está dentro de lo que varía una corrida.
- **La rama `despliegue` pesa unos 1,3 MB más** por los `.gz`; `master` no cambia.
- **Lo que no cambia:** la memoria de nginx (7,8 MiB en reposo con dos workers) ni la de la API.
  `worker_processes auto` de la imagen arranca un worker por CPU del servidor, no por la CPU del
  contenedor; medido, cada worker suma unos 3 MiB (4,8 MiB con uno, 7,8 con dos), así que con diez CPUs o más el sitio se
  acercaría a sus 32 MB. Se anota en la evidencia como lo que habría que vigilar, sin cambiar la
  configuración principal de la imagen sin poder probarla en el servidor.

## Cómo se comprobó

- `tests/test_compresion.py`: una respuesta grande va comprimida a quien pide gzip y es la misma
  al descomprimirla; sin pedirla va sin comprimir; `/health` no se comprime; CORS sigue en la
  respuesta comprimida.
- `herramientas/medir_huella.py`, antes y después, con el sitio de `e8de66a` y un nginx local
  con la configuración de la imagen y con la del repositorio.
- El comando de compresión del CI se corrió sobre la misma carpeta: deja los nueve `.gz` de la
  primera carga y nada en `canvaskit/`.

## Reversión

Quitar `COPY default.conf` del Dockerfile del sitio vuelve a la configuración de la imagen (los
`.gz` sobran pero no estorban). Quitar la línea del middleware vuelve la API a como estaba. Ninguna
de las dos toca el contrato.

## Trazabilidad

- Sitio: [`deploy/sitio/default.conf`](../../deploy/sitio/default.conf),
  [`deploy/sitio/Dockerfile`](../../deploy/sitio/Dockerfile),
  [`deploy/sitio/.dockerignore`](../../deploy/sitio/.dockerignore).
- CI: [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), job `publicar-despliegue`.
- API: [`api/main.py`](../../backend/api/main.py) (`GZipMiddleware`).
- Evidencia: [`huella-web-y-api.md`](../evidencia/huella-web-y-api.md).
- Matriz de retroalimentación: [`docs/entrega-final/matriz-de-retroalimentacion.md`](../entrega-final/matriz-de-retroalimentacion.md), fila P-02.
