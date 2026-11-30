# Entrega final: la retroalimentación aplicada

La retroalimentación de las sustentaciones finales y de la revisión entre pares, aplicada en código
y en documentos, sin segunda sustentación. La retroalimentación que llegó por escrito es la
evaluación técnica del profesor al corte final (25-nov, sobre `e8de66a`); de pares no llegó ninguna
por escrito, y el equipo sumó lo que salía de sus propios riesgos abiertos.

| # | Elemento | Dónde está |
|---|---|---|
| 1 | **Matriz de retroalimentación:** cada recomendación con su origen | [Matriz](matriz-de-retroalimentacion.md), columnas «Origen» y «Recomendación», con la cita textual de cada una |
| 2 | **Clasificación:** aceptada, rechazada o aplazada | [Matriz](matriz-de-retroalimentacion.md), columna «Clasificación»: 7 aceptadas, 1 rechazada, 6 aplazadas |
| 3 | **Justificaciones** técnicas de cada rechazo y aplazamiento | [Matriz](matriz-de-retroalimentacion.md), filas E-02 a E-08, y [ADR-0031](../adr/0031-dejar-la-complejidad-de-las-herramientas-y-de-las-pruebas-fuera-del-umbral.md) para el rechazo |
| 4 | **Código y pruebas modificados,** con el commit de cada cambio aceptado | [Matriz](matriz-de-retroalimentacion.md), columna «Commits», y la tabla de los cuatro commits al final, uno por integrante |
| 5 | **ADR** nuevos o marcados como reemplazados | [ADR-0031](../adr/0031-dejar-la-complejidad-de-las-herramientas-y-de-las-pruebas-fuera-del-umbral.md), [ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md), [ADR-0033](../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md) y [ADR-0034](../adr/0034-comprimir-lo-que-mandan-el-sitio-y-la-api.md), nuevos; [ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md), con su consecuencia «el reintento sigue siendo manual» reemplazada por ADR-0032 |
| 6 | **Diagramas y arc42** coherentes con el código | [C4](../c4/doc-c4.md): Nivel 2 corregido (tres flechas que el código ya no cumplía) y relación 16 del Nivel 3. [arc42](../arc42/arc42-template-ES.md): 6.1, 6.13 (nueva, con el diagrama de secuencia de la recuperación), 7.1, 8.4, 9, 11 (R-32, R-24, R-34, R-41, R-42) y 11.4 (nueva) |
| 7 | **Ausencia de regresiones:** el pipeline en verde, con el enlace al run | [Regresiones](regresiones.md): los pasos del CI corridos sobre el último commit con código (766 pruebas pasan, contra 732 antes; la prueba de humo pasa). **El enlace al run de GitHub Actions se agrega después del push** |
| 8 | **Retrospectiva:** qué funcionó, qué no y qué haríamos distinto, con una lección por integrante | [Retrospectiva](retrospectiva.md) |

## Lo que cambió, en una línea por recomendación del profesor

| Recomendación | Respuesta | Evidencia |
|---|---|---|
| Probar la recuperación ante una interrupción con el SHA | La prueba encontró que las hojas pendientes no se calificaban nunca; ADR-0032 lo corrige (de 0 a 12 de 12) | [Recuperación](../evidencia/recuperacion-ante-interrupcion.md) |
| Comparar la huella web y la de la API | Medidas lado a lado; ninguna comprimía; ADR-0034 (la primera carga, de 3,82 a 1,26 MB) | [Huella](../evidencia/huella-web-y-api.md) |
| Inventario de hallazgos de severidad alta y su clasificación | Diez hallazgos: cinco corregidos, cinco rechazados con ADR-0031 | [Inventario](../evidencia/inventario-de-hallazgos.md) |
| El SHA servido y la ejecución de punta a punta | `/health` dice el commit (ADR-0033); prueba de humo en cada push y a mano contra el servidor | [Prueba de humo](../evidencia/prueba-de-humo.md) |

## Lo que queda para el equipo después del push

1. Pegar en [Regresiones](regresiones.md) y en la tabla de arriba el enlace al run del CI.
2. Correr «Prueba de humo contra el servidor» desde Actions, con una cuenta dedicada en los
   secretos `QUANTIA_HUMO_CORREO` y `QUANTIA_HUMO_CONTRASENA`, y enlazar el run en
   [Prueba de humo](../evidencia/prueba-de-humo.md).
3. Exportar del tablero de SonarCloud los hallazgos de severidad alta y pegarlos al final del
   [Inventario](../evidencia/inventario-de-hallazgos.md); marcar allí como aceptados los cinco de
   ADR-0031.
