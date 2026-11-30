# Inventario de hallazgos de severidad alta (corte final)

**Para qué:** la evaluación del corte final (25-nov) dejó la calidad sin bonificación porque «no se
verificó un inventario completo de hallazgos abiertos de severidad alta o superior ni su
clasificación individual». Este documento es ese inventario para el backend, con lo que se hizo
con cada hallazgo. La decisión sobre los que se rechazan está en
[ADR-0031](../adr/0031-dejar-la-complejidad-de-las-herramientas-y-de-las-pruebas-fuera-del-umbral.md).

## 1. Cómo se hizo

El tablero de SonarCloud no se pudo consultar desde el entorno donde se preparó la entrega (la red
solo deja salir a los registros de paquetes y a GitHub). En lugar de esperar, se corrieron en local
las dos reglas de severidad alta que aplican a este backend:

| Regla | Qué mide | Herramienta local | Umbral |
|---|---|---|---|
| `python:S3776` Cognitive Complexity | Cuánto cuesta leer una función: anidamiento, ramas y saltos | `complexipy` 9.0, que implementa el mismo conteo | 15, el de SonarQube por omisión |
| Puntos calientes de seguridad | Construcción de SQL con texto, `eval`, secretos escritos, etc. | `bandit` 1.9 con `-ll` (severidad media o más) | cero |

Comandos, desde `backend/`:

```
complexipy . --max-complexity-allowed 15
bandit -r . -x ./tests -ll
```

**Lo que no cubre:** las reglas de menor severidad del check de SonarCloud (las 46 incidencias
nuevas las incluyen) y el código Dart del sitio. Exportar del tablero la lista con el filtro
*Severity: High, Blocker* y pegarla al final de este documento cierra esa diferencia.

## 2. Antes: al SHA evaluado (`e8de66a`)

| # | Hallazgo | Archivo | Medida | Clasificación |
|---|---|---|---|---|
| H-1 | Complejidad de `panel_del_examen` | `dashboard/panel.py` | 44 | **Aceptado:** se corrige |
| H-2 | Complejidad de `medir` | `herramientas/medir_lectura.py` | 29 | **Rechazado** (ADR-0031, punto 3) |
| H-3 | Complejidad de `revision_del_examen` | `dashboard/revision.py` | 27 | **Aceptado:** se corrige |
| H-4 | Complejidad de `migrar` | `herramientas/migrar_a_postgres.py` | 22 | **Rechazado** (ADR-0031, punto 4) |
| H-5 | Complejidad de `tamano_del_encabezado` | `omr/vision.py` | 22 | **Aceptado:** se corrige |
| H-6 | Complejidad de `recibir_lote` | `ingesta/recepcion.py` | 21 | **Aceptado:** se corrige |
| H-7 | Complejidad de `_cumple_el_esquema` | `tests/test_mensajeria.py` | 18 | **Rechazado** (ADR-0031, punto 5) |
| H-8 | Complejidad de `_diferencias` | `tests/test_contrato.py` | 17 | **Rechazado** (ADR-0031, punto 5) |
| H-9 | Complejidad de `_imports_reales` | `tests/test_fronteras.py` | 17 | **Rechazado** (ADR-0031, punto 5) |
| H-10 | B608: SQL armado con texto (`f"SELECT … FROM {tabla}"`) | `herramientas/migrar_a_postgres.py:78` | severidad media, confianza baja | **Aceptado:** se corrige |

## 3. Después

| # | Qué se hizo | Medida después |
|---|---|---|
| H-1 | El panel suma hoja por hoja en `_Cuentas`, con un paso para la hoja sin nota y otro por pregunta | 2 (el paso más alto, 5) |
| H-3 | La revisión arma cada hoja y cada pregunta en su propia función | 5 (`_hoja_en_revision`, 8) |
| H-5 | El encabezado se lee con un paso para PNG y otro para JPEG | 3 (`_tamano_jpeg`, 14) |
| H-6 | La carga guarda y anota la hoja en `_guardar_y_registrar` y la publica en `publicar_y_confirmar`, que después reutiliza el reencolado de ADR-0032 | 14 |
| H-10 | El nombre de la tabla va con `psycopg.sql.Identifier` | bandit: sin hallazgos |
| H-2, H-4, H-7, H-8, H-9 | Sin cambios, por los motivos de ADR-0031 | igual |

Ninguna función del código que corre en producción (`api`, `worker`, `ingesta`, `omr`,
`calificacion`, `autoria`, `dashboard`, `identidad`, `infraestructura`) pasa de 15. La suite
completa del backend pasa sin cambiar ninguna prueba existente.
