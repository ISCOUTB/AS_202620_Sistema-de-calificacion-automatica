# Huella del sitio y de la API (corte final)

Esta es la evidencia que pidió la evaluación del corte final (25-nov), apartado C2 y C4:
«comparar huella web y API con este SHA». Pone el sitio y la API lado a lado con los mismos
números: memoria, CPU y bytes por la red. La comparación encontró que ninguno de los dos
comprimía lo que manda, y [ADR-0034](../adr/0034-comprimir-lo-que-mandan-el-sitio-y-la-api.md)
lo corrigió; aquí están las dos mediciones.

---

## Resultado

**El sitio** es la carpeta que el CI compiló de `e8de66a` y publicó en la rama `despliegue`
(su `revision.txt` dice `e8de66ab21828bb4bca3fc5441231d5608cae864`), servida por nginx. **La API**
y el worker procesan un lote de 200 hojas escaneadas (95,7 MB) subido por la API.

| | Sitio (nginx) | API (uvicorn) | Worker | Redis |
|---|---|---|---|---|
| Límite de memoria en el servidor | 32 MB | 384 MB | 96 MB | 64 MB |
| Memoria anónima en reposo | — | 67,0 MiB | 37,2 MiB | 2,7 MiB |
| Memoria residente en reposo | 7,8 MiB (3 procesos) | 87,1 a 87,2 MiB | 68,4 MiB | 12,8 a 12,9 MiB |
| Memoria anónima máxima con carga (dos corridas) | — | 176,8 a 177,3 MiB | 69,7 a 69,8 MiB | 3,1 MiB |
| Memoria residente máxima con carga (dos corridas) | 8,2 a 8,3 MiB | 197,0 a 197,6 MiB | 112,8 a 112,9 MiB | 13,1 a 13,2 MiB |
| CPU con carga (dos corridas) | 0,07 a 0,10 s por 50 primeras cargas | 3,5 a 3,7 s por el lote | 51,1 a 51,8 s por el lote (0,26 s por hoja) | 0,2 s |

| Lo que viaja por la red | Antes (sin compresión) | Después (con ADR-0034) | |
|---|---|---|---|
| Primera carga del sitio, pidiendo gzip | 3 819 043 B | **1 263 457 B** | −67 % |
| `GET /examenes/{id}/resultados` (200 hojas), pidiendo gzip | 49 000 B | **7 738 B** | −84 % |
| `GET /examenes/{id}/revision` (200 hojas), pidiendo gzip | 310 467 B | **14 969 B** | −95 % |
| `GET /examenes/{id}/panel`, pidiendo gzip | 6 363 B | **1 124 B** | −82 % |
| `GET /health` | 40 B | 40 B | sin cambio: menos de 1 KB |

Los informes crudos: [`antes.json`](huella-web-y-api/antes.json) y
[`despues.json`](huella-web-y-api/despues.json). El «antes» es el código evaluado con las
refactorizaciones de ADR-0031, `/health` con el commit (ADR-0033), las pruebas de interrupción y
de humo y las herramientas de medición, ninguno de los cuales toca lo que viaja por la red ni la
memoria; el «después» agrega la compresión del sitio y de la API (ADR-0034). Los códigos de commit que aparecen en los informes crudos son los de la rama de trabajo local donde se preparó la entrega; el código medido es el mismo que sube en los commits de la entrega.

## Qué dice la comparación

**En memoria y CPU, las dos piezas caben con margen.** El sitio es la pieza más liviana del
sistema: 8,3 MiB de 32, y casi nada de CPU, porque solo entrega archivos. La API sube de 67 a
177 MiB de memoria anónima al recibir un lote de 95 MB (Python no devuelve al sistema lo que usó),
y queda a menos de la mitad de sus 384. El worker llega a 69,8 MiB anónimos de 96, cerca de lo que
midió `docker stats` en la S14 (78 MiB, R-25): unos 26 MiB de margen.

**Por qué el worker marca 113 MiB de residente y no muere con 96 de límite.** La residente
incluye las bibliotecas mapeadas en memoria (OpenCV y NumPy, unos 43 MiB de `RssFile`). El
contenedor las carga, pero el kernel las puede soltar cuando aprieta el límite; lo que mata al
proceso es la memoria anónima. Por eso la herramienta las separa y muestrea la anónima máxima
durante el lote.

**En la red, las dos piezas mandaban todo sin comprimir.** El navegador pedía gzip en cada
petición y recibía el archivo entero. En el sitio, porque la configuración de
`nginx-unprivileged` trae la compresión comentada; en la API, porque FastAPI no comprime sin el
middleware. La primera carga del sitio (3,8 MB) pesa lo que 78 consultas de resultados, pero la
consulta de resultados se repite cada 3 s mientras el docente espera notas: en los 42 s del lote
son 14 consultas, 686 KB antes y 108 KB después. Las dos importan.

**Lo que hay que vigilar y no se cambió.** nginx arranca con `worker_processes auto`, un worker
por CPU del servidor, no por el cuarto de CPU del contenedor. Medido: 4,8 MiB con un worker, 7,8
con dos, unos 3 MiB por worker. Con diez CPUs o más en el servidor, el sitio se acercaría a sus
32 MB. Cambiarlo es reemplazar la configuración principal de la imagen, que no se puede probar
sin el servidor; si el panel muestra el contenedor del sitio cerca del límite, es lo primero.

**CanvasKit no cuenta en el servidor.** El sitio compilado la pide a `www.gstatic.com`
(`engineRevision` sin `useLocalCanvasKit` en `flutter_bootstrap.js`): unos 5,8 MB que el
navegador baja de Google la primera vez, y que no pasan por el servidor del laboratorio.

## Cómo se repite

Desde `backend/`, con `redis-server` y `nginx` en el PATH y el puerto 8010 libre:

```
git -C .. archive origin/despliegue deploy/sitio/web | tar -x -C /tmp/sitio
python -m herramientas.medir_huella --sitio /tmp/sitio/deploy/sitio/web --hojas 200 \
    --salida ../docs/evidencia/huella-web-y-api/antes.json
```

Para el «después», el sitio lleva los `.gz` que deja el CI (el mismo `find … -exec gzip -k -9 -n`
del job `publicar-despliegue`, corrido sobre la carpeta) y se pasa
`--nginx-conf ../deploy/sitio/default.conf`.

## Entorno y límites

- **En local, sin los topes de CPU ni de memoria del servidor:** procesos de Linux, Python 3.12,
  Redis 7 y nginx 1.24 de Ubuntu, con la configuración de la imagen reproducida en
  `medir_huella.py`. La memoria de un proceso es la misma dentro o fuera de un contenedor; los
  tiempos no, porque aquí el worker tiene una CPU entera y no un cuarto.
- **La base de datos no se midió:** la herramienta corre con los registros en disco. En el
  servidor, Postgres tiene 192 MB y su propio contenedor.
- **Hojas sintéticas** como un escaneo a 200 DPI (unos 480 KB cada una), las de EC-04 (R-01).
