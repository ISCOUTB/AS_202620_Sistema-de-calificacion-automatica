# Retrospectiva del proyecto (entrega final)

Elemento 8 de la entrega. Lo que funcionó, lo que no y lo que haríamos distinto, con hechos del
repositorio y no con impresiones, y una lección de cada integrante.

## Lo que funcionó

- **Decidir por escrito y medir antes de afirmar.** Treinta y cuatro ADR, cada uno con sus
  alternativas y lo que lo revertiría, y los escenarios de calidad medidos tres veces (S14). Cuando
  la evaluación del corte final pidió evidencia, no hubo que reconstruir por qué se había hecho
  nada: estaba escrito, y lo que faltaba se notaba.
- **Los puertos pagaron lo que costaron.** Pasar la bitácora, los resultados y las revisiones a
  Postgres fue configurar una variable (ADR-0027). En esta entrega, el reencolado de ADR-0032
  reutilizó el mismo `publicar_y_confirmar` de la carga y la misma idempotencia por `trabajo_id`
  del worker (ADR-0016): el arreglo fueron 80 líneas de dominio porque las piezas ya estaban.
- **Cada promesa con su paso en el pipeline.** El contrato, el presupuesto, los modos de fallo, la
  mensajería y ahora la recuperación y la prueba de humo tienen nombre propio en el run: cuando algo
  se rompe, se ve qué promesa se rompió.
- **No inventar lo que no se tiene.** La tabla de revisión entre pares quedó vacía porque no hubo
  revisión (arc42 §11.2), y cada cifra medida en local dice «en local». Esa costumbre fue la que
  hizo creíble esta entrega: lo que no se pudo hacer está dicho como pendiente.

## Lo que no funcionó

1. **Un defecto escrito estuvo casi tres meses a la vista sin que nadie lo tratara como defecto.**
   ADR-0006 (6-sep) dejó escrito que «el reintento sigue siendo manual». R-32 lo repitió y dijo
   que llegaría con A-02. A-02 llegó y el pendiente no. Solo cuando una prueba interrumpió el
   sistema de verdad se vio lo que significaba: 0 de 12 hojas calificadas. Lo teníamos anotado
   como deuda; era una hoja de un estudiante que nunca iba a tener nota.
2. **Una métrica en verde escondía el defecto.** EC-07 pide 0 % de pérdida silenciosa y se cumplía:
   la hoja pendiente quedaba «reportada». Pero el docente no quiere un reporte, quiere la nota. La
   métrica medía un paso intermedio, y la dimos por la promesa entera.
3. **Presentamos como una sola evidencia lo que eran tres.** La URL, que respondiera y que
   corriera el commit evaluado: la tercera no la podía comprobar nadie desde fuera, porque la API
   no decía qué commit servía. Lo sabíamos nosotros, y eso no es evidencia.
4. **Tomamos el Quality Gate en verde como calidad.** Aprobado con 46 incidencias nuevas, y nunca
   miramos cuáles eran: `panel_del_examen` tenía complejidad 44 y nadie lo había notado.
5. **Medimos lo que paga el servidor y no lo que paga el docente.** R-25 midió la memoria y la CPU
   de cada contenedor; nadie miró lo que baja el navegador. Desde el 29-oct el sitio mandaba
   3,8 MB sin comprimir en cada primera carga, y la pantalla de carga, 49 KB cada 3 s.
6. **Los diagramas se quedaron atrás del código.** El C4 Nivel 2 siguió diciendo `BLPOP` cinco
   semanas después de ADR-0020 (25-oct) y Postgres como «previsto» una semana después de
   ADR-0027. Ninguna regla obligaba a tocarlo en el mismo cambio.
7. **El trabajo siguió concentrado.** R-09 lo advirtió desde el principio y no se corrigió: 171
   de los 415 commits del proyecto antes de esta entrega son de una sola cuenta. Lo que una
   persona concentra, nadie más lo revisa: el punto 5 es un ejemplo.
8. **Un compromiso con dueño no se cumplió.** R-34 decía «Dueño: Josué, antes del proyecto final».
   No se hizo, y en esta entrega lo aplazamos con un motivo técnico que debimos haber visto cuando
   lo prometimos: Dokploy construye las imágenes, no el CI.

## Lo que haríamos distinto

- **Cada consecuencia «pendiente» de un ADR, convertida en una prueba que falle** mientras siga
  pendiente, no en una línea de un riesgo. «El reintento sigue siendo manual» habría sido una prueba
  roja el 6-sep.
- **Probar como prueba quien evalúa:** desde fuera, contra el SHA, con procesos de verdad y una
  interrupción a la vez. Lo que encontró esta entrega lo habría encontrado la misma prueba en
  octubre.
- **Escribir los escenarios de calidad sobre el resultado que le importa al usuario** (la nota,
  lo que baja el navegador), y los pasos intermedios como diagnóstico, no como la meta.
- **Leer el tablero del análisis estático cada semana**, no solo el semáforo.
- **Tocar el diagrama en el mismo PR que cambia una relación**, y que la revisión del PR lo pida.
- **Rotar quién construye y quién revisa cada parte**, también el sitio y el pipeline.
- **No poner dueño sin fecha y sin revisar antes que se pueda hacer.**

## Una lección de cada integrante

**Josué Ortega De Arco.** Mantuve el C4 durante el proyecto (once commits) y lo dejé diciendo
`BLPOP` y «previsto» semanas después de que el código cambió. Un diagrama desactualizado es peor
que ninguno, porque quien lo lee le cree. Y prometí el escaneo de las imágenes (R-34) sin
revisar dónde se construyen: un dueño sin fecha y sin un primer paso hecho no es un plan.
**Lección:** el diagrama es parte del cambio, no un documento que se pone al día al final; y antes
de comprometerme con algo, lo pruebo una vez.

**María Restrepo Licona.** Redacté ADR-0025 a ADR-0027. ADR-0027 cambió dónde vive la bitácora
y nunca releí las consecuencias pendientes de los ADR que tocaba, entre ellas la de ADR-0006. En
esta entrega, además, casi reporto que el worker pasaba su límite de memoria (113 MiB de 96)
porque leí el RSS, cuando lo que el límite cuenta es la memoria anónima (69,8). **Lección:** antes
de comparar un número con un umbral, saber qué cuenta el umbral; y al cambiar una pieza, releer lo
que los ADR anteriores dejaron pendiente sobre ella.

**Susana Rosales Castellar.** Escribí buena parte de la evidencia y la migración a Postgres.
Dimos EC-07 por cumplido con 0 % de pérdida silenciosa contando como recibida una hoja que no se
iba a calificar nunca: la cifra era verdad y el sistema fallaba igual. Y la migración la escribí
como un bloque de complejidad 22 que ya corrió en producción y que hoy preferimos no tocar.
**Lección:** una métrica tiene que medir lo que le importa al docente, no un paso del camino; y el
código que va a correr una sola vez en producción también se escribe para que otro lo pueda leer.

**Sebastián Cañas Plata.** Hice el 41 % de los commits y casi todo el sitio. Construí el job que
publica el sitio y nunca medí lo que bajaba el navegador: 3,8 MB sin comprimir durante un mes. Y
tomé el Quality Gate aprobado como prueba de calidad sin abrir el tablero. **Lección:** lo que
concentro, nadie lo revisa, ni siquiera yo; repartir el trabajo también es repartir quién mira, y
un semáforo verde no reemplaza mirar la lista.

## Cómo se trabajó esta entrega

Con Claude como asistente, sobre una copia local del repositorio, sin push hasta que el equipo
revisara (registro de IA, [entrada 29](../ia.md#entrada-29)). Lo que no se pudo hacer desde ese
entorno quedó dicho como pendiente en la evidencia y en la matriz: la prueba de humo contra el
servidor, la exportación del tablero de SonarCloud y el run del CI después del push.
