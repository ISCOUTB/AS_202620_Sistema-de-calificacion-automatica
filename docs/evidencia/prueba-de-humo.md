# Prueba de humo de punta a punta (corte final)

La evaluación del corte final (25-nov), apartado C1 y C3, separó tres evidencias que el equipo
presentaba como una: «la URL, la disponibilidad medida y el SHA servido son evidencias distintas.
No se acreditó aquí la ejecución funcional de punta a punta de este SHA». Este documento dice cómo
se acredita ahora cada una.

| Evidencia | Cómo se comprueba | Dónde |
|---|---|---|
| **La URL** | Los enlaces del README | https://calificacion.iscoutb.dev y https://api-calificacion.iscoutb.dev |
| **La disponibilidad** | `GET /health` responde 200 | La prueba de humo, primer paso; el monitor del panel |
| **El SHA servido** | `GET /health` devuelve `revision` ([ADR-0033](../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md)) y el sitio publica `/revision.txt`; los dos tienen que ser el commit esperado | La prueba de humo, pasos 1 y 2 |
| **La ejecución de punta a punta** | El flujo del docente con hojas de respuesta conocida | La prueba de humo, pasos 3 a 8 |

## La prueba

`herramientas/prueba_de_humo.py` hace, contra una API que corre:

1. `GET /health`: responde y su `revision` es la esperada.
2. `GET /revision.txt` del sitio, si se da: el mismo commit que la API.
3. Entra con la cuenta de la prueba (`POST /sesion`).
4. Crea un examen «Prueba de humo …».
5. Registra la clave de 40 preguntas y la habilita.
6. Sube tres hojas escaneadas con marcas completas: todas las respuestas bien, la primera mitad
   bien y ninguna bien.
7. Espera a que el worker las califique y exige `calificada` con 50, 25 y 0 décimas (5,0, 2,5 y
   0,0).
8. El panel del examen cuenta las tres hojas con nota.

Sale con código 1 en el primer paso que no pasa, y su informe dice cuál y por qué. Las pruebas de
la herramienta (`tests/test_prueba_de_humo.py`) comprueban que detecta una API que sirve otro
commit, un sitio que sirve otro commit que la API y una nota equivocada.

## Dónde corre

| Contra qué | Cuándo | Cómo |
|---|---|---|
| **La API y el worker de este commit, como procesos** | En cada push, en el CI, paso «Prueba de humo de punta a punta» del job `backend-tests` | `python -m herramientas.prueba_de_humo --local --redis-del-entorno` |
| **El servidor del laboratorio** | A mano, después de que Dokploy despliega | Actions › «Prueba de humo contra el servidor» › Run workflow (`.github/workflows/humo.yml`), con una cuenta dedicada en los secretos `QUANTIA_HUMO_CORREO` y `QUANTIA_HUMO_CONTRASENA` |

## Resultado en local

Corrida sobre el código de la prueba de humo, con la API y el worker como procesos de esta máquina:
[`prueba-de-humo-local.json`](prueba-de-humo-local.json). Los ocho pasos que aplican (sin sitio)
pasan: `/health` dice el commit que corría, las notas son 50, 25 y 0, y el panel cuenta 3 hojas con nota y
1 aprobado. Las tres hojas se califican en alrededor de un segundo. Los códigos de commit que aparecen en los informes crudos son los de la rama de trabajo local donde se preparó la entrega; el código medido es el mismo que sube en los commits de la entrega.

## Lo que falta: la corrida contra el servidor

**No se corrió contra el servidor del laboratorio desde el entorno donde se preparó esta entrega**:
ese entorno no llega a `*.iscoutb.dev`, y la prueba necesita una cuenta de docente que el equipo
tiene que crear (`python -m herramientas.crear_docente`, agregarla a `DOCENTES` en Dokploy y a los
secretos del repositorio). Además, el primer despliegue después de ADR-0033 es el primero cuyo
`/health` trae `revision`. Los pasos:

1. Hacer push de estos commits a `master` y esperar el CI en verde y el despliegue de Dokploy.
2. Correr el workflow «Prueba de humo contra el servidor» con el SHA de `master`.
3. Enlazar aquí el run y pegar el informe del resumen.
