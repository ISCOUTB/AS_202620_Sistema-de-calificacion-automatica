# Recuperación ante una interrupción (corte final)

Esta es la evidencia que pidió la evaluación del corte final (25-nov), apartado C2 y C4:
«probar recuperación ante una interrupción [...] con este SHA; no se acredita el desafío asignado
solo con el diagrama». Tiene la medición sobre el código evaluado, el defecto que encontró, la
medición después de corregirlo y cómo repetir las dos. La decisión que separa una de otra es
[ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md).

---

## Resultado

| Interrupción | Hojas | Antes (sin ADR-0032) | Después (con ADR-0032) | |
|---|---|---|---|---|
| El worker muere a mitad del lote (`SIGKILL` con 3 de 24 leídas) | 24 | 24 de 24, 5,1 s después de reiniciarlo | 24 de 24, 5,2 s | cumplía |
| **La cola está caída mientras se sube el lote** (3 s sin Redis) | 12 | **0 de 12** a los 60 s de volver Redis | **12 de 12**, 7,8 s después de volver Redis | **corregido** |
| Redis muere de golpe con 12 trabajos en la cola (`SIGKILL`) | 12 | 12 de 12, 2,9 s | 12 de 12, 3,0 s | cumplía |

En los tres, al terminar, la cola, la lista en curso, los reintentos y los fallidos quedan vacíos.
El «antes» es el código evaluado (`e8de66a`) con todo lo de esta entrega salvo ADR-0032: las
refactorizaciones de ADR-0031, `/health` con el commit, la compresión, la prueba de humo y las
herramientas de medición, nada de lo cual toca la recepción ni la cola; el «después» agrega
ADR-0032. Los códigos de commit que aparecen en los informes crudos son los de la rama de trabajo local donde se preparó la entrega; el código medido es el mismo que sube en los commits de la entrega.

Los informes crudos: [`antes.json`](recuperacion-ante-interrupcion/antes.json) y
[`despues.json`](recuperacion-ante-interrupcion/despues.json).

## Qué pasa en cada interrupción

**1. El worker muere a mitad del lote.** Al morir tenía 20 trabajos por tomar y 1 en la mano (en
`procesamiento:en-curso`). Al volver a arrancar, `recuperar_en_curso` devolvió ese uno a la cola
con un intento más (`trabajos_recuperados`: 1) y el worker terminó el lote. Es lo que prometen
ADR-0020 y ADR-0023 (punto 11). La prueba automática con el Redis del CI cuenta además los hechos
del registro: como mucho una hoja tiene uno de más, el del trabajo que el worker estaba terminando
cuando murió, y las vistas toman el último de cada hoja, así que el docente ve cada hoja una vez.

**2. La cola está caída durante la carga.** El lote se confirmó en 0,06 s con las 12 hojas como
`pendiente_de_encolar`: guardadas, en la bitácora, reportadas al docente. EC-07 se cumplía. Lo que
no pasaba era lo siguiente: cuando Redis volvió, **ninguna de las 12 se calificó en 60 s**, ni se
iba a calificar, porque nada volvía a publicarlas. ADR-0006 lo había dejado escrito («el reintento
sigue siendo manual») y R-32 lo tenía abierto. Con ADR-0032, la API las reencola con su mismo
`trabajo_id` en la primera pasada después de que Redis vuelve; aquí, con una pasada cada 5 s, las
12 tenían nota 7,8 s después. En el servidor la pasada es cada 60 s.

**3. Redis muere de golpe.** Con el worker en pausa para que los trabajos sigan en la cola, se
esperaron 2 s (el AOF escribe cada segundo) y se mató Redis con `SIGKILL`. Al volver sobre su AOF
tenía los mismos 11 trabajos por tomar y 1 en curso. El worker, al reanudarse, encontró la conexión
rota, devolvió lo que tenía en curso y terminó las 12. Lo que esta prueba no cubre a propósito es
matar Redis en el mismo segundo de la carga: ahí se puede perder lo escrito en el último segundo,
como acepta R-28, y ADR-0032 no lo recupera (sus Consecuencias dicen cómo se cerraría).

## Cómo se repite

Desde `backend/`, con `redis-server` en el PATH y el puerto 8010 libre:

```
python -m herramientas.probar_interrupcion --hojas 24 --espera 60 \
    --salida ../docs/evidencia/recuperacion-ante-interrupcion/despues.json
```

La herramienta arranca Redis (con la misma persistencia que el servidor), la API y el worker como
procesos en un directorio temporal (`herramientas/sistema_local.py`), sube las hojas por la API
como el sitio y sale con código 1 si algún escenario no se recupera. Para repetir el «antes», se
corre lo mismo con el código del commit anterior al del reencolado (sin ADR-0032).

La parte automática corre en cada push: `tests/test_recuperacion_ante_interrupcion.py`, con el
Redis del CI y el worker como proceso, prueba el escenario 1 y el 2.

## Entorno y límites

- **En local, sin los topes de CPU del servidor:** Redis 7, uvicorn y el worker como procesos de
  Linux, Python 3.12, las dependencias de `backend/requirements.txt`. Los tiempos dependen del
  procesador; lo que se evalúa es que las hojas terminen, no cuánto tardan.
- **Hojas sintéticas** como un escaneo a 200 DPI, las mismas de EC-03 y EC-04 (R-01).
- **Un solo worker**, como en el servidor (R-29).
- No se probó en el servidor del laboratorio: interrumpir sus contenedores pide el panel de
  Dokploy, y la prueba de humo (`herramientas/prueba_de_humo.py`) es lo que sí se corre contra él.
