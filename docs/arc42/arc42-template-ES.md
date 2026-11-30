---
date: 2026-08-30
title: "Arquitectura de QuantIA"
---

# **About arc42**

arc42, la plantilla para documentar arquitecturas de software y de sistemas.

Versión de plantilla 9.0. Creada y mantenida por Dr. Peter Hruschka, Dr. Gernot Starke
y colaboradores. Ver [https://arc42.org](https://arc42.org).

**Estado de este documento:** las doce secciones están escritas. La 7 (*Deployment View*) se
escribió el 27 de septiembre de 2026 con el despliegue en Render (ADR-0009 a ADR-0012) y se rehízo
el 29 de octubre con el servidor del laboratorio del curso, en iscoutb.dev
([ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md)),
junto con las secciones 2, 5, 6, 9, 11 y 12.

**Segundo corte (11 de octubre de 2026).** El escenario operativo de este corte es de **límite
de costo**: una ráfaga contra la ruta pública de distractores. La respuesta del sistema está en
[ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md), su
escenario es [EC-09](#ec-09), su recorrido en ejecución es [6.5](#65-ráfaga-contra-la-ruta-de-distractores-ec-09--adr-0015)
y el experimento está en [`../evidencia/experimento-presupuesto.md`](../evidencia/experimento-presupuesto.md).
Con él se actualizaron las secciones 3, 5, 6, 7, 8, 9, 10 y 11, y la sección 11 anota las
divergencias conocidas entre esta documentación y lo desplegado (R-20).

Las secciones 5 y 6 describen **el estado real del código**, no el diseño previsto. Eso las
obliga a envejecer con cada avance: conviene revisarlas (y con ellas la sección 11) en el mismo
*pull request* que añade código, igual que se actualiza el docstring de un módulo cuando cambia
su frontera.


## Contenido

- [1. Introduction and Goals](#1-introduction-and-goals)
  - [1.1 Requirements Overview](#11-requirements-overview)
  - [1.2 Quality Goals](#12-quality-goals)
  - [1.3 Stakeholders](#13-stakeholders)
- [2. Architecture Constraints](#2-architecture-constraints)
  - [2.1 Restricciones técnicas](#21-restricciones-técnicas)
  - [2.2 Restricciones organizativas](#22-restricciones-organizativas)
  - [2.3 Restricciones legales](#23-restricciones-legales)
- [3. Context and Scope](#3-context-and-scope)
  - [3.1 Business Context](#31-business-context)
  - [3.2 Technical Context](#32-technical-context)
  - [3.3 Fuera de alcance](#33-fuera-de-alcance)
- [4. Solution Strategy](#4-solution-strategy)
  - [4.1 Matriz comparativa de los tres estilos frente al árbol de utilidad](#41-matriz-comparativa-de-los-tres-estilos-frente-al-árbol-de-utilidad)
  - [4.2 Tácticas frente a los escenarios priorizados](#42-tácticas-frente-a-los-escenarios-priorizados)
- [5. Building Block View](#5-building-block-view)
  - [5.1 Whitebox Overall System](#51-whitebox-overall-system)
  - [5.2 Level 2](#52-level-2)
  - [5.3 Level 3](#53-level-3)
- [6. Runtime View](#6-runtime-view)
  - [6.1 Arranque y verificación de salud](#61-arranque-y-verificación-de-salud)
  - [6.2 Carga de una hoja escaneada (RF-01 · aspecto A-01 · EC-07)](#62-carga-de-una-hoja-escaneada-rf-01--aspecto-a-01--ec-07)
  - [6.3 Escenarios pendientes](#63-escenarios-pendientes)
  - [6.4 Solicitud de distractores (RF-11 · aspecto A-06 · EC-08)](#64-solicitud-de-distractores-rf-11--aspecto-a-06--ec-08)
  - [6.5 Ráfaga contra la ruta de distractores (EC-09 · ADR-0015)](#65-ráfaga-contra-la-ruta-de-distractores-ec-09--adr-0015)
  - [6.6 Fallos parciales de las integraciones (S11 · ADR-0016)](#66-fallos-parciales-de-las-integraciones-s11--adr-0016)
  - [6.7 Un mensaje de la API al worker (taller de mensajería · ADR-0020)](#67-un-mensaje-de-la-api-al-worker-taller-de-mensajería--adr-0020)
  - [6.8 Lectura y calificación de una hoja (RF-02 a RF-05 · A-02 y A-03 · ADR-0023)](#68-lectura-y-calificación-de-una-hoja-rf-02-a-rf-05--a-02-y-a-03--adr-0023)
  - [6.9 Revisión manual de una pregunta (RF-08 · A-03)](#69-revisión-manual-de-una-pregunta-rf-08--a-03)
  - [6.10 Entrar y usar una ruta protegida (RF-09 · A-05)](#610-entrar-y-usar-una-ruta-protegida-rf-09--a-05)
  - [6.11 Registrar y habilitar la clave de un examen (RF-07 · A-04)](#611-registrar-y-habilitar-la-clave-de-un-examen-rf-07--a-04)
  - [6.12 Crear un examen y ver su panel (RF-05 · A-03 y A-05)](#612-crear-un-examen-y-ver-su-panel-rf-05--a-03-y-a-05)
  - [6.13 Recuperación ante una interrupción (corte final · ADR-0032)](#613-recuperación-ante-una-interrupción-corte-final--adr-0032)
- [7. Deployment View](#7-deployment-view)
  - [7.1 Las seis piezas del despliegue](#71-las-seis-piezas-del-despliegue)
  - [7.2 Entorno local](#72-entorno-local)
  - [7.3 Lo que no se despliega](#73-lo-que-no-se-despliega)
  - [7.4 Limitaciones de este entorno](#74-limitaciones-de-este-entorno)
  - [7.5 El entorno anterior: Render (de la S8 al 29-oct)](#75-el-entorno-anterior-render-de-la-s8-al-29-oct)
- [8. Cross-cutting Concepts](#8-cross-cutting-concepts)
  - [8.1 Mapa de contextos](#81-mapa-de-contextos)
  - [8.2 Lenguaje ubicuo](#82-lenguaje-ubicuo)
  - [8.3 Propiedad de datos](#83-propiedad-de-datos)
  - [8.4 Resiliencia de las integraciones](#84-resiliencia-de-las-integraciones)
  - [8.5 Consistencia de los datos y caché](#85-consistencia-de-los-datos-y-caché)
  - [8.6 Seguridad](#86-seguridad)
  - [8.7 Privacidad y datos personales](#87-privacidad-y-datos-personales)
  - [8.8 La incertidumbre de la lectura](#88-la-incertidumbre-de-la-lectura)
  - [Conceptos transversales todavía sin desarrollar](#conceptos-transversales-todavía-sin-desarrollar)
- [9. Architecture Decisions](#9-architecture-decisions)
- [10. Quality Requirements](#10-quality-requirements)
  - [10.1 Quality Requirements Overview](#101-quality-requirements-overview)
  - [10.2 Escenarios de calidad priorizados](#102-escenarios-de-calidad-priorizados)
  - [10.3 Escenarios complementarios](#103-escenarios-complementarios)
- [11. Risks and Technical Debts](#11-risks-and-technical-debts)
  - [11.1 Amenazas aceptadas (S13)](#111-amenazas-aceptadas-s13)
  - [11.2 Revisión entre pares (S14)](#112-revisión-entre-pares-s14)
  - [11.3 Lo que dejó la medición de la S14](#113-lo-que-dejó-la-medición-de-la-s14)
  - [11.4 Lo que dejó la retroalimentación del corte final](#114-lo-que-dejó-la-retroalimentación-del-corte-final)
- [12. Glossary](#12-glossary)

---
**Convenciones de identificadores usadas en todo el repositorio:**

| Prefijo | Significado | Dónde se define |
|---|---|---|
| `RF-nn` | Requisito funcional | Sección 1.1 de este documento |
| `RNF-nn` | Restricción (técnica, organizativa o legal) | Sección 2 de este documento |
| `QG-n` | Objetivo de calidad | Sección 1.2 de este documento |
| `EC-nn` | Escenario de calidad | Secciones 10.2 y 10.3 de este documento |
| `R-nn` | Riesgo o deuda técnica | Sección 11 de este documento |
| `A-nn` | Aspecto (corte vertical) | [`../aspectos.md`](../aspectos.md) |
| `T-n` | Tensión de calidad | [`../aspectos.md`](../aspectos.md) |
| `ADR-nnnn` | Decisión de arquitectura | [`../adr/`](../adr/) |

# 1. Introduction and Goals

## 1.1 Requirements Overview

**QuantIA** ([ADR-0008](../adr/0008-renombrar-el-sistema-a-quantia.md)) automatiza la evaluación y calificación de exámenes de
opción múltiple para la asignatura de **Cálculo Diferencial** en facultades de ingeniería,
ciencias exactas y economía. El profesor carga su banco de preguntas y su clave de respuestas,
aplica el examen en papel, y el sistema lee las hojas escaneadas mediante **Reconocimiento
Óptico de Marcas (OMR)**, califica contra esa clave y publica los resultados. Un **modelo de
lenguaje (LLM)** está disponible como apoyo opcional durante la preparación del examen, para
proponer distractores diagnósticos (ver [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md)).

El sistema opera en **dos fases temporalmente separadas**, distinción que condiciona toda la
arquitectura:

- **Fase de autoría (antes del examen):** el profesor registra su banco de preguntas y su
  clave de respuestas, opcionalmente pide al sistema que le proponga distractores
  diagnósticos, y habilita el examen. Es una fase sin presión de tiempo real, y es la única en
  la que puede intervenir el modelo de lenguaje.
- **Fase de calificación (después del examen):** el sistema ingesta escaneos, detecta marcas
  y produce notas. Es la fase con exigencias de latencia y de volumen.

### Funcionalidades principales

| ID | Requisito funcional | Fase |
|---|---|---|
| **RF-01** | El sistema debe permitir a un docente autenticado cargar exámenes escaneados (JPG, PNG o PDF), individualmente o en lote, y confirmar su recepción. | Calificación |
| **RF-02** | El sistema debe detectar, para cada pregunta de una hoja escaneada, la casilla marcada, junto con un nivel de confianza asociado a esa detección. | Calificación |
| **RF-03** | El sistema debe marcar como *requiere revisión manual* toda detección cuya confianza no supere el umbral configurado, en lugar de asignar una respuesta arbitraria. | Calificación |
| **RF-04** | El sistema debe comparar las respuestas detectadas contra la clave habilitada del examen y calcular la calificación resultante. | Calificación |
| **RF-05** | El sistema debe presentar los resultados en un dashboard interactivo con notas por curso, estadísticas por examen y por pregunta, y alertas de revisión manual. Las estadísticas por pregunta informan la distribución de respuestas por opción; cuando una opción tiene registrada la etiqueta del error que representa (ver RF-11), la muestra junto a la distribución. | Calificación |
| **RF-06** | El sistema debe permitir a un docente registrar su banco de preguntas de cálculo diferencial (límites, derivadas y simplificaciones algebraicas) junto con la clave de respuestas del examen. | Autoría |
| **RF-07** | El sistema debe presentar al profesor el examen completo (enunciados, opción correcta y distractores) y no debe habilitarlo para calificación hasta que el profesor lo habilite explícitamente, registrando quién lo hizo y cuándo. | Autoría |
| **RF-08** | El sistema debe permitir a un docente resolver manualmente las preguntas marcadas como ambiguas y recalcular la nota afectada. | Calificación |
| **RF-09** | El sistema debe restringir el acceso a usuarios registrados y limitar cada docente a los cursos que tiene autorizados. | Transversal |
| **RF-10** | El sistema debe registrar quién modificó una calificación y cuándo, de forma consultable. | Transversal |
| **RF-11** *(opcional)* | El sistema debe permitir al profesor solicitar, para una pregunta dada, la generación de **distractores diagnósticos** con apoyo de un modelo de lenguaje: opciones incorrectas que corresponden a un error de procedimiento identificable, cada una con la etiqueta del error que representa. El profesor decide cuáles acepta. El sistema opera completo sin invocar nunca esta función (ver [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md)). | Autoría |

## 1.2 Quality Goals

Los cuatro objetivos de calidad primarios que guían la arquitectura. Son objetivos de negocio,
no funcionalidades, y cada uno se hace verificable a través de los escenarios de la sección 10.

| # | Objetivo de calidad | A quién le importa | Por qué es prioritario | Escenarios que lo verifican |
|---|---|---|---|---|
| **QG-1** | **Precisión y validez matemática.** Lectura OMR confiable, y ningún examen calificado con una clave que el profesor no haya revisado y habilitado explícitamente. | Comité Académico, profesores, estudiantes | Una nota mal calculada tiene consecuencias académicas directas y erosiona la confianza en el sistema de forma irreversible. | [EC-01](#ec-01), [EC-05](#ec-05), [EC-08](#ec-08) |
| **QG-2** | **Rendimiento y eficiencia de procesamiento.** Calificar exámenes individuales en segundos y lotes masivos en minutos. | Profesores, TAs | Si calificar con el sistema no es más rápido que calificar a mano, el sistema no tiene razón de existir. | [EC-03](#ec-03), [EC-04](#ec-04) |
| **QG-3** | **Manejabilidad de casos borde (degradación controlada).** Ninguna marca dudosa se convierte en una calificación silenciosamente errónea. | Estudiantes, profesores | Es la contraparte necesaria de QG-1: la precisión perfecta no existe, así que el sistema debe *saber* cuándo no sabe. | [EC-02](#ec-02) |
| **QG-4** | **Seguridad y aislamiento por rol.** Cada docente accede únicamente a los datos y calificaciones de sus cursos autorizados. | Comité Académico, Administradores de TI | Las calificaciones son datos académicos sensibles y su manipulación indebida es un riesgo institucional y legal, no solo técnico. | [EC-06](#ec-06) |

> **Nota sobre disponibilidad y mantenibilidad.** El árbol de utilidad (sección 10.1) las
> incluye como atributos relevantes, pero no se elevan a objetivo primario: en un sistema de
> uso interno y por lotes, una indisponibilidad breve se absorbe reintentando la carga,
> mientras que un error de precisión no se absorbe. Se documentan y se miden, pero no dominan
> las decisiones de diseño.

## 1.3 Stakeholders

| Stakeholder | Rol frente al sistema | Contacto | Expectativas |
|---|---|---|---|
| **Profesores de Cálculo / Cátedra** | Usuario principal | docentes.calculo@utb.edu | Reducir drásticamente el tiempo de calificación de exámenes masivos. Revisar el examen completo antes de habilitarlo, para detectar ambigüedades matemáticas en la clave. Disponer de un dashboard con métricas por curso y por pregunta. |
| **Asistentes de Cátedra (TAs)** | Usuario operativo | tas.ingenieria@utb.edu | Ingesta ágil en lote de imágenes escaneadas. Interfaz clara para resolver manualmente las preguntas clasificadas como ambiguas. |
| **Comité Académico / Dirección de Programa** | Patrocinador y auditor | direccion.sistemas@utb.edu | Alta precisión y confiabilidad de las calificaciones. Seguridad, confidencialidad y auditabilidad del almacenamiento de notas. |
| **Administradores de TI / Sistema** | Operador | admin.sys@utb.edu | Sistema modular, mantenible y desacoplado, con bajo consumo de CPU/memoria. Disponibilidad ≥95% en periodos críticos. |
| **Estudiantes** | Afectado, **no usuario** | — | Que su respuesta sea leída como la marcó y que una marca dudosa no se convierta en un error en su contra. Que sus datos personales se traten conforme a la ley y que pueda ejercer su derecho de revisión de la nota. No interactúan con el sistema (RNF-05); se listan porque son los titulares de los datos y quienes soportan las consecuencias de un fallo de QG-1 y QG-3. |
| **Equipo de desarrollo** | Constructor | Josué Ortega, María Restrepo, Sebastián Cañas, Susana Rosales | Un repositorio que arranque de forma reproducible y una estructura que permita trabajar en la lógica de negocio sin pelear con el montaje. |

---

# 2. Architecture Constraints

Las restricciones fijan los límites del diseño: son condiciones dadas, no decisiones del
equipo. Se clasifican en las tres categorías del curso (**técnicas**, **organizativas** y
**legales**) y cada una indica **de dónde viene**.

Ninguna de estas restricciones es un requisito funcional disfrazado: los requisitos
funcionales están en la sección 1.1 y describen lo que el sistema *hace*; las restricciones
describen el espacio dentro del cual se puede diseñar.

## 2.1 Restricciones técnicas

| ID | Restricción | Origen | Justificación e impacto en el diseño |
|---|---|---|---|
| **RNF-01** | **Stack obligatorio: OMR. El LLM es una capacidad de apoyo, no un paso del flujo.** | Enunciado del problema, ajustado dos veces: por retroalimentación del profesor ([ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md)) y por precisión del equipo sobre el flujo real ([ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md)) | La calificación se realiza mediante OMR: es el único componente sin el cual el sistema no funciona, y obliga a que exista un módulo separado para visión por computador. El LLM queda disponible como capacidad de apoyo en la fase de autoría (RF-11), a solicitud del profesor, y **no participa en ningún paso de la calificación** —lo que además es condición para cumplir EC-03 y EC-04, porque una llamada a un modelo externo dentro del procesamiento de cada hoja rompería el techo de cinco segundos. La versión original incluía también SymPy para validar la clave automáticamente; el profesor confirmó que esa automatización no es necesaria (ADR-0004). Sigue sin ser una decisión libre del equipo, y sigue condicionando la elección de lenguaje por el lado de OpenCV (ver ADR-0003). |
| **RNF-02** | **Entrada: hoja de respuestas estructurada con casillas en posiciones fijas.** | Enunciado del problema | El examen se resuelve en una hoja física de formato estandarizado, no en papel de escritura libre. Obliga a que el layout sea conocido de antemano para que el OMR pueda localizar las marcas por posición, y a incluir marcas de registro que permitan corregir inclinación del escaneo. |
| **RNF-03** | **Solo preguntas evaluables como opción múltiple.** | Consecuencia de RNF-01 y RNF-02 | Al procesar marcas y no expresiones escritas, el sistema solo puede evaluar preguntas con una única respuesta final identificable entre varias opciones. Las preguntas de desarrollo o demostración quedan fuera de alcance. Define directamente cómo se construye el banco de preguntas. |
| **RNF-04** | **Salida obligatoria en dashboard interactivo.** | Enunciado del problema | Los resultados se presentan en un dashboard, no como archivo aislado ni reporte por correo. Fija que la arquitectura incluya una capa de visualización, y que la estructura de datos esté pensada para agregación (por curso, examen y pregunta), no solo para almacenamiento. |

## 2.2 Restricciones organizativas

| ID | Restricción | Origen | Justificación e impacto en el diseño |
|---|---|---|---|
| **RNF-05** | **Usuarios objetivo: profesores y TAs, no estudiantes.** | Enunciado del problema (alcance definido por el cliente) | El sistema está dirigido a docentes y asistentes de cátedra. El estudiante es la fuente de las marcas en la hoja, pero no es usuario ni interactúa con el sistema. Condiciona el diseño de roles y permisos: no existe interfaz ni cuenta de estudiante, y todo el flujo se diseña para el rol docente. |
| **RNF-06** | **Dominio acotado a cálculo diferencial.** | Alcance acordado con el cliente | El alcance temático se limita a límites, derivadas y simplificaciones algebraicas. Acota lo que el LLM debe generar y lo que el profesor debe revisar al aprobar la clave, y evita sobredimensionar el sistema para integrales, ecuaciones diferenciales o álgebra lineal. |
| **RNF-07** | **Arranque reproducible con un solo comando.** | Condición de entrega del curso (`CONTRATO.md`) | El repositorio debe levantarse con un único comando y presentar un esqueleto ejecutable con una prueba automatizada en verde. Es la restricción con más peso en [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md), porque penaliza cualquier topología que exija orquestar varios despliegues. |
| **RNF-08** | **Stack de implementación limitado a las opciones del curso:** backend en NestJS o FastAPI; frontend en Flutter o Next.js. | Impuesta por la asignatura | El equipo no puede elegir libremente el lenguaje ni el framework. Combinada con RNF-01, condiciona fuertemente la elección de backend, porque el ecosistema de visión por computador (OpenCV) solo existe con madurez en Python. En el frontend, lo determinante es la experiencia previa del equipo bajo el cronograma de RNF-09. Resuelta en [ADR-0003](../adr/0003-usar-fastapi-y-flutter.md); [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md) deja constancia de que la elección se sostiene sin cambios aunque SymPy deje de ser obligatorio. |
| **RNF-09** | **Equipo de cuatro estudiantes con dedicación parcial y cronograma fijado por el curso** (cortes en las semanas 5 y 10, entrega final en la 16). | Contexto académico | Limita la complejidad operacional asumible: no hay capacidad para operar infraestructura distribuida ni para sostener varios despliegues. Es uno de los argumentos que sostiene la elección de monolito modular frente a microservicios en ADR-0002. |
| **RNF-10** | **Todos los integrantes deben contribuir al historial del repositorio**, con código y documentación repartidos a lo largo del semestre. | `CONTRATO.md` §10 del curso | Criterio calificado. Obliga a repartir el trabajo por módulos y a usar ramas y *pull requests* en lugar de commits directos de una sola persona, lo que a su vez favorece una descomposición con fronteras claras que puedan asignarse por separado. |
| **RNF-11** | **Repositorio público, en la organización `ISCOUTB` y con la convención de nombres del curso.** | `CONTRATO.md` del curso | Ninguna parte del sistema puede depender de artefactos privados ni de secretos versionados. Cualquier credencial (por ejemplo, la clave del proveedor de LLM) debe leerse de variables de entorno y nunca del repositorio. |
| **RNF-16** | **Costo mensual de US$0 y ninguna cuenta con tarjeta vinculada.** | Política de costos de la «Guía de despliegue y costos» del curso: «Ninguna cuenta personal de pago es obligatoria en este curso.» | Obliga a que toda pieza desplegada quepa en algo que el equipo no paga y que no pide tarjeta. Hasta el 29-oct fue la capa gratuita de Render (servicio web Free, Key Value Free y sitio estático, ADR-0009 a ADR-0012), y descartó cualquier instancia de pago (Starter US$7, disco persistente US$0,25/GB). Desde [ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md) el sistema corre en el servidor del laboratorio del curso, dentro de la cuota del equipo (6 contenedores y 1 GB de memoria sumando los límites, 0,5 CPU por contenedor): el servidor lo paga el curso, y lo que nos corresponde está estimado en [`costo-mensual.md`](../despliegue/costo-mensual.md). La cuota gratuita del proveedor de LLM cae bajo la misma restricción: como no hay tarjeta, se protege con un presupuesto propio en la API ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)). |

## 2.3 Restricciones legales

| ID | Restricción | Origen | Justificación e impacto en el diseño |
|---|---|---|---|
| **RNF-12** | **Tratamiento de datos personales conforme al régimen colombiano de protección de datos** (Ley Estatutaria 1581 de 2012 y normas que la desarrollan). | Marco legal colombiano | Las hojas escaneadas y las calificaciones son datos personales de estudiantes identificables. Obliga a declarar la finalidad del tratamiento, a limitar el acceso a quien tenga una razón legítima (lo que refuerza QG-4) y a aplicar medidas de seguridad sobre el almacenamiento. |
| **RNF-13** | **Ningún dato personal de estudiantes sale hacia el proveedor de LLM.** | Consecuencia de RNF-12 | El LLM solo participa en la fase de autoría, proponiendo distractores diagnósticos cuando el profesor los pide (RF-11). Ninguna hoja escaneada, nombre ni calificación se envía a un servicio de terceros. Esta restricción es la que hace aceptable usar un proveedor externo, y debe preservarse en cualquier evolución del sistema. |
| **RNF-14** | **Política explícita de retención y eliminación de las imágenes escaneadas.** | Principio de finalidad de RNF-12 | Los escaneos no pueden conservarse indefinidamente «por si acaso»: una vez cerrado el periodo de reclamación, deben eliminarse o anonimizarse. Obliga a que el almacén de imágenes tenga un ciclo de vida definido, no solo una operación de guardado. |
| **RNF-15** | **Trazabilidad de las calificaciones para el derecho de revisión del estudiante.** | Reglamento estudiantil de la institución | El estudiante puede reclamar su nota, y la institución debe poder responder con evidencia. Obliga a conservar la imagen de la hoja durante el periodo de reclamación, a registrar quién modificó una calificación y cuándo (RF-10), y a que una nota corregida manualmente sea distinguible de una calculada automáticamente. |

---

# 3. Context and Scope

## 3.1 Business Context

El sistema recibe insumos físicos digitalizados (hojas de respuestas escaneadas) y los
convierte en calificaciones y métricas analíticas para los usuarios docentes.

| Socio de comunicación | Entradas al sistema | Salidas desde el sistema |
|---|---|---|
| **Profesor / TA** | Creación y edición de bancos de preguntas; claves de respuesta; parámetros de evaluación; archivos escaneados (imágenes o PDF); resolución manual de casos ambiguos. | Vistas del dashboard interactivo; reportes consolidados por curso; analítica de ítems por pregunta; alertas de casos dudosos, y la estadística por pregunta, que deja ver un distractor que compite con la respuesta correcta (ver la [ficha del problema](../ficha-problema.md)). |
| **Proveedor de LLM** *(sistema externo: Groq, [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md))* | La pregunta para la que el profesor pide distractores. **Nunca datos personales** (RNF-13). | Distractores diagnósticos candidatos, cada uno con la etiqueta del error que representa. El profesor decide cuáles acepta, y ninguno entra a un examen sin su habilitación (RF-07, [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md)). |

> **Nota de modelado.** La *hoja de respuestas física* no se representa como socio de
> comunicación. Un documento en papel no es un actor ni un sistema: es el **artefacto de
> entrada** que el docente digitaliza y carga. Quien se comunica con el sistema es el docente;
> la hoja es el contenido de esa comunicación. El escáner tampoco aparece: es una herramienta
> ofimática ajena al sistema, cuya salida el docente sube manualmente.

Los actores y sistemas externos de esta sección se corresponden **uno a uno** con los del
diagrama C4 de contexto en [`../c4/doc-c4.md`](../c4/doc-c4.md).

## 3.2 Technical Context

| Canal / Interfaz | Entrada | Salida | Protocolo / Formato | Socio de 3.1 |
|---|---|---|---|---|
| **Interfaz Web (Dashboard)** | Autenticación, gestión de cursos y bancos de preguntas, carga de escaneos, resolución de marcas ambiguas | Notas, gráficos, alertas de ambigüedad y estadística por pregunta | HTTPS · JSON en las respuestas; multipart/form-data en la carga de escaneos. Frontend en Flutter compilado a web. Interfaz descrita campo por campo en [../contrato/openapi.json](../contrato/openapi.json) | Profesor / TA |
| **Canal de ingesta OMR** | Lote de fotos o escaneos de las hojas, en JPG o PNG. Desde el sitio, las fotos salen en gris y con 3 200 px de lado mayor, en tandas de hasta 90 MB | La respuesta de cada pregunta con su confianza (de 0 a 100) y su estado, el código del estudiante y la nota, o la hoja ilegible con su motivo | Carga HTTP multipart; la lectura la hace el worker con OpenCV sobre la hoja de formato v1, carta ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). La carga acepta PDF, pero esta versión no lo lee: la hoja queda ilegible con el motivo | Profesor / TA |
| **Proveedor de LLM** *(opcional)* | Especificación de la pregunta para la que se piden distractores | Distractores candidatos, cada uno con la etiqueta del error de procedimiento que representa, sujetos a la decisión del profesor (RF-11) | HTTPS · JSON, `POST /chat/completions` compatible con OpenAI, contra Groq; clave en la variable `LLM_API_KEY`; 20 s de espera, sin reintentos ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)); a lo sumo 6 solicitudes por minuto y 150 por día, y lo que no cabe se responde con 429 sin salir a la red ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)) | Proveedor de LLM |

## 3.3 Fuera de alcance

- Integración con el sistema académico institucional (publicación automática de notas).
- Interfaz o cuenta para estudiantes (RNF-05).
- Evaluación de preguntas abiertas o de desarrollo (RNF-03).
- Impresión o distribución física de los exámenes generados.
- **Otros formatos de hoja este semestre:** otro papel, más de 40 preguntas o una quinta opción. La única hoja es la v1 (carta, 40 preguntas de A a D), que es con la que se midió cada corte de la lectura y la única que se imprimió y fotografió; un examen sí puede tener menos de 40 preguntas. El motivo y lo que lo reabre están en [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md), punto 1.
- Verificación automática por computación simbólica de la equivalencia entre opciones de la
  clave de respuestas (ver [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md)): esa verificación la hace el profesor manualmente.

---

# 4. Solution Strategy

## 4.1 Matriz comparativa de los tres estilos frente al árbol de utilidad

Antes de elegir estilo se compararon los tres candidatos **contra los escenarios de calidad de
este proyecto**, no en abstracto. La pregunta en cada celda es: *¿este estilo hace más
alcanzable o menos alcanzable este escenario concreto?*

| Escenario / atributo | Capas (Layered) | Hexagonal completa | Monolito modular + asíncrono |
|---|---|---|---|
| **[EC-01](#ec-01)** · Exactitud OMR ≥98% | **Neutro con reserva.** La exactitud depende del algoritmo, no del estilo. Pero el código de detección queda mezclado en una única capa de negocio con la calificación y la autoría, lo que dificulta iterar sobre él de forma aislada. | **Mejora.** El dominio de detección se prueba sin base de datos ni web, lo que permite ciclos de ajuste rápidos sobre el algoritmo. | **Mejora.** El módulo `omr` tiene frontera propia: se puede optimizar y medir sin arrastrar el resto del sistema. |
| **[EC-02](#ec-02)** · Marcas ambiguas ≥99% | **Empeora.** La política de umbral y el manejo de la incertidumbre se dispersan entre la capa de negocio y la de presentación. | **Mejora.** La política de confianza vive en el dominio, aislada de cómo se muestre o se persista. | **Mejora.** Contenida en `omr`, junto a la detección que la produce. |
| **[EC-03](#ec-03)** · ≤5 s por hoja (p95) | **Neutro.** Nada en el estilo ayuda ni estorba a la latencia de una hoja suelta. | **Neutro.** Las capas de indirección añaden un coste despreciable frente al de procesar una imagen. | **Neutro.** |
| **[EC-04](#ec-04)** · 200 hojas en ≤10 min | **Empeora, y es determinante.** El estilo no dice nada sobre concurrencia: el flujo ocurre dentro de la petición, de forma secuencial, y 200 × 5 s = 16,6 min incumple el escenario. | **Neutro.** Es ortogonal al problema: aísla el dominio, pero no resuelve el caudal. | **Mejora, y es determinante.** Es el único de los tres que incorpora cola y workers, que es lo que hace el escenario alcanzable. |
| **[EC-05](#ec-05)** · Validez de la clave 100% | **Empeora.** El flujo de aprobación de la clave y el consumo del LLM quedan acoplados a la infraestructura, y la salida no determinista del LLM se vuelve difícil de aislar para probar. | **Mejora.** Aislar el proveedor de LLM tras un puerto es exactamente lo que permite probar el flujo de aprobación sin depender del servicio externo. | **Mejora.** Se obtiene el mismo beneficio aplicando el aislamiento **solo** en `autoria`, donde compensa, en lugar de en los siete módulos. |
| **[EC-06](#ec-06)** · Aislamiento por curso | **Empeora.** La autorización se reparte entre los controladores de la capa de presentación, sin un lugar único donde auditarla. | **Mejora.** | **Mejora.** El módulo `identidad` concentra la autorización con frontera declarada. |
| **[EC-07](#ec-07)** · Recepción sin pérdida | **Empeora.** Sin cola persistente no hay durabilidad: una caída a mitad del lote pierde el trabajo en curso. | **Neutro.** No aporta durabilidad por sí mismo. | **Mejora.** Separa la carga del procesamiento, que es donde puede garantizarse que nada se pierda. Esa garantía la da hoy la bitácora de recepción de [ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md), no la cola: Redis corre sin persistencia configurada. |
| **Mantenibilidad** *(atributo del árbol)* | **Empeora.** Las capas cortan en horizontal, pero el cambio en este sistema llega en vertical: tocar el OMR no debería tocar el dashboard, y en capas ambos viven en la misma capa de negocio. | **Mejora mucho.** | **Mejora.** Los módulos coinciden con las fronteras funcionales reales y con los aspectos del ADD. |
| **Coste de montaje** *(RNF-07, RNF-09)* | **El más bajo.** Es lo que se monta más rápido con un equipo sin experiencia. | **El más alto.** Puertos y adaptadores en los siete módulos, con curva de aprendizaje, compitiendo con el tiempo de entrega. | **Intermedio.** Siete paquetes con frontera, más el coste de modelar los estados del trabajo asíncrono. |

**Lectura de la matriz.** Capas es el más barato de montar pero empeora cinco de los siete
escenarios, incluidos los dos de mayor impacto. Hexagonal mejora casi todo, pero su coste se
paga por igual en los siete módulos, y en los más delgados (`dashboard`, `identidad`) produce
indirección sin contenido; además no resuelve EC-04, que es el escenario que más aprieta. El
monolito modular con procesamiento asíncrono mejora seis de siete y es el único que hace
alcanzable EC-04, a un coste de montaje intermedio.

De ahí sale la decisión registrada en
[ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md), incluido el matiz de
adoptar el aislamiento hexagonal **de forma selectiva** en los dos puntos donde la matriz
muestra que compensa (el proveedor de LLM y el almacenamiento de imágenes) en lugar de como
política global.

## 4.2 Tácticas frente a los escenarios priorizados

| Decisión | Motivación | Objetivo de calidad | Registro |
|---|---|---|---|
| **Monolito modular** con siete módulos de fronteras explícitas (`autoria`, `ingesta`, `omr`, `calificacion`, `dashboard`, `identidad`, `infraestructura`). | Un único despliegue satisface RNF-07 sin renunciar a fronteras internas claras, que además permiten repartir el trabajo entre los cuatro integrantes (RNF-10). | Mantenibilidad | [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md) |
| **Procesamiento asíncrono con cola de trabajos y workers**; la respuesta HTTP confirma la recepción, no la calificación. | Es la única forma de cumplir EC-04 (200 hojas en ≤10 min) sin romper EC-03 (≤5 s por hoja). Además separa el trabajo pendiente del proceso que atiende la carga, que es lo que permite recuperarlo ante fallos. | QG-2 | [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md) |
| **Umbral de confianza explícito** en la detección OMR, con desvío a revisión manual en vez de decisión automática. | El OMR es intrínsecamente probabilístico. Convertir la incertidumbre en un estado visible del sistema es preferible a ocultarla tras una respuesta inventada. | QG-1, QG-3 | [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md), con el umbral de 70 medido sobre hojas sintéticas; la calibración con hojas reales sigue en R-04 |
| **Habilitación explícita obligatoria antes de calificar un examen**: el profesor revisa el examen completo (enunciados, opción correcta y distractores, incluidos los que haya propuesto el modelo de lenguaje) y lo habilita con su nombre y la fecha. | Dos opciones pueden ser la misma expresión escrita distinto, y un distractor propuesto por el modelo puede ser plausible sin ser correcto. La revisión del profesor es el único filtro antes de calificar, y se mide en EC-05. | QG-1 | [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md) · [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md) |
| **Separación temporal entre fase de autoría y fase de calificación.** | Aísla la dependencia del LLM (lenta, externa, potencialmente costosa) de la ruta crítica de calificación. Es además lo que hace cumplible RNF-13: ningún dato personal circula por el proveedor externo. | QG-2, RNF-13 | Implícita en ADR-0002 |
| **Registro de auditoría sobre las calificaciones** (quién modificó qué y cuándo). | Exigido por RNF-15 para poder responder a una reclamación de nota con evidencia. | QG-4 | Desde RF-08, cada resolución del docente es un hecho con el nombre que escribe y la hora, y la nota automática no se reescribe ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). Verificar ese nombre es de A-05, con su ADR |

---

# 5. Building Block View

> **Estado.** El C4 está cerrado en sus Niveles 1, 2 y 3
> ([`../c4/doc-c4.md`](../c4/doc-c4.md)). El código ya materializa
> parcialmente esos contenedores: el aspecto **A-01 (carga de examen para calificación)** está
> en estado *Construido* según [`../aspectos.md`](../aspectos.md#a-01), con recepción,
> almacenamiento y encolado funcionando de punta a punta. El aspecto **A-06 (distractores
> diagnósticos)** también está *Construido* desde la S9, y en el segundo corte se le agregó el
> presupuesto del proveedor de LLM (ADR-0015). Desde el 6-nov lo están **A-02 (la lectura de la
> hoja) y A-03 (su calificación, con la revisión manual)**, salvo las estadísticas por curso
> ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)).
> A-04 (el registro de la clave) está *Construido en parte* desde ADR-0026, y A-05 (la identidad),
> *Construido en parte*: la entrada con sesión de [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md) y, desde ADR-0028, cada
> examen con su dueño; sin cursos todavía.

## 5.1 Whitebox Overall System

La tabla recorre los elementos del Nivel 2 y su estado de implementación. La correspondencia
con lo que `docker compose up` levanta **no es uno a uno**, y conviene tenerlo presente al leer
los dos documentos juntos:

- La **«Aplicación web»** del C4 se despliega hoy como **dos servicios**: `api`, que atiende la
  API HTTP, y `frontend`, que sirve la interfaz Flutter ya compilada. El C4 los trata como una
  unidad lógica; el `docker-compose.yml` los levanta y reinicia por separado.
- El **«Almacén de imágenes»** no es un servicio sino un **volumen** de Docker, montado en `api`
  y en `worker` para que ambos vean el mismo archivo.
- El **proveedor de LLM** aparece en la tabla porque el Nivel 2 lo dibuja, pero es externo: no se
  despliega con el sistema.

| Contenedor | Responsabilidad (C4 Nivel 2) | Tecnología | Estado de implementación |
|---|---|---|---|
| **Aplicación web** *(lado servidor)* | Autenticación, cursos, preguntas, exámenes, carga de escaneos y consulta de resultados; inicia los trabajos de procesamiento. | FastAPI (`backend/api/main.py`), Uvicorn (servicio `api`). | Expone `GET /health`, `POST /examenes/{examen_id}/hojas` (RF-01, aspecto A-01), `POST /distractores` (RF-11, aspecto A-06) y `GET /metricas` (EC-09, ADR-0015). Desde A-02 y A-03, cinco rutas más (contrato 1.8.0): `GET /examenes` (los exámenes que tienen clave, sin las respuestas), `GET /examenes/{examen_id}/resultados` (la nota de cada hoja, sin el código del estudiante), `GET /examenes/{examen_id}/revision`, `POST /examenes/{examen_id}/hojas/{hoja_id}/revision` (RF-08) y el recorte de cada pregunta en revisión. Desde [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md), `POST /sesion` da el token de una sesión, y todas las rutas salvo `/health`, `/metricas` y esa lo piden (contrato 2.0.0). Desde [ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md), `GET` y `PUT /examenes/{examen_id}/clave` y `POST .../clave/habilitacion` (contrato 2.1.0). Lee el registro de resultados que escribe el worker y es el único que escribe el de revisiones ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). Los cursos, las preguntas y la clave siguen sin ruta (A-04, A-05). Desde [ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md) guarda en su memoria, 24 horas, las propuestas del proveedor para cada pregunta, y [ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md) le da a cada hoja aceptada una identidad propia (`hoja_id`). |
| **Interfaz web** *(parte de «Aplicación web» en el C4)* | Presenta al docente el dashboard, la carga de escaneos y la resolución de marcas ambiguas. | Flutter compilado a web, servido por nginx (servicio `frontend`). | Cuatro pantallas, una carpeta por funcionalidad en `frontend/lib/features/`, con el estado de conexión en la barra superior. **Carga** (A-01) elige el examen de la lista de los que tienen clave, prepara las fotos antes de subirlas y muestra la nota de cada hoja a medida que el worker la lee (A-02, A-03). **Revisión** muestra el recorte de cada pregunta dudosa y guarda lo que resuelve el docente (RF-08). **Pauta y distractores** (A-06) llama a la API. El **Panel** y la clave de Pauta muestran datos de ejemplo bajo un aviso visible, porque las estadísticas de RF-05 y A-04 no están construidos. |
| **Worker de procesamiento** | Ejecuta el OMR, calcula calificaciones y genera alertas de revisión. | Proceso Python (`backend/worker/main.py`), misma imagen que la aplicación web. | Consume la cola y confirma que la hoja encolada por `ingesta` le llegó, registrando en log su identificador, examen, archivo y referencia. **Desde A-02 y A-03 ejecuta el pipeline `omr → calificacion`** (`leer_y_calificar`): lee la hoja, busca la clave del examen por un puerto, califica, guarda un recorte de cada pregunta dudosa en el almacén y deja el resultado en el registro de resultados, del que es el único escritor ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). En EC-04 usó todo su cuarto de CPU y el 81 % de su memoria. Desde la S11 procesa cada trabajo una sola vez aunque la cola lo entregue dos veces ([ADR-0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md)), y sigue siendo la misma imagen y el mismo código que la API por decisión, no por omisión ([ADR-0017](../adr/0017-no-extraer-ningun-modulo-del-monolito-todavia.md)); en el servidor del laboratorio corre en su propio contenedor ([ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md)). Desde el taller de mensajería consume con acuse, reintentos y lista de fallidos, y abre la imagen de cada hoja ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)). |
| **Cola de trabajos** | Desacopla la aplicación web del procesamiento OMR. | Redis 7, adaptador FIFO en `infraestructura/cola.py` (RPUSH/BLPOP). | Implementado y probado contra un Redis real (`backend/tests/test_encolado.py`); sigue siendo, según su propio docstring, «el germen» de lo que EC-07 exige, no una cola de producción con reintentos o acuses de recibo. Desde la S11 la API la espera 2 s y el worker 10 s, sin reintentos ocultos del cliente ([ADR-0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md)); el acuse de recibo sigue pendiente (R-22). Desde el taller de mensajería, el mensaje tiene contrato versionado ([`trabajo-v1.schema.json`](../contrato/trabajo-v1.schema.json)) y la entrega es al menos una vez: listas en curso y de fallidos y un conjunto de reintentos en el mismo Redis ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md), R-22 cerrado). |
| **Base de datos** | Almacena usuarios, cursos, preguntas, claves, exámenes y resultados. | PostgreSQL 16, volumen `datos_postgres`. | Desde [ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md) guarda la bitácora de recepción, los resultados de lectura y las revisiones del profesor; los usuarios, los cursos, las preguntas y las claves todavía no (las claves son archivos, ADR-0026). |
| **Almacén de imágenes** | Conserva las hojas escaneadas, la bitácora de recepción y archivos asociados. | Volumen Docker `almacen_imagenes`, montado en `api` y `worker`. | **Implementado como dos puertos con adaptadores provisionales**: `infraestructura/almacen.py` define el puerto `AlmacenDeImagenes` y el adaptador `AlmacenEnDisco`, que escribe en el volumen con nombres saneados (`nombre_seguro`) para evitar escapes de directorio; `infraestructura/bitacora.py` define `BitacoraDeRecepcion` y `BitacoraEnDisco`, de solo agregado y con `fsync` por línea ([ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md)). Los dos son deliberadamente provisionales: el riesgo R-06 (decisión de persistencia) sigue abierto, y cuando se resuelva solo cambian los adaptadores, no los puertos ni quien los consume. La política de retención de RNF-14 aterrizará aquí y hoy no está implementada. **Desde A-02 y A-03 guarda tres cosas más, cada una detrás de su puerto y con un solo escritor:** la clave de cada examen, un JSON escrito a mano hasta A-04 (`infraestructura/claves.py`, la leen el worker y la API); el registro de resultados (`resultados.py`, lo escribe el worker); y el de revisiones (`revisiones.py`, lo escribe la API). Los recortes de las preguntas dudosas son imágenes del mismo almacén. |
| **Proveedor de LLM** *(externo y opcional)* | Propone distractores diagnósticos durante la autoría. | Groq, modelo `openai/gpt-oss-120b`, con el protocolo de chat de OpenAI ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)). | Lo llama `autoria/proveedor_llm.py` desde la aplicación web, nunca desde el worker (RNF-13). Sin clave, la ruta de distractores responde 503 y nada más cambia. Desde el segundo corte, cada llamada pasa antes por el presupuesto de `autoria/presupuesto.py`: 6 por minuto y 150 por día, y 429 sin salir a la red si no hay cupo (ADR-0015). |

## 5.2 Level 2

Dentro de **Aplicación web** y **Worker de procesamiento** viven los siete módulos fijados en
[ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md), con la frontera de
importación que declara el docstring de cada `__init__.py` y que hace cumplir
`backend/tests/test_fronteras.py` en CI:

| Módulo | Responsabilidad | Requisitos | Importa (declarado) | Estado de implementación |
|---|---|---|---|---|
| **ingesta** | Recepción y validación de archivos escaneados (individual o en lote) y encolado del procesamiento. | RF-01 | `infraestructura`, `identidad` | **Implementado** (`recepcion.py`): valida extensión *y* firma de bytes por archivo, no aborta el lote ante un archivo inválido ni ante un fallo de la cola (ADR-0006), y por cada hoja almacena, acuña el trabajo, registra en la bitácora y solo entonces publica. Expone `recibir_lote`, `motivo_de_rechazo` y `EXTENSIONES_ACEPTADAS` como interfaz pública vía `__all__`. Aún no verifica el `examen_id` contra nada (hueco conocido: depende de `autoria`, A-04) ni que el docente pueda cargar en ese examen: desde [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md) la API pide una sesión, pero todavía no hay cursos (EC-06). |
| **infraestructura** | Persistencia, almacenamiento de imágenes, bitácora de recepción y adaptador de la cola de trabajos. | Transversal | ninguno | **Parcialmente implementado.** `cola.py` (acuñar, publicar y desencolar sobre Redis, con `ColaNoDisponible` como traducción de los errores de redis-py al dominio), `almacen.py` (puerto `AlmacenDeImagenes` + adaptador `AlmacenEnDisco`), `bitacora.py` (puerto `BitacoraDeRecepcion` + adaptadores `BitacoraEnDisco` y `BitacoraEnMemoria`, ADR-0006) y `modelo.py` (el modelo de datos compartido: `ArchivoCargado`, `HojaAceptada`, `ArchivoRechazado`, `ResultadoRecepcion`, `EntradaDeBitacora`) ya tienen código. Desde A-02 y A-03, tres puertos más con sus adaptadores en disco: `claves.py` (`FuenteDeClaves` para el worker y `CatalogoDeClaves` para la lista de exámenes), `resultados.py` (`RegistroDeResultados` y `LectorDeResultados`) y `revisiones.py` (`RegistroDeRevisiones` y `LectorDeRevisiones`); y `modelo.py` declara también la clave, la lectura y la nota, que son de `autoria`, `omr` y `calificacion`. Sigue sin persistencia estructurada (Postgres sin esquema) y sin política de retención (R-06, RNF-14 abiertos). |
| **autoria** | Bancos de preguntas y clave de respuestas, generación opcional de distractores diagnósticos con LLM, y habilitación del examen. | RF-06, RF-07, RF-11 | `infraestructura`, `identidad` | **Implementado en parte** (aspecto A-06): `distractores.py` (los tipos, el puerto `GeneradorDeDistractores` y la regla de qué propuestas llegan al profesor) y `proveedor_llm.py` (el adaptador al proveedor, [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)), y desde el segundo corte `presupuesto.py` (el presupuesto de solicitudes al proveedor, [ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)). Desde A-03, `examenes.py` (la lista de exámenes que tienen clave, sin las respuestas, y desde [ADR-0028](../adr/0028-dar-a-cada-examen-un-dueno-y-un-identificador-distinto-de-su-nombre.md) cada examen con su dueño; y desde [ADR-0029](../adr/0029-guardar-los-distractores-que-el-docente-aprueba.md), `distractores_guardados.py`, los distractores que el docente aprueba), y es la dueña de la clave y su habilitación. Desde [ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md), `registro_de_claves.py` (registrar y habilitar la clave desde la aplicación, y cuándo se puede cambiar). Del banco de preguntas (aspecto A-04, RF-06), desde [ADR-0030](../adr/0030-empezar-el-banco-con-las-preguntas-que-agrega-el-docente.md), `preguntas_del_docente.py`: las que agrega el docente, todavía sin ligarse al examen. |
| **omr** | Detección de marcas y cálculo del nivel de confianza; clasificación de ambigüedad. | RF-02, RF-03 | `infraestructura`, `identidad` | **Implementado** (aspecto A-02, [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)): `formato.py` (la hoja v1), `plantilla.py` (la hoja imprimible), `vision.py` (el único archivo con OpenCV), `decision.py` (la confianza de cada burbuja, la regla de cada pregunta y, desde [ADR-0024](../adr/0024-preseleccionar-en-la-revision-la-unica-intencion.md), la única intención que se preselecciona), `lectura.py` (`leer_hoja` y `leer_hoja_con_recortes`, funciones puras) y `errores.py` (los motivos de una hoja ilegible). |
| **calificacion** | Comparación contra la clave habilitada por el profesor y cálculo de notas; recálculo tras revisión manual. | RF-04, RF-08 | `infraestructura`, `identidad`, `omr` | **Implementado** (aspecto A-03): `nota.py` (`calificar`, el veredicto de cada resolución, `nota_vigente`) y `revision.py` (`resolver_preguntas`, el caso de uso de RF-08). Recibe la lectura como tipo de `modelo.py`, así que hoy no importa `omr`. |
| **dashboard** | Presentación de resultados y agregaciones por curso, examen y pregunta. | RF-05 | `infraestructura`, `identidad`, `calificacion` | **Implementado en parte** (aspecto A-03): `resultados.py` (la nota vigente de cada hoja, sin el código del estudiante) y `revision.py` (las preguntas en revisión con su recorte, sin la respuesta correcta). Desde [ADR-0028](../adr/0028-dar-a-cada-examen-un-dueno-y-un-identificador-distinto-de-su-nombre.md), `panel.py`: las cifras de cada examen, con la distribución de notas, las marcas y los aciertos por pregunta. Las agregaciones por curso siguen sin código. |
| **identidad** | Autenticación, roles y aislamiento de datos por curso. | RF-09, RF-10 | `infraestructura` | **Implementado en parte** ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)): `contrasenas.py` (scrypt), `sesiones.py` (el token firmado y su vencimiento) y `docentes.py` (la lista `DOCENTES` y la entrada). Solo lo usa `api`, en `POST /sesion` y en la dependencia de cada ruta. Los roles y el aislamiento por curso siguen sin código (EC-06); el dueño de cada examen lo comprueba `api` con `autoria` ([ADR-0028](../adr/0028-dar-a-cada-examen-un-dueno-y-un-identificador-distinto-de-su-nombre.md)). |

`api/main.py` es la traducción entre HTTP y dominio: entrega sus dependencias (almacén, bitácora,
cliente de cola) vía `Depends` y las construye la primera vez que se piden, no al importar,
precisamente para que arrancar la aplicación (y probarla) no exija que el volumen o Redis existan.
El almacén y la bitácora se construyen por petición; el cliente de cola, desde los arreglos del 19-oct, se crea
una vez y se reusa, para no repetir la conexión y el saludo inicial de Redis en cada lote.
`worker/main.py` comparte esa misma base de
dominio. Los bordes de importación que existen hoy, todos dentro de lo declarado: `api/main.py`
importa `autoria`, `calificacion`, `dashboard`, `ingesta` e `infraestructura`; `api/settings.py`
importa `autoria`, `ingesta` e `infraestructura` (los valores por omisión de los presupuestos y de
las rutas de los registros); `ingesta` importa `infraestructura`; `worker/main.py` importa `omr`,
`calificacion` e `infraestructura`; `dashboard` importa `calificacion` e `infraestructura`;
`calificacion` y `omr` importan `infraestructura`; y `autoria/examenes.py` importa
`infraestructura.claves`. A `identidad` solo la importa `api`, desde ADR-0025: ningún módulo del
dominio la necesita todavía.

## 5.3 Level 3

Los aspectos **A-01**, **A-02**, **A-03** y **A-06** tienen estructura interna suficiente para
bajar a Nivel 3; `identidad` tiene desde ADR-0025 la autenticación, que la API usa como un servicio,
y `autoria` registra la clave desde ADR-0026, sin el banco de preguntas (ver 5.2).

**Dentro de `ingesta` (aspecto A-01):**

| Componente | Responsabilidad |
|---|---|
| `recibir_lote()` | Orquesta el lote completo: por cada archivo, valida, y si es válido, almacena y encola; siempre devuelve un `ResultadoRecepcion` con aceptadas y rechazados. |
| `motivo_de_rechazo()` | Valida extensión declarada (RF-01: JPG, PNG, PDF) y la firma real de los primeros bytes del archivo, para que renombrar un archivo no lo haga pasar. |

**Dentro de `infraestructura` (soporte de A-01):**

| Componente | Responsabilidad |
|---|---|
| `AlmacenDeImagenes` (puerto) | Contrato que `ingesta` conoce: `guardar(examen_id, nombre_archivo, contenido) -> referencia`. |
| `AlmacenEnDisco` (adaptador provisional) | Escribe en el volumen compartido, con nombre único por UUID y saneado (`nombre_seguro`) para que un nombre hostil no escape del directorio del examen. |
| `cola.py` (`encolar`/`desencolar`) | Adaptador FIFO sobre Redis, ya descrito en 5.1. |
| `modelo.py` | Dataclasses inmutables compartidas por los siete módulos (`ArchivoCargado`, `HojaAceptada`, `ArchivoRechazado`, `ResultadoRecepcion`, `EntradaDeBitacora`), sin dependencias fuera de la librería estándar. |

**Dentro de `autoria` (aspecto A-06 y escenario EC-09):**

| Componente | Responsabilidad |
|---|---|
| `proponer_distractores()` y `filtrar_propuestas()` | La regla de qué propuestas llegan al profesor y con qué motivo se descartan las demás (`distractores.py`). |
| `GeneradorDeDistractores` (puerto) | Contrato hacia el proveedor de LLM: `proponer(pregunta) -> list[DistractorPropuesto]`. |
| `GeneradorCompatibleConOpenAI` (adaptador) | Capa anticorrupción hacia Groq: traduce la pregunta a `POST /chat/completions` y la respuesta a `DistractorPropuesto` (`proveedor_llm.py`, ADR-0013). |
| `GeneradorConPresupuesto` (adaptador) | Implementa el mismo puerto: reserva un cupo en `PresupuestoDeSolicitudes` y solo entonces delega en el adaptador de Groq; sin cupo levanta `PresupuestoAgotado` sin salir a la red (`presupuesto.py`, ADR-0015). |
| `PresupuestoDeSolicitudes` | Dos ventanas deslizantes, de 60 s y de 24 h, en la memoria del proceso de la API; publica su `EstadoDelPresupuesto` para `GET /metricas`. |

**Dentro de `omr` (aspecto A-02):**

| Componente | Responsabilidad |
|---|---|
| `FORMATO_V1` (`formato.py`) | La hoja como datos: carta, las cuatro marcas, las 40 filas de A a D y las ocho columnas del código, en milímetros. La plantilla y la lectura salen de la misma definición. |
| `vision.py` | Píxeles dentro, píxeles o números fuera: el tamaño por el encabezado, decodificar en gris, las marcas, la orientación, enderezar, ajustar cada burbuja, medirla contra su anillo de papel y recortar la fila de una pregunta. |
| `decision.py` | Números dentro, decisiones fuera: la confianza de cada burbuja y el estado de cada pregunta y de cada columna del código, con el umbral. Se prueba sin imágenes. |
| `leer_hoja()` y `leer_hoja_con_recortes()` (`lectura.py`) | La lectura completa, en el orden de ADR-0023, como función pura: no conoce la cola, el disco ni la clave. |

**Dentro de `calificacion` (aspecto A-03):**

| Componente | Responsabilidad |
|---|---|
| `calificar()` | Compara cada fila con la clave habilitada y arma la `CalificacionDeHoja`: décimas de 0 a 50, provisional si queda algo por revisar. |
| `resolucion_con_opcion()`, `resoluciones_vigentes()` y `nota_vigente()` | Convierten la opción que eligió el docente en un veredicto con la clave guardada en la calificación, se quedan con la última resolución de cada pregunta y recalculan. |
| `resolver_preguntas()` (`revision.py`) | El caso de uso de RF-08: comprueba que cada pregunta siga por revisar, calcula la nota vigente y solo entonces registra las resoluciones. |

**Dentro de `dashboard` (aspecto A-03, en la aplicación web):**

| Componente | Responsabilidad |
|---|---|
| `resultados_del_examen()` | La nota vigente de cada hoja, su estado y si fue revisada, sin el código del estudiante, para `GET /examenes/{examen_id}/resultados`. |
| `revision_del_examen()` y `referencia_del_recorte()` | Las hojas con preguntas por revisar, con lo que se ve en cada burbuja y su recorte, sin la respuesta correcta; y la referencia del recorte, que sale del registro y nunca de lo que manda el cliente. |

**Los puertos que agregaron A-02 y A-03, en `infraestructura`:**

| Puerto | Quién lo usa | Adaptador provisional |
|---|---|---|
| `FuenteDeClaves` y `CatalogoDeClaves` | El worker, para calificar; `autoria`, para la lista de exámenes | `ClavesEnDisco`, un JSON por examen en `RUTA_CLAVES` |
| `RegistroDeResultados` y `LectorDeResultados` | El worker escribe; `dashboard` y `calificacion` leen | `ResultadosEnDisco`, de solo agregado con `fsync` por línea |
| `RegistroDeRevisiones` y `LectorDeRevisiones` | `calificacion` escribe desde la API; `dashboard` lee | `RevisionesEnDisco`, igual |

A-04 se documenta a Nivel 3 cuando tenga código, según [`../aspectos.md`](../aspectos.md). Lo que ya
existe de A-05 está en el Nivel 3 del C4, como el componente `identidad` de la aplicación web.

---

# 6. Runtime View

> **Estado.** Los escenarios de negocio con código real son la carga de un examen (RF-01,
> aspecto A-01, [EC-07](#ec-07), en 6.2), la solicitud de distractores (RF-11, aspecto A-06,
> [EC-08](#ec-08), en 6.4), desde el segundo corte la ráfaga contra esa ruta ([EC-09](#ec-09),
> en 6.5), y desde el 6-nov la lectura y la calificación de una hoja (A-02 y A-03, en 6.8) y la
> resolución manual de una pregunta dudosa (RF-08, en 6.9). Lo que sigue bloqueado, el registro y la
> banco de preguntas (A-04) y el aislamiento por curso (A-05), está en 6.3 con lo que falta para
> desbloquearlo. Desde ADR-0025, la entrada con sesión está en 6.10, y desde ADR-0026, el registro
> y la habilitación de la clave, en 6.11.

## 6.1 Arranque y verificación de salud

Verifica RNF-07. Cambió en la entrega final: `/health` dice qué commit sirve y la API arranca el reencolado.

1. `docker compose up` levanta `redis`, `postgres`, `api`, `worker` y `frontend`.
2. `api` instancia la aplicación FastAPI (`backend/api/main.py`), configurando CORS con el
   origen leído de `ALLOWED_ORIGIN`.
3. Un cliente hace `GET /health` y recibe `200 {"status": "ok", "revision": "<sha>"}` sin tocar
   Redis, Postgres ni ningún módulo de dominio. Desde
   [ADR-0033](../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md), `revision` es el
   commit de `master` que sirve la API (el CI lo escribe en la rama `despliegue`), o
   `desconocida` en local.
4. Si `REENCOLAR_PENDIENTES_CADA_SEGUNDOS` es mayor que cero (60 en el servidor), `api` arranca un
   hilo que reencola lo pendiente en la bitácora (ver 6.13).

**Prueba que lo verifica:** `backend/tests/test_arranque.py`; de punta a punta, la prueba de humo
(`herramientas/prueba_de_humo.py`), que el CI corre en cada push.

## 6.2 Carga de una hoja escaneada (RF-01 · aspecto A-01 · EC-07)

Es el primer recorrido de extremo a extremo del sistema: una hoja sale del disco del docente y
llega, ya registrada, hasta el log del worker en otro contenedor.

1. El profesor (o TA) sube uno o varios archivos a
   `POST /examenes/{examen_id}/hojas` desde la aplicación web.
2. `api/main.py` lee cada archivo (`UploadFile`) y arma la lista de `ArchivoCargado`
   (nombre + bytes); construye por dependencia el almacén (`AlmacenEnDisco`) y el cliente de
   cola, sin tocarlos al importar el módulo.
3. Llama a `ingesta.recibir_lote(examen_id, archivos, almacen, cliente_cola, nombre_cola,
   bitacora)`, que procesa el lote **archivo por archivo, sin abortar ante uno inválido ni ante
   un fallo de la cola**:
   - `motivo_de_rechazo()` revisa la extensión declarada y la firma de los primeros bytes. Si
     falla cualquiera de las dos, el archivo se reporta como *rechazado con motivo* y el lote
     sigue con el siguiente.
   - Si el archivo es válido son cuatro pasos y el orden es deliberado ([ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md)):
     `almacen.guardar()` lo escribe en el volumen bajo un directorio por examen, con nombre
     saneado y único (UUID); `cola.preparar_trabajo()` acuña el trabajo y su identificador **sin
     tocar la cola**; `bitacora.registrar()` deja constancia en disco de que esa hoja está
     adentro; y solo entonces `cola.publicar()` hace `RPUSH`, seguido de
     `bitacora.confirmar_encolada()`. Almacenar antes de encolar evita que un trabajo apunte a
     una imagen que todavía no existe; registrar antes de publicar evita lo contrario, que la
     imagen exista y nadie sepa que está ahí.
   - **Si la cola no responde**, `publicar()` levanta `ColaNoDisponible` y la hoja se reporta
     como *aceptada* con estado `pendiente_de_encolar`, no como rechazada: está almacenada y
     registrada, y su reintento no debería costarle al docente volver a subir el archivo.
4. El endpoint responde **siempre 200** (una petición sin archivos es la excepción: 422),
   con el reporte completo: cuántos archivos se procesaron, cuáles quedaron aceptados (con su
   `referencia` y `trabajo_id`) y cuáles rechazados (con el motivo). Un lote mixto no es un
   error — devolver un error obligaría al docente a reenviar el lote entero, justo lo que
   EC-07 quiere evitar.
5. En paralelo, `worker/main.py` sigue en su ciclo `desencolar()` sobre la cola que nombra
   `NOMBRE_COLA` (`BLPOP`, timeout 5 s), la misma variable de entorno que lee `api/settings.py`. Al recibir el trabajo, registra en log su `id`,
   el `examen_id`, el `nombre_archivo` y la `referencia`. Desde A-02 y A-03, además, lee la hoja
   y la califica: ese recorrido sigue en [6.8](#68-lectura-y-calificación-de-una-hoja-rf-02-a-rf-05--a-02-y-a-03--adr-0023).
6. Si Redis falla de forma transitoria, el worker captura `redis.exceptions.RedisError`,
   espera 5 segundos y reintenta el ciclo sin caerse.

**Lo que este recorrido demuestra y lo que no.** Está verificado que ningún archivo del lote
desaparece sin dejar traza y que el identificador de trabajo que ve el docente en pantalla es el
mismo que aparece en el log del worker, en otro contenedor — evidencia de que el recorrido cruza
de verdad la cola. **Las dos cifras de EC-07 ya están medidas**, con el procedimiento y sus
límites en [`../evidencia/medicion-ec07.md`](../evidencia/medicion-ec07.md): 1,744 s de
confirmación para un lote de 200 hojas contra un umbral de 10 s, y 0 % de pérdida silenciosa
contra un umbral de 0 %. La segunda cifra valía 100 % antes de ADR-0006, y esa medición es la
que motivó la decisión.

**Lo que sigue sin demostrarse, y conviene no confundirlo con lo anterior:** la durabilidad ante
la caída del sistema operativo, que `fsync` defiende pero que solo se comprobaría cortándole la
corriente a la máquina; el reintento automático de las hojas pendientes, que no llegó con A-02
(R-32); y el tiempo con un Redis real, ya que la medición usa una cola sustituta y por eso
su cifra de latencia es una cota inferior.

**Pruebas que lo verifican:** `backend/tests/test_recepcion.py` (la regla de negocio, sin
Redis ni servidor) y `backend/tests/test_carga_hojas.py` (el endpoint visto desde fuera, con
`dependency_overrides` sustituyendo almacén y cola). En el frontend,
`frontend/test/features/carga_test.dart` cubre que la pantalla de carga no ofrece subir si el
backend no responde, que el reporte distingue una falla de red de un rechazo y que una hoja
`pendiente_de_encolar` no aparece como encolada. El contrato de este recorrido está versionado en
[`../contrato/openapi.json`](../contrato/openapi.json) y lo vigila
`backend/tests/test_contrato.py`, que el pipeline ejecuta como paso propio; que esa prueba falla
de verdad ante un cambio incompatible está comprobado en
[`../evidencia/prueba-de-contrato-falla.md`](../evidencia/prueba-de-contrato-falla.md).

**Desde la S11**, el paso 3 tiene un techo propio para la cola lenta (la API se rinde en 2 s, no en
10) y el paso 5 descarta el trabajo que llega dos veces. Lo que pasa en cada caso de fallo de este
recorrido está en [6.6](#66-fallos-parciales-de-las-integraciones-s11--adr-0016).

**Desde [ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md)**, en el paso 3 `ingesta` acuña además la identidad de cada hoja,
`hoja_id`, distinta de la de su trabajo: la entrada de bitácora, el trabajo que viaja por la cola y
la respuesta llevan la misma, y el worker la registra. La bitácora es la fuente de verdad del estado
de la hoja; el `estado` de la respuesta es la instantánea del paso 4. Las garantías de cada paso
están en la [tabla de consistencia](../evidencia/consistencia-y-cache.md), filas C-01 a C-05.

## 6.3 Escenarios pendientes

| Escenario | Recorre | Verifica | Bloqueado por |
|---|---|---|---|
| Registro del banco de preguntas | RF-06 | EC-05 | `autoria` con las preguntas que agrega el docente, sin ligarse al examen (aspecto A-04, ADR-0030). La clave y su habilitación ya se registran desde la aplicación (6.11), y los distractores están construidos (6.4) |
| Resolución manual limitada a los docentes del curso | RF-08, RF-10 | EC-06 | Sin cursos (A-04, A-05). Desde ADR-0025 la resolución pide sesión y queda a nombre del docente que entró (6.9 y 6.10), y desde ADR-0028 solo el dueño del examen la hace (6.12) |
| Estadísticas por pregunta y por curso | RF-05 | Ninguno declarado | Desde ADR-0028, el Panel con las cifras de cada examen (6.12); por curso, no |

**Salieron de esta tabla el 6-nov:** la detección de marcas, la calificación de un lote y la
resolución manual de una marca ambigua, que se recorren en 6.8 y 6.9.

## 6.4 Solicitud de distractores (RF-11 · aspecto A-06 · EC-08)

El profesor pide distractores diagnósticos para una pregunta. La llamada pasa por `api`, `autoria`
y el proveedor externo; ninguna parte de la calificación interviene (ADR-0005).

```mermaid
sequenceDiagram
    actor P as Profesor o TA
    participant API as api, POST /distractores
    participant A as autoria, regla
    participant G as autoria, adaptador
    participant L as Groq, externo
    P->>API: enunciado, respuesta correcta y cantidad
    API->>API: valida la solicitud, 422 si está mal formada
    API->>A: proponer_distractores(pregunta, generador)
    A->>G: proponer(pregunta)
    G->>L: POST /chat/completions, solo con la pregunta (RNF-13)
    L-->>G: JSON con las propuestas
    G-->>A: DistractorPropuesto, sin juzgarlos
    A->>A: descarta la que repite la respuesta correcta, las repetidas, las sin etiqueta y las que sobran
    A-->>API: propuestas y descartadas, cada una con su motivo
    API-->>P: 200
```

**El camino degradado** ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)):
- **Sin clave configurada**, la ruta responde 503 sin salir a la red.
- **Si el proveedor no responde en 20 s, rechaza la solicitud** (cuota agotada, clave rechazada) **o
  devuelve algo ilegible**, el adaptador levanta `ProveedorNoDisponible`, y la ruta responde 503
  con el motivo para el profesor.
- **No hay reintentos.** El registro manual de preguntas y la calificación no dependen de este
  camino.
- **Si no hay cupo en el presupuesto** (6 por minuto, 150 por día), la ruta responde 429 con
  `Retry-After` antes de llegar al adaptador, sin salir a la red ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)).
  El recorrido completo está en 6.5.

Cada solicitud deja un evento JSON, `distractores_propuestos` o `proveedor_no_disponible`, con la
duración y los tokens: es la métrica de [EC-08](#ec-08).

**Desde [ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md), antes del presupuesto está la caché de propuestas.** Si la misma pregunta
(el mismo enunciado y la misma respuesta correcta, sin contar espacios, y la misma cantidad) se pidió
en las últimas 24 horas con el mismo modelo y las mismas instrucciones, las propuestas guardadas pasan
otra vez por la regla y se responden con `desde_la_cache: true`, sin reservar cupo ni salir a la red.
«Pedir otras propuestas» manda `otras: true`, que salta la caché y reemplaza lo guardado. Lo que no
entra: un 503, un 429 o una respuesta sin propuestas. La política completa está en
[`consistencia-y-cache.md`](../evidencia/consistencia-y-cache.md).

## 6.5 Ráfaga contra la ruta de distractores (EC-09 · ADR-0015)

Es el escenario operativo del segundo corte, de límite de costo. Alguien lanza veinte solicitudes
seguidas contra `POST /distractores`: un profesor que insiste, un script, o alguien fuera del curso
que encontró la URL pública (R-17). Antes de ADR-0015 las veinte llegaban a Groq, y el proveedor
cortaba las que pasaban de su límite por minuto con un 503 para todos. Desde ADR-0015 la API corta
primero.

```mermaid
sequenceDiagram
    actor C as Cliente de la URL pública
    participant API as api, POST /distractores
    participant P as autoria, presupuesto
    participant G as autoria, adaptador
    participant L as Groq, externo
    loop solicitudes 1 a 6 del minuto
        C->>API: enunciado y respuesta correcta
        API->>P: reservar()
        P-->>API: hay cupo, queda reservado
        API->>G: proponer(pregunta)
        G->>L: POST /chat/completions
        L-->>G: propuestas
        G-->>API: DistractorPropuesto, filtrados por la regla
        API-->>C: 200
    end
    loop solicitudes 7 a 20
        C->>API: enunciado y respuesta correcta
        API->>P: reservar()
        P-->>API: PresupuestoAgotado, ventana del minuto
        API->>API: evento presupuesto_agotado en el registro
        API-->>C: 429 con Retry-After, sin salir a la red
    end
    C->>API: GET /metricas
    API->>P: estado()
    API-->>C: enviadas 6, rechazadas 14
```

1. Cada solicitud válida (la mal formada sale antes con 422, y la que llega sin proveedor
   configurado, con 503) pide un cupo a `PresupuestoDeSolicitudes.reservar()`, bajo un candado,
   porque la ruta corre en el grupo de hilos de FastAPI.
2. Si cabe en la ventana de 60 s y en la de 24 h, el cupo queda reservado y la solicitud sigue el
   recorrido de 6.4. Cuenta aunque el proveedor falle después.
3. Si no cabe, `GeneradorConPresupuesto` levanta `PresupuestoAgotado` sin llamar al adaptador. La
   API deja el evento `presupuesto_agotado` en el registro y responde 429, con el motivo en
   `detail` y los segundos que faltan en `Retry-After`.
4. `/health` y la carga de hojas no pasan por el presupuesto: siguen respondiendo durante la ráfaga.
5. `GET /metricas` publica lo usado en las dos ventanas y lo enviado y cortado desde el arranque.

**Lo que demuestra el experimento y lo que no.** Medido en local con un proveedor que aplica el
límite publicado de Groq, la ráfaga pasa de 20 solicitudes en el proveedor y 11 cortes por cuota a
6 y 0, y los 14 rechazos de la API tardan 2 ms de mediana
([experimento](../evidencia/experimento-presupuesto.md)). No demuestra el reparto entre clientes,
que no existe (R-19), ni el comportamiento tras un reinicio, que vacía el presupuesto (R-18).

**Pruebas que lo verifican:** `backend/tests/test_presupuesto.py` (las ventanas, con un reloj falso)
y `backend/tests/test_ruta_distractores.py` (el 429, `Retry-After` y `/metricas` vistos desde fuera),
que el pipeline corre como paso propio, «Escenario del segundo corte».

## 6.6 Fallos parciales de las integraciones (S11 · ADR-0016)

Es el recorrido de 6.2 cuando la cola no se porta bien. La S11 pide los tres casos de la
integración principal (que el otro lado no responda, que responda tarde y que responda dos veces),
y la tabla completa, con las tres integraciones y trece modos, está en
[`modos-de-fallo.md`](../evidencia/modos-de-fallo.md). Aquí van los dos que cambiaron el código.

```mermaid
sequenceDiagram
    actor D as Docente
    participant API as api e ingesta
    participant B as bitácora
    participant R as Redis, lento
    participant W as worker
    D->>API: lote de 200 hojas
    API->>B: registrar(hoja 1)
    API->>R: RPUSH trabajo 1
    Note over API,R: no contesta: la API se rinde a los 2 s
    API->>B: hoja 1 pendiente_de_encolar
    API->>B: hojas 2 a 200 registradas y pendientes, sin insistir
    API-->>D: 200 con el lote completo, en 2,0 s
    Note over R: el RPUSH de la hoja 1 sí había entrado
    API->>R: reintento desde la bitácora (previsto, R-32), mismo trabajo_id
    R-->>W: trabajo 1
    W->>R: SET trabajo-visto:1 NX EX
    R-->>W: OK, primera vez
    W->>W: procesa la hoja
    R-->>W: trabajo 1, otra vez
    W->>R: SET trabajo-visto:1 NX EX
    R-->>W: ya estaba
    W->>W: registra trabajo_repetido y no procesa
```

1. **Responde tarde (MF-02).** La API pide el cliente de la cola con 2 s de espera para conectar y
   para responder, y sin reintentos propios. Contra un Redis que acepta la conexión y no contesta,
   la primera hoja se rinde a los 2 s y el lote deja de insistir (ADR-0006): las 200 quedan
   pendientes en la bitácora y el docente recibe la confirmación en 2,017 s. Antes de ADR-0016, con
   la espera de 10 s del worker, tardaba 10,017 s, fuera del techo de EC-07.
2. **Responde dos veces (MF-03).** Un `RPUSH` que venció en el cliente pudo haber entrado. Cuando la
   hoja se republique desde la bitácora, llevará el mismo `trabajo_id`, y el worker recibirá dos
   veces el mismo trabajo. Antes de procesar, el worker hace `SET trabajo-visto:<id> NX EX` de 7
   días: la primera entrega se procesa, la segunda se registra como `trabajo_repetido`. Si Redis
   falla en ese momento, el trabajo se procesa igual y queda `idempotencia_sin_comprobar`.
3. **No responde, de los dos lados (MF-01 y MF-04).** Lo resolvía ya ADR-0006 para la API; el
   worker captura el error, espera 5 s y vuelve a pedir.
4. **El worker muere después de retirar el trabajo (MF-06).** No está resuelto: la lista no tiene
   acuse de recibo. Es R-22, con su plan para A-02.

**Por qué no hay saga.** No hay una transacción que cruce servicios: si la publicación falla, no
hay nada que deshacer, sino algo que terminar después desde la bitácora (recuperación hacia
adelante). El argumento completo está en la [sección 5 de la tabla](../evidencia/modos-de-fallo.md#saga).

**Pruebas que lo verifican:** `backend/tests/test_modos_de_fallo.py` (nueve pruebas; la de «responde
dos veces» corre contra un Redis real) y `backend/tests/test_durabilidad_recepcion.py`, que el
pipeline corre como paso propio, «Modos de fallo de las integraciones (S11)». Se validaron
provocando la falla con las mutaciones que lista el docstring del primero.

## 6.7 Un mensaje de la API al worker (taller de mensajería · ADR-0020)

Es el recorrido de un trabajo por la cola desde que la API lo publica hasta que el worker lo
confirma, con lo que decidió [ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md): contrato versionado, entrega al menos una vez,
idempotencia, reintentos con espera creciente y lista de fallidos. La evidencia de una ejecución
real, con los cuatro casos, está en [`taller-mensajeria.md`](../evidencia/taller-mensajeria.md).

```mermaid
sequenceDiagram
    participant API as api e ingesta
    participant C as Redis, procesamiento
    participant EC as Redis, en-curso
    participant RE as Redis, reintentos
    participant F as Redis, fallidos
    participant W as worker
    API->>C: RPUSH trabajo v1 (trabajo_publicado)
    W->>EC: al arrancar, LMOVE de en-curso a la cola (trabajos_recuperados)
    W->>C: BLMOVE a en-curso (trabajo_tomado, espera_en_cola_ms)
    W->>W: leer_trabajo: ¿cumple el contrato?
    alt no cumple
        W->>F: RPUSH con el motivo, y LREM de en-curso
    else ya procesado
        W->>EC: LREM (trabajo_repetido)
    else la imagen no se puede leer, intento menor que 4
        W->>RE: ZADD con la hora del próximo intento, y LREM de en-curso
        RE-->>C: cuando llega la hora, vuelve a la cola
    else intentos agotados
        W->>F: RPUSH con el motivo, y LREM de en-curso
    else bien
        W->>W: hoja_recibida
        W->>C: SET trabajo-visto:id (la marca, después de procesar)
        W->>EC: LREM (el acuse)
    end
```

1. **El productor publica** un mensaje que cumple el contrato versión 1 y registra
   `trabajo_publicado` con su `trabajo` y su `hoja`.
2. **El worker, al arrancar, recupera lo que quedó en curso**: lo que tomó un worker que murió sin
   confirmarlo vuelve a la cabeza de la cola.
3. **Toma con `BLMOVE`**: el mensaje pasa a la lista en curso en un solo paso, y ahí se queda hasta
   uno de los cuatro finales. Cada final es una operación atómica.
4. **Si murió en cualquier punto antes del acuse**, el mensaje sigue en curso y el paso 2 lo
   devuelve: al menos una vez. Si murió después de marcar, la entrega que vuelve solo se confirma.

**Qué no cubre.** Un segundo worker: el paso 2 le quitaría lo que está procesando (R-29). En
Render, además, un reinicio del Key Value se llevaba las cuatro listas (R-28); en el servidor del
laboratorio persisten, con el AOF de Redis ([ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md)).
El recorrido de una hoja en ese entorno está en
[`despliegue-iscoutb.md`](../evidencia/despliegue-iscoutb.md).

**Pruebas que lo verifican:** `backend/tests/test_mensajeria.py`, contra Redis, y las del worker en
`backend/tests/test_modos_de_fallo.py`.

## 6.8 Lectura y calificación de una hoja (RF-02 a RF-05 · A-02 y A-03 · ADR-0023)

Sigue al recorrido de 6.7 donde este dice «bien»: el worker ya tomó el trabajo y abrió la imagen.
La decisión de cada paso, con sus alternativas, está en
[ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md),
y las cifras, en [`medicion-lectura-omr.md`](../evidencia/medicion-lectura-omr.md).

```mermaid
sequenceDiagram
    actor P as Profesor o TA
    participant S as Sitio, pantalla de carga
    participant API as api
    participant W as worker
    participant O as omr
    participant C as calificacion
    participant A as almacén
    S->>API: GET /examenes
    API-->>S: los exámenes con clave, sin las respuestas
    P->>S: elige el examen y las fotos
    S->>S: cada foto a gris, 3 200 px y JPEG, en tandas de hasta 90 MB
    S->>API: POST /examenes/{id}/hojas, una vez por tanda (6.2)
    W->>A: abre la imagen (6.7)
    W->>O: leer_hoja_con_recortes(bytes, umbral)
    alt no se puede leer
        O-->>W: LecturaImposible con su motivo
        W->>A: registro de resultados: ilegible, sin reintento
    else leída
        O-->>W: la lectura y el recorte de cada fila dudosa
        W->>A: la clave del examen, por FuenteDeClaves
        W->>C: calificar(lectura, clave)
        C-->>W: la nota en décimas, provisional si algo queda por revisar
        W->>A: los recortes, y el hecho «leída» en el registro de resultados
    end
    W->>W: hoja_procesada en el log, sin el código del estudiante
    loop cada 3 s, hasta que no quede ninguna por leer o pasen 15 min
        S->>API: GET /examenes/{id}/resultados
        API-->>S: el estado y la nota de cada hoja, sin el código
    end
```

1. **El sitio prepara las fotos.** Una foto de celular pesa de 3,5 a 4,6 MB; pasada a gris y a
   3 200 px queda en unos 650 KB y se lee igual, burbuja por burbuja. Así 200 fotos caben en el
   tope de 100 MB por petición y en el presupuesto de carga (ADR-0022).
2. **La lectura** es una función pura de `omr`, en este orden: el tamaño por el encabezado (un PNG de
   más de 16 megapíxeles o un JPEG de más de 256 se rechaza sin decodificar), gris, las cuatro
   marcas, la orientación por el parecido con la plantilla, la resolución (7,5 px/mm como mínimo),
   el enderezado, el ajuste de cada burbuja a ±1,5 mm, la nitidez y la medida de cada burbuja
   contra su anillo de papel.
3. **La decisión de cada pregunta**, con `c1` y `c2` las dos confianzas más altas y el umbral `u`
   (70): una marca si `c1` y `100 − c2` llegan a `u`; doble marca si las dos llegan; sin marca si
   `100 − c1` llega; dudosa en cualquier otro caso. Una burbuja con el interior desparejo o sin
   contorno visible queda con confianza 50, que manda la pregunta a revisión.
4. **La calificación** recibe la lectura y la clave, que el worker buscó por un puerto: `calificacion`
   no sabe de dónde salió. Sin clave, sin habilitar o mal escrita, la lectura se guarda igual y la
   hoja queda sin nota, con el motivo.
5. **El resultado** es un hecho de solo agregado en el registro de resultados, con el `hoja_id`, el
   estado, la lectura (con el código del estudiante, que es donde hace falta) y la nota. Un fallo
   de disco al guardarlo se reintenta como el de abrir la imagen (ADR-0020).
6. **La pantalla de carga** consulta las notas cada 3 s y las muestra junto a cada archivo:
   «Calificada · 4,9», «En revisión · 4,2» con sus preguntas y el botón «Revisar», «Sin nota» o
   «Ilegible» con el motivo en palabras.

**Qué no cubre.** El estado de una hoja queda en tres registros, cada uno con su escritor: la
bitácora (la API, al recibir), los resultados (el worker, al leer) y las revisiones (la API, cuando
el docente resuelve). La consulta los relee enteros cada vez (R-26). Y una hoja subida dos veces se
lee y se califica dos veces (R-24).

**Pruebas que lo verifican:** `test_vision.py`, `test_decision.py`, `test_lectura.py` y
`test_lectura_fotos_r05.py` (la lectura); `test_calificacion.py` y `test_claves.py` (la nota y la
clave); `test_leer_y_calificar.py` (el paso del worker y que el código no llega al log);
`test_resultados.py` y `test_ruta_resultados.py` (el registro y la ruta); y en el sitio,
`preparacion_de_hojas_test.dart`, `servicio_resultados_test.dart` y `carga_test.dart`. Las cifras
de EC-01 a EC-04 salen de `herramientas/medir_lectura.py` y `herramientas/medir_procesamiento.py`.

## 6.9 Revisión manual de una pregunta (RF-08 · A-03)

El docente resuelve las preguntas que la lectura dejó por revisar. Mira el recorte de la fila y dice
qué marcó el estudiante; el sistema decide si es correcto. Desde [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md) las tres rutas piden
sesión, y cada resolución queda a nombre del docente que entró.

```mermaid
sequenceDiagram
    actor P as Profesor o TA
    participant S as Sitio, pantalla de revisión
    participant API as api
    participant D as dashboard
    participant C as calificacion
    participant R as registros
    S->>API: GET /examenes/{id}/revision
    API->>D: revision_del_examen
    D->>R: el último hecho de cada hoja y las revisiones
    D-->>API: las hojas con preguntas por revisar, sin la respuesta correcta
    API-->>S: cada hoja con el código del estudiante, y cada pregunta con sus burbujas y la opción sugerida
    S->>API: GET .../hojas/{hoja}/preguntas/{n}/recorte
    API->>D: referencia_del_recorte, sacada del registro
    API-->>S: la fila en PNG, sin el código del estudiante
    P->>S: confirma o cambia lo preseleccionado y elige en las confusas
    S->>API: POST /examenes/{id}/hojas/{hoja}/revision, con el token de la sesión
    API->>C: resolver_preguntas
    C->>R: la calificación de la hoja
    C->>C: ¿cada pregunta sigue por revisar? veredicto con la clave guardada y nota vigente
    C->>R: registro de revisiones: una resolución por pregunta, con el correo de la sesión y la hora
    API->>API: revision_guardada en el log, sin el correo
    API-->>S: la hoja con la nota recalculada y revisada
    S->>S: pasa a la siguiente hoja por revisar
```

1. **El docente nunca ve la clave.** La revisión publica lo que se ve en cada burbuja y su
   confianza, no la respuesta correcta; `calificacion` convierte la opción elegida en un veredicto:
   la de la clave es correcta, otra es incorrecta y «Ninguna» la anula (cero puntos, sin cambiar el
   total posible).
2. **Lo que no cuadra no se escribe.** Una pregunta que ya no está por revisar, una repetida o una
   opción que la hoja no imprime responden 422, y una hoja sin nota que revisar, 404, sin tocar el
   registro.
3. **La nota automática no se borra.** Cada resolución es un hecho nuevo, la última de cada pregunta
   manda, y la nota vigente se recalcula sobre la calificación de la hoja. Si la hoja se vuelve a
   leer y la pregunta ya no está por revisar, la resolución deja de aplicarse.
4. **Quién y cuándo (RF-10).** Cada resolución lleva el correo del docente de la sesión y la hora; la
   solicitud no lo trae ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)). El log dice que se guardó una revisión, pero no
   quién.
5. **La única intención llega elegida ([ADR-0024](../adr/0024-preseleccionar-en-la-revision-la-unica-intencion.md)).** Si exactamente una
   burbuja de una pregunta en revisión llega al corte de intención (40), la revisión la trae como
   `opcion_sugerida` y la pantalla la muestra elegida, igual que una elección del docente; con dos
   o con ninguna, la pregunta llega sin nada elegido. La pantalla pone primero esas confusas,
   después las preseleccionadas y al final las resueltas, y «Guardar» envía las preseleccionadas
   con las demás. Hasta que el docente guarda, la nota no las cuenta. La lista de hojas pone
   primero las que faltan por revisar y después las revisadas, cada grupo de la más nueva a la
   más vieja.

**Qué no cubre.** Los cursos (EC-06): desde ADR-0028 solo el docente dueño del examen resuelve sus
revisiones (6.12). Sigue valiendo solo con hojas sintéticas (AM-02).

**Pruebas que lo verifican:** `test_calificacion.py` (el veredicto, la última resolución, la que ya
no aplica), `test_revisiones.py` (el registro, incluida una línea truncada) y `test_ruta_revision.py`
(las tres rutas, que la revisión no publica la clave y sí el código, que quien resuelve es el
docente de la sesión, y que lo que no cuadra se rechaza sin escribir nada); en el sitio, `revision_test.dart` y `servicio_revision_test.dart`. La
[evidencia con las fotos del prototipo](../evidencia/medicion-lectura-omr.md#4-la-revisión-manual-con-las-fotos-del-prototipo-rf-08)
muestra una hoja que pasa de 3,9 a 4,0, y la
[evidencia de la preselección](../evidencia/preseleccion-omr.md) cuenta cómo llegan las 28 preguntas
en revisión de esas fotos: 25 preseleccionadas con lo que se marcó, 3 confusas y ninguna equivocada.

## 6.10 Entrar y usar una ruta protegida (RF-09 · A-05)

Desde [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md), el docente entra con su correo y su contraseña, y el sitio manda el token en cada
petición.

```mermaid
sequenceDiagram
    actor P as Profesor o TA
    participant S as Sitio
    participant API as api
    participant I as identidad
    P->>S: correo y contraseña
    S->>API: POST /sesion
    API->>I: autenticar contra la lista DOCENTES
    I-->>API: el correo, o nada
    API-->>S: el token y su vencimiento, o 401 sin decir qué falló
    S->>S: guarda el token (localStorage o sessionStorage)
    S->>API: GET /examenes, con Authorization: Bearer
    API->>I: leer_sesion: firma, vencimiento y correo todavía en la lista
    API-->>S: 200, o 401 y el sitio vuelve a la entrada
```

1. **Falla cerrado.** Sin `SESION_SECRETO` o sin `DOCENTES`, `POST /sesion` responde 503 y nadie
   entra; `/health` sigue igual.
2. **El servidor no guarda las sesiones.** Comprueba cada token contra la lista vigente: quitar a un
   docente de `DOCENTES` y desplegar lo saca, y cambiar el secreto cierra todas las sesiones.
3. **El registro** dice `sesion_iniciada` o `entrada_rechazada`, sin el correo.

**Qué no cubre.** Los cursos (EC-06) y un límite de intentos de entrada (R-38).

**Pruebas que lo verifican:** `test_sesion.py` (recorre todas las rutas de la aplicación y exige 401
sin sesión) y `test_identidad.py`; en el sitio, `app_test.dart`, `pantalla_entrada_test.dart` y
`servicios_con_sesion_test.dart`.

## 6.11 Registrar y habilitar la clave de un examen (RF-07 · A-04)

Desde [ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md), el docente escribe la clave en la pantalla de pauta y la habilita a su nombre.

```mermaid
sequenceDiagram
    actor P as Profesor o TA
    participant S as Sitio, pantalla de pauta
    participant API as api
    participant A as autoria
    participant C as claves
    P->>S: llena la cuadrícula, o pega las respuestas y las confirma
    S->>API: PUT /examenes/{id}/clave, con el token de la sesión
    API->>A: registrar_clave: de 1 a 40, entre A y D, y ninguna hoja con nota
    A->>C: guardar, sin habilitar (temporal y os.replace)
    API-->>S: la clave guardada, o 422 o 409 con el motivo
    P->>S: Habilitar, y confirma
    S->>API: POST /examenes/{id}/clave/habilitacion
    API->>A: habilitar_clave, a nombre del docente de la sesión
    A->>C: guardar con quién y cuándo
    S->>S: la carga y la revisión vuelven a pedir la lista de exámenes
```

1. **Se cambia mientras ninguna hoja tenga nota.** Las notas no se recalculan solas: después, 409.
2. **Cambiarla la deja sin habilitar,** porque la habilitación certifica unas respuestas.
3. **El worker no cambia:** lee el mismo archivo, en la misma forma.

**Qué no cubre.** El banco de preguntas (RF-06) ni los pesos distintos de 1.

**Pruebas que lo verifican:** `test_registro_de_claves.py` y `test_ruta_clave.py`; en el sitio,
`clave_test.dart`, `servicio_clave_test.dart` y `app_test.dart`.

## 6.12 Crear un examen y ver su panel (RF-05 · A-03 y A-05)

Desde [ADR-0028](../adr/0028-dar-a-cada-examen-un-dueno-y-un-identificador-distinto-de-su-nombre.md), cada examen tiene un dueño y un identificador que acuña el sistema. La
pantalla de pauta lo crea antes de guardar la clave de 6.11, y el panel muestra sus cifras.

```mermaid
sequenceDiagram
    actor P as Profesor o TA
    participant S as Sitio
    participant API as api
    participant A as autoria
    participant R as registro de exámenes
    participant D as dashboard
    P->>S: escribe el nombre del examen y guarda la clave
    S->>API: POST /examenes con el nombre
    API->>A: crear_examen, a nombre del docente de la sesión
    A->>R: el que ya tiene con ese nombre, o uno nuevo con el siguiente identificador
    API-->>S: 201 con el identificador, o 200 con el que ya existía
    S->>API: PUT /examenes/{id}/clave (6.11)
    P->>S: abre el panel
    S->>API: GET /examenes/{id}/panel
    API->>A: examen_del_docente: si no es suyo, 404
    API->>D: panel_del_examen, con los resultados, las revisiones y la bitácora
    API-->>S: las cifras, sin códigos de estudiante ni nombres de archivo
```

1. **Un examen ajeno no existe.** Toda ruta de un examen responde 404 al docente que no es su dueño,
   con el mismo mensaje que para uno que no existe.
2. **El nombre no choca entre docentes:** dos pueden llamar igual a sus exámenes. Un mismo docente
   no repite nombre, sin distinguir mayúsculas ni espacios de más.
3. **Los exámenes anteriores** van, la primera vez que la API usa el registro, a quien habilitó su
   clave; si no hay rastro, a `DOCENTE_DE_LOS_EXAMENES_ANTERIORES`.
4. **El worker no cambia:** el dueño se deduce del registro de exámenes, no de las hojas.

**Qué no cubre.** Los cursos y los roles (EC-06), ni las cifras por curso.

**Pruebas que lo verifican:** `test_aislamiento_entre_docentes.py`, `test_examenes_del_docente.py`
y `test_panel.py`; en el sitio, `clave_por_nombre_test.dart`, `servicio_panel_test.dart` y
`panel_test.dart` ([evidencia](../evidencia/examenes-por-docente.md)).

---

## 6.13 Recuperación ante una interrupción (corte final · ADR-0032)

La evaluación del corte final pidió probar la recuperación con procesos de verdad. Hay tres
interrupciones medidas ([evidencia](../evidencia/recuperacion-ante-interrupcion.md)), y la segunda
no se recuperaba hasta [ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md):

| Interrupción | Qué la recupera | Medido |
|---|---|---|
| El worker muere a mitad del lote | Al volver, `recuperar_en_curso` devuelve a la cola lo que tenía en la mano (ADR-0020) | 24 de 24 hojas, 5,2 s después de reiniciarlo |
| La cola está caída mientras se sube un lote | El lote se confirma con las hojas `pendiente_de_encolar` (ADR-0006); la API las reencola en la pasada siguiente (ADR-0032) | Antes, 0 de 12 a los 60 s; después, 12 de 12 en 7,8 s (pasada cada 5 s) |
| Redis muere de golpe con trabajos | El AOF (`appendfsync everysec`) devuelve la cola al arrancar; el worker recupera lo que tenía en curso | 12 de 12 hojas, 3,0 s |

```mermaid
sequenceDiagram
    participant S as Sitio
    participant API as api (hilo de reencolado)
    participant B as Bitácora
    participant R as Redis
    participant W as worker
    S->>API: POST /examenes/{id}/hojas (Redis caído)
    API->>B: registrar(entrada) por hoja
    API--xR: publicar: ColaNoDisponible
    API-->>S: 200, hojas pendiente_de_encolar
    Note over R: Redis vuelve
    loop cada REENCOLAR_PENDIENTES_CADA_SEGUNDOS, si no hay un lote en curso
        API->>B: pendientes()
        API->>R: RPUSH trabajo con el mismo trabajo_id
        API->>B: confirmar_encolada(trabajo_id)
    end
    R->>W: BLMOVE a en-curso
    W->>W: leer_y_calificar
    W->>R: marcar_procesado y LREM (acuse)
```

**Lo que no se recupera:** un trabajo que la bitácora ya da por encolado y que se pierde dentro de
Redis en el último segundo antes del AOF (R-28, R-42).

**Pruebas que lo verifican:** `tests/test_recuperacion_ante_interrupcion.py` (Redis real y el
worker como proceso; paso propio en el pipeline), `tests/test_reencolado.py` y
`herramientas/probar_interrupcion.py`.

# 7. Deployment View

La «Guía de despliegue y costos» del curso pide una caja por cada una de sus seis piezas: el
sitio, la API, la base de datos, los ficheros, los trabajos y consumidores de cola, y el
pipeline. Esta sección sigue ese orden. Desde el 29 de octubre de 2026 el entorno desplegado es el
servidor del laboratorio del curso, en iscoutb.dev
([ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md));
el anterior, en Render, está resumido en 7.5.

## 7.1 Las seis piezas del despliegue

| # | Pieza (guía) | Dónde se ejecuta | ADR |
|---|---|---|---|
| 1 | El sitio | Contenedor `web`: nginx sin privilegios sirve el Flutter web que compiló el CI, en https://calificacion.iscoutb.dev. Desde ADR-0034, con su `default.conf`, que manda los `.gz` que deja el CI a quien acepta gzip | [ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md), [ADR-0034](../adr/0034-comprimir-lo-que-mandan-el-sitio-y-la-api.md) |
| 2 | La API | Contenedor `api`, con `backend/Dockerfile`, en https://api-calificacion.iscoutb.dev. Desde la entrega final, `GET /health` dice qué commit sirve (ADR-0033) y la API reencola lo pendiente cada 60 s (`REENCOLAR_PENDIENTES_CADA_SEGUNDOS`, ADR-0032) | ADR-0021, [ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md), [ADR-0033](../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md) |
| 3 | La base de datos | Contenedor `db`, Postgres 16, desde ADR-0027: la bitácora, los resultados y las revisiones, con `DATABASE_URL`; datos en el volumen `datos_db` | [ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md) |
| 4 | Los ficheros | Volumen con nombre `almacen_imagenes`, montado en `api` y en `worker`; sobrevive a los despliegues. Guarda las hojas, la bitácora y, desde A-02 y A-03, las claves, el registro de resultados, el de revisiones y los recortes | ADR-0021 y [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md) |
| 5 | Trabajos y consumidores de cola | Contenedor `worker`, con la misma imagen que la API, y contenedor `redis`, con AOF en el volumen `datos_cola` | ADR-0021 y [ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md) |
| 6 | El pipeline | GitHub Actions (`.github/workflows/ci.yml`): las pruebas (con pasos propios para la recuperación ante una interrupción y la prueba de humo de punta a punta, desde la entrega final) y, si pasan, el job `publicar-despliegue`, que publica la rama `despliegue` con el sitio compilado, sus `.gz` y el commit de la API en `backend/api/revision.txt`; el panel lee esa rama y despliega solo. `.github/workflows/humo.yml` corre a mano la prueba de humo contra el servidor | ADR-0021, ADR-0033, ADR-0034 |

```mermaid
flowchart TB
    profesor["Profesor o TA<br/>(navegador)"]
    github["GitHub Actions<br/>Pieza 6: el pipeline<br/>pruebas y rama despliegue"]
    cloudflare["Cloudflare<br/>DNS y proxy de *.iscoutb.dev"]

    subgraph servidor["Servidor del laboratorio: VM de Oracle Cloud compartida por 23 equipos, panel Dokploy"]
        traefik["Traefik<br/>HTTPS con el certificado *.iscoutb.dev"]
        subgraph equipo["Proyecto calificacion, servicio sistema: red aislada, deploy/compose.lab.yaml"]
            web["web<br/>Pieza 1: el sitio<br/>nginx, 32 MB"]
            api["api<br/>Pieza 2: la API<br/>384 MB, 0,5 CPU"]
            worker["worker<br/>Pieza 5: consumidor de cola<br/>96 MB"]
            redis["redis<br/>Pieza 5: la cola<br/>AOF, 64 MB"]
            almacen[("almacen_imagenes<br/>Pieza 4: los ficheros")]
            datos[("datos_cola<br/>AOF de Redis")]
            db["db<br/>Pieza 3: la base de datos<br/>Postgres 16, 192 MB"]
        end
    end

    groq["Groq<br/>proveedor de LLM externo"]

    profesor -->|HTTPS: el sitio y la API| cloudflare
    cloudflare -->|HTTPS| traefik
    traefik -->|calificacion, puerto 8080| web
    traefik -->|api-calificacion, puerto 8000| api
    api -->|guarda hojas, bitácora y revisiones, lee resultados y recortes| almacen
    worker -->|lee la hoja y la clave, guarda el resultado y los recortes| almacen
    api -->|RPUSH| redis
    redis -->|BLMOVE| worker
    redis --- datos
    api -->|bitácora, resultados y revisiones| db
    worker -->|guarda el resultado| db
    api -->|HTTPS: distractores, opcional| groq
    github -->|rama despliegue, el panel despliega solo| servidor
```

### Contenedores del servicio `sistema`

| Contenedor | Imagen | Límite de memoria y CPU | Notas |
|---|---|---|---|
| `web` | [`deploy/sitio/Dockerfile`](../../deploy/sitio/Dockerfile): `nginxinc/nginx-unprivileged:alpine` con el sitio compilado | 32 MB, 0,25 | El CI compila el sitio con `BACKEND_URL=https://api-calificacion.iscoutb.dev`; si la URL cambia, hay que recompilar. En `master` la imagen sirve una página provisional, y en la rama `despliegue`, el sitio. `revision.txt` dice qué commit de `master` está desplegado. |
| `api` | `backend/Dockerfile` | 384 MB, 0,50 | Lee `ALLOWED_ORIGIN` (el origen del sitio, el único que acepta CORS), `LLM_URL_BASE`, `LLM_MODELO` y `LLM_API_KEY` ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)), y el presupuesto `LLM_SOLICITUDES_POR_MINUTO` (6) y `LLM_SOLICITUDES_POR_DIA` (150), que vive en la memoria de su único proceso de uvicorn y se vacía cada vez que el contenedor se recrea ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md), R-18). Desde A-02 y A-03 lee también `RUTA_RESULTADOS`, `RUTA_CLAVES` y `RUTA_REVISIONES`, tres rutas del volumen que el compose fija. Desde [ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md), `DATABASE_URL`, hacia el contenedor `db`. Desde [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md), `SESION_SECRETO`, `DOCENTES` y `SESION_HORAS` (12, para que una jornada de calificación no pida entrar otra vez y un token robado no sirva más de medio día), las de la entrada con sesión. Su *healthcheck* en `/health` decide cuándo Traefik le manda tráfico. |
| `worker` | La misma imagen, con `python -m worker.main` | 96 MB, 0,25 | Espera a que Redis esté sano. Abre cada imagen del volumen (ADR-0020) y, desde A-02 y A-03, la lee y la califica con OpenCV, con la clave de `RUTA_CLAVES` y el resultado en `RUTA_RESULTADOS` ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). El umbral es `OMR_UMBRAL_DE_CONFIANZA` (70 si no se fija; fuera de 51 a 100 no arranca), y el corte de intención, `OMR_CORTE_DE_INTENCION` (40 si no se fija; fuera de 31 a 50 no arranca, [ADR-0024](../adr/0024-preseleccionar-en-la-revision-la-unica-intencion.md)). Medido en local con estos límites: 78 MiB de memoria de trabajo en un lote de 200 hojas, y todo su cuarto de CPU mientras procesa. |
| `redis` | `redis:7-alpine` | 64 MB, 0,25 | AOF con `appendfsync everysec`, sin instantáneas RDB, `maxmemory 32mb` y `noeviction`. |
| `db` | `postgres:16-alpine` | 192 MB, 0,50 | Desde [ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md): la bitácora, los resultados y las revisiones. Sin puertos; la contraseña va en el panel (`POSTGRES_PASSWORD`) y la API y el worker esperan a que esté sana. Medido en local con un lote de 200 hojas: 12,1 MiB de memoria anónima. |

Suman 768 MB de 1 GB y 5 de los 6 contenedores de la cuota. Los límites salen de medir el compose:
están en la sección 5 de [`despliegue-iscoutb.md`](../evidencia/despliegue-iscoutb.md).

`ALLOWED_ORIGIN`, `LLM_API_KEY`, `SESION_SECRETO` y `DOCENTES` se escriben en el panel, en
*Environment*. Dokploy genera con ellas
`deploy/.env` al desplegar y el compose las lee como `${VARIABLE}`: no hay secretos versionados.

**URL declaradas:** el sitio, https://calificacion.iscoutb.dev; la API,
https://api-calificacion.iscoutb.dev, con su *health check* en `/health`, el estado del
presupuesto en `/metricas` (EC-09) y la documentación interactiva en `/docs`. La raíz de la API
responde 404 porque no existe `GET /`. La revisión desplegada está en
https://calificacion.iscoutb.dev/revision.txt.

## 7.2 Entorno local

`docker-compose.yml` levanta cinco servicios en una sola máquina con un solo comando (RNF-07):
`redis`, `postgres`, `api`, `worker` y `frontend`, que es el sitio compilado y servido por nginx
en el puerto 8080. Como en el servidor del laboratorio, `api` y `worker` son servicios separados y
el almacén vive en un volumen de Docker que persiste entre reinicios. A diferencia de él, publica
puertos y compila el sitio en su propia imagen (`frontend/Dockerfile`). `deploy/compose.lab.yaml` también se puede levantar en un computador, con
`deploy/compose.local-override.yaml`, que publica la API y el sitio en `127.0.0.1`. El pipeline no
usa ninguno de los dos: `.github/workflows/ci.yml` corre las pruebas del backend con Redis y
Postgres como servicios y las del frontend con Flutter 3.44.3.

## 7.3 Lo que no se despliega

- **El proveedor de LLM.** No es una pieza nuestra: es Groq, un servicio externo al que la API
  llama por HTTPS ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)). No se despliega nada para él; solo se configura su clave.
- **La compilación de Flutter.** La hace el CI: el manual del servidor pide no compilar Flutter ahí
  (ADR-0021).

## 7.4 Limitaciones de este entorno

- **Servidor compartido, sin copias de seguridad:** los volúmenes se borran después del
  30-nov-2026, así que solo se cargan hojas sintéticas (RNF-12). Ver R-31.
- **0,5 CPU por contenedor:** con cinco lotes de EC-07 a la vez vence el plazo del lote. Ver R-32.
- **La red de la UTB no resuelve `*.iscoutb.dev`:** ver R-30.
- **Redespliegue condicionado (pieza 6):** solo se despliega lo que pasó el CI, pero cada push a
  `master` que lo pasa redespliega, también uno de documentación: el contenedor del sitio se recrea
  porque cambia `revision.txt`.
- **Las rutas piden sesión desde ADR-0025**, y `SESION_SECRETO` y `DOCENTES` van en el panel: sin
  ellas nadie entra. Lo que queda de AM-02, sin cursos: ver [11.1](#111-amenazas-aceptadas-s13).
- **La clave de cada examen se registra desde la aplicación** desde ADR-0026 (R-35 cerrado).
- **Cada examen tiene dueño** desde ADR-0028. `DOCENTE_DE_LOS_EXAMENES_ANTERIORES`, opcional en el
  panel, dice a quién van los exámenes anteriores cuyo dueño no se puede deducir.
- **La ruta de distractores gasta cuota del proveedor:** la acota un presupuesto en memoria desde el
  segundo corte (ADR-0015), ver R-18 y R-19, y pide sesión desde ADR-0025.
- **Divergencias conocidas entre esta documentación y lo desplegado:** ver R-20.
- **El costo** que nos corresponde del servidor está en
  [`docs/despliegue/costo-mensual.md`](../despliegue/costo-mensual.md).

## 7.5 El entorno anterior: Render (de la S8 al 29-oct)

Del 27-sep al 29-oct el sistema corrió en la capa gratuita de Render, declarado en `render.yaml`
(ADR-0009 a ADR-0012, reemplazados por ADR-0021):

- el sitio, como sitio estático (`quantia-utb`);
- la API y el worker, en una sola instancia Free (`quantia-utb-api`, 0,1 CPU);
- la cola, en el Key Value Free, que no persiste (`quantia-utb-cola`);
- las hojas, en el disco efímero de la instancia.

Un monitor de UptimeRobot mantenía despierta la API, que en frío tardaba 12,5 s. El entorno sigue
arriba, sin cambios, en https://quantia-utb.onrender.com y https://quantia-utb-api.onrender.com,
hasta que el docente confirme las filas de despliegue de la S8 y el taller. Después se apaga y
`render.yaml` sale del repositorio.

---

# 8. Cross-cutting Concepts

Esta sección fija los conceptos que atraviesan más de un módulo. Ocho están desarrollados aquí:
el mapa de contextos (8.1), el lenguaje ubicuo (8.2), la propiedad de datos (8.3), la resiliencia
de las integraciones (8.4), la consistencia de los datos (8.5), la seguridad (8.6), la privacidad
(8.7) y, desde A-02, la incertidumbre de la lectura (8.8).

Antes de todos, dos acuerdos que el resto de la sección da por sentados. Una vez fijados, no se
cambian sin avisar al equipo: renombrar un contexto a mitad de camino descoordina los documentos
que se apoyan en él.

**Contextos del dominio (lista cerrada):** Identidad, Ingesta, OMR, Calificación, Autoría,
Dashboard, Infraestructura.

**Definición de «dueño»:** el dueño de una entidad es el módulo que **decide el contenido de sus
campos de negocio**, es decir, el único autorizado a construir una instancia con valores nuevos o
a modificar los que ya tiene. Los demás pueden importar el tipo, recibirlo como parámetro o (si
son adaptadores de persistencia) reconstituirlo fielmente a partir de lo que el dueño ya escribió,
pero no pueden decidir por su cuenta qué significa un campo ni qué valor le corresponde. Propiedad
no es lo mismo que ubicación: dónde está declarada una clase y quién decide su contenido pueden
ser módulos distintos. La aplicación de esta regla, entidad por entidad, está en la
[sección 8.3](#83-propiedad-de-datos).

## 8.1 Mapa de contextos

El sistema se organiza en siete contextos. Seis son contextos de dominio (Identidad, Ingesta,
OMR, Calificación, Autoría, Dashboard); el séptimo, Infraestructura, no modela un subdominio de
negocio propio sino que provee persistencia y servicios técnicos que los otros seis comparten.
Se incluye igual en el mapa porque la relación que tiene con el resto (núcleo compartido) es
justamente uno de los tres tipos que este criterio pide nombrar.

```mermaid
---
title: "Mapa de contextos · QuantIA"
---
flowchart TB
    identidad["<b>Identidad</b>
    [Contexto]

    Autentica al profesor/TA y
    autoriza el acceso por curso."]

    ingesta["<b>Ingesta</b>
    [Contexto]

    Recibe y valida las hojas
    escaneadas, y encola su proceso."]

    omr["<b>OMR</b>
    [Contexto]

    Reconocimiento óptico
    de marcas."]

    calificacion["<b>Calificación</b>
    [Contexto]

    Compara contra la clave habilitada
    y calcula las notas."]

    autoria["<b>Autoría</b>
    [Contexto]

    Registra el banco y la clave,
    habilita el examen y
    propone distractores."]

    dashboard["<b>Dashboard</b>
    [Contexto]

    Presenta resultados y alertas
    de revisión al profesor."]

    infraestructura["<b>Infraestructura</b>
    [Contexto de soporte]

    Persistencia y servicios técnicos
    compartidos por los otros seis."]

    llm["<b>Proveedor de LLM · Groq</b>
    [Sistema externo]"]

    infraestructura <-.->|"<b>Núcleo compartido</b>
    modelo.py"| identidad
    infraestructura <-.->|"<b>Núcleo compartido</b>
    modelo.py"| ingesta
    infraestructura <-.->|"<b>Núcleo compartido</b>
    modelo.py"| omr
    infraestructura <-.->|"<b>Núcleo compartido</b>
    modelo.py"| calificacion
    infraestructura <-.->|"<b>Núcleo compartido</b>
    modelo.py"| autoria
    infraestructura <-.->|"<b>Núcleo compartido</b>
    modelo.py"| dashboard

    identidad -->|"<b>Cliente/Proveedor</b>"| ingesta
    identidad -->|"<b>Cliente/Proveedor</b>"| omr
    identidad -->|"<b>Cliente/Proveedor</b>"| calificacion
    identidad -->|"<b>Cliente/Proveedor</b>"| autoria
    identidad -->|"<b>Cliente/Proveedor</b>"| dashboard

    omr -->|"<b>Cliente/Proveedor</b>"| calificacion
    calificacion -->|"<b>Cliente/Proveedor</b>"| dashboard

    autoria -.->|"<b>Capa anticorrupción</b>
    GeneradorCompatibleConOpenAI"| llm

    classDef contexto fill:#1168BD,stroke:#3379B7,color:#ffffff
    classDef soporte fill:#5B3A8E,stroke:#42295F,color:#ffffff
    classDef external fill:#999999,stroke:#6B6B6B,color:#ffffff,stroke-dasharray: 5 5

    class identidad,ingesta,omr,calificacion,autoria,dashboard contexto
    class infraestructura soporte
    class llm external
```

### Leyenda

| Símbolo | Significado |
|---|---|
| Caja azul | **Contexto de dominio.** Subdominio propio del sistema. |
| Caja morada | **Contexto de soporte.** No modela negocio; provee servicios técnicos a los demás. |
| Caja gris con borde punteado | **Sistema externo.** Fuera de nuestro control. |
| Flecha punteada bidireccional | **Núcleo compartido.** Ambos lados dependen del mismo modelo de datos. |
| Flecha continua | **Cliente/Proveedor.** Va del proveedor (upstream) al cliente (downstream). |
| Flecha punteada dirigida | **Capa anticorrupción.** El contexto de origen traduce/aísla lo que recibe del externo. |

### Elementos del mapa

| Contexto | Tipo | Responsabilidad |
|---|---|---|
| Identidad | Dominio | Autenticación y autorización de profesores/TAs por curso (RF-09). |
| Ingesta | Dominio | Recepción y validación de las hojas escaneadas, individuales o en lote, y encolado de su procesamiento (RF-01). |
| OMR | Dominio | Reconocimiento óptico de marcas sobre las hojas recibidas. |
| Calificación | Dominio | Comparación de las respuestas detectadas contra la clave habilitada y cálculo de la nota; recálculo tras revisión manual (RF-04, RF-08). |
| Autoría | Dominio | Registro del banco de preguntas y de la clave, y habilitación explícita del examen (RF-06, RF-07). Opcionalmente propone distractores diagnósticos con apoyo de un LLM (RF-11). |
| Dashboard | Dominio | Presentación de notas, estadísticas y alertas de revisión manual. |
| Infraestructura | Soporte | Persistencia y servicios técnicos compartidos por los seis contextos de dominio. |
| Proveedor de LLM | Externo | Modelo de lenguaje de terceros (Groq, [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)) usado solo desde Autoría, opcional (ADR-0005). |

### Relaciones y su tipo

| # | Contextos | Tipo | Evidencia |
|---|---|---|---|
| 1 | Infraestructura ↔ {Identidad, Ingesta, OMR, Calificación, Autoría, Dashboard} | Núcleo compartido | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py), cuyo docstring de la línea 1 dice «Modelo de datos compartido por los siete módulos del dominio» |
| 2 | Identidad → {Ingesta, OMR, Calificación, Autoría, Dashboard} | Cliente/Proveedor | Línea 4 de los cinco `__init__.py`, todas con `identidad` en su `Importa:`: [`ingesta`](../../backend/ingesta/__init__.py), [`omr`](../../backend/omr/__init__.py), [`calificacion`](../../backend/calificacion/__init__.py), [`autoria`](../../backend/autoria/__init__.py), [`dashboard`](../../backend/dashboard/__init__.py) |
| 3 | OMR → Calificación | Cliente/Proveedor | [`backend/calificacion/__init__.py`](../../backend/calificacion/__init__.py) línea 4: `Importa: infraestructura, identidad, omr` |
| 4 | Calificación → Dashboard | Cliente/Proveedor | [`backend/dashboard/__init__.py`](../../backend/dashboard/__init__.py) línea 4: `Importa: infraestructura, identidad, calificacion` |
| 5 | Autoría → Proveedor de LLM | Capa anticorrupción | `GeneradorCompatibleConOpenAI` en [`backend/autoria/proveedor_llm.py`](../../backend/autoria/proveedor_llm.py) línea 65: traduce la pregunta a una solicitud y el JSON del modelo a `DistractorPropuesto`, y el formato del proveedor no sale de ese archivo. Construido en la S9 ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)); el uso sigue siendo opcional ([ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md)) |
| 6 | {Ingesta, Calificación, Dashboard, Autoría} → Infraestructura, vía puertos | Capa anticorrupción interna | `AlmacenDeImagenes` en [`almacen.py`](../../backend/infraestructura/almacen.py) línea 47 y `BitacoraDeRecepcion` en [`bitacora.py`](../../backend/infraestructura/bitacora.py) línea 39, los dos declarados como `Protocol`: `ingesta` conoce el contrato, no el disco ni Redis. Desde A-02 y A-03, los de [`claves.py`](../../backend/infraestructura/claves.py), [`resultados.py`](../../backend/infraestructura/resultados.py) y [`revisiones.py`](../../backend/infraestructura/revisiones.py): `calificacion` y `dashboard` leen y escriben los registros por sus puertos, y `autoria` lista las claves por `CatalogoDeClaves` |

La fila 6 es una capa anticorrupción **interna**: no aísla al dominio de un sistema externo sino
de una decisión de infraestructura todavía abierta (R-06). El arc42 §4.1 la justifica como
aislamiento hexagonal selectivo, aplicado en dos puntos y no en los siete módulos. A-02 y A-03 no
abrieron un tercer punto: la clave y los dos registros nuevos son persistencia, como el almacén y
la bitácora, y van detrás del mismo tipo de puerto por la misma razón.

**La fila 3 sigue declarada y hoy no la usa el código.** `calificacion` declara poder importar
`omr`, pero recibe la lectura como los tipos de `modelo.py` (`LecturaDeHoja` y las demás), y quien
llama a las dos es el worker. La relación entre los contextos existe (Calificación consume lo que
OMR produce); lo que no existe es el import.

### Notas de modelado

**Por qué Infraestructura es núcleo compartido y no solo un proveedor más.** A diferencia de
Identidad (que los demás *consumen* como servicio), Infraestructura expone directamente
`modelo.py`, y los siete módulos (incluida ella misma) importan las mismas clases de datos. Eso
es la definición de núcleo compartido: cambiar el modelo obliga a los siete a recompilar/ajustar
a la vez, no solo al que lo consume.

**Por qué Identidad es cliente/proveedor y no núcleo compartido.** Los cinco módulos de dominio
dependen de lo que Identidad *decide* (si el profesor está autenticado y autorizado sobre el
curso), no de una estructura de datos que compartan literalmente con ella. Es una dependencia de
servicio, no de modelo: por eso es cliente/proveedor.

**Por qué la relación con el LLM es capa anticorrupción y no cliente/proveedor simple.** El
proveedor de LLM es un sistema externo que el equipo no controla y cuyo contrato puede cambiar
sin aviso. Autoría necesita su propio adaptador que traduzca la respuesta del modelo externo a
los tipos internos del dominio, para que un cambio en el proveedor no se propague directo al
resto del sistema. Es el caso canónico de ACL: aislar al dominio de un modelo externo (ver
ADR-0005, que ya lo trata como capacidad opcional y no como dependencia obligatoria).

**Por qué los puertos hacia Infraestructura son una capa anticorrupción y no solo un núcleo
compartido más.** La relación entre los contextos de dominio e Infraestructura es de dos clases a
la vez, y conviene no confundirlas. Por el lado del **modelo de datos** es núcleo compartido: los
siete importan las mismas dataclasses de `modelo.py`. Por el lado de la **persistencia** es capa
anticorrupción: `ingesta` no conoce el disco ni Redis, solo los `Protocol` `AlmacenDeImagenes` y
`BitacoraDeRecepcion`, y el día que el ADR de persistencia (R-06) cambie el medio, lo que se
reemplaza es el adaptador. Las dos relaciones aparecen por separado en la tabla, como filas 1 y 6.

---

## 8.2 Lenguaje ubicuo

El mapa de arriba nombra los contextos; esta sección fija **cómo se llaman las cosas dentro de
ellos**. La regla es que el mismo término signifique lo mismo en la conversación con el profesor,
en los documentos y en el código, y que cuando no coincidan quede dicho por qué.

El [glosario de la sección 12](arc42-template-ES.md#12-glossary) define los veinticuatro términos
del proyecto. Lo que esta sección agrega es dónde vive cada uno en el código y qué contexto es el dueño
de su significado, que es lo que convierte un glosario en lenguaje ubicuo.

| Término del dominio | Contexto dueño | Cómo aparece en el código |
|---|---|---|
| **Hoja de respuestas** | Ingesta | `ArchivoCargado` mientras es solo nombre y bytes; `HojaAceptada` una vez validada y almacenada |
| **Lote** | Ingesta | El parámetro `archivos` de `recibir_lote`, y `ResultadoRecepcion` como su respuesta |
| **Rechazo con motivo** | Ingesta | `ArchivoRechazado`, cuyo campo `motivo` es obligatorio |
| **Trabajo** | Infraestructura | `Trabajo` en `cola.py`, acuñado por `preparar_trabajo` antes de tocar la cola |
| **Registro de recepción** | Infraestructura | `EntradaDeBitacora`, y el puerto `BitacoraDeRecepcion` que lo persiste |
| **Formato de hoja** | OMR | `FormatoDeHoja` en [`omr/formato.py`](../../backend/omr/formato.py), con su versión: hoy `FORMATO_V1`, carta, 40 preguntas |
| **Marca** | OMR | `LecturaDeBurbuja`, con su `tipo` (`vacia`, `tenue`, `borron`, `completa`), y `LecturaDePregunta`, con su `estado` (`una_marca`, `sin_marca`, `doble_marca`, `dudosa`) en `modelo.py` (A-02) |
| **Nivel de confianza** | OMR | El campo `confianza` de `LecturaDeBurbuja` y de `LecturaDePregunta`, de 0 a 100: la probabilidad de que la marca sea intencional (A-02) |
| **Umbral de confianza** | OMR | `OMR_UMBRAL_DE_CONFIANZA`, 70 por omisión, de 51 a 100; medido sobre hojas sintéticas, sin calibrar con hojas reales (R-04) |
| **Corte de intención** | OMR | `OMR_CORTE_DE_INTENCION`, 40 por omisión, de 31 a 50: desde ahí una burbuja cuenta como intención del estudiante (ADR-0024); medido con las fotos del prototipo y hojas sintéticas, sin calibrar con hojas reales (R-04) |
| **Opción sugerida** | OMR | El campo `opcion_sugerida` de `LecturaDePregunta`: la única intención de una pregunta en revisión, que la pantalla muestra preseleccionada; nula si hay dos o ninguna (ADR-0024) |
| **Clave de respuestas** | Autoría | `ClaveDeRespuestas` y `PreguntaDeLaClave` en `modelo.py`; hoy se escribe a mano y se lee por un puerto (A-04) |
| **Distractor diagnóstico** | Autoría | `DistractorPropuesto` en [`autoria/distractores.py`](../../backend/autoria/distractores.py), con la etiqueta del error en su campo `error` (A-06) |
| **Presupuesto del proveedor** | Autoría | `PresupuestoDeSolicitudes` y `EstadoDelPresupuesto` en [`autoria/presupuesto.py`](../../backend/autoria/presupuesto.py): cuántas solicitudes pueden salir al proveedor de LLM por minuto y por día (EC-09, ADR-0015) |
| **Habilitación del examen** | Autoría | `Habilitacion` (quién y cuándo), dentro de `ClaveDeRespuestas`; su invariante, que ningún examen se califica sin ella (RF-07), lo hace cumplir `calificar` |
| **Nota** | Calificación | `CalificacionDeHoja`, con `nota_en_decimas` de 0 a 50 (A-03) |
| **Nota provisional** | Calificación | El campo `provisional`: queda una pregunta por revisar o el código del estudiante incompleto (ADR-0002) |
| **Pregunta por revisar** y **resolución del docente** | Calificación | El veredicto `por_revisar` de `ResultadoDePregunta`, y `ResolucionDelProfesor`, con la opción que vio el docente, su correo y la hora (RF-08, ADR-0025) |
| **Recorte** | OMR | La fila de una pregunta en revisión, en PNG y sin el código del estudiante, que `vision.recortar_fila` saca de la hoja enderezada |
| **Curso** | Identidad | Sin código todavía (A-05) |
| **Docente / TA** | Identidad | Una entrada de `DOCENTES`, con su correo y su contraseña cifrada; en cada petición, el correo de su `Sesion` ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)). Sin rol ni curso todavía |

### Tres decisiones de vocabulario que conviene poder defender

**«Distractores», no «distracciones».** Un distractor es una opción incorrecta plausible de una
pregunta de opción múltiple. El término apareció mal escrito en versiones anteriores de la
documentación y se corrigió; se deja anotado para que no vuelva.

**«Reconocimiento de marcas», no «OCR».** El sistema detecta si una casilla está rellenada, no
qué está escrito. El glosario incluye OCR precisamente para decir que **no** se usa, porque
documentación anterior lo mencionaba por error. La diferencia no es de matiz: OCR implicaría
poder leer respuestas manuscritas, que RNF-02 y RNF-03 dejan fuera de alcance.

**«Confirmación de recepción», no «calificación».** Lo que el sistema promete al docente cuando
sube un lote es que todo archivo quedó *aceptado* o *rechazado con motivo*, no que ya esté
calificado. La calificación ocurre después y de forma asíncrona
([ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md)). EC-07 mide lo primero, y
EC-03 y EC-04 lo segundo. Confundirlos fue lo que llevó a medir el escenario equivocado en su
momento.

### Dónde el código todavía no habla el lenguaje

Dos desajustes conocidos, que se anotan en vez de esconderse:

- **El estudiante no tiene nombre en el código.** Es el titular de los datos (RNF-12) y el
  afectado por un error de lectura, pero no es usuario del sistema (RNF-05), así que no aparece
  como entidad. Cuando A-05 tenga cursos habrá que decidir si merece una, o si sigue siendo solo el
  contenido de una hoja.
- **«Examen» se usa hoy como un identificador opaco.** `examen_id` viaja en la ruta HTTP y en el
  almacén, pero no existe ninguna entidad Examen: la creará `autoria` en A-04. Hasta entonces el
  término está en el lenguaje pero no en el modelo, y `recepcion.py` lo dice explícitamente. Desde
  A-03, un examen es, de hecho, el que tiene una clave: `ExamenConClave` es la vista que lista la
  pantalla de carga, y la carga sigue aceptando cualquier `examen_id`.

---

## 8.3 Propiedad de datos

Esta sección desarrolla el primer **concepto transversal** que dejó de ser una intención: la
**propiedad de datos**. Existe porque el sistema es un monolito modular
([ADR-0001](../adr/0001-usar-monolito-modular.md) ·
[ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md)) con siete módulos que se
prueban por frontera (`test_fronteras.py`), y una frontera de *imports* sin una frontera
equivalente de *datos* solo previene un tipo de acoplamiento y deja pasar el otro: dos módulos
que no se importan entre sí pueden seguir escribiendo la misma entidad sin que ninguna prueba
actual lo detecte.

**La regla.** Cada entidad de datos del dominio tiene **exactamente un módulo dueño**: el único
módulo autorizado a decidir el contenido de sus campos de negocio, es decir, a construir una
instancia con valores nuevos o a mutar los que ya tiene. Los demás módulos pueden importar el
tipo, pasarlo como parámetro, o —en el caso de un adaptador de persistencia— reconstituirlo
fielmente a partir de lo que el dueño ya escribió, pero no pueden decidir por su cuenta qué
significa un campo ni qué valor le corresponde. Esta es la regla contra la que se
contrastan las violaciones de propiedad de datos de esta sección.

### Tabla módulo → dato

Una fila por entidad existente en el código, con su dueño, la ruta del archivo donde está
**declarada** y la línea exacta. La tabla no incluye datos que todavía no tienen clase propia:
eso se trata aparte, en [«Entidades previstas»](#entidades-previstas-sin-construir).

| Entidad | Módulo dueño | Ruta | Línea |
|---|---|---|---|
| `ArchivoCargado` | `ingesta` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 79 |
| `HojaAceptada` | `ingesta` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 90 |
| `ArchivoRechazado` | `ingesta` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 126 |
| `ResultadoRecepcion` | `ingesta` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 137 |
| `EntradaDeBitacora` | `ingesta` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 153 |
| `Trabajo` | `infraestructura` | [`backend/infraestructura/cola.py`](../../backend/infraestructura/cola.py) | 114 |
| `PreguntaParaDistractores` | `autoria` | [`backend/autoria/distractores.py`](../../backend/autoria/distractores.py) | 42 |
| `DistractorPropuesto` | `autoria` | [`backend/autoria/distractores.py`](../../backend/autoria/distractores.py) | 54 |
| `PropuestaDescartada` | `autoria` | [`backend/autoria/distractores.py`](../../backend/autoria/distractores.py) | 63 |
| `ResultadoDePropuesta` | `autoria` | [`backend/autoria/distractores.py`](../../backend/autoria/distractores.py) | 71 |
| `EstadoDelPresupuesto` | `autoria` | [`backend/autoria/presupuesto.py`](../../backend/autoria/presupuesto.py) | 60 |
| `EstadoDeLaCache` | `autoria` | [`backend/autoria/cache.py`](../../backend/autoria/cache.py) | 85 |
| `Habilitacion` | `autoria` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 178 |
| `PreguntaDeLaClave` | `autoria` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 188 |
| `ClaveDeRespuestas` | `autoria` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 200 |
| `ExamenConClave` | `autoria` | [`backend/autoria/examenes.py`](../../backend/autoria/examenes.py) | 15 |
| `LecturaDeBurbuja` | `omr` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 236 |
| `LecturaDePregunta` | `omr` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 251 |
| `LecturaDelCodigo` | `omr` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 268 |
| `LecturaDeHoja` | `omr` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 281 |
| `ResultadoDePregunta` | `calificacion` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 310 |
| `CalificacionDeHoja` | `calificacion` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 324 |
| `ResolucionDelProfesor` | `calificacion` | [`backend/infraestructura/modelo.py`](../../backend/infraestructura/modelo.py) | 341 |
| `ResultadoDeHoja` | `dashboard` | [`backend/dashboard/resultados.py`](../../backend/dashboard/resultados.py) | 43 |
| `ResultadosDelExamen` | `dashboard` | [`backend/dashboard/resultados.py`](../../backend/dashboard/resultados.py) | 64 |
| `BurbujaEnRevision` | `dashboard` | [`backend/dashboard/revision.py`](../../backend/dashboard/revision.py) | 44 |
| `PreguntaEnRevision` | `dashboard` | [`backend/dashboard/revision.py`](../../backend/dashboard/revision.py) | 53 |
| `HojaEnRevision` | `dashboard` | [`backend/dashboard/revision.py`](../../backend/dashboard/revision.py) | 70 |
| `RevisionDelExamen` | `dashboard` | [`backend/dashboard/revision.py`](../../backend/dashboard/revision.py) | 86 |
| `Sesion` | `identidad` | [`backend/identidad/sesiones.py`](../../backend/identidad/sesiones.py) | 22 |

**Por qué el dueño de las cinco es `ingesta` y no `infraestructura`, si las cinco clases están
declaradas en `infraestructura/modelo.py`.** La ruta y la línea son de dónde vive la
*declaración*, no de quién decide el *contenido*. `modelo.py` dice de sí mismo por qué está en
`infraestructura` y no en otro módulo: es el único que los siete `__init__.py` declaran poder
importar todos, así que ubicar ahí el modelo compartido no exige mover ninguna frontera. Pero
propiedad no es lo mismo que ubicación: quien decide qué significa cada campo y en qué momento
cambia de valor es `ingesta.recepcion.recibir_lote`, que es donde se construyen las cinco
instancias con datos reales —el motivo de un rechazo, el estado `encolada` o
`pendiente_de_encolar`, el `trabajo_id`— y no `infraestructura`, que no conoce esas reglas de
negocio. `api/main.py` construye un `ArchivoCargado` en la línea 363, pero solo como el adaptador
HTTP que traduce el `multipart/form-data` de la petición al tipo que `ingesta` ya definió; no
decide ningún campo de negocio, se limita a copiar nombre y bytes.

**Por qué `Trabajo` es la única entidad cuyo dueño no es `ingesta`.** `Trabajo`
([`cola.py:26`](../../backend/infraestructura/cola.py)) no es una entidad de negocio sino el
**sobre de transporte** con el que un encargo viaja a la cola, y su dueño es `infraestructura`
porque es quien decide lo único que el sobre declara por su cuenta: el identificador, acuñado en
`preparar_trabajo` (`cola.py:40`). El `payload` lo arma `ingesta` en
[`recepcion.py:196`](../../backend/ingesta/recepcion.py), y a primera vista eso parece dos manos
sobre la misma entidad. No lo es: `infraestructura` nunca interpreta ese diccionario, lo serializa
entero al publicar (`cola.py:60`), así que no decide ninguno de sus campos ni se convierte en
segundo autor del dato que transporta. El identificador que acuña sí viaja después a
`EntradaDeBitacora` y a `HojaAceptada`, pero como el mismo valor propagado y no redecidido, que es
exactamente lo que [ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md)
exige al separar el acuñado de la publicación.

**La única aparente excepción, y por qué no rompe la regla.** `infraestructura/bitacora.py`
reconstruye un `EntradaDeBitacora` en su línea 117, dentro de `BitacoraEnDisco.pendientes()`.
No es una segunda autoría: es la lectura de vuelta de exactamente los mismos cuatro campos que
`ingesta` ya escribió en la línea 138 de `recepcion.py`, deserializados desde el JSON Lines que
la propia bitácora produjo. `BitacoraDeRecepcion` es un puerto (`Protocol`) que `ingesta`
declara y que `infraestructura` implementa; el adaptador puede rearmar el dato que le
confiaron, pero no le añade ni le cambia ningún campo. Si algún día `BitacoraEnDisco` empezara a
inferir o corregir un campo al releerlo —por ejemplo, a decidir un `estado` que `ingesta` no le
dio— ahí sí pasaría a tener dos dueños, y esta tabla es la que lo haría visible.

**Por qué las cuatro de `autoria` son de `autoria`.** Las cuatro están declaradas en
`autoria/distractores.py`, y su contenido lo decide la regla de ese mismo archivo
(`filtrar_propuestas`): qué propuesta llega al profesor y con qué motivo se descarta otra.
`api/main.py` construye una `PreguntaParaDistractores` con lo que envía el profesor, pero solo
como el adaptador HTTP que traduce la petición, igual que hace con `ArchivoCargado`. `autoria` las
declara además en la línea `Posee:` de su `__init__.py`: es el primer módulo que lo hace.

**Por qué `EstadoDelPresupuesto` es de `autoria`.** Lo construye `PresupuestoDeSolicitudes.estado()`
([`presupuesto.py`](../../backend/autoria/presupuesto.py)), que es quien decide qué solicitudes
cuentan y cuándo salen de la ventana (ADR-0015). `api/main.py` lo copia campo por campo en
`EstadoDelPresupuestoEnRespuesta` para publicarlo en `GET /metricas`, igual que hace con las
entidades de A-01: traduce, no decide. Se agregó a la línea `Posee:` de `autoria` en el segundo
corte.

**Por qué `EstadoDeLaCache` es de `autoria`, y por qué la caché no es dueña de nada más.** Lo
construye `CacheDePropuestas.estado()` ([`cache.py`](../../backend/autoria/cache.py)), que decide
qué entra, cuándo vence y qué sale ([ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md)); `api` lo copia en
`EstadoDeLaCacheEnRespuesta`, igual que el presupuesto. Las propuestas que la caché guarda siguen
siendo `DistractorPropuesto` tal como las devolvió el proveedor: la caché no decide ninguno de sus
campos, y la regla que decide qué llega al profesor corre en cada lectura.

**La identidad de la hoja.** Desde [ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md), `HojaAceptada` y `EntradaDeBitacora` llevan
`hoja_id`, que acuña `ingesta` al aceptar la hoja. No cambia la tabla: las dos clases siguen en las
mismas líneas de `modelo.py` (`hoja_id` es un campo más) y el dueño sigue siendo `ingesta`. Lo que
cambia es que `Trabajo` deja de ser, de hecho, la identidad de la hoja: su `id` es el del encargo.

**Por qué la lectura es de `omr`, la nota de `calificacion` y la clave de `autoria`, si las diez
están declaradas en `modelo.py`.** Por la misma razón que las cinco de `ingesta`: están ahí para
que los adaptadores de persistencia, que viven en `infraestructura`, las escriban y las relean sin
importar a sus dueños (ADR-0007, punto 4). Quien decide sus campos está en otro lado:
`omr/decision.py` y `omr/lectura.py` construyen las cuatro de la lectura, con la confianza y el
estado de cada burbuja y de cada pregunta; `calificacion/nota.py` construye las tres de la nota,
con el veredicto y las décimas; y la clave es de `autoria`, que la declara en su línea `Posee:`.
Los tres módulos lo declaran así en su `__init__.py`.

**Por qué las seis de `dashboard` son de `dashboard`, y por qué no decide ninguna nota.**
`dashboard/resultados.py` y `dashboard/revision.py` construyen lo que la API publica: qué hojas
mostrar, en qué estado y sin qué campos (el código del estudiante, la respuesta correcta). La nota
que llevan la calcula `calificacion.nota_vigente`, a la que `dashboard` llama; `dashboard` la
copia. Es la regla que esta sección anticipaba para A-03: si una nota se mutara desde `dashboard`,
aunque fuera para redondearla, estaría fuera de regla.

**La clave, que hoy escribe una persona.** `ClaveDeRespuestas` es de `autoria`, pero `autoria`
todavía no tiene con qué escribirla: eso es A-04. Mientras tanto, el docente escribe un JSON por
examen y `ClavesEnDisco` ([`claves.py`](../../backend/infraestructura/claves.py)) lo convierte en una
`ClaveDeRespuestas`. No es una segunda autoría: el adaptador no decide ningún campo, solo rechaza un
archivo que no tiene la forma de una clave (`ClaveMalEscrita`), igual que la bitácora descarta una
línea truncada. Cuando A-04 exista, el que escriba será `autoria` y el adaptador seguirá releyendo.

### Entidades previstas (sin construir)

Los aspectos A-04 y A-05 todavía no tienen todo su código ([`docs/aspectos.md`](../aspectos.md)),
así que sus datos no pueden llevar ruta ni línea sin inventarlas. Se dejan aquí, con dueño previsto
según la responsabilidad que cada módulo ya declara en su `__init__.py`, para que la tabla de
arriba se complete por adición y no se reescriba cuando esos aspectos se especifiquen.

| Entidad prevista | Módulo dueño previsto | Aspecto | Estado |
|---|---|---|---|
| Marca detectada y su nivel de confianza | `omr` | A-02 | **Construida**: pasó a la tabla de arriba (las cuatro `Lectura…`) |
| Nota / resultado de calificación | `calificacion` | A-03 | **Construida**: `ResultadoDePregunta`, `CalificacionDeHoja` y `ResolucionDelProfesor`, referidas por `hoja_id`. La nota vigente de cada hoja se recalcula con las resoluciones (ADR-0018, ADR-0023) |
| Banco de preguntas y clave de respuestas | `autoria` | A-04 | **La clave, construida** (`ClaveDeRespuestas`, `PreguntaDeLaClave` y `Habilitacion`), registrada y habilitada desde la aplicación ([ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md)); el banco, pendiente |
| Distractor diagnóstico (RF-11, opcional) | `autoria` | A-06 | **Construido en la S9**: pasó a la tabla de arriba (`DistractorPropuesto` y las otras tres de `autoria`) |
| Usuario, rol y curso | `identidad` | A-05 | **El docente, construido** como entrada de `DOCENTES` y `Sesion` ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)); el rol y el curso, pendientes |

Que el dueño previsto de la nota sea `calificacion` y no `omr` ni `dashboard` es deliberado:
`calificacion` es el único módulo cuyo `__init__.py` declara la responsabilidad de «cálculo de
notas»; `omr` entrega la detección y su confianza, `dashboard` solo agrega y presenta lo que
`calificacion` ya decidió. Si al construir A-03 una nota terminara mutándose desde `dashboard`
—por ejemplo, para redondear una cifra visible— esta tabla es la que declara que eso está fuera
de regla, sin esperar a que una prueba de fronteras lo detecte primero.

### Recorrido de la auditoría

Este apartado es lo contrario de la tabla de arriba: no qué módulo *debería* decidir cada dato, sino
qué se encontró al recorrer el código preguntando quién lo decide de verdad. Es un recorrido
**manual** del backend completo, no de una muestra, y lo hace una persona porque ninguna
herramienta conoce la regla de dueño único que esta sección enuncia. Los hallazgos que SonarQube Cloud
reporta sobre el mismo código son de otra clase y están documentados aparte, en
[`docs/evidencia/hallazgos-y-correcciones.md`](../evidencia/hallazgos-y-correcciones.md).

**Qué se buscó, en este orden.** Primero, dónde se construye o se muta cada una de las entidades de
[`modelo.py`](../../backend/infraestructura/modelo.py) y el `Trabajo` de
[`cola.py`](../../backend/infraestructura/cola.py): un `grep` de cada nombre de clase sobre
`backend/`, descartando las pruebas, y la lectura de cada sitio para distinguir la autoría real de
la traducción o la deserialización. Segundo, qué mecanismo del repositorio hace cumplir hoy la
regla, que resultó ser la prueba de fronteras
([`test_fronteras.py`](../../backend/tests/test_fronteras.py)) y su lista `MODULOS`, y qué queda
fuera de su alcance. Tercero, qué datos viajan entre procesos sin ser entidades: el nombre de la
cola, la ruta de la bitácora y el estado de una hoja.

**Los dos comandos que la ficha propone devuelven vacío sobre este repositorio, y eso es parte del
hallazgo, no un fallo de la búsqueda.** El primero busca migraciones, esquemas o un directorio
`models/`: en esa fecha no había base de datos en uso (el ADR de persistencia seguía abierto como
riesgo R-06, y `postgres` estaba en el compose sin esquema ni módulo que lo consultara), y además el modelo
compartido se llama `modelo.py`, en español, y el patrón `models?/` no lo alcanza. El segundo busca
escrituras con `INSERT INTO`, `.save(` o `repository.`, y aquí las escrituras pasan por puertos con
nombres del dominio, `almacen.guardar` y `bitacora.registrar`. Por eso cada hallazgo de esta
sección se cita con ruta y línea explícitas.

**Alcance.** Cubre el backend en el estado en que estaba en la S6, cuando A-01 era el único aspecto
construido. La porción de la S9 (A-06) la recorre [`auditoria-s9.md`](../evidencia/auditoria-s9.md),
y A-02 y A-03, el párrafo siguiente. Las entidades de A-04 y A-05 que faltan no tienen código, así
que todavía no pueden tener violaciones: lo que les corresponde es la tabla de dueños previstos de
la sección anterior. La lista crece por adición con cada aspecto que se construya.

**Lo que encontró el recorrido de A-02 y A-03** (6-nov), con el mismo método: un `grep` de cada
constructor de las entidades nuevas sobre `backend/`, sin las pruebas.

- **Cada entidad nueva se construye solo en su dueño**, salvo dos adaptadores que releen:
  `ResultadosEnDisco` rearma la `CalificacionDeHoja` que escribió el worker
  (`calificacion_del_hecho`), y `RevisionesEnDisco`, cada `ResolucionDelProfesor`. Son la misma
  excepción que la bitácora: rearman lo que el dueño ya decidió, sin agregar ningún campo.
- **El estado de la hoja después de leerla** (`calificada`, `en_revision`, `sin_clave_habilitada`,
  `ilegible`) lo deriva `estado_tras_la_lectura`, en `infraestructura/resultados.py`, que usan el
  worker y `dashboard`. No decide nada propio: traduce el campo `provisional`, que decide
  `calificacion`. Si algún día agregara una regla que `calificacion` no dijo, esta línea sería la
  violación que hay que anotar.
- **La clave escrita a mano** se convierte en `ClaveDeRespuestas` en un adaptador de
  `infraestructura`, como dice la sección anterior; el dueño, `autoria`, escribe cuando exista
  A-04.
- **El estado de una hoja pasa a vivir en tres registros**, lo que agranda V-3, y hay dos
  adaptadores más con el supuesto de un solo escritor, lo que agranda V-4. Están en sus apartados.

### Violaciones de propiedad de datos

Las cinco que salieron del recorrido. **Las cinco siguen abiertas**; de V-2 ya se cerró la mitad
de configuración, como explica su apartado. Rutas y líneas verificadas contra `2269ca5`; cada
una lleva su acción correctiva y aquello de lo que depende para poder hacerse.

| ID | Violación | Dónde está | Acción correctiva | Depende de |
|---|---|---|---|---|
| V-1 | `api` y `worker` importan el dominio sin declarar frontera, y la prueba que la verifica no los recorre | `backend/api/__init__.py`, `backend/worker/__init__.py`, `backend/tests/test_fronteras.py:17` | Docstring con `Responsabilidad:` e `Importa:` en ambos y agregarlos a `MODULOS`, comprobando la prueba en rojo | Nada |
| V-2 | El nombre de la cola está declarado dos veces y ninguna declaración es la fuente de verdad | `backend/api/settings.py:17`, `backend/worker/main.py:31` | Una sola declaración en `infraestructura/cola.py` y la prueba que falla si los dos procesos resuelven nombres distintos | Nada |
| V-3 | El estado de una hoja existe en la bitácora y en la `HojaAceptada` que viajó al frontend, sin nada que los concilie | `backend/infraestructura/modelo.py:65`, `backend/ingesta/recepcion.py:258` | Que la bitácora sea la única fuente de verdad del estado al construir el reintento | Que exista A-02 |
| V-4 | `BitacoraEnDisco` supone un único proceso escritor, y nada lo declara ni lo impide | `backend/infraestructura/bitacora.py:70` | Declarar el supuesto en el adaptador y cerrarlo en el ADR de persistencia definitiva | El ADR que cierra R-06 |
| V-5 | La regla de dueño único vive solo en esta sección: ninguna prueba la verifica (desde la S9, `autoria` ya la declara con `Posee:`) | `backend/infraestructura/modelo.py`, `backend/tests/test_fronteras.py` | Línea `Posee:` en el docstring de cada módulo y extender la prueba de fronteras a la propiedad | Nada |

**Lo que cambió en la S9.** La auditoría de la porción de la S9 (`docs/evidencia/auditoria-s9.md`)
agregó a `test_fronteras.py` la prueba de que ningún módulo del dominio importa `api` ni `worker`,
que es la dirección contraria de V-1, y `autoria` es el primer módulo con línea `Posee:`, que es
la primera mitad de V-5. Las cinco siguen abiertas: a V-1 le falta que `api` y `worker` declaren
su frontera, y a V-5, la prueba.

**Lo que cambió con A-02 y A-03.** `omr`, `calificacion` y `dashboard` declaran su línea `Posee:`
desde que tienen código, así que ya son cuatro de los siete módulos; faltan `ingesta`,
`infraestructura` (dueña de `Trabajo`) e `identidad`, y la prueba de V-5 sigue sin escribirse. V-3
y V-4 crecieron, como dicen sus apartados. Ninguna se cerró. **Con ADR-0025**, `identidad` declara
`Posee: Sesion`: son cinco de los siete, y faltan `ingesta` e `infraestructura`.

#### V-1 · `api` y `worker` importan el dominio sin declarar frontera

`backend/api/__init__.py` y `backend/worker/__init__.py` **pesan cero bytes**: son los dos únicos
paquetes del backend sin docstring, frente a los siete del dominio, que declaran todos su
`Responsabilidad:` y su `Importa:`. Y los dos importan dominio:
[`api/main.py`](../../backend/api/main.py) trae `infraestructura.almacen`,
`infraestructura.bitacora`, `infraestructura.cola`, `infraestructura.modelo` e `ingesta` en sus
líneas 24 a 28, y [`worker/main.py`](../../backend/worker/main.py) trae `infraestructura.cola` en
su línea 15.

Por qué es una violación de propiedad de datos y no solo de estructura: el único mecanismo que hoy
hace cumplir algo parecido a la regla de dueño único es
[`test_fronteras.py`](../../backend/tests/test_fronteras.py), que lee la línea `Importa:` de cada
docstring y falla si un módulo importa algo que no declaró. Su lista `MODULOS` (líneas 17 a 25)
contiene exactamente los siete módulos del dominio, así que **los dos paquetes que tocan las
entidades desde fuera del dominio son precisamente los dos que la prueba no recorre**.
`api/main.py` construye un `ArchivoCargado` en su línea 174; hoy es traducción fiel del
`multipart/form-data` a un tipo que `ingesta` ya definió, y por eso no aparece como segundo dueño
en la tabla de arriba, pero nada en el repositorio verificaría que siga siéndolo.

Que la prueba sí sirve para lo que declara está comprobado: quitarle la línea `Importa:` a
cualquiera de los siete la pone en rojo, con el mensaje que `_importados_permitidos` levanta
(`test_fronteras.py:36`). El hueco no es la prueba, es su alcance.

**Acción correctiva.** Escribir el docstring de los dos paquetes con `Responsabilidad:` e
`Importa:`, declarando lo que cada uno ya importa, y agregar `api` y `worker` a `MODULOS`. La
corrección no se da por buena hasta ver la prueba en rojo quitándole la línea `Importa:` a uno de
los dos recién agregados, por el mismo criterio con el que se validaron las pruebas de A-01.

#### V-2 · El nombre de la cola está declarado dos veces

`NOMBRE_COLA` aparece en [`api/settings.py`](../../backend/api/settings.py) línea 17 y en
[`worker/main.py`](../../backend/worker/main.py) línea 31. Las dos leen la misma variable de
entorno y las dos repiten el mismo literal por omisión, `"procesamiento"`. Hoy el sistema funciona
porque coinciden, pero **nada verifica que coincidan**, y el dato que relaciona a los dos procesos
no tiene un dueño: tiene dos declaraciones de igual rango.

Que esto no lo cubre ninguna prueba no es una suposición: ya está registrado. La sexta mutación de
las seis con las que se validaron las pruebas del corte 1 era devolver el nombre de la cola del
worker a un literal, y **no la detecta ninguna** de las 47 pruebas que tenía entonces el backend; quedó declarada
como hueco en [ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md) y
en el [documento de evidencia](../evidencia/medicion-ec07.md). Lo que agregó este recorrido es la
segunda mitad del problema: **ni `NOMBRE_COLA` ni `RUTA_BITACORA` aparecían en
`docker-compose.yml` ni en `.env.example`**, donde sí están `REDIS_URL`, `DATABASE_URL`,
`RUTA_ALMACEN` y `ALLOWED_ORIGIN`. Un despliegue que quisiera cambiar el nombre de la cola tenía
que fijarlo en dos servicios sin que ningún archivo del repositorio dijera que son dos: fijarlo
solo en `api` deja a la API encolando en una lista y al worker escuchando otra, con el lote
confirmado al docente y ninguna hoja procesada. Es el mismo modo de fallo que ADR-0006 ataca desde
el otro lado.

**Esa mitad ya está cerrada.** Las dos variables están declaradas en `.env.example` y en
`docker-compose.yml`: `NOMBRE_COLA` en los servicios `api` y `worker`, con el mismo valor por
omisión que ya tenía el código, y `RUTA_BITACORA` solo en `api`, que es el único proceso que la
lee. Lo que sigue abierto de V-2 es la declaración única y la prueba que la verifica.

**Acción correctiva.** Dejar una sola declaración del valor por omisión en
[`infraestructura/cola.py`](../../backend/infraestructura/cola.py), que es el módulo que los dos
procesos ya importan, y que `api/settings.py` y `worker/main.py` la lean de ahí en vez de
repetirla. Poner la declaración en `api/settings.py` y hacer que el worker la importe resolvería la
duplicación creando una dependencia nueva de `worker` hacia `api`, que es justamente la frontera
que V-1 deja sin declarar. Falta además la prueba que hoy no existe, que es la que falla si los
dos procesos resuelven nombres distintos. Esa prueba es también la que
cierra el hueco de mutación declarado en ADR-0006.

#### V-3 · El estado de una hoja vive en dos sitios

La bitácora es de solo agregado y guarda **hechos, no estado**: `recibida` cuando la hoja quedó
almacenada (`bitacora.py:77`) y `encolada` cuando su trabajo llegó a la cola (`bitacora.py:89`). El
estado se deriva releyendo el archivo, que es lo que hace `pendientes()` (`bitacora.py:98`). Pero
`HojaAceptada` tiene además un campo `estado`
([`modelo.py:65`](../../backend/infraestructura/modelo.py)), que `recepcion.py` fija en su línea
165 con el valor que corresponda en ese instante y que viaja en la respuesta HTTP hasta el
frontend.

Las dos representaciones nacen del mismo dueño, `ingesta`, así que la regla no se rompe en el
momento de la escritura. Se rompe después: la copia que viajó al frontend **no se actualiza
nunca**. Cuando A-02 construya el reintento de las hojas `pendiente_de_encolar`, la bitácora dirá
`encolada` y la pantalla que el docente tiene abierta seguirá diciendo `pendiente_de_encolar`, sin
que nada concilie las dos. El dato tiene un dueño pero dos copias con vidas distintas, que es la
forma en que este tipo de violación aparece en un sistema que todavía no tiene base de datos.

**Acción correctiva.** Al construir el reintento en A-02, declarar la bitácora como única fuente de
verdad del estado de una hoja y que cualquier consulta posterior se resuelva contra ella. El campo
`estado` de `HojaAceptada` se mantiene, porque el frontend lo lee y quitarlo rompería el contrato
con la pantalla de carga, pero pasa a documentarse en el modelo como lo que es: una instantánea del
momento de la respuesta, no el estado vigente.

**Decidida en [ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md), antes de A-02.** La bitácora es la única fuente de verdad del estado
de una hoja, y toda otra copia es una proyección; el docstring de `HojaAceptada` ya dice que su
`estado` es una instantánea. Para poder preguntarle a la bitácora por una hoja hacía falta una
identidad estable, y ADR-0018 la agrega (`hoja_id`). Queda pendiente lo que sí es de A-02: la
consulta del estado vigente, que hoy ninguna ruta ofrece (R-26).

**Con A-02 y A-03 son tres registros**
([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md),
punto 9, que precisa a ADR-0018): la bitácora dice cómo se recibió la hoja, el registro de
resultados cómo se leyó y el de revisiones qué resolvió el docente, cada uno con un solo escritor.
El estado vigente es el último hecho entre los tres, y ya hay una ruta que lo consulta
(`GET /examenes/{examen_id}/resultados`), pero relee los registros enteros en cada consulta: R-26
sigue abierto, ahora con una pantalla que consulta cada 3 s.

#### V-4 · `BitacoraEnDisco` supone un único proceso escritor

`_agregar` ([`bitacora.py:70`](../../backend/infraestructura/bitacora.py)) abre el archivo en modo
`a`, escribe una línea completa, hace `flush` y `fsync`, y cierra. No hay bloqueo de archivo ni
coordinación de ningún tipo, y ni el docstring del adaptador ni ADR-0006 declaran el supuesto.

Con una sola réplica de `api` el diseño es correcto y es lo que EC-07 midió. Con dos, dos líneas
pueden entrelazarse en el mismo archivo, y `pendientes()` descarta la línea que no parsea
(`bitacora.py:110`, con el comentario que explica por qué una línea truncada solo puede ser la
última). Ese descarte es seguro cuando el único escritor murió a mitad de línea, pero con dos
escritores la línea corrupta puede describir una hoja que sí se almacenó: **perder su registro es
exactamente la pérdida silenciosa que ADR-0006 existe para evitar**, y el 0 % medido dejaría de
valer. La regla dice que `ingesta` es el dueño del dato; el adaptador no puede sostener esa
propiedad si el proceso que lo ejecuta se replica.

**Acción correctiva.** Declarar el supuesto de una sola réplica en el docstring de
`BitacoraEnDisco` y en el compose, que es lo inmediato, y cerrarlo en el ADR de persistencia
definitiva que resuelve R-06, que es donde se decide el medio. No se corrige poniéndole un bloqueo
de archivo a este adaptador: es provisional por diseño, y darle garantías de concurrencia lo
convertiría en la decisión de persistencia que ese ADR todavía no ha tomado.

**Desde A-02 y A-03, el mismo supuesto vale para dos adaptadores más**, y esta vez está declarado en
sus docstrings: `ResultadosEnDisco`, que escribe solo el worker (que es uno, R-29), y
`RevisionesEnDisco`, que escribe solo la API (que es un proceso, como el presupuesto, R-18). Por eso
el registro de resultados no es la bitácora: si el worker escribiera en ella, serían dos escritores.

#### V-5 · La regla de dueño único no la verifica ninguna prueba

Las cinco entidades de `modelo.py` y el `Trabajo` de `cola.py` tienen dueño asignado en la tabla de
arriba, pero nada en el código lo sostiene. `modelo.py` es el único módulo que los siete
`__init__.py` declaran poder importar, decisión deliberada y justificada en el propio archivo, con
una consecuencia que hay que decir: **cualquier entidad que se declare ahí queda por omisión al
alcance de los siete módulos**, y esta tabla es lo único que dice cuál de ellos la posee.
`test_fronteras.py` verifica quién importa a quién, no quién decide qué.

El efecto práctico llega con el próximo aspecto. Cuando A-02 declare la marca detectada con su
nivel de confianza, o A-03 la nota, nada impedirá que nazcan sin dueño declarado, o que un segundo
módulo empiece a fijarles un campo, hasta que alguien vuelva a hacer a mano el recorrido de esta
sección. Una regla que solo vive en un documento se degrada exactamente igual que la frontera de
imports que el riesgo R-08 describe, y por la misma razón.

**Acción correctiva.** Llevar la declaración de propiedad al código, con una línea `Posee:` en el
docstring de cada `__init__.py`, del mismo modo en que `Importa:` ya declara la frontera de
importaciones, y extender `test_fronteras.py` para que falle si una entidad de `modelo.py` no
aparece declarada por exactamente un módulo. Es la corrección que convierte esta tabla en algo que
el CI mantiene, y la que hace que las cuatro anteriores no vuelvan a aparecer.

### Aspectos ↔ contextos

Este apartado conecta la propiedad de datos con la tabla de trazabilidad de
[`aspectos.md`](../aspectos.md#tabla-de-trazabilidad), y se lee en dos direcciones a propósito.
La primera tabla va del aspecto al contexto; la segunda va del contexto al aspecto, que es la que
deja ver si algún contexto del mapa se quedó sin nadie que lo realice.

Los nombres en versalita son los **contextos del [mapa de la sección 8.1](#81-mapa-de-contextos)**;
entre paréntesis va el módulo del backend que los implementa, que es el mismo nombre en minúscula.
La última columna es otra cosa y conviene no confundirla: son las relaciones del **Nivel 1 del
C4**, que describen cómo el sistema se comunica con actores externos, no cómo se divide por dentro.

#### De cada aspecto a su contexto

| Aspecto | Contexto del mapa (§8.1) | Módulo dueño de los datos | Entidades que crea | Relación del C4 Nivel 1 |
|---|---|---|---|---|
| [A-01](../aspectos.md#a-01) | **Ingesta** | `ingesta` | `ArchivoCargado`, `HojaAceptada`, `ArchivoRechazado`, `ResultadoRecepcion`, `EntradaDeBitacora` | [Rel. 1](../c4/doc-c4.md#relaciones): Profesor/TA → Sistema |
| [A-02](../aspectos.md#a-02) | **OMR** | `omr` | `LecturaDeBurbuja`, `LecturaDePregunta`, `LecturaDelCodigo`, `LecturaDeHoja` | Ninguna: proceso interno |
| [A-03](../aspectos.md#a-03) | **Calificación** y **Dashboard** | `calificacion` decide la nota; `dashboard` la presenta | `ResultadoDePregunta`, `CalificacionDeHoja`, `ResolucionDelProfesor`; y en `dashboard`, `ResultadoDeHoja`, `ResultadosDelExamen` y las cuatro de la revisión | [Rel. 2](../c4/doc-c4.md#relaciones): Sistema → Profesor/TA |
| [A-04](../aspectos.md#a-04) | **Autoría** | `autoria` | La clave (`ClaveDeRespuestas`, `PreguntaDeLaClave`, `Habilitacion`), registrada desde la aplicación ([ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md)), y `ExamenConClave`; el banco, previsto | [Rel. 1](../c4/doc-c4.md#relaciones): Profesor/TA → Sistema |
| [A-06](../aspectos.md#a-06) | **Autoría** | `autoria` | `PreguntaParaDistractores`, `DistractorPropuesto`, `PropuestaDescartada`, `ResultadoDePropuesta`, `EstadoDelPresupuesto` (segundo corte) | [Rel. 3](../c4/doc-c4.md#relaciones): Sistema → Proveedor de LLM |
| [A-05](../aspectos.md#a-05) | **Identidad** | `identidad` | `Sesion` y la lista `DOCENTES` ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)); rol y curso, previstos | [Rel. 1 y 2](../c4/doc-c4.md#relaciones): transversal a ambas |

**Por qué A-03 abarca dos contextos.** Su enunciado es «calificación contra la clave y
**publicación de resultados**», y sus requisitos incluyen RF-05, las estadísticas por pregunta. La
comparación contra la clave y el cálculo de la nota son de Calificación; presentar esa nota, las
estadísticas y las alertas de revisión es la responsabilidad que §8.1 le asigna a Dashboard. Es el
único aspecto que cruza dos contextos, y por eso el dueño de los datos sigue siendo uno solo:
`calificacion` decide la nota, `dashboard` solo la presenta.

#### De cada contexto a su aspecto

| Contexto del mapa (§8.1) | Aspecto que lo realiza | Estado |
|---|---|---|
| **Ingesta** | [A-01](../aspectos.md#a-01) | Construido |
| **OMR** | [A-02](../aspectos.md#a-02) | Construido |
| **Calificación** | [A-03](../aspectos.md#a-03) | Construido |
| **Dashboard** | [A-03](../aspectos.md#a-03), en su mitad de publicación (RF-05) | Construido en parte: las notas por hoja, la revisión y, desde ADR-0028, el Panel de cada examen; faltan las estadísticas por curso |
| **Autoría** | [A-04](../aspectos.md#a-04) y [A-06](../aspectos.md#a-06) | A-04 construido en parte: la clave y su habilitación, sin el banco; A-06 construido |
| **Identidad** | [A-05](../aspectos.md#a-05) | Construido en parte: la entrada con sesión ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)); faltan los roles y los cursos |
| **Infraestructura** | Ninguno, y es correcto que así sea | Interviene en A-01, A-02 y A-03 |

**Por qué Infraestructura no tiene aspecto propio, y no es un olvido.** Es el único contexto de
soporte del mapa: no modela un subdominio de negocio, provee persistencia y servicios técnicos a
los otros seis. Interviene en A-01 con el almacén, la bitácora y el modelo compartido, y en A-02 y
A-03 con la clave y los registros de resultados y de revisiones, pero no
decide ningún campo de negocio, que es justo lo que la regla de dueño único separa. Un aspecto
describe una capacidad que le sirve a alguien; Infraestructura no le sirve a un usuario, le sirve a
los otros seis contextos. El día que eso cambie será porque el ADR de persistencia (R-06) le dé una
decisión propia que defender, y entonces habrá que revisar esta fila.

**Por qué A-02 aparece sin relación del C4 Nivel 1 y eso no es un hueco.** Las tres relaciones del
Nivel 1 ([`c4/doc-c4.md`](../c4/doc-c4.md#nivel-1--diagrama-de-contexto-del-sistema)) cruzan la
frontera del sistema: el profesor que sube hojas o registra un banco, el sistema que devuelve notas
y alertas, y el sistema que pide distractores al LLM. La detección de marcas ocurre enteramente
dentro de la caja negra, entre el almacén y la cola, disparada por el worker y no por un actor
externo. **En el mapa de contextos de §8.1, en cambio, A-02 sí tiene contexto y es OMR**: los dos
usos de la palabra «contexto» en esta documentación significan cosas distintas, y esta es la fila
donde más se nota.

## 8.4 Resiliencia de las integraciones

Desde la S11 es un concepto transversal y no una decisión de un módulo: atraviesa `infraestructura`,
`ingesta`, `autoria`, los dos puntos de entrada y el sitio. Son cinco reglas, y cada una tiene su
caso en la [tabla de modos de fallo](../evidencia/modos-de-fallo.md):

| Regla | Dónde se aplica hoy |
|---|---|
| **Toda llamada fuera del proceso tiene una espera explícita**, elegida para el escenario que la mide, no el valor por omisión de la biblioteca | Cola: 2 s al publicar y conectar, 10 s al consumir (ADR-0016). Proveedor de LLM: 20 s (ADR-0013). Sitio: 5 s para `/health` y 25 s para los distractores; la carga, sin espera en el navegador y con su motivo |
| **Ningún reintento a ciegas.** El reintento es un estado visible: la hoja pendiente en la bitácora, el `Retry-After` del 429, el aviso que le dice al docente qué pudo haber entrado | `Retry(NoBackoff(), 0)` en el cliente de Redis; el adaptador del proveedor no reintenta; el presupuesto responde 429 con `Retry-After` (ADR-0015) |
| **El consumidor es idempotente por identificador**, no por contenido | El worker, con `SET trabajo-visto:<id> NX EX` (ADR-0016). Es lo que deja reencolar sin miedo: lo que la API vuelve a publicar desde la bitácora lleva el mismo `trabajo_id` (ADR-0032). Para la carga, con la huella del archivo, sigue aplazado (R-24) |
| **Lo pendiente no espera a una persona** | La API reencola cada minuto lo que la bitácora tiene sin encolar ([ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md)); antes, «el reintento sigue siendo manual» (ADR-0006) |
| **Degradar con motivo, nunca con 500.** Cada falla se traduce a un estado que el dominio entiende | `pendiente_de_encolar`, 503 con motivo, 429 con `Retry-After` |
| **Al menos una vez, con acuse, y lo que no se puede procesar queda a la vista** | El worker toma con `BLMOVE` y confirma al terminar; reintenta con espera creciente (5, 10 y 20 s) y manda a la lista de fallidos lo que no se arregla insistiendo ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)). Una hoja que no se puede leer no se reintenta: queda `ILEGIBLE` con su motivo, porque leer otra vez la misma imagen da lo mismo ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). Y la muerte del worker cuenta como un intento: lo que vuelve de la lista en curso vuelve con uno más, y después de cuatro va a fallidos (ADR-0023, punto 11; R-36 cerrado) |
| **Cada mitigación tiene una prueba que falla sin ella** | `test_modos_de_fallo.py`, `test_durabilidad_recepcion.py`, `test_proveedor_llm.py` y `test_ruta_distractores.py`, en el paso «Modos de fallo de las integraciones (S11)» del pipeline |

## 8.5 Consistencia de los datos y caché

Atraviesa `ingesta`, `infraestructura`, `autoria`, `api` y el worker, y por eso va aquí y no en un
módulo. La tabla completa, operación por operación, con lo que garantiza, lo que no y la prueba que
la sostiene, está en [`consistencia-y-cache.md`](../evidencia/consistencia-y-cache.md). Las reglas que la ordenan:

| Regla | Dónde se aplica hoy |
|---|---|
| **Cada dato tiene una fuente de verdad, y lo demás son proyecciones** | El estado de una hoja sale de la bitácora; el `estado` de la respuesta es una instantánea ([ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md)). Desde A-02 y A-03, es el último hecho entre tres registros de solo agregado, cada uno con un solo escritor: la bitácora (la API), los resultados (el worker) y las revisiones (la API) ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md), punto 9) |
| **Lo que decide el docente no reescribe lo automático** | La nota que calculó el worker queda como historia; la vigente se recalcula con la última resolución de cada pregunta y sale marcada `revisada` (RNF-15) |
| **Lo confirmado está escrito** antes de responder | Cada hoja aceptada está en el almacén y en la bitácora, con `fsync`, antes de la respuesta (C-01) |
| **Atómico por hoja, no por lote; nunca un trabajo sin hoja registrada** | El orden almacenar → registrar → publicar → confirmar, con recuperación hacia adelante (C-02, ADR-0006) |
| **Una identidad por cosa, acuñada una vez** | `hoja_id` para la hoja y `trabajo_id` para cada encargo de procesarla ([ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md)); la idempotencia es por encargo (ADR-0016) |
| **Lo que vive en memoria es correcto con una instancia y se dice** | El presupuesto (R-18) y la caché (R-27): linealizables dentro del proceso, nada entre instancias |
| **Una caché solo guarda lo que puede estar viejo sin daño, y su invalidación no depende de acordarse** | Solo propuestas de distractores, nunca el estado de una hoja; la versión del modelo y de las instrucciones en la clave, 24 horas, 256 entradas y `otras: true` ([ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md)) |

## 8.6 Seguridad

Desde la S13 es un concepto transversal: atraviesa `api`, `ingesta`, `infraestructura`, `autoria`,
el worker, el despliegue y el pipeline. Las amenazas, cada una con su prioridad, su mitigación, su
dueño y su estado, están en el [modelo de amenazas](../evidencia/modelo-de-amenazas.md); esta sección fija las reglas que las
mitigan y dónde se aplican.

**Los límites de confianza.** Desde [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md), a la API solo pasa lo que trae el token de una
sesión: `/health`, `/metricas` y `POST /sesion` siguen siendo de cualquiera, y la IP del servidor es
pública, así que se puede llegar sin pasar por Cloudflare. Lo único que sale de nuestra red es la llamada a Groq. Lo que entra a `master` y pasa el
CI se despliega solo. Y el almacén está en un disco que comparten 23 equipos.

| Regla | Dónde se aplica hoy |
|---|---|
| **Toda ruta que gasta disco o cuota tiene un tope**, aunque pida sesión | La carga: 20 MB por hoja, 250 hojas por lote, 256 MB por día y 100 MB por petición ([ADR-0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md)). Los distractores: 1 000 caracteres de enunciado, 6 solicitudes por minuto y 150 por día ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)) |
| **Lo que entra se juzga por su contenido, no por su nombre** | La firma de los primeros bytes de cada hoja; el nombre del archivo pasa por `nombre_seguro` y lleva un UUID delante, así que no puede escribir fuera del directorio del examen (`infraestructura/almacen.py`). Desde A-02, el worker lee el tamaño en el encabezado antes de decodificar: un PNG de 120 KB y 10 000 × 10 000 px lo mataba por memoria ([AM-16](../evidencia/modelo-de-amenazas.md#8-actualización-la-lectura-las-notas-y-la-revisión-2026-11-06)). Y el recorte de una pregunta se busca por la referencia que guardó el worker, nunca por una ruta que mande el cliente |
| **Lo que se publica no lleva la clave, y el código del estudiante solo va con sesión** | La revisión trae el código, para saber de quién es cada hoja, y pide sesión ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)); las notas y los recortes salen sin él; la revisión y la lista de exámenes, sin la respuesta correcta, que solo publica `GET /examenes/{examen_id}/clave` a quien entró ([ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md)); y el log, sin el código ni el correo de quien entra o revisa (`test_ruta_resultados.py`, `test_ruta_revision.py`, `test_leer_y_calificar.py`, `test_sesion.py`) |
| **Lo que sale de nuestra red es lo mínimo** | A Groq solo van el enunciado y la respuesta correcta (RNF-13, `PreguntaParaDistractores`), por HTTPS validado con un almacén de certificados al día (`certifi` 2026.10.18) |
| **Lo que vuelve del modelo es dato, no instrucción** | Instrucciones del sistema separadas del enunciado, respuesta en JSON con forma fija, la regla que descarta repeticiones, texto de Flutter y no HTML en el sitio, y la habilitación del docente antes de usar nada (RF-07) |
| **Solo entra quien tiene cuenta** | Todas las rutas de la API salvo `/health`, `/metricas` y `POST /sesion` piden un token firmado que vence a las 12 horas, de un correo que siga en `DOCENTES`; las contraseñas, con scrypt; y una prueba recorre todas esas rutas. `/docs`, `/redoc` y `/openapi.json`, que FastAPI sirve por omisión, también quedan abiertas: publican el contrato, que ya está en el repositorio, y ningún dato (la prueba no las recorre) ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md), `test_sesion.py`) |
| **Ningún secreto en el repositorio** | La `LLM_API_KEY`, `SESION_SECRETO` y `DOCENTES` se escriben en el panel y Dokploy las pone en `deploy/.env` al desplegar (RNF-11); el barrido de `HEAD` y del historial del 31-oct no encontró ninguna |
| **Cada contenedor con el mínimo privilegio** | `api` y `worker` como `appuser`; `web` con `nginx-unprivileged`; sin puertos publicados, modo privilegiado ni montajes del servidor; límites de memoria y CPU ([7.1](#71-las-seis-piezas-del-despliegue)) |
| **Solo se despliega lo que pasó el CI, incluido el análisis de dependencias** | El job `dependencias` (OSV-Scanner) va antes de `publicar-despliegue`; las acciones van fijadas por hash y las dependencias se instalan con `--require-hashes` |
| **Cada mitigación tiene una prueba que falla sin ella**, como en 8.4 | `test_presupuesto_de_carga.py`, `test_presupuesto.py`, `test_recepcion.py` (el nombre con rutas) y `test_proveedor_llm.py` (la respuesta sin la forma esperada) |

**Lo que todavía no existe:** la autorización por curso (EC-06) y un límite de intentos de entrada
(R-38). Por la primera, la amenaza AM-02 sigue aceptada con la misma condición, ninguna hoja real
([11.1](#111-amenazas-aceptadas-s13)): ya no la aprovecha cualquiera con la URL, y desde ADR-0028
cada docente ve y cambia solo sus exámenes, pero sin cursos todavía no hay roles ni aislamiento por
curso.

## 8.7 Privacidad y datos personales

Cumple RNF-12 a RNF-15. El detalle, contrastado con el código, está en la
[sección 6 del modelo de amenazas](../evidencia/modelo-de-amenazas.md#6-privacidad-qué-datos-personales-se-tratan-y-con-qué-base).

| | |
|---|---|
| **Qué datos personales se tratan** | La imagen de cada hoja, con el nombre o el código que escribió el estudiante y sus marcas; el nombre del archivo, que es el del estudiante si el docente los nombra así, en la bitácora y en la ruta del almacén; y la IP del docente, en el registro de acceso. Desde A-02 y A-03, **las calificaciones y el código del estudiante**, en el registro de resultados (nunca en el log, y en una ruta solo en la de revisión, que pide sesión); el recorte de las filas dudosas, sin el código; y **quién resolvió** cada pregunta de una revisión, en el registro de revisiones y en la ruta de revisión (no en el log): desde [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md), el correo del docente de la sesión. **Los correos de los docentes** viven en la variable `DOCENTES` del panel, con su contraseña cifrada. No hay base de datos, y a Groq no va nada de esto (RNF-13) |
| **Quién es el responsable** | La universidad. QuantIA es una herramienta con la que el docente califica en su nombre |
| **Con qué base** | La Ley 1581 de 2012 y el Decreto 1377 de 2013, compilado en el Decreto 1074 de 2015: la autorización que el estudiante da a la universidad (artículo 9), con la finalidad académica de evaluarlo. Ninguno es un dato sensible (artículo 5) |
| **Cuánto tiempo** | Hoy nada lo borra, y el servidor borra los volúmenes después del 30-nov. La retención de RNF-14 (borrar o anonimizar al cerrar el periodo de revisión de nota) es parte del ADR que cierra R-06 |
| **Hoy** | Solo hojas sintéticas, sin datos de ninguna persona |

**Antes de la primera hoja real:** los cursos y su aislamiento (EC-06), que completan A-05; confirmar
con la universidad que su
autorización cubre calificar con esta herramienta; la retención de RNF-14; y una indicación en la
pantalla de carga para nombrar los archivos sin datos del estudiante.

## 8.8 La incertidumbre de la lectura

Desde A-02 atraviesa `omr`, `calificacion`, `dashboard`, la API y dos pantallas del sitio. La regla
que las ordena es una: **lo que el sistema no ve con certeza no se convierte en una respuesta; se
convierte en un estado visible que espera al docente** (RF-03, QG-3). La decisión, con sus cortes
y lo que los fijó, es [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md), y la preselección de lo que va a revisión, [ADR-0024](../adr/0024-preseleccionar-en-la-revision-la-unica-intencion.md).

| Dónde | Cómo viaja la incertidumbre |
|---|---|
| `omr` | Cada burbuja lleva una confianza de 0 a 100 (la probabilidad de que la marca sea intencional) y un tipo; cada pregunta, un estado: una marca, sin marca, doble marca o dudosa. Lo que no se ve bien (brillo, contorno tapado) queda en 50, que con cualquier umbral válido es dudoso. Una hoja que no se puede leer no tiene preguntas: queda `ILEGIBLE` con su motivo. Desde ADR-0024, una burbuja con 40 o más cuenta como intención: la única intención de una pregunta en revisión se guarda como `opcion_sugerida`, y una columna del código con una sola intención da su dígito |
| `calificacion` | Una dudosa o una doble marca es `por_revisar`: suma 0 y deja la nota `provisional`. Un código incompleto también la deja provisional. Nunca se elige entre candidatas |
| `dashboard` y la API | Publican el estado y la confianza de lo que se ve en cada burbuja, y la opción sugerida, para que el docente decida; nunca la respuesta correcta |
| El sitio | La pantalla de carga dice «En revisión» con las preguntas que esperan; la de revisión muestra el recorte y lo que se ve, pone primero las confusas, trae elegida la única intención y pide qué marcó el estudiante |
| El docente | Resuelve, también lo preseleccionado, que no cuenta hasta que guarda; su decisión queda con su nombre y la hora, y la nota automática no se borra (RNF-15) |

**El umbral es configuración, no una constante escondida**: `OMR_UMBRAL_DE_CONFIANZA`, de 51 a 100,
comprobado al arrancar el worker. Con 50 o menos, una burbuja podría contar a la vez como marcada y
como vacía. Su valor, 70, se midió sobre hojas sintéticas; calibrarlo con hojas reales es R-04, y el
dato que haría revisarlo está en la tensión [T-1](../aspectos.md#t-1).

**El corte de intención también**: `OMR_CORTE_DE_INTENCION`, de 31 a 50, comprobado al arrancar.
Con 30 o menos contaría una burbuja que la lectura da por vacía, y con más de 50 dejaría de contar
la que la lectura dejó en 50 por no verla bien. Su valor, 40, queda 5 puntos sobre el borrón más
fuerte de las fotos del prototipo (35) y 10 bajo la marca real más débil (50). Se calibra junto
con el umbral: si el umbral es 100 menos el corte o menos (60, con el corte en 40), una segunda
intención podría quedar dentro de una marca aceptada. El worker comprueba cada valor por separado,
así que una pareja así arrancaría sin aviso; la de omisión, 70 y 40, no lo es.

## Conceptos transversales todavía sin desarrollar

Un concepto transversal se documenta cuando ya atraviesa más de un módulo del código. Escribir los
que todavía no lo hacen produciría intenciones, no conceptos, que es exactamente lo que el equipo
pagó caro en las secciones 5 y 6 antes de tener que reescribirlas contra el código. Cada uno queda
con la condición que debe cumplirse para redactarlo:

- **Autorización por curso:** cómo se aplica el aislamiento de RNF-05 y QG-4 de forma uniforme en
  todos los módulos. Depende de que existan cursos: `identidad` tiene la autenticación desde
  ADR-0025, no los roles. La seguridad de lo que ya existe
  salió de esta lista en la S13: es la [sección 8.6](#86-seguridad).
- **Auditoría de calificaciones y de aprobaciones de clave:** registro de quién modificó una nota
  y cuándo (RF-10, RNF-15), extendido a quién aprobó una clave de respuestas y cuándo (RF-07,
  [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md)). Desde RF-08 ya
  hay registro de cada resolución y de la habilitación de cada clave, con un nombre y una hora;
  desde ADR-0025, el de cada resolución es el correo de la sesión, y desde ADR-0026, también el de
  la habilitación de cada clave.
- **Ciclo de vida de los datos personales:** retención y eliminación de escaneos conforme a
  RNF-14. Hoy nada borra lo que se guarda; lo cierra el ADR de persistencia que resuelve R-06. Qué
  datos se tratan y con qué base ya está en la [sección 8.7](#87-privacidad-y-datos-personales).

**Salió de esta lista en la S9: el manejo de errores del proveedor de LLM.** [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md) lo decidió (20 s
de espera, sin reintentos, 503 con el motivo) y [6.4](#64-solicitud-de-distractores-rf-11--aspecto-a-06--ec-08)
lo describe. Todavía no atraviesa más de un módulo, así que no se desarrolla aquí como concepto.

**El registro de recepción** que [ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md)
introdujo, y que hoy vive en `infraestructura`, es el siguiente candidato a subir a esta lista:
cuando algo lo consuma para reintentar las hojas pendientes, pasará a atravesar dos módulos. A-02
no lo hizo (R-32).

**Salió de esta lista con A-02: el manejo de la incertidumbre del OMR.** Es la
[sección 8.8](#88-la-incertidumbre-de-la-lectura). La condición era que A-02 existiera y que el
umbral estuviera medido contra el conjunto de R-01; lo primero se cumplió, y del umbral se dice ahí
mismo lo que está medido y lo que no.

---

# 9. Architecture Decisions

Las decisiones se registran una por archivo en [`../adr/`](../adr/), siguiendo la convención
del curso `NNNN-titulo-en-kebab-case.md`. Un ADR aceptado no se edita ni se borra: si la
decisión cambia, se escribe uno nuevo y el anterior pasa a estado *reemplazado por*. Los ajustes
menores que no son de arquitectura, como un enlace roto o una errata, se permiten dejando
constancia en el commit y en esta sección ([0014](../adr/0014-dejar-constancia-del-ajuste-de-enlaces-en-adr-0007.md)).

| ADR | Título | Estado | Fecha | Escenarios relacionados |
|---|---|---|---|---|
| [0001](../adr/0001-usar-monolito-modular.md) | Arquitectura de Monolito Modular | reemplazado por 0002 | 2026-08-22 | ninguno declarado |
| [0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md) | Procesar la calificación de forma asíncrona sobre el monolito modular | **aceptado** | 2026-08-23 | [EC-03](#ec-03), [EC-04](#ec-04) |
| [0003](../adr/0003-usar-fastapi-y-flutter.md) | Usar FastAPI en el backend y Flutter en el frontend | **aceptado** | 2026-08-23 | [EC-01](#ec-01), [EC-05](#ec-05) |
| [0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md) | Quitar la validación simbólica obligatoria de la clave de respuestas | **aceptado** | 2026-08-24 | [EC-05](#ec-05) |
| [0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md) | Acotar el LLM a la generación de distractores diagnósticos | **aceptado** | 2026-08-29 | [EC-05](#ec-05) |
| [0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md) | Registrar la recepción en una bitácora antes de encolar | **aceptado**; su consecuencia «el reintento sigue siendo manual», reemplazada por 0032 | 2026-09-06 | [EC-07](#ec-07) |
| [0007](../adr/0007-declarar-los-contextos-delimitados-y-la-regla-de-dueno-unico.md) | Declarar los contextos delimitados y la regla de dueño único de los datos | **aceptado** | 2026-09-13 | ninguno declarado |
| [0008](../adr/0008-renombrar-el-sistema-a-quantia.md) | Renombrar el sistema a QuantIA | **aceptado** | 2026-09-22 | ninguno declarado |
| [0009](../adr/0009-desplegar-la-api-en-el-servicio-web-gratuito-de-render-y-mantenerla-despierta.md) | Desplegar la API en el servicio web gratuito de Render y mantenerla despierta | reemplazado por 0021 | 2026-09-27 | [EC-07](#ec-07) |
| [0010](../adr/0010-servir-el-sitio-como-archivos-estaticos-en-render.md) | Servir el sitio como archivos estáticos en Render | reemplazado por 0021 | 2026-09-27 | ninguno declarado |
| [0011](../adr/0011-consumir-la-cola-desde-la-instancia-de-la-api-con-el-key-value-gratuito.md) | Consumir la cola desde la instancia de la API con el Key Value gratuito | reemplazado por 0021 | 2026-09-27 | ninguno declarado |
| [0012](../adr/0012-mantener-el-almacen-en-el-disco-efimero-de-la-instancia-hasta-cerrar-r-06.md) | Mantener el almacén en el disco efímero de la instancia hasta cerrar R-06 | reemplazado por 0021 | 2026-09-27 | [EC-07](#ec-07) |
| [0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md) | Consumir Groq detrás de un puerto y degradar sin bloquear la autoría | **aceptado** | 2026-10-04 | [EC-08](#ec-08) |
| [0014](../adr/0014-dejar-constancia-del-ajuste-de-enlaces-en-adr-0007.md) | Dejar constancia del ajuste de enlaces en ADR-0007 | **aceptado** | 2026-10-04 | ninguno declarado |
| [0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md) | Limitar el gasto del proveedor de LLM con un presupuesto en la API | **aceptado** | 2026-10-11 | [EC-09](#ec-09) |
| [0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md) | Acotar la espera de la cola y hacer idempotente al worker | **aceptado** | 2026-10-18 | [EC-07](#ec-07) |
| [0017](../adr/0017-no-extraer-ningun-modulo-del-monolito-todavia.md) | No extraer ningún módulo del monolito todavía | **aceptado** | 2026-10-18 | [EC-04](#ec-04), [EC-07](#ec-07), [EC-08](#ec-08) |
| [0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md) | Dar a la hoja una identidad propia y derivar su estado de la bitácora | **aceptado** | 2026-10-24 | [EC-07](#ec-07), [EC-03](#ec-03), [EC-04](#ec-04) |
| [0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md) | Guardar en caché las propuestas de distractores | **aceptado** | 2026-10-24 | [EC-08](#ec-08), [EC-09](#ec-09) |
| [0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md) | Entregar los trabajos al menos una vez, con reintentos y lista de fallidos | **aceptado** | 2026-10-25 | [EC-07](#ec-07), [EC-03](#ec-03), [EC-04](#ec-04) |
| [0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md) | Desplegar en el servidor del laboratorio, con el sitio compilado en el CI | **aceptado** | 2026-10-29 | [EC-07](#ec-07) |
| [0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md) | Poner un presupuesto de carga delante del almacén | **aceptado** | 2026-10-31 | [EC-07](#ec-07) |
| [0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md) | Leer las hojas en posiciones fijas y mandar a revisión lo que no se ve bien | **aceptado** | 2026-11-05 | [EC-01](#ec-01), [EC-02](#ec-02), [EC-03](#ec-03), [EC-04](#ec-04) |
| [0024](../adr/0024-preseleccionar-en-la-revision-la-unica-intencion.md) | Preseleccionar en la revisión la única intención | **aceptado** | 2026-11-19 | [EC-01](#ec-01), [EC-02](#ec-02) |
| [0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md) | Identificar al docente con una sesión firmada y una lista de cuentas | **aceptado** | 2026-11-21 | [EC-06](#ec-06) |
| [0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md) | Registrar y habilitar la clave desde la aplicación | **aceptado** | 2026-11-22 | [EC-05](#ec-05) |
| [0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md) | Guardar los registros en Postgres detrás de los mismos puertos | **aceptado** | 2026-11-22 | R-06 |
| [0028](../adr/0028-dar-a-cada-examen-un-dueno-y-un-identificador-distinto-de-su-nombre.md) | Dar a cada examen un dueño y un identificador distinto de su nombre | **aceptado** | 2026-11-23 | [EC-06](#ec-06) |
| [0029](../adr/0029-guardar-los-distractores-que-el-docente-aprueba.md) | Guardar los distractores que el docente aprueba | **aceptado** | 2026-11-23 | [EC-08](#ec-08) |
| [0030](../adr/0030-empezar-el-banco-con-las-preguntas-que-agrega-el-docente.md) | Empezar el banco con las preguntas que agrega el docente | **aceptado** | 2026-11-23 | [EC-05](#ec-05) |
| [0031](../adr/0031-dejar-la-complejidad-de-las-herramientas-y-de-las-pruebas-fuera-del-umbral.md) | Dejar la complejidad de las herramientas y de las pruebas fuera del umbral | **aceptado** | 2026-11-29 | ninguno declarado (calidad del código, corte final) |
| [0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md) | Reencolar desde la API lo que quedó pendiente en la bitácora | **aceptado**; reemplaza la consecuencia «el reintento sigue siendo manual» de 0006 | 2026-11-29 | [EC-07](#ec-07), [EC-02](#ec-02) |
| [0033](../adr/0033-publicar-en-health-el-commit-que-sirve-la-api.md) | Publicar en `/health` el commit que sirve la API | **aceptado** | 2026-11-29 | ninguno declarado (evidencia del despliegue, corte final) |
| [0034](../adr/0034-comprimir-lo-que-mandan-el-sitio-y-la-api.md) | Comprimir lo que mandan el sitio y la API | **aceptado** | 2026-11-29 | ninguno declarado (huella, corte final) |

**Por qué 0032 reemplaza una consecuencia de 0006 y no a 0006.** La decisión de 0006, anotar la
hoja en la bitácora antes de encolarla, sigue entera: es la que hace posible reencolar sin pedirle
el archivo al docente. Lo que 0032 reemplaza es una consecuencia que 0006 dejó escrita como
pendiente, «el reintento sigue siendo manual», y que la prueba de interrupción del corte final
midió (0 de 12 hojas calificadas con la cola caída durante la carga). Por eso 0006 sigue
**aceptado**, con la consecuencia tachada y un enlace a 0032.

**Por qué 0031 es un ADR y no una nota en la evidencia.** Rechaza cinco hallazgos de severidad alta
del análisis estático. Si el motivo quedara solo en un documento de evidencia, el próximo que vea
el tablero de SonarCloud no sabría que se decidió dejarlos; con un ADR, el rechazo queda con su
contexto, sus alternativas y lo que lo revertiría, como cualquier otra decisión.

**Por qué 0002 reemplaza a 0001.** La revisión de coherencia previa al corte 1 encontró que
EC-03 y EC-04 no se pueden cumplir a la vez con procesamiento síncrono(200 hojas × 5 s son
16,6 minutos frente a un techo de 10), lo que obliga a una decisión estructural que 0001 no
tomó: trataba las colas como una optimización futura. La revisión encontró además que el
contexto de 0001 se apoyaba en tres premisas que el proyecto contradice (sistema monousuario,
ausencia de LLM y de equivalencia matemática) y que su descomposición en cuatro módulos dejaba
sin ubicación los requisitos RF-06, RF-07 y RF-09. La elección de fondo (monolito modular
frente a capas o microservicios) se confirma sin cambios en 0002.

**Por qué 0004 no reemplaza a 0002 ni a 0003.** 0004 retira la obligatoriedad de SymPy
(RNF-01), lo que toca a los dos ADR anteriores sin invalidar la decisión de ninguno:

- **0003** apoyaba la elección de FastAPI en dos argumentos duros, SymPy y OpenCV. Se retira el
  primero, pero la decisión no cambia porque el segundo (OpenCV solo existe con madurez en
  Python) ya bastaba por sí mismo.
- **0002** describe en su tabla de módulos la responsabilidad de `autoria` incluyendo la
  «validación simbólica con SymPy». Esa descripción queda superada por 0004, pero su decisión
  de fondo (siete módulos y procesamiento asíncrono) se mantiene intacta, y `autoria` conserva
  los mismos requisitos y las mismas fronteras de importación.

En ambos casos el texto original se conserva sin editar, como exige la convención del curso: es
0004 el que los deja sin efecto en ese punto concreto, y lo hace explícito en su trazabilidad.

**Por qué 0005 no reemplaza a 0004.** Las dos decisiones acotan RNF-01, pero por razones y
fuentes distintas, y ninguna anula a la otra. 0004 nace de la retroalimentación del profesor y
retira SymPy del stack obligatorio. 0005 nace de una revisión interna del equipo, que encontró
que la documentación seguía describiendo la generación con LLM como el camino principal de la
autoría cuando el flujo real es otro: el profesor llega con sus preguntas escritas. 0005 no
reintroduce SymPy ni contradice nada de 0004; precisa dónde queda el LLM. Se registran por
separado porque tuvieron disparadores distintos y en momentos distintos, y esa secuencia es
parte de lo que el historial de decisiones debe conservar.

**Por qué 0006 no reemplaza a 0002.** 0002 estableció el procesamiento asíncrono y la cola de
trabajos, y esa decisión sigue intacta: 0006 no la contradice en ningún punto. Lo que hace es
responder una pregunta que 0002 no se planteó, y que solo apareció cuando el aspecto A-01 se
construyó y se midió: qué ocurre con una hoja ya almacenada cuando la cola no responde. La
respuesta (registrarla antes de encolar, para que sea recuperable) precisa a 0002 sin anularlo,
y por eso conviven. Es el mismo criterio con el que 0005 convive con 0004: la pregunta es si la
decisión nueva *contradice* a la anterior o la *precisa*.

**Qué distingue a 0006 de los cinco anteriores.** Es el primero que nace de una **medición** y
no de una revisión de coherencia o de la retroalimentación del docente. Su contexto abre con la
cifra que lo motiva (100 % de pérdida silenciosa contra un umbral de 0 %) obtenida sobre el
commit anterior con la herramienta que queda versionada en el repositorio, de modo que cualquiera
puede repetirla. Ver [`../evidencia/medicion-ec07.md`](../evidencia/medicion-ec07.md).

**Por qué 0007 no reemplaza a 0002.** 0002 dividió el sistema en siete módulos y fijó qué puede
importar cada uno, y esa decisión sigue intacta: 0007 no mueve ninguna frontera de importación ni
cambia la responsabilidad de ningún módulo. Lo que hace es responder una pregunta que 0002 no se
planteó y que solo apareció al construir A-01: quién es dueño de cada dato. Una frontera de
*imports* sin una frontera equivalente de *datos* previene un tipo de acoplamiento y deja pasar el
otro, porque dos módulos que no se importan entre sí pueden escribir la misma entidad. 0007
precisa a 0002 en ese punto, con el mismo criterio con el que 0006 convive con él y 0005 con 0004.

**Qué distingue a 0007 de los seis anteriores.** Es el primero que no cambia ni una línea de
código. Su objeto es una regla, y por eso su punto más débil está declarado dentro de la propia
decisión: nada la verifica todavía. La corrección que la haría automática (una línea `Posee:` en
cada docstring y una prueba análoga a la de fronteras) queda registrada como la violación V-5 de la
[sección 8.3](#violaciones-de-propiedad-de-datos), no como una intención en el texto del ADR.

**Qué decide 0008 y qué no toca.** Es una decisión de identidad del producto: no mueve
fronteras, contratos ni escenarios, así que no reemplaza ni precisa a ningún ADR anterior. Los
ADR 0001 a 0007 conservan el nombre anterior, porque un ADR aceptado no se edita.

**Por qué 0013 no reemplaza a 0005.** 0005 decidió *dónde* participa el LLM: solo en la autoría, a
pedido del profesor y fuera de la calificación. 0013 decide *cómo* se consume: Groq, detrás del
puerto de `autoria`, con 20 s de espera, sin reintentos y 503 ante cualquier falla. No contradice
nada de 0005; lo precisa, y cierra el riesgo R-02.

**Qué decide 0014.** Deja constancia de que ADR-0007 se editó después de aceptarse (`1c8bcfb`)
solo para mover cuatro referencias a un archivo retirado, y fija qué se puede tocar en un ADR
aceptado: sus decisiones nunca; los ajustes menores que no son de arquitectura (un enlace, una
errata), solo dejando constancia en el commit y en esta sección. Precisa a 0007 sin reemplazarlo.

**Por qué 0015 no reemplaza a 0013.** Es la respuesta al escenario operativo del segundo corte, de
límite de costo, y nace de una medición: en el entorno desplegado, una ráfaga de 20 solicitudes
llegó entera a Groq y 8 terminaron en 503 por cuota (`presupuesto-antes.json`). 0015 pone un
presupuesto propio delante del adaptador (6 por minuto, 150 por día, 429 si no cabe) y publica su
estado en `GET /metricas`, con el contrato en 1.2.0. Los nueve puntos de la decisión de 0013 siguen
vigentes, incluido el 503 ante una falla del proveedor: lo que cambia es la mitigación de R-17, que
0013 dejaba como consecuencia aceptada. Por eso lo precisa y no lo reemplaza, y ninguno de los dos
cambia de estado.

**Por qué 0016 no reemplaza a 0006.** Nace de la tabla de modos de fallo de la S11 y de una
medición: con Redis lento, un lote de 200 hojas tardaba 10,017 s en confirmarse, porque la API usaba
la espera de 10 s que necesita el worker. Es el dato que 0006 dejó escrito en «Qué dato haría
revisar esta decisión». 0016 separa las esperas (2 s la API, 10 s el worker), quita los reintentos
ocultos del cliente y hace idempotente al worker. La bitácora, el orden de los pasos y el corte del
lote de 0006 siguen igual: lo precisa, y ninguno de los dos cambia de estado.

**Por qué 0017 no cambia ningún ADR.** Es la reconsideración que 0011 dejó para cuando el worker
fuera idempotente, y la decisión de extracción que pide la S11. Evalúa cuatro opciones con siete
criterios y decide no extraer: el aislamiento ya está medido, no hay carga que escalar sin OMR, las
hojas están en el disco efímero de la instancia (0012) y un segundo servicio rompe RNF-16 o las
horas de Render. Confirma la forma de 0002 sin tocarla, y deja escritos los datos que la harían
revisar (R-25).

**Por qué 0018 precisa a 0006 y a 0016 sin reemplazarlos.** Es el ADR de la decisión de datos más
costosa de revertir que pide la entrega de consistencia, y empieza por demostrar cuál es: recorre las
decisiones de datos del sistema con lo que costaría revertir cada una y encuentra que es la identidad
de la hoja, que no está detrás de ningún puerto y cuyo costo crece con cada registro. Separa `hoja_id`
de `trabajo_id` y declara la bitácora fuente de verdad del estado. La bitácora de 0006 sigue siendo de
solo agregado con el mismo orden de pasos, y la idempotencia de 0016 sigue siendo por trabajo: 0018
dice por qué esa es la clave correcta. Ninguno de los tres cambia de estado.

**Por qué 0019 precisa a 0013 y a 0015 sin reemplazarlos.** Es el diseño de caché de la misma entrega.
El proveedor, sus 20 s sin reintentos, el 503 y el presupuesto siguen igual; la caché, por fuera del
presupuesto, decide cuántas solicitudes salen a la red. Guarda lo que devolvió el proveedor, sin
filtrar, para que la regla corra en cada lectura, y se invalida por versión (modelo e instrucciones en
la clave), por tiempo, por capacidad y a pedido del profesor.

**Por qué 0020 precisa a 0016 sin reemplazarlo.** Es el taller de mensajería, sobre la cola de
trabajos, y confirma la decisión asíncrona de 0002 frente a la alternativa síncrona con lo medido
desde entonces: procesar en la petición de carga serían 16,6 minutos para un lote de 200 contra los
10 s de EC-07. Le da al mensaje un contrato versionado y pasa la entrega de «como mucho una vez» a
«al menos una vez», con acuse, reintentos con espera creciente y lista de fallidos. De 0016 cambia
solo dónde va la marca de idempotencia, después de procesar, que su punto 5 ya anticipaba; las
esperas y la idempotencia por `trabajo_id` siguen.

**Por qué 0021 reemplaza a 0009, 0010, 0011 y 0012.** Las cuatro decidían el entorno de Render: la
API despierta con un monitor, el sitio estático, el worker dentro de la instancia de la API con el
Key Value gratuito y las hojas en el disco efímero. 0021 cambia las cuatro a la vez, porque cambia
el lugar donde corre todo: el servidor del laboratorio del curso, con un compose de cuatro
contenedores, Redis con persistencia, las hojas en un volumen con nombre y el sitio compilado por el
CI en una rama que solo recibe lo que pasó las pruebas. Nace del requisito del docente (el sitio y la
API bajo iscoutb.dev) y cierra en ese entorno lo que las cuatro dejaban asumido: R-13, R-15, R-16 y
R-28. El código no cambia, así que 0002, 0006, 0016, 0018 y 0020 siguen igual, y 0017 tampoco: el
worker tiene su propio contenedor, pero es la misma imagen. Las cuatro reemplazadas solo cambian su
línea de estado.

**Por qué 0022 no reemplaza a ninguno.** Pone un freno delante del almacén, con el mismo patrón que
0015 delante del proveedor, y no cambia nada de lo que 0006, 0018 y 0021 decidieron sobre cómo y
dónde se guarda una hoja. Es la única mitigación del modelo de amenazas de la S13 que cambia la
estructura (AM-01): las demás son reglas de la [sección 8.6](#86-seguridad) o ya existían.

**Por qué 0023 precisa a 0018 y a 0020 sin reemplazarlos.** Es el ADR que la
sección 4.2 anunciaba «al calibrar el umbral (R-04)», y nace del prototipo que pedía R-05: una hoja
impresa, marcada a mano y fotografiada tres veces, cuyas fotos cambiaron cuatro decisiones de
diseño. Decide cómo se lee una hoja (posiciones fijas, cada burbuja contra su papel, lo que no se ve
bien a revisión), cómo se califica (la nota en décimas, la clave por un puerto) y dónde queda el
resultado: un registro aparte de la bitácora, con su propio escritor. Eso precisa el punto 4 de
0018, que hacía de la bitácora la única fuente del estado de una hoja; la identidad de la hoja y
los hechos de solo agregado siguen igual. Usa los reintentos de 0020 y precisa uno de sus puntos:
la vuelta desde la lista en curso, al arrancar el worker, ahora cuenta como un intento (R-36). La
entrega al menos una vez, el acuse y la lista de fallidos siguen como estaban. Con él quedaron
medidos EC-01 a EC-04 y cerrados R-05, R-07 y R-36. El equipo lo aceptó el 6-nov.

**Por qué 0024 complementa a 0023 sin reemplazarlo.** Las mismas preguntas siguen yendo a
revisión, el umbral sigue en 70 y la nota se calcula igual: 0024 cambia cómo llegan esas preguntas
al docente. Nace de las mismas fotos del prototipo, donde 25 de las 28 preguntas en revisión tenían
una sola marca a la vista y el docente tenía que elegirla a mano. También relaja el código del
estudiante, que con 0023 exigía una marca segura en cada columna: ahora basta una sola intención,
medida con cero dígitos mal aceptados en 7 200 columnas.

**Por qué 0025 no reemplaza a ninguno.** Nadie había decidido cómo se entra: ADR-0002 declaró
`identidad`, y ADR-0023 dejó para A-05 quién resuelve cada revisión. 0025 llena ese hueco sin
cambiar ninguna decisión anterior, y guarda sus secretos en el panel de ADR-0021, junto a la clave
de Groq.

**Por qué 0026 tampoco reemplaza a ninguno.** Escribe desde la aplicación la clave que ADR-0023 dejó
como dato escrito a mano, en la misma forma, y usa la sesión de 0025 para saber quién la habilita.

**Decisiones previstas (aún no tomadas):**

- La verificación automática de equivalencias en las propuestas de distractores, con SymPy, que
  ADR-0004 retiró del proyecto. El equipo prevé retomarla la próxima semana con su propio ADR;
  [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md) deja el prototipo, sus cifras y las condiciones que la vuelven obligatoria (ver R-11).
- Mecanismo de persistencia y almacenamiento de las imágenes, con su política de retención
  (RNF-14). **Sigue abierta después de ADR-0006**, que cubrió solo el registro de la recepción y
  dejó el medio definitivo sin elegir, detrás del mismo puerto que ya aislaba el almacén. **Desde
  ADR-0018 ya tiene fijado lo que debe respetar**: `hoja_id` como clave de la hoja y la bitácora como
  tabla de hechos de solo agregado, no como una columna de estado. **Desde ADR-0021**, las hojas
  persisten en un volumen con nombre del servidor del laboratorio, y la base de datos cabe ahí como
  quinto contenedor.
- La calibración del umbral de confianza con hojas reales (R-04). [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)
  fijó 70 con hojas sintéticas y las fotos del prototipo, y dejó cada corte como una constante con
  nombre: calibrar es cambiar un número y volver a medir. [ADR-0024](../adr/0024-preseleccionar-en-la-revision-la-unica-intencion.md)
  sumó el corte de intención (40), que se calibra junto con el umbral.
- Los roles y el aislamiento por curso (EC-06), cuando existan cursos (A-04). ADR-0025 dejó la
  autenticación.
- Si EC-05 necesita una medida de tiempo de revisión, y con qué valor — ver ADR-0004.
- Si la calificación de riesgo técnico de EC-05 en el árbol de utilidad (hoy *Alto*) debe
  bajar, ahora que el riesgo dejó de ser de cómputo simbólico y pasó a ser de criterio humano.
  Se dejó sin cambiar a propósito: es una decisión del equipo sobre el árbol, no una
  consecuencia automática de ADR-0004.

---

# 10. Quality Requirements

## 10.1 Quality Requirements Overview

El árbol de utilidad organiza los atributos de calidad priorizados por impacto de negocio y
riesgo técnico. Las hojas marcadas con `EC-nn` están formalizadas como escenarios.

**Precisión** *(→ QG-1, QG-3)*

- **[EC-01](#ec-01) · Reconocimiento OMR:** identificación correcta de la opción marcada con
  ≥98% de exactitud sobre un dataset de 300 hojas. *(Impacto: Alto | Riesgo técnico: Alto)*
- **[EC-02](#ec-02) · Manejo de marcas ambiguas:** ≥99% de las marcas bajo umbral se envían a
  revisión manual. *(Impacto: Alto | Riesgo técnico: Alto)*
- **[EC-05](#ec-05) · Validez de la clave de respuestas:** aprobación manual del profesor
  registrada en el 100% de los exámenes habilitados. *(Impacto: Alto | Riesgo técnico: Alto)*
  **La naturaleza del riesgo cambió con [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md)**:
  ya no es el de que el cómputo simbólico falle, sino el de que el profesor no advierta una
  equivalencia algebraica al revisar (riesgo R-11 de la sección 11). La
  calificación *Alto* se conserva sin cambios porque bajarla es una decisión del equipo sobre
  el árbol de utilidad, no una consecuencia automática de ADR-0004; queda pendiente en la
  sección 9.
- **[EC-08](#ec-08) · Propuesta de distractores diagnósticos:** ninguna propuesta que repita la
  respuesta correcta llega al profesor; p95 de 15 s o menos; 503 en 21 s o menos con el proveedor
  caído o lento. *(Impacto: Medio | Riesgo técnico: Medio)*

**Rendimiento** *(→ QG-2)*

- **[EC-03](#ec-03) · Tiempo de respuesta individual:** ≤5 segundos end-to-end por hoja (p95).
  *(Impacto: Medio | Riesgo técnico: Medio)*
- **[EC-04](#ec-04) · Escalabilidad ante carga masiva:** lote de 200 hojas en ≤10 minutos con
  CPU y memoria por debajo del 85%. *(Impacto: Alto | Riesgo técnico: Alto)*

**Seguridad** *(→ QG-4)*

- **[EC-06](#ec-06) · Aislamiento por curso y por rol:** ningún acceso cruzado entre cursos.
  *(Impacto: Alto | Riesgo técnico: Medio)*
- Autenticación: solo acceden usuarios registrados. *(Impacto: Alto | Riesgo técnico: Medio)*

**Escalabilidad** *(atributo secundario)*

- Crecimiento de datos: el crecimiento del almacenamiento de imágenes no debe degradar
  significativamente el tiempo de respuesta. *(Impacto: Medio | Riesgo técnico: Alto)*
- Usuarios concurrentes: al menos 10 sin errores ni degradación significativa.
  *(Impacto: Medio | Riesgo técnico: Bajo)*

**Disponibilidad** *(atributo secundario)*

- Recuperación ante fallos: los exámenes ya cargados se conservan y reanudan su procesamiento
  sin volver a cargarlos, lo que se verifica en **[EC-07](#ec-07)**.
  *(Impacto: Alto | Riesgo técnico: Alto)*
- Disponibilidad del servicio ≥95% durante los periodos de evaluación.
  *(Impacto: Alto | Riesgo técnico: Medio)*

**Costo** *(atributo secundario, desde el segundo corte)*

- **[EC-09](#ec-09) · Ráfaga contra la ruta de distractores:** una ráfaga de 20 solicitudes no
  agota la cuota del proveedor de LLM: ninguna termina en 503 por cuota, a lo sumo 6 llegan al
  proveedor, los rechazos responden en 1 s o menos y `/health` sigue en 200.
  *(Impacto: Medio | Riesgo técnico: Bajo)*

**Mantenibilidad** *(atributo secundario, dirige ADR-0002)*

- Un cambio en un módulo no debe requerir modificaciones en los demás.
  *(Impacto: Medio | Riesgo técnico: Alto)*
- Una corrección de errores debe poder implementarse sin interrumpir el resto del sistema.
  *(Impacto: Medio | Riesgo técnico: Alto)*

## 10.2 Escenarios de calidad priorizados

Los **cinco escenarios priorizados** del árbol de utilidad, uno por cada hoja de impacto y
riesgo más altos. Cada uno tiene las seis partes y una medida con cifra, unidad y condición
de carga.

**Desde la S14, EC-01 a EC-04 tienen su resultado medido** en una fila más de su tabla, frente a
la misma medida de respuesta, que no cambió: tres repeticiones por escenario, en local, con su
conclusión ([`medicion-s14.md`](../evidencia/medicion-s14.md)). Es la línea base del reto de
corte.

<a id="ec-01"></a>

### EC-01 · Exactitud de detección de marcas OMR

| Atributo | Detalle |
|---|---|
| **Fuente** | Profesor |
| **Estímulo** | Sube una hoja de respuestas escaneada con casillas marcadas por el estudiante. |
| **Artefacto** | Módulo `omr` (detección de marcas). |
| **Entorno** | Operación normal, carga individual. |
| **Respuesta** | El sistema identifica correctamente la opción marcada en cada pregunta. |
| **Medida de respuesta** | **≥98% de exactitud** en la detección de la marca correcta, sobre un dataset de prueba de 300 hojas escaneadas con etiquetado manual de referencia. |
| **Relacionado** | QG-1 · RF-02 · [ADR-0003](../adr/0003-usar-fastapi-y-flutter.md) · Aspecto [A-02](../aspectos.md#a-02) |
| **Resultado medido (S14)** | **100 %** (28 127 de 28 127 marcas claras) en tres corridas de 300 hojas sintéticas, contra ≥98 %. **Cumple bajo una condición:** las hojas son sintéticas, no las 300 escaneadas con etiquetado manual que pide esta medida (R-01). [Medición de la S14](../evidencia/medicion-s14.md#3-ec-01-y-ec-02-tres-corridas-de-300-hojas) |

<a id="ec-02"></a>

### EC-02 · Manejo de marcas ambiguas (degradación controlada)

| Atributo | Detalle |
|---|---|
| **Fuente** | El propio módulo OMR, al detectar ambigüedad en la hoja. |
| **Estímulo** | El estudiante dejó doble marca, marca tenue o marca borrada parcialmente en una pregunta. |
| **Artefacto** | Módulo `omr`. |
| **Entorno** | Operación normal. |
| **Respuesta** | El sistema no asigna una respuesta arbitraria: marca la pregunta como **requiere revisión manual** en el dashboard. |
| **Medida de respuesta** | El sistema clasifica correctamente como ambigua **≥99% de las marcas** cuyo contraste de llenado no supera el umbral de confianza definido (valor inicial 70%, sujeto a calibración), evitando calificaciones erróneas silenciosas. |
| **Relacionado** | QG-3 · RF-03 · Aspecto [A-02](../aspectos.md#a-02) |
| **Resultado medido (S14)** | **100 %** (3 134 de 3 134 marcas ambiguas a revisión) en las mismas tres corridas, contra ≥99 %, y 0 errores silenciosos en 36 000 preguntas. **Cumple bajo dos condiciones:** las mismas hojas sintéticas, y el umbral inicial de 70, sin calibrar con hojas reales (R-04). [Medición de la S14](../evidencia/medicion-s14.md#3-ec-01-y-ec-02-tres-corridas-de-300-hojas) |

<a id="ec-03"></a>

### EC-03 · Tiempo de respuesta en calificación individual

| Atributo | Detalle |
|---|---|
| **Fuente** | Profesor |
| **Estímulo** | Solicita la calificación de una hoja ya escaneada. |
| **Artefacto** | Pipeline de calificación completo (`ingesta` → `omr` → `calificacion` → `dashboard`). |
| **Entorno** | Operación normal, carga típica del servidor, sin lote masivo en curso. |
| **Respuesta** | El sistema procesa la hoja y el resultado queda visible en el dashboard. |
| **Medida de respuesta** | **Tiempo end-to-end ≤5 segundos** por examen (percentil 95), medido desde la confirmación de carga hasta la disponibilidad del resultado. |
| **Relacionado** | QG-2 · RF-01, RF-04, RF-05 · [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md) · Aspecto [A-03](../aspectos.md#a-03) |
| **Resultado medido (S14)** | **p95 de 1,22 s** (60 hojas en tres corridas; 1,42 s la peor), contra ≤5 s. **Cumple en local**, con los topes de CPU del servidor; en el entorno desplegado no se midió (R-37). [Medición de la S14](../evidencia/medicion-s14.md#4-ec-03-tres-corridas-de-20-hojas-sueltas) |

<a id="ec-04"></a>

### EC-04 · Escalabilidad ante carga masiva

| Atributo | Detalle |
|---|---|
| **Fuente** | Profesor o TA de un curso masivo. |
| **Estímulo** | Sube en lote 200 hojas de respuestas escaneadas. |
| **Artefacto** | Cola de trabajos y pool de workers de procesamiento. |
| **Entorno** | Pico de carga (fin de periodo de examen). |
| **Respuesta** | El sistema confirma la recepción del lote de inmediato, lo encola y lo procesa completo sin caídas ni pérdida de datos, mostrando el avance en el dashboard. |
| **Medida de respuesta** | **100% de las hojas procesadas correctamente en ≤10 minutos** desde la confirmación de recepción, con uso de CPU y memoria del servidor por debajo del 85% durante todo el proceso. |
| **Relacionado** | QG-2 · RF-01 · [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md) · Aspecto [A-03](../aspectos.md#a-03) |
| **Resultado medido (S14)** | **600 de 600 hojas**, cada lote de 200 en 3,5 a 3,6 min, contra el 100 % en ≤10 min. **Cumple en tiempo y en hojas procesadas, en local.** La condición de CPU y memoria del servidor no se midió (R-37): el worker usa todo su tope de 0,25 CPU y 66 MiB de sus 96. [Medición de la S14](../evidencia/medicion-s14.md#5-ec-04-tres-lotes-de-200-hojas) |

> **Nota de coherencia entre EC-03 y EC-04.** 200 hojas × 5 s = 16,6 min de trabajo
> secuencial, por encima del límite de 10 minutos. Los dos escenarios solo son satisfacibles a
> la vez si el procesamiento del lote es paralelo: con 4 workers concurrentes el lote baja a
> ~4,2 min. Por eso el procesamiento asíncrono no es una optimización futura sino parte de la
> decisión estructural registrada en [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md).
> El número de workers es el parámetro que se
> ajusta si la medición real se desvía.
>
> **Lo que dijo la medición (6-nov).** Una hoja no tarda 5 s sino de 1,0 a 1,7 s en el cuarto de
> CPU del worker, así que un solo worker procesó el lote de 200 en 3,6 min. El paralelismo sigue
> disponible, pero hoy no hace falta, y un segundo worker pide antes resolver R-29.

> **EC-01 a EC-04, medidos** con la lectura de [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md),
> con el procedimiento y los informes en
> [`medicion-lectura-omr.md`](../evidencia/medicion-lectura-omr.md):
>
> | Escenario | Umbral | Medido | Sobre qué |
> |---|---|---|---|
> | EC-01 | ≥98 % | 100 % (9 406 de 9 406 marcas claras) | 300 hojas **sintéticas**, no las escaneadas y etiquetadas que pide el escenario (R-01) |
> | EC-02 | ≥99 % | 100 % (1 026 de 1 026 marcas ambiguas a revisión), 0 errores silenciosos | Las mismas 300, y las 3 fotos del prototipo |
> | EC-03 | ≤5 s (p95) | 1,7 s (p95), 2,5 s el máximo | 20 hojas sueltas, sistema completo en local con los límites del servidor |
> | EC-04 | ≤10 min, CPU y memoria <85 % | 200 de 200 en 3,6 min; el worker al 81 % de su memoria y al 100 % de su cuarto de CPU, que es su tope | Un lote, el mismo sistema. La CPU del servidor, que es lo que pide el escenario, se mide allá |

> **EC-01 a EC-04, repetidos en la S14** con tres corridas cada uno, en otra máquina y en local,
> con los topes de CPU del servidor ([`medicion-s14.md`](../evidencia/medicion-s14.md)). Es la
> línea base del reto de corte:
>
> | Escenario | Umbral | 6-nov, una corrida | S14, tres corridas | Conclusión |
> |---|---|---|---|---|
> | EC-01 | ≥98 % | 100 % | 100 % (28 127 de 28 127) | Cumple, con hojas sintéticas (R-01) |
> | EC-02 | ≥99 % | 100 % | 100 % (3 134 de 3 134), 0 errores silenciosos en 36 000 preguntas | Cumple, con el umbral de 70 sin calibrar (R-04) |
> | EC-03 | ≤5 s (p95) | 1,7 s | 1,22 s (p95 de 60 hojas) | Cumple en local; sin medir en el desplegado (R-37) |
> | EC-04 | ≤10 min, CPU y memoria <85 % | 3,6 min | 3,5 a 3,6 min, 600 de 600 | Cumple en tiempo, en local; la CPU y la memoria del servidor, sin medir (R-37) |

<a id="ec-05"></a>

### EC-05 · Validez de la clave de respuestas (habilitación explícita)

| Atributo | Detalle |
|---|---|
| **Fuente** | Profesor, al preparar un examen. |
| **Estímulo** | El profesor registra su banco de preguntas y su clave de respuestas. Los distractores pueden ser suyos o haber sido propuestos por el modelo de lenguaje (RF-11). |
| **Artefacto** | Módulo `autoria` (registro del banco y flujo de habilitación del examen). |
| **Entorno** | **Fase de autoría**, antes de aplicar el examen. Fuera de la ruta crítica de calificación. |
| **Respuesta** | El sistema presenta el examen completo al profesor y no lo habilita para calificación hasta que él lo habilite explícitamente. |
| **Medida de respuesta** | **100% de los exámenes habilitados tienen una habilitación registrada**, con la identidad de quien la hizo y la fecha. *(Medida de tiempo de revisión: pendiente de que el equipo decida si aplica — ver [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md).)* |
| **Relacionado** | QG-1 · RF-06, RF-07 · [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md) · [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md) · Aspecto [A-04](../aspectos.md#a-04) |

**Hoy** ([ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md)): cada clave habilitada desde la aplicación queda con el correo del docente de la
sesión y la hora, así que la medida se cumple por construcción para esas claves; una escrita a mano
no pasa por ahí. El banco de preguntas del estímulo sigue sin construir.

> **Nota.** Esta versión del escenario reemplaza a la anterior, que medía una validación
> simbólica automática con SymPy, incluido un tiempo objetivo de «≤5 segundos por pregunta»
> pensado para una operación de cómputo. La retroalimentación del profesor confirmó que esa
> automatización no es necesaria; el detalle de la decisión y sus alternativas están en
> [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md).

## 10.3 Escenarios complementarios

Escenarios formalizados posteriormente para cubrir dos atributos que el árbol de utilidad
recoge pero que los cinco priorizados no medían: la seguridad (QG-4) y la recuperación ante
fallos. Desde la S9 se suma EC-08, el de la propuesta opcional de distractores, y desde el segundo
corte EC-09, el del escenario operativo de límite de costo. Se documentan aparte para no alterar la
priorización original.

<a id="ec-06"></a>

### EC-06 · Aislamiento de datos por curso y por rol

| Atributo | Detalle |
|---|---|
| **Fuente** | Docente autenticado. |
| **Estímulo** | Intenta acceder a las calificaciones o al banco de preguntas de un curso que no tiene asignado, o intenta modificar una nota sin el permiso correspondiente. |
| **Artefacto** | Módulo `identidad` (autenticación y autorización). |
| **Entorno** | Operación normal. |
| **Respuesta** | El sistema deniega la operación, no revela la existencia ni el contenido del recurso, y registra el intento. |
| **Medida de respuesta** | **100% de los intentos de acceso cruzado son denegados** en la batería de pruebas de autorización, que cubre todas las rutas que exponen datos de curso. |
| **Relacionado** | QG-4 · RF-09 · RNF-05, RNF-12 · Aspecto [A-05](../aspectos.md#a-05) |

**Hoy** ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)): está construida la primera mitad, que solo entre quien tiene cuenta, y
`test_sesion.py` recorre todas las rutas de la aplicación y exige 401 sin sesión. La medida pide
más, que se niegue el acceso **cruzado entre cursos**, y sin cursos todavía no hay batería que lo
mida.

<a id="ec-07"></a>

### EC-07 · Confirmación fiable de recepción del lote

| Atributo | Detalle |
|---|---|
| **Fuente** | Docente autenticado (profesor o TA). |
| **Estímulo** | Sube un lote de hasta 200 hojas de respuesta escaneadas. |
| **Artefacto** | Módulo `ingesta` (recepción, validación de formato y encolado). |
| **Entorno** | Operación normal, curso masivo al cierre de un periodo de evaluación. |
| **Respuesta** | El sistema valida el formato de cada archivo, almacena los válidos, encola su procesamiento, rechaza los inválidos indicando el motivo y confirma al docente qué se recibió y qué no. |
| **Medida de respuesta** | **Confirmación de recepción del lote en ≤10 segundos**, con **0% de pérdida silenciosa**: todo archivo cargado queda registrado como *aceptado* o *rechazado con motivo*. |
| **Relacionado** | QG-2, QG-3 · RF-01 · Aspecto [A-01](../aspectos.md#a-01) |

> **Nota.** EC-07 mide la *recepción*, no la calificación. La separación es consecuencia de
> [ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md): al procesar de forma asíncrona, la carga
> promete que nada se pierde, mientras que
> la promesa de calificar en tiempo la sostienen EC-03 y EC-04.

<a id="ec-08"></a>

### EC-08 · Propuesta de distractores diagnósticos

| Atributo | Detalle |
|---|---|
| **Fuente** | Profesor, en la fase de autoría. |
| **Estímulo** | Pide distractores diagnósticos para una pregunta: el enunciado y la respuesta correcta. |
| **Artefacto** | Módulo `autoria` (la regla, el puerto y el adaptador) y la ruta `POST /distractores`. |
| **Entorno** | Operación normal; y degradada: proveedor caído, cuota agotada o proveedor lento. |
| **Respuesta** | El sistema devuelve propuestas, cada una con la etiqueta del error que representa, y descarta, con su motivo, las que repiten la respuesta correcta o a otra propuesta. Si el proveedor falla, avisa que no está disponible sin afectar el registro manual ni el resto del sistema. |
| **Medida de respuesta** | **M1:** 0 % de propuestas que repiten textualmente la respuesta correcta llegan al profesor. **M2:** p95 de la latencia de la ruta de 15 s o menos, sobre el conjunto de evaluación. **M3:** con el proveedor caído o lento, la ruta responde 503 en 21 s o menos (20 s de espera más 1 s). |
| **Relacionado** | QG-1 · RF-11 · RNF-13 · [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md) · [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md) · Aspecto [A-06](../aspectos.md#a-06) · R-11 |

> **Nota.** La calidad pedagógica de las propuestas se informa como resultado de la evaluación, sin
> umbral: decide el profesor (ADR-0005). M1 solo cubre la repetición textual; una equivalencia
> algebraica no la detecta el sistema (ADR-0004), y por eso la evaluación mide cuántas veces la
> propone el modelo.

<a id="ec-09"></a>

### EC-09 · Ráfaga contra la ruta de distractores (límite de costo)

| Atributo | Detalle |
|---|---|
| **Fuente** | Cualquier cliente de la URL pública de la API: un profesor que insiste, un script o alguien fuera del curso (R-17). |
| **Estímulo** | Una ráfaga de 20 solicitudes seguidas, sin pausa, a `POST /distractores`. |
| **Artefacto** | La ruta `POST /distractores` y el presupuesto de `autoria` (`presupuesto.py`). |
| **Entorno** | Entorno desplegado en Render, con la API despierta y la capa gratuita de Groq (8 000 tokens por minuto, 200 000 por día). |
| **Respuesta** | La API corta con 429 y `Retry-After`, sin salir a la red, las solicitudes que no caben en el presupuesto; el proveedor nunca llega a su límite; el resto de la API sigue atendiendo. |
| **Medida de respuesta** | **M1:** 0 solicitudes de la ráfaga cortadas por el proveedor por cuota (503). **M2:** 6 o menos llegan al proveedor. **M3:** p95 del tiempo de un 429 de la API, desde el cliente, de 1 s o menos. **M4:** `/health` responde 200 durante y después de la ráfaga. |
| **Relacionado** | RNF-16 · RF-11 · R-17 · [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md) · [ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md) · Aspecto [A-06](../aspectos.md#a-06) |

> **Nota.** Es el escenario operativo del segundo corte. La línea base, medida en el entorno
> desplegado antes del cambio, lo incumplía en M1 y M2: 8 cortes por cuota y 20 solicitudes en el
> proveedor. El experimento, con su hipótesis, sus dos montajes y su resultado, está en
> [`../evidencia/experimento-presupuesto.md`](../evidencia/experimento-presupuesto.md).

---

# 11. Risks and Technical Debts

| ID | Riesgo / deuda | Impacto | Qué lo dispara | Mitigación prevista |
|---|---|---|---|---|
| **R-01** | **No existe todavía el dataset de 300 hojas escaneadas** que EC-01 usa como medida. Sin él, el objetivo de calidad más importante no es verificable. | Alto | Llegar a la semana de medición sin hojas etiquetadas. | Producir el dataset temprano: imprimir plantillas, llenarlas con marcas variadas (incluyendo casos borde deliberados) y etiquetarlas manualmente. Es trabajo de laboratorio, no de programación, y puede repartirse entre los cuatro integrantes (RNF-10). **Desde [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)**, EC-01 está medido sobre 300 hojas sintéticas, con un generador versionado (`herramientas/hojas_sinteticas.py`), y sobre tres fotos de una hoja real: 100 % y ningún error silencioso. Mide la lógica, no el papel arrugado ni una luz cualquiera, así que el conjunto escaneado y etiquetado sigue haciendo falta. **S14:** tres corridas más de 300 hojas sintéticas dieron otra vez el 100 % ([medición de la S14](../evidencia/medicion-s14.md)). Sigue abierto por la misma razón: son sintéticas, y la medida de EC-01 pide hojas escaneadas y etiquetadas a mano. |
| **R-02** | **Cerrado en la S9 por [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md):** el proveedor de LLM es Groq, con `openai/gpt-oss-120b`, consumido por HTTPS con el protocolo de chat compatible con OpenAI desde un adaptador de `autoria`. | Cerrado | Que la capa gratuita de Groq cambie o deje de alcanzar. | Cambiar de proveedor es cambiar la URL base, el modelo y la clave, no el código. |
| **R-03** | **Dependencia de un servicio externo no controlado** si el LLM es una API alojada: cuotas, latencia variable, cambios de modelo, indisponibilidad. | Medio | Superar la cuota gratuita durante una sesión de generación intensiva. | **Mitigado en la S9** ([ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md)): el adaptador espera 20 s y no reintenta, y cualquier falla del proveedor se convierte en 503 con un motivo; nada más del sistema depende de él. Medido en EC-08: con el proveedor caído, 503 en 2,2 s; lento, en 20,25 s. |
| **R-04** | **El umbral de confianza del 70% es un valor supuesto, no medido.** Mal calibrado dispara falsos positivos (todo va a revisión manual y el sistema deja de ahorrar tiempo) o falsos negativos (errores silenciosos, se rompe QG-3). | Alto | Fijar el umbral sin evidencia y descubrirlo en producción. | Calibrar sobre el dataset de R-01 y documentar la curva de precisión frente a umbral en un ADR. **Desde [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)**, el 70 está medido sobre hojas sintéticas: ningún error silencioso y 0,46 preguntas por hoja a revisión sin necesitarlo. En las fotos del prototipo el brillo pesó más (12 de las 30 marcas claras de la foto inclinada fueron a revisión). Es configuración (`OMR_UMBRAL_DE_CONFIANZA`, de 51 a 100) y cada corte de la lectura es una constante con nombre. Sigue abierto hasta medirlo con el conjunto de R-01. **S14:** en tres corridas, 0 errores silenciosos y de 0,42 a 0,46 preguntas por hoja a revisión sin necesitarlo, todas por el brillo ([medición de la S14](../evidencia/medicion-s14.md)). Lo que se ignora es la proporción con exámenes reales; sigue abierto. **Desde ADR-0024** hay un segundo valor supuesto, el corte de intención (40, de 31 a 50): con él se preselecciona la única marca de una pregunta en revisión y se acepta la de una columna del código. En las fotos lo borrado llegó a 35 y toda marca real a 50 o más, y en las hojas sintéticas no hubo sugerencias equivocadas ni dígitos mal aceptados ([evidencia](../evidencia/preseleccion-omr.md)). Se calibra con el umbral, sobre el mismo conjunto de R-01; el worker comprueba cada uno por separado, así que una pareja con el umbral en 100 menos el corte o menos arrancaría sin aviso. Con hojas reales, la señal de que el docente guarda sin mirar es la proporción de preseleccionadas que se guardan sin cambio, comparando `opcion_sugerida` con la resolución. |
| **R-05** | **Cerrado con [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md):** el prototipo se hizo con una hoja impresa, marcada a mano con diez casos difíciles y fotografiada tres veces (desde arriba, inclinada y con sombra), y lo que mostró cambió cuatro decisiones de la lectura ([evidencia](../evidencia/medicion-lectura-omr.md#1-la-hoja-del-prototipo-r-05)). Era que **el equipo no tenía experiencia previa medible con OpenCV / OMR**, la parte de mayor riesgo técnico del sistema. | Cerrado | Dejar el módulo `omr` para el final del cronograma. | Construir un prototipo desechable de detección de marcas antes de especificar A-02, aunque sea sobre una sola hoja, para convertir la incertidumbre en información. Lo que queda del riesgo técnico está en R-01 y R-04. |
| **R-06** | **Deuda: no hay decisión de persistencia ni de almacenamiento de imágenes**, ni política de retención (RNF-14). **Dejó de bloquear la construcción** y **dejó de bloquear la medición**: A-01 se construyó con el almacenamiento detrás del puerto `AlmacenDeImagenes` y un adaptador en disco declarado provisional (ver 5.1 y 5.3), y [ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md) cubrió la parte de recepción que impedía medir [EC-07](#ec-07), con el mismo mecanismo de puerto y adaptador provisional. Las dos cifras del escenario ya están medidas ([evidencia](../evidencia/medicion-ec07.md)). Lo que sigue abierto es el medio definitivo, la persistencia estructurada y la retención, y ninguno de los tres se tomó por omisión. **Desde [ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md)** las hojas y la bitácora sobreviven a los despliegues en un volumen con nombre, pero el servidor no hace copias y borra los volúmenes después del 30-nov-2026 (R-31); la base de datos cabe ahí como quinto contenedor. **Desde [ADR-0027](../adr/0027-guardar-los-registros-en-postgres-detras-de-los-mismos-puertos.md)** la bitácora, los resultados y las revisiones van en Postgres, en ese quinto contenedor; siguen abiertos el medio de las imágenes (el volumen) y la retención. | **Medio** (bajó de *Alto*: ya no bloquea ni la construcción ni la medición) | Llegar al despliegue sin política de retención, o escalar la API a más de una instancia, que es el día en que `BitacoraEnDisco` deja de ser correcto. | ADR propio, que debe cubrir el ciclo de vida de los escaneos y de la bitácora, no solo el guardado. Cuando exista, lo que cambia son los adaptadores: `ingesta`, el modelo de datos y las pruebas del aspecto no se tocan. |
| **R-07** | **Cerrado con la medición de [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md):** una hoja cuesta de 1,0 a 1,7 s del cuarto de CPU del worker, y un solo worker procesó un lote de 200 en 3,6 min, dentro de los 10 de EC-04. El número de workers es uno, y un segundo pide antes resolver R-29. Era que **EC-04 suponía paralelismo sin número de workers fijado** ni consumo de CPU por hoja medido. | Cerrado | Que el límite de 85% de CPU se incumpla con la concurrencia elegida. | Medir el costo de una hoja en el prototipo de R-05 y derivar el número de workers de ese dato. Lo que falta medir es la CPU del servidor durante el lote, que es lo que pide EC-04. |
| **R-08** | **Riesgo de erosión de los límites entre módulos** («big ball of mud»), inherente al monolito modular. **Mitigado en lo esencial.** | Bajo | Cambiar la línea `Importa:` de un docstring para acomodar un import, en lugar de corregir el import. | Ya en marcha, no prevista: `backend/tests/test_fronteras.py` corre en cada push y compara los imports reales de cada módulo, leídos con `ast`, contra la línea `Importa:` de su docstring. **Queda un flanco:** verifica el módulo importado, no el símbolo. Cerrarlo exige un `__all__` por módulo (hoy solo lo declara `ingesta`) y extender la prueba para comprobarlo. |
| **R-09** | **Deuda organizativa: la contribución al repositorio está concentrada en pocas cuentas**, lo que incumple RNF-10. | Alto | Que el reparto por módulos no se traduzca en commits de las cuatro personas. | Asignar módulos por integrante y trabajar con ramas y *pull requests* revisados, de modo que la contribución individual sea verificable en el historial. |
| **R-10** | **Deuda legal: no está redactada la finalidad del tratamiento de datos ni la política de retención** que exigen RNF-12 y RNF-14. | Medio | Llegar al despliegue con datos reales de estudiantes sin política declarada. | Redactar ambas antes de procesar la primera hoja con datos reales, y consultar la referencia normativa vigente con la coordinación del programa. **Desde la S13**, qué datos se tratan y con qué base está en la [sección 8.7](#87-privacidad-y-datos-personales); siguen abiertas la retención (R-06) y la confirmación con la universidad. |
| **R-11** | **La aprobación manual de la clave puede pasar por alto una equivalencia algebraica no evidente** entre un distractor y la respuesta correcta, ahora que no hay verificación simbólica automática ([ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md)). | Alto | Revisar el examen bajo presión de tiempo, sea la clave propia o con distractores propuestos por el modelo, sin apoyo visual para comparar expresiones. | Diseñar la pantalla de aprobación para mostrar las expresiones simplificadas o graficadas una junto a otra, facilitando la comparación visual sin exigir cómputo simbólico obligatorio. Si la tasa de error resulta alta en la práctica, reevaluar con un ADR nuevo. **Medido en la S9:** La evaluación de EC-08 no encontró ninguna propuesta equivalente a la respuesta correcta en 120 (calificación del equipo, confirmada con un prototipo fuera del sistema); la corrida de prueba previa sí mostró una: `sin(2x)` para `2·sin(x)·cos(x)`. El filtro de las propuestas solo detecta repeticiones textuales; el criterio para reabrir la verificación automática está en [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md). |
| **R-12** | **Cerrado en la S9:** RF-11 se construyó como el aspecto A-06 (`autoria` y `POST /distractores`), con su escenario EC-08 medido. | Cerrado | No aplica. | Ver [A-06](../aspectos.md#a-06) y [ADR-0013](../adr/0013-consumir-groq-detras-de-un-puerto-y-degradar-sin-bloquear-la-autoria.md). |
| **R-13** | **Cerrado con [ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md):** en el servidor del laboratorio los contenedores no se duermen, y `/health` respondió con p95 de 0,53 s desde fuera de la universidad ([evidencia](../evidencia/despliegue-iscoutb.md)). Era el **arranque en frío de Render, medido en 12,5 s, por encima del techo de 10 s de EC-07** y de los 5 s que espera el sitio al consultar `/health`. Medido el 27-sep en `docs/evidencia/medicion-arranque-en-frio.json`: `GET /health` en frío 12,5 s frente a p95 de 0,13 s en caliente; un lote de 20 hojas de 200 KB, 13,5 s y 24,0 s en frío frente a p95 de 1,3 s en caliente. | Cerrado | Que pasen más de 15 minutos sin tráfico antes de que llegue una carga. | Mitigado con un monitor gratuito (UptimeRobot) que consulta `/health` cada 5 minutos y mantiene la instancia despierta; eso consume entre 720 y 744 de las 750 horas compartidas del workspace (ver R-15). Detalle completo en el taller ([`docs/despliegue/taller-despliegue-api.md`](../despliegue/taller-despliegue-api.md)). |
| **R-14** | **Cerrado con [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md): la carga pide sesión.** Era: **endpoint de carga público sin autenticación.** `POST /examenes/{id}/hojas` está desplegado y accesible por su URL pública; `identidad` sigue sin construir (5.2), así que nada impide que alguien fuera del curso cargue archivos al almacén de la demostración. Desde ADR-0021 lo cargado ya no se borra en cada despliegue: queda en el volumen hasta el 30-nov, en un disco que comparten 23 equipos. | Medio | Publicar la URL de la API antes de construir `identidad` (aspecto A-05). | Aceptado para la demostración de la S8 porque solo se cargan hojas sintéticas (ADR-0012) y el disco es efímero. Construir `identidad` antes de cualquier uso con datos reales. **Desde la S13** es la amenaza AM-02, aceptada con esa condición ([11.1](#111-amenazas-aceptadas-s13)), y lo que alguien puede cargar tiene tope: 250 hojas por lote, 256 MB por día y 100 MB por petición ([ADR-0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md), AM-01). |
| **R-15** | **Cerrado con ADR-0021:** el entorno ya no depende de la capa gratuita de Render; la dependencia ahora es el servidor del curso (R-31). Era la **dependencia de la capa gratuita de Render, cuyas condiciones pueden cambiar sin aviso.** Las 750 horas de servicio web son compartidas por todo el workspace, y el monitor que mitiga R-13 ya consume entre 720 y 744 de esas 750: quedan entre 6 horas (mes de 31 días) y 30 (mes de 30) de margen. Se suman el límite de 5 GB de ancho de banda y 500 minutos de build. | Cerrado | Agotar el cupo compartido en la semana de sustentación, con más tráfico del habitual, o que Render cambie las condiciones de su capa gratuita. | Punto de ruptura por recurso documentado en [`docs/despliegue/costo-mensual.md`](../despliegue/costo-mensual.md). Verificar la capa gratuita vigente antes de cada sustentación, como pide la guía del curso. |
| **R-16** | **Cerrado con ADR-0021:** en el panel del servidor del laboratorio cada integrante entra con su correo institucional, y el manual registra a los cuatro. Era que **solo una persona podía operar el workspace de Render** (el plan gratuito da un único puesto); si Sebastián no está disponible, nadie más del equipo puede redesplegar, cambiar variables o revisar logs en Render. Es el criterio 7 de la guía del curso: «¿Puede operarlo el equipo entero? Si solo una persona sabe redesplegarlo, eso es un riesgo de la sección 11 de arc42, no un detalle.» | Cerrado | Que Sebastián no esté disponible cuando el equipo necesite redesplegar o depurar algo en producción. | El entorno completo se recrea desde `render.yaml` (Blueprint) en la cuenta de cualquier integrante; los pasos quedan en el README, «Cómo se despliega». No depende de configuración manual guardada solo en la cuenta de Sebastián. |
| **R-17** | **Cerrado con [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md): la ruta pide sesión.** Era: **la ruta `POST /distractores` es pública y sin autenticación** en el entorno desplegado, y cada solicitud gasta cuota del proveedor de LLM. | Bajo | Que alguien fuera del curso la use en bucle y agote la cuota diaria de la capa gratuita de Groq (1 000 solicitudes y 200 000 tokens por día para el modelo, consultado el 4-oct-2026 en https://console.groq.com/docs/rate-limits). | Sin tarjeta, el peor caso es agotar la cuota y nunca una factura (RNF-16): la ruta responde 503 y nada más se afecta (EC-08). Se cierra con `identidad` (A-05), igual que R-14. **Mitigado en el segundo corte** ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)): la línea base mostró que una ráfaga de 20 agotaba el límite por minuto para todos (8 cortes por cuota); con un presupuesto de 6 por minuto y 150 por día, lo que no cabe se responde con 429 sin gastar cuota ([EC-09](#ec-09)). |
| **R-18** | **El presupuesto del proveedor de LLM vive en la memoria del proceso de la API** ([ADR-0015](../adr/0015-limitar-el-gasto-del-proveedor-de-llm-con-un-presupuesto-en-la-api.md)). Se vacía en cada despliegue y cada reinicio, y con más de una instancia o más de un proceso de uvicorn cada uno tendría el suyo. | Bajo | Un reinicio a mitad del día, que devuelve el cupo diario completo (hasta 300 solicitudes en 24 h, más de las que caben en la cuota diaria de Groq); o escalar la API horizontalmente. | Mientras haya una instancia y un proceso, se acepta: el último freno sigue siendo el 503 del proveedor. Si la API escala, el presupuesto pasa a Redis detrás del mismo adaptador `GeneradorConPresupuesto`. |
| **R-19** | **El presupuesto es global, no por profesor.** Un cliente puede gastar el cupo de los demás: un minuto si lanza una ráfaga, un día si insiste 150 veces. | Medio | Que alguien fuera del curso use la URL pública en bucle. | Lo cierra `identidad` (A-05), con un cupo por profesor autenticado, igual que R-14 y R-17. Mientras tanto, el presupuesto protege la cuota del proveedor, aunque no la reparte. |
| **R-20** | **Divergencias conocidas entre esta documentación y lo desplegado**, anotadas en vez de esconderse. (1) Corregida con el frontend nuevo: la pantalla de carga mostraba «En cola» para toda hoja aceptada, también para las `pendiente_de_encolar`; ahora lee el campo `estado` (`frontend/lib/features/carga/data/servicio_carga.dart:48`) y la muestra como pendiente. (2) `POST /distractores` ya tiene pantalla (Pauta y distractores); `GET /metricas` sigue sin pantalla y se consulta por la API. (3) La cifra de 1,744 s de EC-07 que citan 6.2, `aspectos.md` y ADR-0006 no está en el informe crudo `medicion-ec07-despues.json`, que registra 1,491 s como peor de tres corridas; las dos cumplen el umbral de 10 s. | Bajo | Que un revisor busque 1,744 en el informe crudo, o la pantalla de `/metricas`. | (1) Hecho: el reporte de la pantalla de carga muestra el `estado`. (2) Una vista de `GET /metricas` solo si la operación la necesita. (3) Repetir la medición de EC-07 con `medir_ec07.py` y citar la cifra del informe que quede versionado. |
| **R-21** | **Cerrado con los arreglos del 19-oct:** mientras se confirmaba un lote, el proceso de la API no atendía otras peticiones, porque `cargar_hojas` es `async def` y `recibir_lote` escribe con `fsync` y espera a Redis de forma bloqueante. Al corregirlo se vio, además, que el lote se leía entero a memoria antes de procesarlo. Ahora `recibir_lote` corre en un hilo aparte con `run_in_threadpool` y lee las hojas de a una. | Cerrado | No aplica. | [`api/main.py`](../../backend/api/main.py) (`cargar_hojas`) y `test_el_lote_se_confirma_fuera_del_event_loop` en [`test_carga_hojas.py`](../../backend/tests/test_carga_hojas.py), que falla si la llamada vuelve al bucle de eventos. |
| **R-22** | **La cola no tiene acuse de recibo** (modo de fallo MF-06 de la [tabla de la S11](../evidencia/modos-de-fallo.md)). Si el worker muere después del `BLPOP` y antes de terminar, el trabajo sale de la lista y no vuelve. La hoja sigue en el almacén y en la bitácora, pero marcada como encolada, así que nada la reintenta. | Bajo hoy, porque procesar es escribir una línea de log; **Alto** con A-02 | Un despliegue o un reinicio de la instancia mientras el worker tiene un trabajo en la mano: en Render pasa con cada push que cambia `backend/`. | Con A-02: `BLMOVE` a una lista de trabajos en curso y `LREM` al terminar, con un barrido que devuelva a la cola los que lleven demasiado tiempo en curso; o Redis Streams con `XACK` y `XAUTOCLAIM`. Lo decide un ADR propio. Mientras tanto, la hoja se puede recuperar a mano desde la bitácora. **Cerrado en el taller de mensajería** ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)): `BLMOVE` a una lista en curso, `LREM` como acuse y la recuperación de lo que quedó en curso al arrancar. El barrido por tiempo no hizo falta con un solo worker; queda para cuando haya dos (R-29). |
| **R-23** | **La marca de idempotencia del worker va antes de procesar y vive en un Redis sin persistencia** ([ADR-0016](../adr/0016-acotar-la-espera-de-la-cola-y-hacer-idempotente-al-worker.md)). Hoy es correcto, porque procesar es registrar. Con A-02, una caída a mitad dejaría el trabajo marcado y sin hacer; y un reinicio del Key Value borra las marcas, así que un duplicado posterior pasaría. | Bajo | Construir A-02 sin mover la marca; o un reinicio del Key Value seguido de un reintento desde la bitácora. | Con A-02, la marca pasa a después de terminar, o a dos estados (en curso, con vencimiento corto, y hecho). La persistencia de las marcas se resuelve con la de la cola, cuando se cierre R-06. Está escrito en el docstring del worker. **Cerrado en el taller de mensajería** ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)): la marca va después de procesar y antes del acuse. Sigue sin persistencia, con el resto de la cola (R-28). |
| **R-24** | **La API no detecta una hoja subida dos veces** (MF-13). Si la respuesta de una carga se corta, el docente no sabe qué entró y puede volver a subir el lote; las hojas repetidas se almacenan y se encolan otra vez, con otro `trabajo_id`, así que la idempotencia del worker no las ve. | Medio | Una carga con la red inestable seguida de un reenvío; con A-02, dos calificaciones de la misma hoja. | Diseñado en la [sección 4 de la tabla](../evidencia/modos-de-fallo.md): clave `(examen_id, SHA-256 del contenido)` en la bitácora y un estado `ya_recibida` con el `trabajo_id` original, como cambio menor del contrato. Se construye antes de que A-02 califique. Mientras tanto, el sitio quita de la selección lo recibido y avisa cuando la respuesta no llegó. **A-02 ya califica y esto no se construyó:** una hoja subida dos veces se lee y se califica dos veces, con dos `hoja_id`, y la pantalla de carga la muestra dos veces. Sigue pendiente, con el mismo diseño.  **Aplazado en la entrega final** (matriz de retroalimentación, fila E-02): hace falta un estado nuevo en el contrato que el sitio tiene que mostrar, una migración de la bitácora en producción y medir antes si el sitio produce los mismos bytes al subir dos veces la misma foto. |
| **R-25** | **En Render, el worker compartía 0,1 CPU y 512 MB con la API** y no se extrae ([ADR-0017](../adr/0017-no-extraer-ningun-modulo-del-monolito-todavia.md)). Con el OMR, un lote grande podía hacer más lenta la API mientras se procesaba, y EC-04 podía no cumplirse. **En el servidor del laboratorio** ([ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md)) el worker tiene su propio contenedor, con la misma imagen, 0,25 CPU y 96 MB, y la API 0,5 CPU y 384 MB: lo que queda es medir el worker cuando lea las marcas. **Medido con A-02** (EC-04, en local con esos límites): un lote de 200 en 3,6 min, el worker con todo su cuarto de CPU y 78 MiB de 96, y la API con el 14 % de un núcleo y 57 MiB. El margen de memoria del worker es de unos 14 MiB. | Bajo | Que EC-04 se mida con el OMR y no se cumpla, o que `/health` pase de 1 s mientras se procesa un lote. | Extraer el worker a un servicio propio, como describe la reversión de ADR-0017, después de cerrar R-06 con un almacén de objetos (sin eso, otro servicio no ve las hojas). |
| **R-26** | **Saber el estado vigente de una hoja es releer toda la bitácora.** [ADR-0018](../adr/0018-dar-a-la-hoja-una-identidad-propia-y-derivar-su-estado-de-la-bitacora.md) la declara fuente de verdad, pero hoy la única lectura es `pendientes()`, que recorre el archivo entero, y ninguna ruta le permite al docente preguntar por una hoja: el reporte que tiene en pantalla es una instantánea que no se actualiza (V-3). **Desde A-03 hay esa ruta** (`GET /examenes/{examen_id}/resultados`), pero relee enteros los registros de resultados y de revisiones en cada consulta: unos 21 KB por hoja, unos 4 MB por un examen de 200, cada 3 s mientras la pantalla de carga espera notas. | **Medio** | Construir el reintento automático o una pantalla que consulte el estado, con una bitácora que crece con cada lote. | Una proyección del estado por `hoja_id`, reconstruible desde los hechos, cuando exista la primera consulta; con la base de R-06, una tabla de hechos con índice por `hoja_id`. Lo que no se hace: guardar el estado en una caché ([ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md), punto que lo excluye). |
| **R-27** | **La caché de propuestas vive en la memoria de cada proceso** ([ADR-0019](../adr/0019-guardar-en-cache-las-propuestas-de-distractores.md)). Se vacía en cada despliegue, y con más de una instancia cada una tendría la suya: los aciertos bajarían y un profesor podría recibir propuestas distintas para la misma pregunta según la instancia que lo atienda. Dos pedidos simultáneos de una pregunta nueva salen los dos al proveedor. | Bajo | Escalar la API a más de una instancia o de un proceso; o que `GET /metricas` muestre pocos aciertos con tráfico real. | Mientras haya una instancia, se acepta. Si escala, la caché pasa a Redis con la misma clave y `SET … EX 86400`, detrás del mismo `GeneradorConCache`, junto con el presupuesto (R-18). |
| **R-28** | **Cerrado en el servidor del laboratorio con [ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md):** Redis guarda la cola con AOF (`appendfsync everysec`) en el volumen `datos_cola`, así que ante una caída brusca se pierde como mucho el último segundo; lo que sigue es la falta de copias (R-31). Sigue abierto en Render mientras siga arriba. Era que **toda la cola vive en un Redis sin persistencia** ([ADR-0011](../adr/0011-consumir-la-cola-desde-la-instancia-de-la-api-con-el-key-value-gratuito.md), [ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)). Un reinicio del Key Value se lleva los trabajos por tomar, los que están en curso, los que esperan reintento, la lista de fallidos y las marcas de idempotencia. La bitácora sigue diciendo «encolada» para esas hojas, y nada las reintenta. | Cerrado en el servidor del laboratorio; Medio en Render | Un reinicio o un mantenimiento del Key Value gratuito de Render con trabajos en cualquiera de las cuatro listas. | Cuando R-06 elija un medio persistente: un Redis con persistencia (el Key Value de pago) o la cola en la base de datos. Mientras tanto, una conciliación entre la bitácora y lo procesado, que es parte del reintento automático de A-02. |
| **R-29** | **La recuperación de lo que quedó en curso supone un solo worker** ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)). Al arrancar, el worker devuelve a la cola todo lo que está en `procesamiento:en-curso`: con dos workers, uno le quitaría al otro lo que está procesando, y ese trabajo se procesaría dos veces (lo absorbe la idempotencia, pero se desperdicia). | Bajo | Agregar un segundo worker, por ejemplo si EC-04 lo pide (ADR-0017). | Antes de un segundo worker, la cola pasa a Redis Streams con grupos de consumidores y `XAUTOCLAIM`, que reclama solo lo abandonado por tiempo. |
| **R-30** | **La red de la UTB no resuelve `*.iscoutb.dev`** ([ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md)). Desde el campus, el DNS devuelve una dirección que no es la del servidor (198.135.184.22), así que el sitio y la API no abren en la universidad. Desde fuera, el DNS público los resuelve sin problema. | Medio | Una sustentación o una demostración desde la red de la universidad. | Presentar con datos móviles o desde fuera de esa red, y comprobarlo el día antes en el lugar donde se presente. |
| **R-31** | **El servidor del curso es compartido, no hace copias de seguridad y borra los volúmenes después del 30-nov-2026** (ADR-0021). Las hojas, la bitácora y la cola sobreviven a los despliegues, pero no a una pérdida del servidor. Además, la cuota que anunció el panel el 29-oct (6 contenedores y 1 GB) todavía no está en `docs/politicas-uso.md` del manual, que dice 4 y 512 MB, y nuestros límites suman 576 MB. | Medio | Una falla del servidor, el 30-nov, o que la auditoría semanal aplique la cuota escrita. | Solo se cargan hojas sintéticas (RNF-12): perder el entorno no pierde datos reales. La copia y la retención son parte de R-06. Si se aplica la cuota escrita, la API vuelve a 256 MB (448 MB en total): aguanta tres lotes de EC-07 a la vez con margen y queda justa con cinco ([evidencia del despliegue](../evidencia/despliegue-iscoutb.md)). Desde [ADR-0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md), lo que la ruta pública puede llenar del disco compartido tiene tope (AM-01). |
| **R-32** | **Con 0,5 CPU por contenedor, cinco lotes de EC-07 a la vez no caben en el plazo del lote.** Medido en local con el compose del servidor: los cinco lotes tardan 11 s y entre el 8 y el 30 % de las hojas quedan `pendiente_de_encolar`. Quedan guardadas y en la bitácora, pero sin trabajo en la cola hasta que algo las reintente. Con tres lotes a la vez, ninguna. | Bajo: un docente carga un lote a la vez | Varios docentes cargando a la vez, o uno que sube varios lotes en paralelo. | El reintento automático de las hojas pendientes desde la bitácora, con A-02. Medir EC-07 en el servidor con un lote de 200 hojas. **No llegó con A-02:** el worker ya lee y califica, pero nada republica las hojas pendientes. Sigue siendo lo primero que mitiga este riesgo. **Mitigado en la entrega final con [ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md):** la API reencola lo pendiente cada 60 s, así que esas hojas se califican solas como mucho un minuto después; la medición en el servidor sigue pendiente (R-37). |
| **R-33** | **El presupuesto de carga es global y vive en la memoria de la API** ([ADR-0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md)). Un cliente puede gastar el cupo del día y dejar al docente sin carga hasta 24 horas, y cada despliegue devuelve el cupo entero: con diez despliegues más hasta el 30-nov, el peor caso sobre el disco sube de 7,5 a unos 10 GB. | Bajo; **Medio** con datos reales | Que alguien use la ruta en bucle, o que `lotes_rechazados_desde_el_arranque` crezca en `GET /metricas` sin que el equipo haya cargado. | A-05, con un cupo por docente. Si aparecen cortes, el presupuesto pasa a Redis, que en el servidor persiste. |
| **R-34** | **El sistema de las imágenes base no se analiza** (amenaza AM-04 del [modelo de amenazas](../evidencia/modelo-de-amenazas.md)). El job `dependencias` mira los paquetes de Python y de Dart, no `python:3.12-slim`, `nginx-unprivileged:alpine` ni `redis:7-alpine`. | Medio | Una vulnerabilidad publicada en una de esas imágenes. | Escanear las imágenes en el pipeline, con la misma regla de no desplegar con un hallazgo sin decidir. Dueño: Josué, antes del proyecto final.  **Aplazado en la entrega final** (matriz, fila E-04): las imágenes las construye Dokploy en el servidor desde el compose (ADR-0021), no el CI, así que una imagen construida y escaneada en el CI no es la que corre: tendría otra capa base, la del día en que se construyó. Escanear la de verdad pide que el CI construya la imagen y la publique en un registro del que Dokploy la tome, y eso cambia ADR-0021. |
| **R-35** | **Cerrado con [ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md): la clave se registra y se habilita desde la aplicación.** Era: **la clave de cada examen se copia a mano al volumen** hasta A-04 ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). Es un JSON por examen en `RUTA_CLAVES`, con su habilitación (quién y cuándo) escrita en el mismo archivo. `ClavesEnDisco` rechaza uno que no tenga la forma de una clave, pero no puede saber si una respuesta está equivocada: con una clave mal copiada, todas las hojas salen mal calificadas sin pasar por revisión. En el servidor, además, copiarla pide entrar al contenedor desde el panel, y eso no se ha probado. | Medio | Copiar la clave de otro examen, o con una letra corrida; o llegar a la demostración sin haber copiado ninguna (las hojas quedan «Sin nota», con el motivo). | A-04: registrar la clave desde la aplicación y que el docente la revise antes de habilitarla (RF-07). Mientras tanto, la pantalla de carga solo ofrece los exámenes que tienen clave, una hoja cuya clave no está habilitada queda «Sin nota» con ese motivo, y la copia en el servidor se ensaya antes de la demostración. |
| **R-36** | **Cerrado con [ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md), punto 11:** la vuelta desde la lista en curso cuenta como un intento, y después de cuatro el trabajo va a fallidos con el motivo, salvo que ya se haya procesado; las demás hojas siguen. Era que **un trabajo cuyo worker muere volvía a la cola sin contar el intento** ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)): `recuperar_en_curso` lo ponía otra vez a la cabeza de la cola, así que una hoja que mataba al worker lo volvía a matar en cada reinicio, y ninguna otra hoja se leía. Se encontró al documentar A-02, con un PNG blanco de 120 KB y 10 000 × 10 000 px que lo mataba por memoria en un contenedor de 96 MB; ese caso lo cierra además el tope por encabezado ([evidencia](../evidencia/medicion-lectura-omr.md#5-imágenes-que-piden-más-memoria-de-la-que-tiene-el-worker)). | Cerrado | Un error de OpenCV que tumbe el proceso, o una imagen que agote la memoria por otro camino. | Contar cada recuperación como un intento, en `consumo.recuperar_en_curso`, con tres pruebas contra Redis en `test_mensajeria.py`, validadas provocando la falla. Una hoja así queda en la lista de fallidos, donde una persona la ve. |
| **R-37** | **EC-03 y EC-04 solo se han medido en local** ([medición de la S14](../evidencia/medicion-s14.md#6-entorno-de-la-medición)). Las cuatro corridas de cada uno (la del 6-nov con Docker y las tres de la S14 sin Docker) usaron los topes de CPU del servidor, pero no su red, su procesador ni la carga de los demás equipos; y la condición de EC-04 sobre la CPU y la memoria **del servidor** durante un lote no se midió. Lo que se sabe es que hay margen: 1,22 s de p95 contra 5 s, y 3,6 min contra 10. | Medio | Que el reto de corte o el proyecto final juzguen EC-03 o EC-04 en el entorno desplegado, o que el servidor cambie de topes o tenga más carga. | Medir en el servidor un lote de EC-04 y 20 hojas sueltas de EC-03 cuando se pueda copiar la clave al volumen (R-35), con el registro del panel para los tiempos (`medir_procesamiento analizar` ya lo lee) y la CPU y la memoria del servidor durante el lote. Hasta entonces, cada cifra de EC-03 y EC-04 dice «en local». |
| **R-38** | **La entrada no limita los intentos** ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)). Probar contraseñas solo lo frenan scrypt, unos 50 ms por intento, y el mínimo de 10 caracteres. | Medio | Que alguien pruebe contraseñas contra `POST /sesion`; se vería como `entrada_rechazada` seguidos en el registro. | Un límite de intentos por correo y por IP, en memoria como los presupuestos, si el registro muestra intentos seguidos. |
| **R-39** | **Un token no se revoca antes de vencer** ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)). | Bajo | Una sesión robada o un docente que deja el curso. | Vence a las 12 horas; quitar la cuenta de `DOCENTES` o cambiar `SESION_SECRETO` y desplegar la cierra, porque cada petición comprueba la lista. |
| **R-40** | **El token vive en el almacenamiento del navegador** ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)), al alcance de los scripts de la página. | Bajo | Un script ajeno en el sitio. | El sitio no muestra HTML de terceros ni de usuarios, y el token vence a las 12 horas. Una cookie no sirve: en web, Flutter baja los recortes sin credenciales. |
| **R-41** | **nginx arranca un worker por CPU del servidor, no por la CPU del contenedor** (`worker_processes auto` de la imagen `nginx-unprivileged`). Medido: unos 3 MiB por worker (4,8 MiB con uno, 7,8 con dos, [evidencia](../evidencia/huella-web-y-api.md)). | Bajo | Que el servidor del laboratorio tenga diez CPUs o más: el contenedor del sitio se acercaría a sus 32 MB. | Mirar la memoria del contenedor `web` en el panel; si se acerca al límite, reemplazar la configuración principal de la imagen con `worker_processes 1`, probándola antes en el servidor. |
| **R-42** | **Un trabajo que la bitácora da por encolado puede perderse dentro de Redis** en el último segundo antes del AOF (`appendfsync everysec`, R-28). El reencolado de [ADR-0032](../adr/0032-reencolar-desde-la-api-lo-que-quedo-pendiente-en-la-bitacora.md) no lo ve, porque la entrada ya está confirmada. | Bajo | Una caída brusca de Redis (corte del servidor, `SIGKILL`) en el segundo que sigue a una carga. | Conciliar la bitácora con los resultados: las encoladas hace más de N minutos, sin resultado y en ninguna lista de la cola, se reencolan. Pide su propio ADR; la idempotencia por `trabajo_id` ya lo permite. |

## 11.1 Amenazas aceptadas (S13)

Las del [modelo de amenazas](../evidencia/modelo-de-amenazas.md) que se aceptan, con el motivo y lo que las reabre. Las
pendientes, con su dueño, están en el modelo; las que quedaron como deuda son R-33 y R-34.

| Amenaza | Por qué se acepta | Qué la reabre |
|---|---|---|
| **AM-02** · Suplantación en la relación 1 del C4: cualquiera carga hojas y pide distractores sin cuenta. **Ampliada el 6-nov con A-03**: cualquiera ve las notas de un examen, resuelve una revisión con cualquier nombre y, como la respuesta trae la nota recalculada, podría deducir la clave probando opciones | **Reducida el 21-nov con [ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)**: sin cuenta ya no se llega a ninguna de esas rutas. **Reducida otra vez el 23-nov con [ADR-0028](../adr/0028-dar-a-cada-examen-un-dueno-y-un-identificador-distinto-de-su-nombre.md)**: cada docente ve y resuelve solo sus exámenes. Lo que queda, los roles y el aislamiento por curso, se cierra con los cursos (EC-06), que dependen de A-04. Mientras tanto, en el servidor solo hay hojas sintéticas, y los dos presupuestos acotan lo que alguien puede gastar o llenar. Lo que se publica no lleva el código del estudiante ni la respuesta correcta, y la nota automática no se borra: una revisión malintencionada queda registrada y se deshace con otra ([modelo de amenazas, sección 8](../evidencia/modelo-de-amenazas.md#8-actualización-la-lectura-las-notas-y-la-revisión-2026-11-06)) | **La primera hoja de un estudiante real**: antes tienen que existir los cursos (EC-06). No es un plazo, es una condición |
| **AM-08** · Repudio: nadie puede probar quién cargó un lote. **Desde ADR-0025, cada revisión queda con el correo de la sesión** | La bitácora ya dice qué entró y cuándo, pero no quién: la ruta de carga pide sesión y todavía no guarda el correo. Se cumplió lo que la reabría, las calificaciones de A-03, pero son de hojas sintéticas: sin notas reales no hay reclamo que responder | La primera nota real |
| **AM-09** · `/docs`, `/openapi.json` y `/metricas`, públicos | Solo exponen esquemas y cuentas, ningún dato personal; el contrato es público por decisión, versionado en el repositorio | Que `/metricas` tenga que publicar algo de un docente o de un curso |
| **AM-11** · Lo que queda de la inyección de prompt | La salida solo vuelve a quien la pidió, con forma fija, y el docente revisa cada propuesta antes de usarla (RF-07) | Que una propuesta se use sin revisión humana, o que el sitio muestre la salida del modelo como HTML |
| **AM-12** · Envenenamiento de la caché de propuestas | La clave es el texto completo de la pregunta: quien deje algo guardado tuvo que mandar la misma pregunta, y el modelo respondió a esa | Una caché por docente con A-05, o que la caché guarde algo distinto de la respuesta del modelo |
| **AM-13** · Quien entra al panel ve la `LLM_API_KEY` | Entran el equipo y el docente, cada uno con su correo institucional; sin tarjeta, el peor caso es la cuota de Groq, no una factura (RNF-16) | Una clave con tarjeta, o alguien ajeno con acceso al panel |
| **El borde y el panel por dentro** (Cloudflare, Traefik y Dokploy) | Son del curso y no los configuramos | Que el curso nos dé acceso a su configuración |

## 11.2 Revisión entre pares (S14)

La ficha de la S14 pide recoger aquí lo que señaló la revisión de los pares, con su estado:
corregido, asumido o pendiente. **Esa revisión no se hizo:** el profesor estuvo incapacitado la
semana 14 y no hubo clases, así que la actividad individual de revisión entre pares no ocurrió y
el equipo **no recibió ningún señalamiento**. La tabla queda vacía a propósito: no se inventa lo
que nadie dijo.

| Origen | Señalamiento | Respuesta del equipo | Estado |
|---|---|---|---|
| — | Ninguno: la revisión entre pares de la S14 no se realizó | — | — |

**Qué la reabre.** Si la revisión se hace más adelante (la ficha de la S17 vuelve a pedir esas
recomendaciones), cada señalamiento entra en esta tabla con quién lo hizo, lo que el equipo
respondió y su estado, aunque el equipo decida no corregirlo.

**En la entrega final tampoco hubo señalamientos de pares por escrito.** La retroalimentación que
llegó fue la evaluación técnica del profesor al corte final (25-nov); está en 11.4 y, recomendación
por recomendación, en la [matriz de retroalimentación](../entrega-final/matriz-de-retroalimentacion.md).

## 11.3 Lo que dejó la medición de la S14

Lo que no vino de los pares sino de medir: separado en lo que se **conoce**, porque se midió; lo
que se **asume**, sin haberlo comprobado; y lo que se **ignora**. El estado usa las mismas tres
palabras que la tabla anterior. El detalle está en la
[medición de la S14](../evidencia/medicion-s14.md#8-lo-que-se-conoce-lo-que-se-asume-y-lo-que-se-ignora).

| Qué | Se conoce, se asume o se ignora | Estado | Dónde sigue |
|---|---|---|---|
| La medición del 6-nov tenía una sola corrida por escenario | Se conoce | **Corregido:** tres corridas de cada uno en la S14, que dieron lo mismo dentro del margen esperable | [Medición de la S14](../evidencia/medicion-s14.md) |
| EC-01 a EC-04 cumplen su umbral, con margen en EC-03 (1,22 s contra 5) y EC-04 (3,6 min contra 10) | Se conoce, en local | **Asumido** como línea base del reto de corte | §10.2, fila «Resultado medido (S14)» de cada escenario |
| El worker usa todo su cuarto de CPU durante un lote: el lote tarda lo que tarda por ese tope | Se conoce | **Asumido:** 3,6 min cabe en 10; un segundo worker pide antes resolver R-29 | R-29, ADR-0017 |
| Las hojas sintéticas representan bien las escaneadas | Se asume | **Pendiente** | R-01 |
| El umbral de 70 es adecuado | Se asume | **Pendiente** | R-04 |
| Los topes de CPU aplicados en local se parecen a los del servidor | Se asume | **Asumido:** el lote dio 3,5 a 3,6 min con Docker y sin él | R-37 |
| El resultado está disponible cuando el worker lo guardó; la pantalla de carga lo muestra en su consulta siguiente, cada 3 s | Se asume | **Asumido** | §10.2, EC-03 |
| Cuánto tardan EC-03 y EC-04 en el servidor desplegado | Se ignora | **Pendiente** | R-37 |
| La CPU y la memoria del servidor durante un lote, que es la condición de EC-04 | Se ignora | **Pendiente** | R-37 |
| Qué parte de las preguntas va a revisión con exámenes reales | Se ignora | **Pendiente** | R-04 |
| Cómo se leen fotos de celular tomadas de día | Se ignora | **Pendiente** | R-01 |


## 11.4 Lo que dejó la retroalimentación del corte final

La evaluación técnica del corte final (25-nov) hizo cuatro recomendaciones, y el equipo sumó las
que salían de sus propios riesgos abiertos. Cada una, con su clasificación, su motivo y sus
commits, está en la [matriz de retroalimentación](../entrega-final/matriz-de-retroalimentacion.md);
aquí, lo que cambió en los riesgos.

| Qué | Estado | Dónde sigue |
|---|---|---|
| Probar la recuperación ante una interrupción con el SHA evaluado | **Corregido:** la prueba encontró que lo pendiente en la bitácora no se calificaba nunca, y ADR-0032 lo corrigió | 6.13, R-32 (mitigado), R-42 (nuevo) |
| Comparar la huella web y la de la API | **Corregido:** medido; ninguna de las dos comprimía, y ADR-0034 lo corrigió | [Evidencia](../evidencia/huella-web-y-api.md), R-41 (nuevo) |
| Inventario de hallazgos de severidad alta y su clasificación | **Corregido** para producción; cinco rechazados con su motivo (ADR-0031) | [Inventario](../evidencia/inventario-de-hallazgos.md) |
| El SHA servido y la ejecución de punta a punta | **Corregido:** `/health` dice el commit (ADR-0033) y la prueba de humo corre en cada push | 6.1, 7.1 |
| Detectar una hoja subida dos veces | **Pendiente**, aplazado con su motivo | R-24 |
| Escanear las imágenes base | **Pendiente**, aplazado con su motivo | R-34 |
| EC-03 y EC-04 en el servidor | **Pendiente** | R-37 |

---

# 12. Glossary

| Término | Definición |
|---|---|
| **ADR** | *Architecture Decision Record.* Registro de una decisión arquitectónica: contexto, alternativas evaluadas, lo decidido y sus consecuencias. |
| **Aspecto** | Corte vertical del sistema con valor propio, recorrible completo desde la necesidad hasta la evidencia. No es una capa ni un módulo. Ver [`../aspectos.md`](../aspectos.md). |
| **Clave de respuestas** | Conjunto de opciones correctas de un examen, contra el cual se comparan las marcas detectadas. |
| **Cola de trabajos** | Lista de tareas pendientes de procesar, que separa la carga de las hojas de su procesamiento. En este sistema es una lista de Redis: lo que garantiza que ninguna hoja recibida se pierda es la bitácora de recepción ([ADR-0006](../adr/0006-registrar-la-recepcion-en-una-bitacora-antes-de-encolar.md)), no la cola. Desde el taller de mensajería la entrega es al menos una vez, con acuse, reintentos y lista de fallidos ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)). En Render la lista no persistía (R-28); en el servidor del laboratorio, Redis la guarda con AOF ([ADR-0021](../adr/0021-desplegar-en-el-servidor-del-laboratorio-con-el-sitio-compilado-en-el-ci.md)). |
| **Clave habilitada** | La que el docente certificó, con su correo y la hora: solo con ella las hojas de su examen reciben nota (RF-07). Se puede cambiar mientras ninguna hoja tenga nota, y cambiarla la deja sin habilitar ([ADR-0026](../adr/0026-registrar-y-habilitar-la-clave-desde-la-aplicacion.md)). |
| **Corte de intención** | Confianza desde la cual una burbuja cuenta como marcada a propósito por el estudiante, aunque no llegue al umbral: hoy 40, configurable de 31 a 50 (`OMR_CORTE_DE_INTENCION`). Con exactamente una burbuja sobre el corte, una pregunta en revisión llega preseleccionada y una columna del código se acepta ([ADR-0024](../adr/0024-preseleccionar-en-la-revision-la-unica-intencion.md)). |
| **Distractor** | Opción incorrecta de una pregunta de opción múltiple, diseñada para ser plausible. Un distractor equivalente a la respuesta correcta invalida la pregunta. |
| **Escenario de calidad (EC)** | Especificación medible de un atributo de calidad en seis partes: fuente, estímulo, artefacto, entorno, respuesta y medida de respuesta. |
| **Formato de hoja** | La hoja de respuestas como datos: tamaño del papel, posición de las marcas de registro, de cada burbuja y de cada casilla del código. La plantilla imprimible y la lectura salen de la misma definición. Hoy existe la versión 1: carta, 40 preguntas de A a D y un código `T` + 8 dígitos ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). |
| **Habeas data** | Derecho de toda persona a conocer, actualizar y rectificar los datos personales que sobre ella se hayan recogido. Base de RNF-12. |
| **Distractor diagnóstico** | Distractor que corresponde a un error de procedimiento identificable: la respuesta que se obtiene al cometer esa equivocación concreta. Permite que la estadística por pregunta informe *qué* error cometió el curso, no solo cuántos fallaron. |
| **Marca de registro** | Cada uno de los cuatro cuadrados negros cerca de las esquinas de la hoja. Con ellos la lectura endereza la foto y lleva cada burbuja a su posición en el formato (RNF-02). |
| **LLM** | *Large Language Model.* Modelo de lenguaje disponible como apoyo **opcional** en la fase de autoría, para proponer distractores diagnósticos a solicitud del profesor (RF-11). No participa en la calificación (ver [ADR-0005](../adr/0005-acotar-el-llm-a-la-generacion-de-distractores-diagnosticos.md)). |
| **Lista de fallidos** | Lista de Redis (`procesamiento:fallidos`) con los trabajos que no se pudieron procesar y que no se arreglan insistiendo: no cumplen el contrato, su imagen ya no está o agotaron los cuatro intentos. Cada uno lleva su motivo. No se vacía sola: se mira y se devuelve a la cola con `herramientas/cola_de_fallidos.py` ([ADR-0020](../adr/0020-entregar-los-trabajos-al-menos-una-vez-con-reintentos-y-lista-de-fallidos.md)). |
| **OCR** | *Optical Character Recognition.* Reconocimiento de caracteres escritos. **No se usa en este sistema**; se aclara porque versiones anteriores de la documentación lo mencionaban por error. |
| **OMR** | *Optical Mark Recognition.* Reconocimiento de marcas en posiciones conocidas de una hoja estructurada. Detecta *si una casilla está rellenada*, no *qué está escrito*. |
| **Nota provisional** | La de una hoja con alguna pregunta por revisar o con el código del estudiante incompleto: cuenta 0 en las preguntas pendientes y deja de ser provisional cuando el docente las resuelve ([ADR-0002](../adr/0002-procesar-calificacion-de-forma-asincrona.md)). |
| **Percentil 95 (p95)** | Valor por debajo del cual queda el 95% de las mediciones. Se usa en EC-03 para que un caso lento aislado no invalide el escenario. |
| **SymPy** | Librería de Python para matemática simbólica. **Ya no es obligatoria en este sistema**: se consideró para verificar automáticamente la equivalencia algebraica de la clave de respuestas, pero el profesor confirmó que no es necesaria y esa verificación pasó a ser una aprobación manual del profesor (ver [ADR-0004](../adr/0004-quitar-validacion-simbolica-obligatoria-de-la-clave.md)). |
| **Recorte** | La imagen de la fila de una pregunta en revisión, con su número y sus cuatro burbujas, sin el código del estudiante. El worker la guarda al leer la hoja, y es lo que el docente mira para resolver la pregunta (RF-08). |
| **Registro de resultados** | Archivo de solo agregado con un hecho por hoja leída: su estado, la lectura y la nota. Lo escribe solo el worker; lo que resuelve el docente va aparte, en el registro de revisiones, que escribe solo la API ([ADR-0023](../adr/0023-leer-las-hojas-en-posiciones-fijas-y-mandar-a-revision-lo-que-no-se-ve-bien.md)). |
| **Presupuesto de carga** | Tope de lo que la ruta de carga deja entrar al almacén: hojas por lote, bytes por día y tamaño de la petición ([ADR-0022](../adr/0022-poner-un-presupuesto-de-carga-delante-del-almacen.md)). Lo que no cabe se responde con 413 o 429, sin que entre ninguna hoja. |
| **Preselección** | La opción que la pantalla de revisión trae ya elegida en una pregunta: la única intención que vio la lectura. Se ve igual que una elección del docente y no cuenta en la nota hasta que él guarda (ADR-0024). |
| **Sesión** | El permiso con que un docente usa el sistema después de entrar con su correo y su contraseña: un token firmado por la API, con el correo y el vencimiento, que el sitio manda en cada petición ([ADR-0025](../adr/0025-identificar-al-docente-con-una-sesion-firmada-y-una-lista-de-cuentas.md)). |
| **STRIDE** | Clasificación de amenazas en seis categorías: suplantación, manipulación, repudio, divulgación de información, denegación de servicio y elevación de privilegios. Es el método del [modelo de amenazas](../evidencia/modelo-de-amenazas.md) de la S13. |
| **TA** | *Teaching Assistant.* Asistente de cátedra; usuario operativo del sistema. |
| **Umbral de confianza** | Valor mínimo de certeza de la detección OMR por debajo del cual una respuesta se envía a revisión manual en lugar de calificarse. Hoy es 70, configurable de 51 a 100 (`OMR_UMBRAL_DE_CONFIANZA`), y sin calibrar con hojas reales (R-04). |
| **Worker** | Proceso que consume trabajos de la cola y los ejecuta en segundo plano, independiente del proceso que atiende las peticiones web. |
