# Manual de Usuario — Simulador de Legalización Regulada de la Coca en Colombia

**Versión del documento:** `2.2` (Revisión de adecuación a ISO/IEC/IEEE 26514:2022)  
**Producto de software:** `coca-abm v0.1.0`  
**Fecha de publicación:** `2026-12-14`  
**Institución:** Universidad Manuela Beltrán — Facultad de Ingeniería, Programa de Ingeniería de Software (Práctica Empresarial II)  
**Autores:** Juan Camilo López Larrotta · Christian David Garzón Pinilla

---

## Datos de Identificación y Control del Documento

*Tabla 1. Control del documento.*

| Campo de identificación | Especificación oficial |
| --- | --- |
| **Código del documento** | `MU-COCA-ABM-2026-02` |
| **Título del documento** | Manual de Usuario — Simulador de Legalización Regulada de la Coca en Colombia |
| **Versión del documento** | `2.2` (Revisión de adecuación a ISO/IEC/IEEE 26514:2022) |
| **Estado del documento** | `Aprobado` |
| **Fecha de publicación** | `2026-12-14` |
| **Producto de software** | Simulador de Legalización Regulada de la Coca en Colombia (`coca-abm`) |
| **Versión del software** | Paquete `coca-abm v0.1.0` · Modos de motor: `v2` (recomendado), `v1`, `legacy` (`v0`) |
| **Marco normativo de referencia** | ISO/IEC/IEEE 26514:2022 (*Systems and software engineering — Design and development of information for users*) en armonía con IEC/IEEE 82079-1:2019 |
| **Licencia del software y documentación** | `N/A` (declarada en el archivo `LICENSE` y en `pyproject.toml`: proyecto académico sin licencia comercial ni de código abierto externa asignada) |
| **Entorno publicado (Web)** | https://modelo-legalizacion-coca-colombia.streamlit.app/ |
| **Repositorio oficial** | https://github.com/christianumb18/modelo-legalizacion-coca |
| **Organización responsable** | Universidad Manuela Beltrán — Facultad de Ingeniería, Programa de Ingeniería de Software (Práctica Empresarial II, Línea de Analítica de Datos) |
| **Autores** | Juan Camilo López Larrotta · Christian David Garzón Pinilla |
| **Revisor técnico** | Ingeniero Julian Silva y Ingeniero Hector Vargas |
| **Aprobador institucional** | Hector Vargas |
| **Idioma** | Español de Colombia (`es-CO`) |

### Aviso legal, propiedad intelectual y exención de responsabilidad

- **Propiedad intelectual y condiciones de uso:** Este manual y el código fuente del paquete `coca-abm` fueron elaborados en el marco de la Práctica Empresarial II de la Universidad Manuela Beltrán (2026) con fines académicos, científicos y de análisis de políticas públicas. Conforme a la declaración oficial publicada en el archivo [`LICENSE`](../LICENSE) (referenciado en `pyproject.toml`), la licencia del software y la documentación es **`N/A`** (uso académico sin licencia comercial ni de código abierto externa asignada; derechos reservados a los autores y a la Universidad Manuela Beltrán, salvo autorización expresa por escrito).
- **Restricción de datos geográficos de terceros (GADM 4.1):** La cobertura rasterizada de `50 × 50` parcelas (`data/referencia/departamentos_netlogo_50x50.csv`) está incluida en el repositorio; sin embargo, el archivo *shapefile* fuente de GADM 4.1 (*Database of Global Administrative Areas*) es de uso libre solo para fines académicos y no comerciales, no se redistribuye en el repositorio por restricciones de su licencia original y debe descargarse directamente desde `gadm.org` si el usuario requiere reconstruir la rejilla geográfica o ejecutar NetLogo.
- **Alcance científico de las simulaciones:** Los resultados producidos por el simulador son trayectorias computacionales condicionales a los supuestos matemáticos y calibraciones documentadas en [`docs/ODD.md`](ODD.md). No constituyen pronósticos oficiales del Estado colombiano ni asesoría jurídica o de política pública vinculante.
- **Marcas registradas:** Python, Streamlit, Plotly, Mesa, NetLogo, Microsoft Excel, Windows, macOS y Linux son marcas registradas de sus respectivos titulares y se citan únicamente con fines descriptivos.

### Historial de revisiones del documento

*Tabla 2. Historial de revisiones del documento.*

| Versión | Fecha | Autores | Descripción de cambios |
| --- | --- | --- | --- |
| `1.0` | `2026-12-13` | Juan Camilo López Larrotta · Christian David Garzón Pinilla | Emisión inicial del manual de usuario con 6 capturas de la aplicación publicada y 2 figuras analíticas de `v2`. |
| `2.0` | `2026-12-14` | Juan Camilo López Larrotta · Christian David Garzón Pinilla | Reestructuración bajo la arquitectura de información de ISO/IEC/IEEE 26514:2022 (cláusulas 8 y 9): preliminares, listas de figuras y tablas, convenciones de interfaz, jerarquía de alertas, separación por tipo de contenido, catálogo de mensajes, glosario e índice analítico. |
| `2.1` | `2026-12-14` | Juan Camilo López Larrotta · Christian David Garzón Pinilla | Remediación integral de auditoría técnica ISO/IEC/IEEE 26514:2022: consolidación de portada y Tabla 1 sin duplicación, eliminación de afirmaciones improcedentes de certificación, estandarización de fechas ISO 8601, corrección factual de `legitimidad_prom` en `v1`, ajuste literal de `MSG-01` a `MSG-05` contra `app/app.py`, atribución correcta de API a cláusula 8.15 con fichas completas del código real, desagregación de procedimientos a un paso por acción, expansión de siglas, corrección de pie de Figuras 4 y 8, índice analítico letra por letra, declaración prudente en Anexo A y creación de plantillas de proceso en `docs/calidad_documental/`. |
| `2.2` | `2026-12-14` | Juan Camilo López Larrotta · Christian David Garzón Pinilla | Cierre del 100 % de las subcláusulas verificables de producto (cero campos pendientes): incorporación de metadatos institucionales aprobados (estado `Aprobado`, revisores, aprobador, licencia `N/A` en `LICENSE` y `pyproject.toml`, soporte `N/A`), expansión oficial ART/DNP de las 5 siglas PNIS (`AAI`, `ATI`, `SA`, `PPCC`, `PPCL`), diferenciación redundante por color y patrón de trazo (WCAG 2.2 criterio 1.4.1) en Plotly y Figura 7, ajuste de altura de la tabla en Vista 2 y recaptura completa de las Figuras 1 a 6 en entorno local con tema claro de alto contraste, sin insignias flotantes y con las 11 filas visibles en la Figura 4. |

---

## Tabla de Contenido

- [1. Acerca de este manual](#1-acerca-de-este-manual)
  - [1.1 Propósito y alcance](#11-propósito-y-alcance)
  - [1.2 Audiencia prevista y prerrequisitos](#12-audiencia-prevista-y-prerrequisitos)
  - [1.3 Cómo usar este manual (rutas de lectura modular)](#13-cómo-usar-este-manual-rutas-de-lectura-modular)
  - [1.4 Convenciones tipográficas, numéricas y de interfaz](#14-convenciones-tipográficas-numéricas-y-de-interfaz)
  - [1.5 Jerarquía de avisos de seguridad y alertas operativas](#15-jerarquía-de-avisos-de-seguridad-y-alertas-operativas)
  - [1.6 Accesibilidad, legibilidad y uso del color](#16-accesibilidad-legibilidad-y-uso-del-color)
- [2. Información conceptual del sistema](#2-información-conceptual-del-sistema)
  - [2.1 Visión general y arquitectura funcional](#21-visión-general-y-arquitectura-funcional)
  - [2.2 Territorio, agentes y dinámicas del modelo](#22-territorio-agentes-y-dinámicas-del-modelo)
  - [2.3 Versiones del motor de simulación (v2, v1 y legacy)](#23-versiones-del-motor-de-simulación-v2-v1-y-legacy)
  - [2.4 Escenarios de política pública](#24-escenarios-de-política-pública)
  - [2.5 Mecanismos de decisión: Q-learning TD(0) y reparto de Shapley](#25-mecanismos-de-decisión-q-learning-td0-y-reparto-de-shapley)
- [3. Guía de procedimientos paso a paso (información instruccional)](#3-guía-de-procedimientos-paso-a-paso-información-instruccional)
  - [3.1 Tarea 1: Acceder a la aplicación web y ejecutar la primera simulación](#31-tarea-1-acceder-a-la-aplicación-web-y-ejecutar-la-primera-simulación)
  - [3.2 Tarea 2: Simular un escenario individual, ajustar Shapley y descargar CSV (Vista 1)](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1)
  - [3.3 Tarea 3: Comparar múltiples escenarios simultáneamente (Vista 2)](#33-tarea-3-comparar-múltiples-escenarios-simultáneamente-vista-2)
  - [3.4 Tarea 4: Explorar la evolución territorial en el mapa animado (Vista 3)](#34-tarea-4-explorar-la-evolución-territorial-en-el-mapa-animado-vista-3)
  - [3.5 Tarea 5: Consultar supuestos integrados en pantalla (Vista 4)](#35-tarea-5-consultar-supuestos-integrados-en-pantalla-vista-4)
  - [3.6 Tarea 6: Importar archivos CSV descargados en Microsoft Excel (UTF-8)](#36-tarea-6-importar-archivos-csv-descargados-en-microsoft-excel-utf-8)
  - [3.7 Tarea 7: Ejecutar casos prácticos guiados de análisis de política](#37-tarea-7-ejecutar-casos-prácticos-guiados-de-análisis-de-política)
  - [3.8 Tarea 8: Instalar y ejecutar el simulador en computador local](#38-tarea-8-instalar-y-ejecutar-el-simulador-en-computador-local)
- [4. Información de referencia](#4-información-de-referencia)
  - [4.1 Requisitos mínimos del sistema (entorno web y local)](#41-requisitos-mínimos-del-sistema-entorno-web-y-local)
  - [4.2 Catálogo de parámetros y controles de la barra lateral](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral)
  - [4.3 Diccionario de los 11 indicadores del tablero](#43-diccionario-de-los-11-indicadores-del-tablero)
  - [4.4 Esquema de exportación CSV (Contrato de Interfaz de 17 columnas)](#44-esquema-de-exportación-csv-contrato-de-interfaz-de-17-columnas)
  - [4.5 Paleta cromática fija, capas cartográficas y sistema de caché](#45-paleta-cromática-fija-capas-cartográficas-y-sistema-de-caché)
- [5. Referencia de comandos CLI e interfaz programática API](#5-referencia-de-comandos-cli-e-interfaz-programática-api)
  - [5.1 Comando de lanzamiento de la aplicación web local (Cláusula 8.8)](#51-comando-de-lanzamiento-de-la-aplicación-web-local-cláusula-88)
  - [5.2 Scripts de validación, comparación y análisis de sensibilidad (Cláusula 8.8)](#52-scripts-de-validación-comparación-y-análisis-de-sensibilidad-cláusula-88)
  - [5.3 Comandos de verificación de calidad y pruebas automatizadas (Cláusula 8.8)](#53-comandos-de-verificación-de-calidad-y-pruebas-automatizadas-cláusula-88)
  - [5.4 Interfaz programática en Python — API pública de coca-abm (Cláusula 8.15)](#54-interfaz-programática-en-python--api-pública-de-coca-abm-cláusula-815)
- [6. Resolución de problemas (Troubleshooting)](#6-resolución-de-problemas-troubleshooting)
- [7. Catálogo de mensajes de error y avisos del sistema](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema)
- [8. Glosario de términos y acrónimos](#8-glosario-de-términos-y-acrónimos)
- [9. Soporte, retroalimentación y documentación relacionada](#9-soporte-retroalimentación-y-documentación-relacionada)
- [10. Índice analítico](#10-índice-analítico)
- [Anexo A. Matriz de trazabilidad con ISO/IEC/IEEE 26514:2022 y declaración de alcance](#anexo-a-matriz-de-trazabilidad-con-isoiecieee-265142022-y-declaración-de-alcance)

### Lista de Figuras

| Número | Título de la figura | Sección |
| --- | --- | --- |
| **Figura 1** | Vista 1 (`Simular un escenario`) en modo `v2`: barra lateral, tarjetas KPI del mes 120 y gráficas de cultivos | [Sección 3.2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1) |
| **Figura 2** | Parte inferior de Vista 1: panel desplegado `Supuestos de v(S) (Shapley)`, aviso `v2`, coaliciones en mes 100 y descarga CSV | [Sección 3.2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1) |
| **Figura 3** | Vista 2 (`Comparar escenarios`) en modo `v2`: selectores múltiples y curvas comparativas con bandas IC 95 % | [Sección 3.3](#33-tarea-3-comparar-múltiples-escenarios-simultáneamente-vista-2) |
| **Figura 4** | Parte inferior de Vista 2: tabla ejecutiva `Valores en el mes 120 (media ± IC 95 %)` y exportación CSV consolidada | [Sección 3.3](#33-tarea-3-comparar-múltiples-escenarios-simultáneamente-vista-2) |
| **Figura 5** | Vista 3 (`Mapa`) en modo `v2` (`total-realista`, mes 56): capas discretas sobre las 636 parcelas de Colombia | [Sección 3.4](#34-tarea-4-explorar-la-evolución-territorial-en-el-mapa-animado-vista-3) |
| **Figura 6** | Vista 4 (`Acerca del modelo`): tabla de escenarios y descripción de versiones `legacy`, `v1`, `v2` y Shapley | [Sección 3.5](#35-tarea-5-consultar-supuestos-integrados-en-pantalla-vista-4) |
| **Figura 7** | Trayectorias de referencia del lote oficial `v2` (50 corridas, 10 semillas, media ± IC 95 %) con hitos mes 24 y mes 100 | [Sección 3.7](#37-tarea-7-ejecutar-casos-prácticos-guiados-de-análisis-de-política) |
| **Figura 8** | Análisis de sensibilidad global de Morris (`SALib`, 7 parámetros, tick 99 en `total-realista`) | [Sección 3.7](#37-tarea-7-ejecutar-casos-prácticos-guiados-de-análisis-de-política) |

### Lista de Tablas

| Número | Título de la tabla | Sección |
| --- | --- | --- |
| **Tabla 1** | Control del documento | [Datos de Identificación](#datos-de-identificación-y-control-del-documento) |
| **Tabla 2** | Historial de revisiones del documento | [Historial de revisiones](#historial-de-revisiones-del-documento) |
| **Tabla 3** | Perfiles de usuario objetivo y prerrequisitos | [Sección 1.2](#12-audiencia-prevista-y-prerrequisitos) |
| **Tabla 4** | Rutas de lectura recomendadas por tarea | [Sección 1.3](#13-cómo-usar-este-manual-rutas-de-lectura-modular) |
| **Tabla 5** | Convenciones tipográficas, numéricas, de iconos, teclado, puntero y pantalla táctil | [Sección 1.4](#14-convenciones-tipográficas-numéricas-y-de-interfaz) |
| **Tabla 6** | Jerarquía normativa de avisos y alertas (ISO/IEC/IEEE 26514 / IEC 82079-1) | [Sección 1.5](#15-jerarquía-de-avisos-de-seguridad-y-alertas-operativas) |
| **Tabla 7** | Comparación de las tres versiones del motor (`v2`, `v1` y `legacy`) | [Sección 2.3](#23-versiones-del-motor-de-simulación-v2-v1-y-legacy) |
| **Tabla 8** | Definición operativa de los cinco escenarios de política pública | [Sección 2.4](#24-escenarios-de-política-pública) |
| **Tabla 9** | Requisitos mínimos de entorno web y entorno local | [Sección 4.1](#41-requisitos-mínimos-del-sistema-entorno-web-y-local) |
| **Tabla 10** | Catálogo completo de los 14 controles de la barra lateral | [Sección 4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral) |
| **Tabla 11** | Diccionario oficial de los 11 indicadores del tablero | [Sección 4.3](#43-diccionario-de-los-11-indicadores-del-tablero) |
| **Tabla 12** | Especificación del esquema CSV oficial de 17 columnas | [Sección 4.4](#44-esquema-de-exportación-csv-contrato-de-interfaz-de-17-columnas) |
| **Tabla 13** | Paleta cromática fija, patrones de trazo, capas cartográficas y sistema de caché | [Sección 4.5](#45-paleta-cromática-fija-capas-cartográficas-y-sistema-de-caché) |
| **Tabla 14** | Scripts de línea de comandos (CLI), opciones y artefactos de salida | [Sección 5.2](#52-scripts-de-validación-comparación-y-análisis-de-sensibilidad-cláusula-88) |
| **Tabla 15** | Opciones detalladas de `scripts/analisis_sensibilidad_v2.py` | [Sección 5.2](#52-scripts-de-validación-comparación-y-análisis-de-sensibilidad-cláusula-88) |
| **Tabla 16** | Constantes públicas exportadas por `coca_abm` | [Sección 5.4](#54-interfaz-programática-en-python--api-pública-de-coca-abm-cláusula-815) |
| **Tabla 17** | Referencia de clases, métodos y funciones públicas de `coca_abm` | [Sección 5.4](#54-interfaz-programática-en-python--api-pública-de-coca-abm-cláusula-815) |
| **Tabla 18** | Matriz de diagnóstico y resolución de problemas (*Troubleshooting*) | [Sección 6](#6-resolución-de-problemas-troubleshooting) |
| **Tabla 19** | Catálogo literal de mensajes de error y avisos del sistema | [Sección 7](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema) |
| **Tabla 20** | Matriz de trazabilidad con ISO/IEC/IEEE 26514:2022 | [Anexo A](#anexo-a-matriz-de-trazabilidad-con-isoiecieee-265142022-y-declaración-de-alcance) |

---

## 1. Acerca de este manual

### 1.1 Propósito y alcance

Este manual entrega la información conceptual, instruccional, de referencia, de línea de comandos (CLI, *Command-Line Interface*), de interfaz de programación de aplicaciones (API, *Application Programming Interface*) y de resolución de problemas necesaria para operar de forma autónoma y reproducible el **Simulador de Legalización Regulada de la Coca en Colombia (`coca-abm`)**.

- **Dentro del alcance:** acceso a la aplicación web, configuración de parámetros y escenarios, ejecución e interpretación de las cuatro vistas interactivas, exportación e importación de archivos de valores separados por comas (CSV, *Comma-Separated Values*) bajo el contrato de 17 columnas, instalación local, ejecución de scripts CLI, uso de la API pública en Python y diagnóstico de avisos o errores del sistema.
- **Fuera del alcance:** modificación del código fuente interno (`src/coca_abm/`), derivación matemática formal de las ecuaciones del modelo (documentadas en [`docs/ODD.md`](ODD.md)), ejecución directa de NetLogo 6.4.0 (cubierta en [`docs/GUIA_EJECUCION_NETLOGO.md`](GUIA_EJECUCION_NETLOGO.md)) y administración del despliegue en Streamlit Community Cloud.

### 1.2 Audiencia prevista y prerrequisitos

El manual está organizado de forma modular para tres perfiles de usuarios:

*Tabla 3. Perfiles de usuario objetivo y prerrequisitos.*

| Perfil de usuario | Rol típico | Conocimientos previos requeridos | Requisitos de software | Secciones prioritarias |
| --- | --- | --- | --- | --- |
| **Perfil A — Usuario final web** | Docente, estudiante, evaluador, analista de política pública | Manejo básico de navegador web y lectura de gráficas de series temporales. No requiere conocimientos de programación. | Navegador web actualizado con acceso a internet. | Secciones 1, 2, 3.1 a 3.7, 4.2, 4.3, 6, 7 y 8. |
| **Perfil B — Analista de datos** | Investigador cuantitativo, analista de datos | Manejo de hojas de cálculo (Microsoft Excel) o Python/Pandas y nociones básicas de intervalos de confianza (`t` de Student). | Navegador web y Microsoft Excel, R o Python. | Secciones 2, 3.2 a 3.7, 4.3 a 4.5, 6 y 8. |
| **Perfil C — Usuario técnico / Desarrollador** | Ingeniero de software, investigador de modelado basado en agentes (ABM, *Agent-Based Modeling*) | Uso de terminal (PowerShell o Bash/Zsh), entornos virtuales de Python, Git y ejecución de pruebas con `pytest`. | Python `>= 3.12`, Git y permisos de escritura en disco local. | Secciones 2, 3.8, 4.1, 4.4, 5, 6 y 7. |

### 1.3 Cómo usar este manual (rutas de lectura modular)

En aplicación de la arquitectura modular y orientada a tareas (cláusulas 8.2 y 8.3 de ISO/IEC/IEEE 26514:2022), consulte directamente el módulo que responda a su objetivo inmediato:

*Tabla 4. Rutas de lectura recomendadas por tarea.*

| Si usted necesita... | Diríjase directamente a... |
| --- | --- |
| Ejecutar su primera simulación web en menos de 1 minuto | [Sección 3.1 (Tarea 1)](#31-tarea-1-acceder-a-la-aplicación-web-y-ejecutar-la-primera-simulación) |
| Comprender las diferencias entre `v2`, `v1` y `legacy` antes de interpretar resultados | [Sección 2.3](#23-versiones-del-motor-de-simulación-v2-v1-y-legacy) y [Sección 2.4](#24-escenarios-de-política-pública) |
| Consultar el valor por defecto, rango y efecto de un control lateral | [Sección 4.2 (Tabla 10)](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral) |
| Comparar los cinco escenarios y descargar la tabla consolidada | [Sección 3.3 (Tarea 3)](#33-tarea-3-comparar-múltiples-escenarios-simultáneamente-vista-2) y [Sección 3.6 (Tarea 6)](#36-tarea-6-importar-archivos-csv-descargados-en-microsoft-excel-utf-8) |
| Reproducir en local el lote de 165 corridas y la sensibilidad de Morris | [Sección 3.8 (Tarea 8)](#38-tarea-8-instalar-y-ejecutar-el-simulador-en-computador-local) y [Sección 5.2](#52-scripts-de-validación-comparación-y-análisis-de-sensibilidad-cláusula-88) |
| Consultar firmas exactas y ejemplos de la API pública en Python | [Sección 5.4](#54-interfaz-programática-en-python--api-pública-de-coca-abm-cláusula-815) |
| Resolver un fallo operativo o interpretar un mensaje literal del sistema | [Sección 6 (Resolución de problemas)](#6-resolución-de-problemas-troubleshooting) y [Sección 7 (Catálogo de mensajes)](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema) |
| Ubicar rápidamente un concepto o parámetro específico | [Sección 8 (Glosario)](#8-glosario-de-términos-y-acrónimos), [Sección 10 (Índice analítico)](#10-índice-analítico) o búsqueda con **`[Ctrl]` + `[F]`** (`[Cmd]` + `[F]` en macOS) |

### 1.4 Convenciones tipográficas, numéricas y de interfaz

Para mantener consistencia en la representación de textos, valores, controles, comandos e iconos (cláusulas 7.3, 9.2, 9.8 y 9.15), este manual sigue las convenciones de la Tabla 5:

*Tabla 5. Convenciones tipográficas, numéricas, de iconos, teclado, puntero y pantalla táctil.*

| Convención | Significado | Ejemplo en este manual |
| --- | --- | --- |
| **Negrita** | Etiquetas literales de elementos de la interfaz gráfica (botones, vistas, pestañas, títulos de panel y nombres de controles). | Haga clic en **Simular** o seleccione **Datos → Desde el texto/CSV**. |
| `A → B` | Ruta jerárquica de navegación entre menús, vistas o subopciones. | Seleccione **Vista → Comparar escenarios**. |
| `Monoespaciado` | Nombres de archivos, rutas, columnas CSV, identificadores de escenarios/versiones, símbolos de código y valores literales ingresados en widgets, CSV o Python. | `total-realista`, `coca_ilicita`, `app/app.py`, `0.85`. |
| `<variable>` | Marcador de posición que el usuario debe sustituir por un valor concreto. | `simulacion_<escenario>.csv` |
| `[Tecla]` o `[Tecla1] + [Tecla2]` | Teclas físicas o atajos de teclado (cláusula 9.8.3). | Presione **`[Ctrl]` + `[F]`** para buscar texto en el documento. |
| *Cursiva* | Énfasis conceptual, títulos de figuras o tablas y términos en inglés en su primera aparición. | *Agent-Based Modeling*, *Figura 1*. |
| **Iconos de interfaz** | Símbolos visuales de la aplicación web y de Plotly (cláusula 9.15): **`>>`** (desplegar barra lateral), **`<<`** (ocultar barra lateral), **`?`** (mostrar unidad o ayuda contextual), **`×`** (retirar un elemento del selector múltiple), **`▶`** (reproducir animación del mapa), **`■`** (detener animación) e **ícono de cámara** en la esquina superior derecha de cada gráfico Plotly (descargar imagen PNG). | Haga clic en **`▶`** para reproducir la animación del mapa o en **`?`** para consultar la unidad del indicador. |
| **Hacer clic / Arrastrar** *(escritorio)* | Interacciones con ratón o panel táctil en computador. | **Arrastre** el deslizador **Mes** hasta el mes `56`. |
| **Tocar / Deslizar** *(pantalla táctil)* | Interacciones equivalentes en teléfonos celulares y tabletas (cláusula 9.8.4). | **Toque** **`>>`** en la esquina superior izquierda para abrir **Parámetros**. |

> **NOTA sobre notación decimal:** En la prosa en español de este manual, en las tarjetas de indicadores clave de desempeño (KPI, *Key Performance Indicator*) y en la tabla de resultados del mes final se usa **coma decimal** (por ejemplo, `0,85` o `66.219,5`). En los controles deslizantes y campos numéricos de la interfaz web, en los archivos CSV exportados y en los comandos o código Python se utiliza **punto decimal** (`0.85`).

### 1.5 Jerarquía de avisos de seguridad y alertas operativas

De acuerdo con la cláusula 9.11 de ISO/IEC/IEEE 26514:2022 y con IEC/IEEE 82079-1:2019, todo aviso se identifica con un nivel explícito en mayúsculas, se coloca **siempre antes del paso o procedimiento al que aplica** y, en los niveles de **ADVERTENCIA** y **PRECAUCIÓN**, declara la naturaleza del riesgo, la consecuencia probable y la acción preventiva:

*Tabla 6. Jerarquía normativa de avisos y alertas (ISO/IEC/IEEE 26514 / IEC 82079-1).*

| Nivel de alerta | Criterio normativo | Aplicabilidad en `coca-abm` |
| --- | --- | --- |
| **PELIGRO** | Situación peligrosa inminente que, de no evitarse, provocaría muerte o lesiones físicas graves. | **No aplica.** El simulador es un sistema estrictamente informático y analítico sin control de equipos físicos; se declara expresamente para trazabilidad normativa. |
| **ADVERTENCIA** | Situación crítica que, de no evitarse, puede provocar **invalidez metodológica grave en la interpretación de resultados** o **sobrescritura irreversible de archivos locales** en el repositorio. | **Aplica** al uso del modo `legacy` (`E14`) y a la ejecución local de scripts que escriben sobre `docs/`. |
| **PRECAUCIÓN** | Situación operativa que puede causar tiempos de espera prolongados en el servidor compartido, resultados incompletos por olvidar enviar el formulario o alteración de formato regional al abrir archivos CSV en Microsoft Excel. | **Aplica** al envío del formulario en bloque, al tamaño de lotes en Vista 2 y a la importación de CSV en Excel. |
| **NOTA** | Información complementaria, atajos interactivos o aclaraciones técnicas sin riesgo de pérdida de datos ni invalidez metodológica. | **Aplica** a la suspensión automática de Streamlit Cloud, controles Plotly, memoria caché y descarga opcional del *shapefile*. |

### 1.6 Accesibilidad, legibilidad y uso del color

En atención a las cláusulas 7.7, 9.5, 9.7 y 9.9 de ISO/IEC/IEEE 26514:2022 y a las pautas vigentes **WCAG 2.2** (*Web Content Accessibility Guidelines 2.2*, Recomendación W3C), este manual incorpora las siguientes medidas integrales de accesibilidad y legibilidad en pantalla e impresión monocroma:

- **Legibilidad tipográfica (cláusula 9.7.2):** el cuerpo emplea la fuente *sans-serif* `Calibri` y todos los comandos, rutas, columnas e identificadores emplean la fuente monoespaciada `Consolas`, que diferencia inequívocamente el numeral `0` de la letra `O` mayúscula y el numeral `1` de `l` minúscula e `I` mayúscula.
- **Capturas de alto contraste en tema claro (cláusulas 8.12, 9.5 y 9.6):** las Figuras 1 a 6 fueron capturadas localmente en tema claro (`light`, fondo blanco) sin insignias flotantes de la nube, garantizando contraste compatible con WCAG 2.2 nivel AA (`≥ 4,5:1`) y legibilidad nítida tanto en pantalla como en impresión en blanco y negro.
- **Alternativas textuales (cláusula 9.5):** las ocho figuras disponen de descripciones alternativas descriptivas (`alt` en Markdown y atributo XML `descr` en cada objeto de imagen del archivo `.docx`) acompañadas de pies de figura detallados para lectores de pantalla.
- **Diferenciación redundante color + patrón de trazo (cláusula 9.9 y WCAG 2.2 criterio 1.4.1):** ninguna gráfica comparativa depende únicamente del color. Tanto las curvas interactivas de Plotly (Figura 3, `PATRONES_ESCENARIO`) como las trayectorias oficiales de Matplotlib (Figura 7, `ESTILOS_ESCENARIO`) asignan un patrón de trazo único a cada escenario (`base` continua, `parcial` punteada, `total-mala` discontinua, `total-buena` raya-punto y `total-realista` trazo largo-corto), verificado en escala de grises. Asimismo, las alertas combinan encabezado textual explícito (`ADVERTENCIA`, `PRECAUCIÓN`, `NOTA`) con color, el mapa discreto incluye leyenda textual de cuatro categorías y la Figura 8 rotula cada barra directamente en el eje vertical.

---

## 2. Información conceptual del sistema

Esta sección reúne la **información conceptual** (cláusula 8.5): explica la arquitectura funcional del simulador, los agentes y el territorio modelado, las tres versiones disponibles y los cinco escenarios de política pública.

### 2.1 Visión general y arquitectura funcional

El **Simulador de Legalización Regulada de la Coca en Colombia (`coca-abm`)** implementa un modelo basado en agentes (ABM) que simula mes a mes, durante un horizonte configurable de hasta **120 meses (10 años)**, la evolución de los cultivos de hoja de coca, la cooperación campesina, la legitimidad institucional y la actividad de grupos armados ilegales.

Desde el punto de vista operativo, el sistema se compone de cuatro capas:

1. **Interfaz web interactiva (`app/app.py`):** tablero desarrollado en Streamlit y Plotly con una barra lateral de configuración en bloque (**Parámetros**) y cuatro vistas funcionales (**Simular un escenario**, **Comparar escenarios**, **Mapa** y **Acerca del modelo**).
2. **Orquestación de lotes y caché (`coca_abm.tablero`):** ejecuta réplicas con semillas consecutivas en paralelo, calcula medias e intervalos de confianza del 95 % (`t` de Student) y almacena en memoria hasta **20 lotes** y **5 mapas** para evitar recálculos innecesarios.
3. **Motor de simulación ABM (`coca_abm.model`, `agents`, `economy`, `cooperative`, `learning`, `scenarios`):** ejecuta las reglas mensuales de los agentes sobre el mapa departamental de Colombia.
4. **Contrato de datos (`coca_abm.contrato`):** verifica automáticamente el esquema oficial de **17 columnas** y sus invariantes antes de exportar tablas CSV o reportes de investigación.

### 2.2 Territorio, agentes y dinámicas del modelo

El espacio geográfico es una rejilla de **50 × 50 parcelas** derivada de la cartografía de Sistema de Información Geográfica (GIS, *Geographic Information System*) GADM 4.1 nivel 1, de la cual **636 parcelas** corresponden al territorio continental colombiano repartido en **31 departamentos** (excluyendo el archipiélago oceánico de San Andrés). En cada mes (*tick*) interactúan tres poblaciones de agentes:

- **994 campesinos:** evalúan mensualmente si cultivar **cacao**, **coca ilícita** o **coca legal** (cuando su parcela pertenece a un territorio habilitado), participan en un dilema cooperativo con sus vecinos en radio 2, forman cooperativas con reparto mediante el **valor de Shapley** cuando su confianza institucional supera `0,50` y actualizan sus expectativas mediante aprendizaje por refuerzo **Q-learning TD(0)**.
- **69 policías:** patrullan el territorio nacional (patrullaje activo en `v2`) y aplican erradicación forzada sobre cultivos ilícitos en radio 2 con probabilidad operativa mensual `prob_erradicacion`.
- **500 actores armados ilegales:** se desplazan elevando la violencia y la presencia ilícita local —con multiplicadores departamentales mayores en Nariño, Cauca, Putumayo, Norte de Santander y Antioquia— y pueden desmovilizarse gradualmente cuando avanza la legalización, disminuye el cultivo ilícito y aumenta la legitimidad del Estado.

### 2.3 Versiones del motor de simulación (v2, v1 y legacy)

El simulador conserva tres versiones explícitas del motor para asegurar trazabilidad científica frente al código NetLogo de la tesis doctoral de referencia:

*Tabla 7. Comparación de las tres versiones del motor (`v2`, `v1` y `legacy`).*

| Versión | Propósito técnico | Unidades de área, riqueza y agravio | Coaliciones por defecto | Uso recomendado |
| --- | --- | --- | --- | --- |
| **`v2` (Recomendada)** | Motor estructuralmente corregido (`C27`–`C31`): decisión libre sin conversión obligatoria por decreto, confianza institucional dinámica, inventarios acoplados a cultivadores y erradicación, Q-learning TD(0) individual, pago retroactivo en el mes 100 y patrullaje policial. | **Hectáreas equivalentes** calibradas con el monitoreo 2023 de la Oficina de las Naciones Unidas contra la Droga y el Delito (UNODC, *United Nations Office on Drugs and Crime*: `253.000 ha`, `453,67 ha/parcela`), **miles de pesos colombianos (COP) por hogar** (siempre `≥ 0`) y agravio acotado en **`−1` a `1`**. | **Shapley (`v2`)** activado endógenamente cuando la confianza individual supera `0,50`. | Análisis de política pública, comparación realista de escenarios, sensibilidad y demostraciones. |
| **`v1`** | Versión con las correcciones de flujo y cableado acordadas en `CONTRATO_INTERFAZ.md` (`ERR-01` a `ERR-14`), validada con paridad estadística frente a NetLogo `v1`. Conserva las ecuaciones económicas originales. | **Parcelas** (`0 a 636`), **unidades del modelo** (la riqueza puede volverse negativa por `E18`) y agravio sin acotar. | **Sin coaliciones** (pueden habilitarse manualmente elevando **Legitimidad inicial del Estado** por encima de `0,50`). | Auditoría de equivalencia estadística entre Python y NetLogo `v1`. |
| **`legacy` (`v0`)** | Réplica fiel del código original en NetLogo `v0`, conservando de forma deliberada sus 20 defectos históricos (`E01`–`E20`), incluido `E14` (sobrescritura interna de siete parámetros en `setup`: `legitimidad`, `cumplimiento`, `prob_erradicacion`, `inicio_legalizacion`, `horizonte_ticks`, `vision` y `objetivo_coca`; los cinco primeros corresponden a controles de la barra lateral de la aplicación web). | **Parcelas** (`0 a 2.500`) y **unidades del modelo**. | **Sin coaliciones** (la legitimidad queda fija internamente en `0,30`). | Auditoría histórica de los hallazgos documentados en [`docs/ERRATA_tesis.md`](ERRATA_tesis.md). |

### 2.4 Escenarios de política pública

Al alcanzarse el mes configurado en **Mes de inicio de la legalización** (por defecto **mes 24**), el simulador aplica las reglas del escenario elegido sobre los subsidios del Programa Nacional Integral de Sustitución de Cultivos Ilícitos (PNIS):

*Tabla 8. Definición operativa de los cinco escenarios de política pública.*

| Escenario | Territorio habilitado para coca legal | Cumplimiento estatal de subsidios PNIS | Dinámica distintiva en modo `v2` |
| --- | --- | --- | --- |
| **`base`** | Ninguno (`0` parcelas) | Sin programa efectivo (`subsidios = 0` en `v2`)* | Línea base sin legalización; únicamente opera la erradicación policial forzada. |
| **`parcial`** | Nariño (`20` parcelas) y Cauca (`16` parcelas) = **`36` parcelas** | Valor del deslizador **Cumplimiento de los subsidios** (por defecto `0,85`) | Sustitución y desmovilización focalizadas en el suroccidente; el resto del país mantiene la dinámica base. |
| **`total-mala`** | Todo Colombia (**`636` parcelas**) | Fijo en **`0,60`** (sobrescribe el deslizador) | Incumplimiento crónico estatal; la confianza desciende por debajo de `0,50`, no emergen coaliciones y persiste un núcleo importante de coca ilícita. |
| **`total-buena`** | Todo Colombia (**`636` parcelas**) | Fijo en **`1,00`** (sobrescribe el deslizador) | Cumplimiento pleno desde el mes 24; la legitimidad supera rápidamente `0,50`, consolida coaliciones de Shapley y logra la mayor reducción de coca ilícita y actores armados. |
| **`total-realista`** | Todo Colombia (**`636` parcelas**) | Valor del deslizador (`0,85`) del mes `24` al `99`; sube a **`1,00`** desde el **mes 100** | Acumula los subsidios retenidos entre los meses `24` y `99` y ejecuta su **liquidación retroactiva en el mes 100**, generando un punto de inflexión en riqueza, legitimidad y activación de coaliciones. |

> **NOTA técnica sobre la tabla de la Vista 4 (*Figura 6*):** La pantalla integrada **Acerca del modelo** (`app/app.py`) muestra `0,85` en la columna **Cumplimiento del Estado** para la fila `base` porque refleja el valor por defecto del parámetro `cumplimiento` (`0.85`), que la función `activar_legalizacion()` en `src/coca_abm/scenarios.py` conserva sin modificar cuando el escenario es `base`. No obstante, en modo `v2` (`src/coca_abm/economy.py`, cambio `C27`), las transferencias del PNIS se entregan únicamente a campesinos cooperadores dentro de parcelas habilitadas; como `base` habilita `0` parcelas, el pago efectivo de subsidios en `v2` es **`0`** durante toda la simulación.

### 2.5 Mecanismos de decisión: Q-learning TD(0) y reparto de Shapley

- **Aprendizaje por refuerzo Q-learning TD(0) (en `v2`):** cada campesino mantiene un vector individual de pesos lineales y estima mensualmente el valor esperado de cultivar *cacao*, *coca legal* o *coca ilícita* con una tasa de exploración que decrece con el tiempo. Así, la transición hacia cultivos legales responde a rentabilidad percibida, subsidios recibidos y confianza estatal, sin imposiciones por decreto.
- **Cooperativas y valor de Shapley (en `v2` y opcional en `v1`):** cuando la confianza institucional de un campesino supera `0,50`, puede integrarse con hasta `4` vecinos cercanos en una coalición `S` (máximo `5` miembros). La función característica $v(S)$ pondera la viabilidad de alternativas productivas locales (`α₂`), la posición socioeconómica relativa (`α₁₀`), la prima por cero desvíos ilícitos (`β`, término $B(S)$) y la sanción cooperativa por desviación ($E(S)$). El valor colectivo se reparte de forma exacta mediante el **valor de Shapley** evaluando las $5! = 120$ permutaciones posibles.

---

## 3. Guía de procedimientos paso a paso (información instruccional)

Esta sección corresponde a la **información instruccional** (cláusulas 8.6 y 9.12). Cada procedimiento se estructura como un módulo independiente con **Objetivo**, **Prerrequisitos**, **Avisos previos** (cuando aplican), **Pasos numerados** (una acción concreta por paso en modo imperativo) y **Resultado esperado**.

### 3.1 Tarea 1: Acceder a la aplicación web y ejecutar la primera simulación

- **Objetivo:** abrir la aplicación publicada en el navegador web, seleccionar el motor `v2` y ejecutar una primera simulación completa sin instalar software local.
- **Prerrequisitos:** conexión activa a internet y navegador web compatible ([Tabla 9](#41-requisitos-mínimos-del-sistema-entorno-web-y-local)).

> **NOTA:** Si la aplicación no ha recibido visitas recientes, Streamlit Community Cloud suspende temporalmente el contenedor y muestra *"This app has gone to sleep due to inactivity"*. En ese caso, haga clic en el botón azul **Yes, get this app back up!** y espere entre `20` y `45` segundos antes de continuar con el paso 2.

**Pasos:**
1. Abra su navegador web e ingrese a https://modelo-legalizacion-coca-colombia.streamlit.app/.
2. Si utiliza un teléfono celular o una pantalla estrecha, toque el botón **`>>`** en la esquina superior izquierda para desplegar la barra lateral **Parámetros**.
3. En la barra lateral, verifique que **Vista** esté seleccionada en **Simular un escenario**.
4. En **Versión del modelo**, seleccione **`v2`**.
5. Verifique que **Escenario** muestre `total-realista`.
6. Verifique que **Corridas** muestre `5`.
7. Verifique que **Semilla inicial** muestre `1000`.
8. Desplácese hasta la parte inferior de la barra lateral.
9. Haga clic en el botón rojo **Simular**.
10. Espere a que la barra de progreso superior (`Simulando: total-realista...`) desaparezca al completar el 100 %.

- **Resultado esperado:** el panel principal muestra el subtítulo `Escenario total-realista: 5 corrida(s), versión v2`, cuatro tarjetas KPI del mes 120 y la cuadrícula de dos columnas con las 11 gráficas interactivas en hectáreas y miles de COP por hogar.

---

### 3.2 Tarea 2: Simular un escenario individual, ajustar Shapley y descargar CSV (Vista 1)

- **Objetivo:** parametrizar un escenario individual en la **Vista 1**, ajustar los pesos cooperativos de Shapley (`α₂`, `α₁₀`, `β`) y descargar la tabla de resultados en formato CSV.
- **Prerrequisitos:** haber completado la [Tarea 1](#31-tarea-1-acceder-a-la-aplicación-web-y-ejecutar-la-primera-simulación).

> **ADVERTENCIA — Ignorancia intencional de controles en modo `legacy` (`E14`):** Si selecciona **Versión del modelo → `legacy`**, el motor sobrescribe internamente siete parámetros en `setup`, incluidos los cinco controles de política de la barra lateral (legitimidad en `0.30`, cumplimiento en `0.85`, erradicación en `0.08`, inicio en `24` y horizonte en `120`, además de los parámetros internos `vision = 3` y `objetivo_coca = 253`). Utilizar este modo para evaluar políticas produce conclusiones metodológicamente inválidas sobre los controles manipulados. Seleccione siempre **`v2`** para análisis de política pública (o **`v1`** para verificación de paridad con NetLogo).

> **PRECAUCIÓN — Envío en bloque y tiempo de cómputo en `v2`:** Los controles de **Parámetros** se aplican en bloque mediante un formulario y no actualizan las gráficas hasta hacer clic en **Simular**; además, cada simulación en `v2` tarda aproximadamente `2,5` veces más que en `v1` por el cálculo exacto de Shapley, por lo que valores altos de **Corridas** pueden ocasionar esperas prolongadas en el servidor público. Mantenga **Corridas** entre `3` y `10` en la versión web y haga clic en **Simular** tras finalizar todos los ajustes.

**Pasos:**
1. En la barra lateral **Parámetros**, seleccione **Vista → Simular un escenario**.
2. En **Versión del modelo**, seleccione **`v2`**.
3. En la lista desplegable **Escenario**, seleccione el régimen a evaluar (por ejemplo, `total-realista`).
4. Ajuste el deslizador **Legitimidad inicial del Estado** al valor deseado (por ejemplo, `0.30`).
5. Ajuste el deslizador **Cumplimiento de los subsidios** al valor deseado (por ejemplo, `0.85`).
6. Ajuste el deslizador **Probabilidad de erradicación** al valor deseado (por ejemplo, `0.08`).
7. Ajuste el deslizador **Mes de inicio de la legalización** (por defecto `24`).
8. Ajuste el deslizador **Meses a simular** (por defecto `120`).
9. En **Coaliciones de campesinos → Mecanismo**, verifique la selección `Según la versión (v2: Shapley)` o elija otro mecanismo para contrastarlo.
10. *(Opcional)* Haga clic en el panel desplegable **Supuestos de v(S) (Shapley)** para revelar los parámetros cooperativos.
11. *(Opcional)* Ajuste los deslizadores **`α₂` · alternativas productivas**, **`α₁₀` · factores socioeconómicos** y **`β` · prima por cero desvíos**.
12. Haga clic en el botón **Simular**.
13. Espere a que finalice la barra de progreso.
14. Revise las cuatro tarjetas KPI superiores (**Coca ilícita**, **Cooperación**, **Grupos armados activos** y **Riqueza promedio**); pase el puntero sobre el ícono **`?`** de cada tarjeta para confirmar su unidad (*Figura 1*).

![Vista 1 de la aplicación web en tema claro y modo v2 con el escenario total-realista y 5 corridas: a la izquierda se observa la barra lateral de parámetros y a la derecha las cuatro tarjetas KPI completas del mes 120 junto con las primeras gráficas Plotly de Coca ilícita y Coca legal en hectáreas con trazo largo-corto y banda de IC 95 %](figuras/manual/01_vista1_simular_escenario_v2.png)  
*Figura 1. Vista 1 (`Simular un escenario`) en tema claro, modo `v2` y escenario `total-realista` (5 corridas, semilla inicial `1000`). Muestra la barra lateral de parámetros, las cuatro tarjetas KPI del mes 120 y la primera fila de gráficas con unidades en hectáreas y bandas de IC 95 %.*

15. Desplácese hacia la parte inferior del panel principal para examinar los indicadores restantes, incluyendo **Presencia ilícita promedio** y el salto de **Tamaño medio de coalición** en el mes 100 (*Figura 2*).
16. Al pie de la página, haga clic en el botón **Descargar datos (CSV)** para guardar `simulacion_<escenario>.csv`.

![Parte inferior de la Vista 1 en tema claro y modo v2 para total-realista: en la barra lateral aparece abierto el panel Supuestos de v(S) (Shapley) con los controles alfa 2, alfa 10 y beta, el botón Simular y el aviso informativo azul de v2; en el panel principal se observan las gráficas de Violencia promedio, Presencia ilícita promedio, Tamaño medio de coalición con salto en el mes 100 y el botón Descargar datos (CSV)](figuras/manual/02_vista1_shapley_y_descarga_csv.png)  
*Figura 2. Parte inferior de la Vista 1 (`total-realista`, `v2`, tema claro): controles desplegados de `Supuestos de v(S) (Shapley)`, aviso azul de `v2`, gráficas de violencia, presencia ilícita y tamaño medio de coalición, y botón `Descargar datos (CSV)`.*

> **NOTA sobre controles interactivos de Plotly:** Pase el puntero sobre cualquier curva para leer el valor exacto por mes; arrastre un rectángulo para ampliar una ventana temporal (por ejemplo, meses `90` a `110`); haga doble clic en el gráfico para restablecer la vista; o haga clic en el ícono de cámara en la esquina superior derecha de la gráfica para guardarla como imagen PNG.

- **Resultado esperado:** visualiza los 4 KPI del mes final, las 11 gráficas Plotly con media e intervalo de confianza del 95 % (cuando `Corridas >= 2`) y descarga el archivo `simulacion_<escenario>.csv` con `17` columnas y `(Meses a simular + 1) × Corridas` filas de datos.

---

### 3.3 Tarea 3: Comparar múltiples escenarios simultáneamente (Vista 2)

- **Objetivo:** ejecutar y superponer entre dos y cinco escenarios bajo números aleatorios comunes (CRN, *Common Random Numbers*), revisar la tabla del mes final y descargar el archivo consolidado `comparacion_escenarios.csv`.
- **Prerrequisitos:** aplicación web abierta y conocimiento básico de los cinco escenarios ([Tabla 8](#24-escenarios-de-política-pública)).

> **PRECAUCIÓN — Límite práctico de réplicas en el servidor compartido:** Al comparar los cinco escenarios en modo `v2`, el sistema ejecuta `5 × Corridas` simulaciones completas con cálculo exacto de Shapley; fijar `10` o `20` corridas en el servidor web gratuito puede provocar demoras superiores a 2 minutos o expiración de sesión. Seleccione entre `3` y `5` corridas en la interfaz web y emplee la instalación local ([Tarea 8](#38-tarea-8-instalar-y-ejecutar-el-simulador-en-computador-local)) para lotes de `50` o más corridas.

**Pasos:**
1. En la barra lateral **Parámetros**, seleccione **Vista → Comparar escenarios**.
2. En **Versión del modelo**, seleccione **`v2`**.
3. En **Corridas**, ingrese `3` o `5`.
4. En **Semilla inicial**, conserve `1000` (o ingrese la semilla base deseada).
5. *(Opcional)* Ajuste los deslizadores de **Política** si desea comparar escenarios bajo una configuración personalizada.
6. Haga clic en el botón **Simular**.
7. Espere a que finalice la barra de progreso de todas las réplicas.
8. *(Opcional)* Haga clic en el ícono **`<<`** en la esquina superior derecha de la barra lateral para ocultarla y ampliar las gráficas.
9. En el selector múltiple **Escenarios** (parte superior central), retire con **`×`** cualquier escenario que no desee visualizar o añada escenarios desde la lista desplegable.
10. En el selector múltiple **Indicadores**, elija las métricas que desea desplegar en pantalla (*Figura 3*); los gráficos se actualizan al instante desde memoria caché.

![Vista 2 Comparar escenarios en tema claro y modo v2 con barra lateral oculta: en la parte superior figuran los selectores múltiples de Escenarios e Indicadores y debajo cuatro paneles Plotly que superponen las trayectorias medias y bandas de IC 95 % de base (línea continua), parcial (punteada), total-mala (discontinua), total-buena (raya-punto) y total-realista (trazo largo-corto)](figuras/manual/03_vista2_comparar_escenarios.png)  
*Figura 3. Vista 2 (`Comparar escenarios`) en tema claro y modo `v2` con los cinco escenarios superpuestos (`3` corridas por escenario, paleta cromática fija con patrones de trazo diferenciados conforme a WCAG 2.2 y bandas de IC 95 %).*

11. Desplácese hasta el final de la página para inspeccionar la tabla completa **`Valores en el mes 120 (media ± IC 95 %)`** (*Figura 4*), donde figuran las 11 filas de indicadores sin recorte.
12. Haga clic en el botón **Descargar datos (CSV)** para guardar `comparacion_escenarios.csv`.

![Parte inferior de la Vista 2 en tema claro con la tabla completa Valores en el mes 120 (media más o menos IC 95 por ciento) mostrando las 11 filas íntegras sin recorte ni desplazamiento vertical, desde Coca ilícita (hectáreas) hasta Tamaño medio de coalición (campesinos), junto al botón Descargar datos (CSV)](figuras/manual/04_vista2_tabla_mes120_csv.png)  
*Figura 4. Sección inferior de la Vista 2 en tema claro: tabla ejecutiva `Valores en el mes 120 (media ± IC 95 %)` mostrando las 11 filas completas sin recorte (incluida `Tamaño medio de coalición (campesinos)`) y el botón de descarga `comparacion_escenarios.csv`.*

- **Resultado esperado:** visualiza las curvas superpuestas de los escenarios seleccionados bajo la paleta cromática fija, consulta la tabla consolidada del mes final y obtiene el archivo `comparacion_escenarios.csv`.

---

### 3.4 Tarea 4: Explorar la evolución territorial en el mapa animado (Vista 3)

- **Objetivo:** observar mes a mes la distribución territorial de los cultivos de coca, la violencia, la presencia ilícita y la densidad de productores sobre las `636` parcelas continentales de Colombia.
- **Prerrequisitos:** aplicación web abierta.

> **NOTA:** La Vista 3 ejecuta una única corrida determinista correspondiente a **Semilla inicial** (no usa el valor de **Corridas**) y guarda en caché los `121` fotogramas completos (hasta `5` mapas). Alternar entre capas cartográficas no vuelve a ejecutar el simulador.

**Pasos:**
1. En la barra lateral **Parámetros**, seleccione **Vista → Mapa**.
2. En **Versión del modelo**, seleccione **`v2`**.
3. En **Escenario**, elija el régimen que desea cartografiar (por ejemplo, `total-realista` o `total-mala`).
4. En **Semilla inicial**, conserve `1000` (o elija otra semilla).
5. Haga clic en el botón **Simular**.
6. Espere entre `5` y `10` segundos mientras aparece el indicador `Simulando y guardando el mapa de cada mes...`.
7. En el selector horizontal superior **Capa**, elija entre **Estado de la coca**, **Violencia**, **Presencia ilícita** o **Campesinos con coca ilícita**.
8. Haga clic en el botón **`▶`** (inferior izquierdo del mapa) para iniciar la animación temporal, o arrastre directamente el deslizador **`Mes: 0..120`** hasta el mes que desee inspeccionar (por ejemplo, **Mes 56**, *Figura 5*).
9. Haga clic en **`■`** cuando desee pausar o detener la reproducción.
10. Pase el puntero sobre cualquier parcela dentro del contorno de Colombia para leer en el cuadro emergente las coordenadas y el valor local de la capa seleccionada.

![Vista 3 Mapa en tema claro y modo v2 para total-realista con semilla 1000 posicionado en el Mes 56: muestra la silueta rasterizada de Colombia de 636 parcelas con las cuatro categorías discretas de Estado de la coca (gris fuera de Colombia, verde claro sin coca, rojo coca ilícita y verde oscuro coca legal), la leyenda a la derecha y los controles de reproducción y deslizador temporal debajo](figuras/manual/05_vista3_mapa_animado_colombia.png)  
*Figura 5. Vista 3 (`Mapa`) en tema claro y modo `v2` (`total-realista`, semilla `1000`, capa `Estado de la coca`) posicionada en el **Mes 56**. Se distinguen las cuatro categorías discretas sobre el territorio nacional.*

- **Resultado esperado:** el mapa anima sin saltos la trayectoria espacial desde el mes `0` hasta el horizonte configurado y permite alternar instantáneamente entre las cuatro capas cartográficas.

---

### 3.5 Tarea 5: Consultar supuestos integrados en pantalla (Vista 4)

- **Objetivo:** consultar dentro de la propia aplicación la síntesis de escenarios, las diferencias entre versiones (`legacy`, `v1`, `v2` y Shapley) y las referencias documentales del repositorio.
- **Prerrequisitos:** aplicación web abierta (no requiere ejecutar ninguna simulación).

**Pasos:**
1. En la barra lateral **Parámetros**, seleccione **Vista → Acerca del modelo**.
2. Lea el resumen **Qué simula**, la tabla de escenarios y el listado **Versiones** (*Figura 6*).

![Vista 4 Acerca del modelo en tema claro dentro de la aplicación web: muestra la barra lateral activa en Acerca del modelo, la sección Qué simula, la tabla resumen de los cinco escenarios de política pública y la descripción de las versiones legacy (v0), v1, v2 y Coaliciones con Shapley](figuras/manual/06_vista4_acerca_del_modelo.png)  
*Figura 6. Vista 4 (`Acerca del modelo`) en tema claro, accesible sin ejecutar simulaciones, con la tabla de escenarios y el resumen técnico de versiones.*

- **Resultado esperado:** la vista despliega de inmediato la guía rápida integrada y las rutas a `docs/REGISTRO_DE_CAMBIOS.md` y `docs/ODD.md`.

---

### 3.6 Tarea 6: Importar archivos CSV descargados en Microsoft Excel (UTF-8)

- **Objetivo:** abrir en Microsoft Excel los archivos `simulacion_<escenario>.csv` o `comparacion_escenarios.csv` sin perder tildes ni alterar separadores de columna o decimales.
- **Prerrequisitos:** contar con un archivo CSV descargado desde la [Tarea 2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1) o la [Tarea 3](#33-tarea-3-comparar-múltiples-escenarios-simultáneamente-vista-2) y tener Microsoft Excel instalado.

> **PRECAUCIÓN — Alteración de columnas y decimales por configuración regional:** Abrir el archivo CSV con doble clic directo desde el Explorador de archivos en sistemas Windows configurados en español suele hacer que Excel espere punto y coma (`;`) como delimitador y coma (`,`) como decimal, juntando las `17` columnas en una sola o convirtiendo cifras en fechas. Importe siempre el archivo desde el asistente **Datos → Desde el texto/CSV** siguiendo los pasos siguientes.

**Pasos:**
1. Abra **Microsoft Excel**.
2. Seleccione **Libro en blanco**.
3. En la cinta superior, haga clic en **Datos → Desde el texto/CSV** (o **Datos → Obtener datos → Desde un archivo → Desde el texto/CSV**).
4. Seleccione el archivo CSV descargado.
5. Haga clic en **Importar**.
6. En **Origen del archivo**, seleccione `65001: Unicode (UTF-8)`.
7. En **Delimitador**, seleccione `Coma`.
8. *(Opcional — si su configuración regional de Windows usa coma decimal)* Haga clic en **Transformar datos**.
9. *(Opcional)* Asigne tipo **Número decimal** con configuración regional **Inglés (Estados Unidos)** a las columnas numéricas decimales.
10. *(Opcional)* Haga clic en **Cerrar y cargar** y omita el paso 11.
11. Si los números ya se previsualizan correctamente con decimales válidos desde el paso 7, haga clic directamente en **Cargar**.

- **Resultado esperado:** la hoja de cálculo despliega una tabla limpia con las `17` columnas oficiales, caracteres acentuados legibles y valores numéricos listos para análisis.

---

### 3.7 Tarea 7: Ejecutar casos prácticos guiados de análisis de política

- **Objetivo:** reproducir tres experimentos controlados en `v2` y contrastar sus hallazgos con el lote científico de `165` corridas documentado en [`docs/analisis_sensibilidad_v2.md`](analisis_sensibilidad_v2.md).
- **Prerrequisitos:** haber completado las Tareas 1, 2 y 3.

#### 3.7.1 Caso práctico A — Brecha de cumplimiento estatal y punto de inflexión del mes 100

**Pasos:**
1. En la barra lateral, seleccione **Vista → Comparar escenarios**.
2. En **Versión del modelo**, seleccione **`v2`**.
3. En **Corridas**, ingrese `5`.
4. Haga clic en **Simular** y espere a que concluya la barra de progreso.
5. En el selector **Escenarios**, verifique que los cinco escenarios permanezcan seleccionados.
6. En el selector **Indicadores**, mantenga visibles **Coca ilícita**, **Legitimidad promedio**, **Tamaño medio de coalición** y **Grupos armados activos**.

- **Resultado esperado:** se distinguen tres regímenes: en `total-mala` (`0,60`), la legitimidad cae hacia `~0,16` y **Tamaño medio de coalición** permanece en `0`; en `total-buena` (`1,00`), la legitimidad cruza `0,50` cerca del mes `40` y consolida coaliciones de `~4,78` campesinos; y en `total-realista`, al llegar al **mes 100**, la liquidación retroactiva impulsa la legitimidad por encima de `0,50` y activa las cooperativas de manera abrupta. Compare sus trayectorias con la referencia oficial de `50` corridas (*Figura 7*).

![Matriz de 2 por 3 gráficos sobre fondo blanco con las trayectorias medias, patrones de trazo diferenciados por escenario y bandas de IC 95 % del lote oficial de 50 corridas en modo v2 (10 semillas oficiales) para Coca ilícita, Coca legal, Cooperación campesina, Legitimidad institucional, Grupos armados activos y Tamaño medio de coalición, con líneas verticales en los meses 24 y 100](figuras/v2_trayectorias_escenarios.png)  
*Figura 7. Referencia científica del lote oficial `v2` (`50` corridas, `10` semillas `1000` a `1009`, media ± IC 95 %, `docs/analisis_sensibilidad_v2.md`), con patrones de trazo diferenciados por escenario (legibles en color y escala de grises), marcando el inicio de la legalización (mes `24`), el desembolso retroactivo en `total-realista` (mes `100`) y el umbral de coaliciones (`0,50`).*

#### 3.7.2 Caso práctico B — Paradoja de la erradicación forzada frente a la legalización

**Pasos:**
1. En la barra lateral, seleccione **Vista → Simular un escenario**.
2. En **Versión del modelo**, seleccione **`v2`**.
3. En **Escenario**, seleccione `base`.
4. En **Probabilidad de erradicación**, fije `0.08`.
5. Haga clic en **Simular**.
6. Anote los valores finales (mes `120`) de **Coca ilícita** y **Legitimidad promedio**.
7. Cambie **Probabilidad de erradicación** a `0.20`.
8. Haga clic en **Simular**.
9. Anote los nuevos valores finales de **Coca ilícita** y **Legitimidad promedio**.
10. Cambie **Escenario** a `total-realista`.
11. Fije **Probabilidad de erradicación** en `0.08`.
12. Haga clic en **Simular**.
13. Registre los valores finales de **Coca ilícita** y **Legitimidad promedio**.
14. Cambie **Probabilidad de erradicación** a `0.20`.
15. Haga clic en **Simular**.
16. Registre los valores finales de **Coca ilícita** y **Legitimidad promedio** y compárelos con los del escenario `base`.

- **Resultado esperado:** en `base`, aumentar la erradicación reduce apenas ~7 % la coca ilícita mientras **erosiona la legitimidad** (`~0,183` a `0,164`) y mantiene intactos los `500` actores armados. En `total-realista`, esa misma fiscalización sobre desvíos dentro de zonas con alternativas legales reduce la coca ilícita en más de 90 % frente a `base` mientras **incrementa la legitimidad** (`~0,61` a `0,64`).

#### 3.7.3 Caso práctico C — Robustez frente a los supuestos cooperativos de Shapley (`α₂`, `α₁₀`, `β`)

**Pasos:**
1. En la barra lateral, seleccione **Vista → Simular un escenario**.
2. En **Versión del modelo**, seleccione **`v2`**.
3. En **Escenario**, seleccione `total-realista`.
4. Haga clic en el panel desplegable **Supuestos de v(S) (Shapley)**.
5. Fije los tres deslizadores (`α₂`, `α₁₀` y `β`) en `0.00`.
6. Haga clic en **Simular**.
7. Anote los cuatro KPI del mes `120`.
8. Suba los tres deslizadores (`α₂`, `α₁₀` y `β`) a `0.25`.
9. Haga clic en **Simular**.
10. Compare los cuatro KPI obtenidos con los registrados en el paso 7.

- **Resultado esperado:** la reducción principal de coca ilícita y la desmovilización de actores armados permanecen estables. Esto concuerda con el análisis de sensibilidad global de Morris (`SALib`, *Sensitivity Analysis Library in Python*, 7 parámetros, *Figura 8*), donde las palancas de política e institucionales (azul) y la dinámica estructural de `v2` (naranja) superan en importancia a los supuestos cooperativos de Shapley (verde).

![Panel de 2 por 2 gráficos de barras horizontales del análisis de sensibilidad global de Morris (SALib, 7 parámetros en total-realista al tick 99) mostrando mu estrella con barras de IC 95 % y sigma para Coca ilícita, Cooperación campesina, Legitimidad institucional y Grupos armados activos; barras azules para palancas de política, naranjas para parámetros de dinámica estructural v2 y verdes para pesos cooperativos de Shapley](figuras/v2_morris_sensibilidad.png)  
*Figura 8. Referencia del análisis de sensibilidad global de Morris (`SALib`, 7 parámetros, tick `99` en `total-realista`, `docs/analisis_sensibilidad_v2.md`). Categorías por color definidas en `scripts/analisis_sensibilidad_v2.py`: **azul** (`#2563EB`) para palancas de política e institucionales (*Cumplimiento PNIS*, *Prob. erradicación*, *Legitimidad inicial*); **naranja** (`#D97706`) para parámetros de dinámica estructural de `v2` (*Tasa de abandono de coca* y *Sensibilidad de confianza*); y **verde** (`#059669`) para los supuestos cooperativos de Shapley (*Pesos cooperativos $\alpha_2 = \alpha_{10}$* y *Prima cooperativa $B(S)$ ($\beta$)*).*

---

### 3.8 Tarea 8: Instalar y ejecutar el simulador en computador local

- **Objetivo:** instalar localmente el paquete `coca-abm` para ejecutar la aplicación web sin conexión a internet, lanzar lotes experimentales paralelos y ejecutar pruebas automatizadas.
- **Prerrequisitos:** perfil técnico ([Tabla 3](#12-audiencia-prevista-y-prerrequisitos)), Python `>= 3.12`, Git y conexión a internet durante la instalación inicial.

> **ADVERTENCIA — Sobrescritura de reportes oficiales al ejecutar scripts locales:** Los scripts en `scripts/` (como `analisis_sensibilidad_v2.py` o `comparar_v1_v2.py`) escriben sus salidas directamente sobre `docs/` y `docs/figuras/`. Ejecutarlos en la rama principal sin precaución puede sobrescribir tablas o reportes versionados. Verifique su rama de Git antes de ejecutarlos o utilice la bandera `--sin-escribir` cuando esté disponible.

#### 3.8.1 Instalación en Windows (PowerShell)

**Pasos:**
1. Abra una ventana de **Windows PowerShell** en la carpeta destino.
2. Clone el repositorio oficial:
   ```powershell
   git clone https://github.com/christianumb18/modelo-legalizacion-coca.git
   ```
3. Ingrese a la carpeta del proyecto:
   ```powershell
   cd modelo-legalizacion-coca
   ```
4. Cree un entorno virtual aislado de Python:
   ```powershell
   python -m venv .venv
   ```
5. Active el entorno virtual:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
6. Instale el paquete en modo editable con las dependencias de la aplicación web y de desarrollo:
   ```powershell
   pip install -e ".[app,dev]"
   ```
7. Verifique la integridad del entorno ejecutando la suite de pruebas:
   ```powershell
   pytest tests -q
   ```
8. Inicie la aplicación web local:
   ```powershell
   streamlit run app/app.py
   ```

#### 3.8.2 Instalación en Linux y macOS (Bash / Zsh)

**Pasos:**
1. Abra una terminal **Bash** o **Zsh** en la carpeta destino.
2. Clone el repositorio oficial:
   ```bash
   git clone https://github.com/christianumb18/modelo-legalizacion-coca.git
   ```
3. Ingrese a la carpeta del proyecto:
   ```bash
   cd modelo-legalizacion-coca
   ```
4. Cree un entorno virtual aislado de Python:
   ```bash
   python3 -m venv .venv
   ```
5. Active el entorno virtual:
   ```bash
   source .venv/bin/activate
   ```
6. Instale el paquete en modo editable con todas las dependencias opcionales:
   ```bash
   pip install -e ".[app,dev]"
   ```
7. Ejecute la suite de pruebas para validar la instalación:
   ```bash
   pytest tests -q
   ```
8. Inicie la aplicación web local:
   ```bash
   streamlit run app/app.py
   ```

> **NOTA sobre el *shapefile* GADM 4.1:** La rejilla rasterizada de `636` parcelas (`data/referencia/departamentos_netlogo_50x50.csv`) ya viene incluida en el repositorio; **no necesita descargar el *shapefile* de GADM 4.1** para usar la aplicación web ni los scripts de Python. Si requiere reconstruir la cobertura GIS o ejecutar NetLogo, ejecute `python scripts/descargar_shapefile.py`.

- **Resultado esperado:** `pytest tests -q` aprueba el 100 % de las pruebas y el navegador abre `http://localhost:8501` con la aplicación operando localmente.

---

## 4. Información de referencia

Esta sección contiene la **información de referencia** (cláusula 8.7): requisitos técnicos, catálogo de controles, diccionario de métricas, esquema del contrato CSV y configuración visual/caché.

### 4.1 Requisitos mínimos del sistema (entorno web y local)

*Tabla 9. Requisitos mínimos de entorno web y entorno local.*

| Modalidad de uso | Componente | Requisito mínimo | Recomendado |
| --- | --- | --- | --- |
| **Aplicación web (sin instalación)** | Navegador web | Chrome 110+, Edge 110+, Firefox 110+ o Safari 16+ con JavaScript habilitado | Última versión estable en escritorio o dispositivo móvil |
| **Aplicación web (sin instalación)** | Conectividad y pantalla | Conexión HTTPS a `streamlit.app`; ancho de pantalla `≥ 360 px` | Resolución `≥ 1280 × 800 px` para cuadrícula de 2 columnas |
| **Instalación local (CLI / Python)** | Sistema operativo | Windows 10/11, Ubuntu/Debian 22.04+ o macOS 13+ | Windows 11 o Linux de 64 bits |
| **Instalación local (CLI / Python)** | Intérprete y herramientas | Python `>= 3.12`, `pip`, `git` | Python `3.12+` dentro de `.venv` |
| **Instalación local (CLI / Python)** | Hardware | CPU de 2 núcleos, 4 GB de RAM, 500 MB libres en disco | CPU de 4 a 8 núcleos, 8 GB de RAM (para lotes paralelos) |
| **Instalación local (CLI / Python)** | Bibliotecas base | `mesa>=3.5,<4`, `networkx>=3.0`, `numpy>=1.26`, `pandas>=2.2`, `scipy>=1.13`, `SALib>=1.5`, `statsmodels>=0.14`, `matplotlib>=3.8`, `streamlit>=1.38`, `plotly>=5.22` | Instaladas automáticamente mediante `pip install -e ".[app,dev]"` |

### 4.2 Catálogo de parámetros y controles de la barra lateral

Todos los controles de la Tabla 10 residen en la barra lateral **Parámetros** (`app/app.py`). Salvo **Vista** (cambio inmediato), los demás controles se aplican en bloque al presionar **Simular**:

*Tabla 10. Catálogo completo de los 14 controles de la barra lateral.*

| Grupo | Control | Tipo de widget | Rango / Valores válidos | Valor por defecto | Efecto operativo en el motor |
| --- | --- | --- | --- | --- | --- |
| **Navegación** | **Vista** | Radio vertical | `Simular un escenario`, `Comparar escenarios`, `Mapa`, `Acerca del modelo` | `Simular un escenario` | Cambia la pantalla principal de forma inmediata conservando la memoria caché. |
| **General** | **Versión del modelo** | Radio horizontal | `v2`, `v1`, `legacy` | `v1` | Selecciona el motor y adapta las unidades de gráficos, KPIs y tablas. Se recomienda seleccionar **`v2`** para análisis de política pública. |
| **General** | **Escenario** | Lista desplegable | `base`, `parcial`, `total-mala`, `total-buena`, `total-realista` | `total-realista` | Define el escenario activo en **Vista 1** y **Vista 3**. |
| **General** | **Corridas** | Campo numérico | Entero de `1 a 20` | `5` | Cantidad de semillas consecutivas (`semilla` a `semilla + Corridas − 1`) usadas para calcular media e IC 95 %. Con `1` no dibuja banda de confianza. |
| **General** | **Semilla inicial** | Campo numérico | Entero de `0 a 100.000` | `1000` | Semilla base del generador pseudoaleatorio (`COMMON_SEEDS` parte en `1000`). Garantiza reproducibilidad exacta. |
| **Política** | **Legitimidad inicial del Estado** | Deslizador | `0.00 a 1.00` (paso `0.05`) | `0.30` | Confianza inicial de los `994` campesinos. En `v1` permanece constante en el valor elegido; en `v2` evoluciona mes a mes (umbral de coaliciones `> 0.50`). |
| **Política** | **Cumplimiento de los subsidios** | Deslizador | `0.00 a 1.00` (paso `0.05`) | `0.85` | Fracción pagada de subsidios del PNIS en `parcial` y en los meses `24 a 99` de `total-realista`. (`total-mala` lo fija en `0.60` y `total-buena` en `1.00`). |
| **Política** | **Probabilidad de erradicación** | Deslizador | `0.00 a 1.00` (paso `0.01`) | `0.08` | Probabilidad mensual de erradicación policial en radio 2 (en `v2` reduce además el `65 %` del inventario ilícito de la parcela). |
| **Política** | **Mes de inicio de la legalización** | Deslizador | Entero de `0 a 120` (paso `1`) | `24` | Tick en el cual se habilitan las zonas de coca legal en escenarios distintos de `base`. |
| **Política** | **Meses a simular** | Deslizador | Entero de `12 a 120` (paso `12`) | `120` | Horizonte de simulación en meses (`120` equivale a 10 años). |
| **Coaliciones de campesinos** | **Mecanismo** | Lista desplegable | `Según la versión (v2: Shapley)`, `Sin coaliciones`, `Réplica de NetLogo`, `Shapley (v2)` | `Según la versión (v2: Shapley)` | Regla de formación de cooperativas locales (hasta `5` vecinos en Shapley). Bajo el valor por defecto, `v2` activa Shapley y `v1`/`legacy` ejecutan sin coaliciones. |
| **Supuestos de `v(S)` (Shapley)** | **`α₂` · alternativas productivas** | Deslizador | `0.00 a 1.00` (paso `0.05`) | `0.10` | Peso de la viabilidad de economía alternativa local (`X₂`) dentro de la función característica $v(S)$. |
| **Supuestos de `v(S)` (Shapley)** | **`α₁₀` · factores socioeconómicos** | Deslizador | `0.00 a 1.00` (paso `0.05`) | `0.10` | Peso de la posición socioeconómica relativa (`X₁₀`) dentro de $v(S)$. |
| **Supuestos de `v(S)` (Shapley)** | **`β` · prima por cero desvíos** | Deslizador | `0.00 a 1.00` (paso `0.05`) | `0.10` | Bono colectivo $B(S)$ recibido cuando ningún miembro de la coalición cultiva coca ilícita. |

### 4.3 Diccionario de los 11 indicadores del tablero

*Tabla 11. Diccionario oficial de los 11 indicadores del tablero.*

| Identificador CSV | Título en interfaz | Unidad en `v1` / `legacy` | Unidad en `v2` | Significado e interpretación operativa |
| --- | --- | --- | --- | --- |
| `coca_ilicita` | Coca ilícita | parcelas (`0 a 636` en `v1`) | **hectáreas** (`× 453,67 ha/parcela`) | Superficie activa con cultivo ilícito no acogido a regulación. |
| `coca_legal` | Coca legal | parcelas | **hectáreas** | Superficie bajo régimen regulado en territorios habilitados. |
| `porc_coop` | Cooperación | `% de campesinos` (`0 a 100`) | `% de campesinos` (`0 a 100`) | Porcentaje de campesinos que cultivan `cacao` o `coca_legal`. |
| `armados_activos` | Grupos armados activos | `agentes` (`0 a 500`) | `agentes` (`0 a 500`) | Número de combatientes ilegales activos en el mes actual. |
| `riqueza_prom` | Riqueza promedio | unidades del modelo | **miles de COP por hogar** | Patrimonio medio acumulado por campesino (siempre `≥ 0` en `v2`). |
| `grievance_prom` | Agravio promedio | índice (sin acotar) | **índice `−1 a 1`** | Ventaja percibida de lo ilícito frente a lo legal ponderada por `(1 − confianza)`. Valores negativos favorecen la legalidad. |
| `legitimidad_prom` | Legitimidad promedio | índice `0 a 1` (en `v1`: constante al valor elegido en **Legitimidad inicial del Estado**, por defecto `0,30`; en `legacy`: fija en `0,30` por el error histórico `E14`) | índice `0 a 1` (dinámico mes a mes) | Confianza media de los campesinos en el Estado; al superar `0,50` habilita coaliciones cooperativas. |
| `transiciones_acum` | Transiciones a lo legal (acumuladas) | `campesinos` | `campesinos` | Conteo acumulado de cambios individuales desde `coca_ilicita` hacia `cacao` o `coca_legal`. |
| `violencia_prom` | Violencia promedio | índice `0 a 1` | índice `0 a 1` | Intensidad promedio de violencia sobre las `636` parcelas de Colombia. |
| `presencia_ilicita_prom` | Presencia ilícita promedio | índice `0 a 1` | índice `0 a 1` | Control territorial promedio de actores armados en Colombia; su caída fortalece la sanción cooperativa $E(S)$. |
| `tamano_coalicion_prom` | Tamaño medio de coalición | `campesinos` | `campesinos` (`0 a 5`) | Tamaño promedio de las cooperativas de Shapley activas ese mes (`0` si no hay coaliciones). |

### 4.4 Esquema de exportación CSV (Contrato de Interfaz de 17 columnas)

Los archivos descargados desde la interfaz web se denominan exactamente `simulacion_<escenario>.csv` (desde **Vista 1**) y `comparacion_escenarios.csv` (desde **Vista 2**). Ambos cumplen el formato **UTF-8** (*Unicode Transformation Format — 8-bit*), delimitado por comas (`,`), con punto decimal (`.`) y sin valores nulos (`NaN`), validado por `coca_abm.contrato.validar()`.

**Encabezado literal exacto (17 columnas):**
```csv
version_modelo,escenario,run_id,semilla,tick,coca_ilicita,coca_legal,coca_total,porc_coop,legitimidad_prom,grievance_prom,armados_activos,riqueza_prom,transiciones_acum,violencia_prom,presencia_ilicita_prom,tamano_coalicion_prom
```

*Tabla 12. Especificación del esquema CSV oficial de 17 columnas.*

| Orden | Nombre de columna | Tipo | Rango / Dominio válido | Descripción y regla de validación |
| --- | --- | --- | --- | --- |
| 1 | `version_modelo` | `str` | `v0`, `v1`, `v2` | Versión del motor (`legacy` se exporta como `v0`). |
| 2 | `escenario` | `str` | `base`, `parcial`, `total-mala`, `total-buena`, `total-realista` | Escenario ejecutado (constante por `run_id`). |
| 3 | `run_id` | `int` | `>= 1` | Identificador entero secuencial de réplica dentro del lote. |
| 4 | `semilla` | `int` | `>= 0` | Semilla aleatoria empleada (constante por `run_id`). |
| 5 | `tick` | `int` | `0 a horizonte` (`0 a 120` estándar) | Mes calendario de la observación (`121` filas por corrida estándar). |
| 6 | `coca_ilicita` | `float` | `>= 0` | Cultivo ilícito (parcelas en `v0`/`v1`, hectáreas en `v2`). |
| 7 | `coca_legal` | `float` | `>= 0` | Cultivo legal (parcelas en `v0`/`v1`, hectáreas en `v2`). |
| 8 | `coca_total` | `float` | `>= 0` | Coca total. Invariante obligatoria en `v1`/`v2`: `coca_total = coca_ilicita + coca_legal` (tolerancia `1e-9`). |
| 9 | `porc_coop` | `float` | `0 a 100` | Porcentaje de cooperación campesina. |
| 10 | `legitimidad_prom` | `float` | `0 a 1` | Confianza/legitimidad promedio en el Estado. |
| 11 | `grievance_prom` | `float` | Real (`−1 a 1` en `v2`) | Agravio promedio. |
| 12 | `armados_activos` | `int` | `0 a 500` | Conteo entero de actores armados activos. |
| 13 | `riqueza_prom` | `float` | Real (`>= 0` en `v2`) | Riqueza promedio por campesino. |
| 14 | `transiciones_acum` | `int` | `>= 0` | Transiciones acumuladas hacia cultivos legales. |
| 15 | `violencia_prom` | `float` | `0 a 1` | Violencia promedio en Colombia. |
| 16 | `presencia_ilicita_prom` | `float` | `0 a 1` | Presencia ilícita promedio en Colombia. |
| 17 | `tamano_coalicion_prom` | `float` | `>= 0` (`0 a 5` en Shapley) | Tamaño promedio de las coaliciones activas. |

### 4.5 Paleta cromática fija, capas cartográficas y sistema de caché

*Tabla 13. Paleta cromática fija, patrones de trazo, capas cartográficas y sistema de caché.*

| Elemento visual / Técnico | Identificador | Color hexadecimal | Patrón de trazo (WCAG 2.2) | Etiqueta textual equivalente (Cláusula 9.9) |
| --- | --- | --- | --- | --- |
| **Escenario `base`** | Serie / banda IC | `#6b7280` (Gris) | Línea continua (`solid` / `'-'`) | `base` (leyenda y tooltip unificado) |
| **Escenario `parcial`** | Serie / banda IC | `#d97706` (Ámbar) | Línea punteada (`dot` / `':'`) | `parcial` (leyenda y tooltip unificado) |
| **Escenario `total-mala`** | Serie / banda IC | `#dc2626` (Rojo) | Línea discontinua (`dash` / `'--'`) | `total-mala` (leyenda y tooltip unificado) |
| **Escenario `total-buena`** | Serie / banda IC | `#16a34a` (Verde) | Raya-punto (`dashdot` / `'-.'`) | `total-buena` (leyenda y tooltip unificado) |
| **Escenario `total-realista`** | Serie / banda IC | `#2563eb` (Azul) | Trazo largo-corto (`longdash` / `(0, (6, 2))`) | `total-realista` (leyenda y tooltip unificado) |
| **Mapa — Categoría 0** | Fuera de Colombia | `#e5e7eb` (Gris claro) | No aplica | `Fuera de Colombia` |
| **Mapa — Categoría 1** | Sin coca | `#d9f99d` (Verde claro) | No aplica | `Sin coca (stock ≤ 0,7)` |
| **Mapa — Categoría 2** | Coca ilícita | `#b91c1c` (Rojo oscuro) | No aplica | `Coca ilícita` |
| **Mapa — Categoría 3** | Coca legal | `#15803d` (Verde oscuro) | No aplica | `Coca legal` (en `v2`: predomina cultivo legal en la parcela, `fraccion_coca_legal_parche >= 0.5`) |
| **Política de caché web** | Lotes y mapas | No aplica | No aplica | Hasta **20 lotes** compartidos entre sesiones (`@st.cache_resource`, `MAX_LOTES = 20`) y hasta **5 mapas** (`@st.cache_data(max_entries=5)`). |

---

## 5. Referencia de comandos CLI e interfaz programática API

Las subsecciones **5.1 a 5.3** documentan los comandos de terminal en cumplimiento de la **cláusula 8.8** de ISO/IEC/IEEE 26514:2022. La subsección **5.4** documenta la interfaz de programación de aplicaciones (API) pública de `coca-abm` en cumplimiento de la **cláusula 8.15** de ISO/IEC/IEEE 26514:2022.

### 5.1 Comando de lanzamiento de la aplicación web local (Cláusula 8.8)

- **Sintaxis:** `streamlit run app/app.py [--server.port <puerto>] [--server.headless true]`
- **Ejemplo:** `streamlit run app/app.py --server.port 8501`
- **Salida esperada:** servidor local activo en `http://localhost:8501`.

### 5.2 Scripts de validación, comparación y análisis de sensibilidad (Cláusula 8.8)

Todos los scripts se ejecutan desde la raíz del repositorio con el entorno virtual `.venv` activado:

*Tabla 14. Scripts de línea de comandos (CLI), opciones y artefactos de salida.*

| Script | Opciones CLI y valores por defecto | Artefactos de salida principales |
| --- | --- | --- |
| `scripts/validar_modelo_v0.py` | `--semillas <N>` (defecto `30`), `--procesos <P>` (defecto `min(8, núcleos)`), `--salida-csv <ruta>`, `--salida-md <ruta>`, `--sin-escribir`, `--desde-csv` | `docs/validacion_v0_python.csv`, `docs/validacion_v0_python.md` |
| `scripts/verificar_paridad_v1.py` | `--semillas <N>` (defecto `50`), `--procesos <P>` (defecto `min(8, núcleos)`), `--salida-csv <ruta>`, `--salida-md <ruta>`, `--sin-escribir`, `--desde-csv` | `docs/paridad_v1_python.csv`, `docs/reporte_paridad_v1.md` |
| `scripts/comparar_v1_v2.py` | `--semillas <N>` (`1 a 50`, defecto `10`), `--workers <W>` (defecto `min(4, núcleos)`), `--sin-escribir` | `docs/comparacion_v1_v2.csv`, `docs/comparacion_v1_v2.md` |
| `scripts/analisis_sensibilidad_v2.py` | Véase **Tabla 15** (`--etapa`, `--semillas-lote`, `--trayectorias-morris`, `--niveles-morris`, `--semillas-barrido`, `--workers`) | 5 archivos CSV en `docs/`, 4 figuras `docs/figuras/v2_*.png` y `docs/analisis_sensibilidad_v2.md` |
| `scripts/descargar_shapefile.py` | Sin argumentos CLI | Descarga `gadm41_COL_shp.zip` y extrae `gadm41_COL_1.{shp,shx,dbf,prj,cpg}` en `data/gis/` y `netlogo/` |

> **NOTA sobre scripts auxiliares de NetLogo y auditoría:** El repositorio incluye además tres utilidades de soporte para el flujo histórico con NetLogo 6.4.0: `scripts/auditar_referencia.py` (`--directorio`, `--sin-escribir`), `scripts/correr_referencia_v1.py` (`--netlogo`, `--hilos`, `--tabla`) y `scripts/exportar_rejilla_netlogo.py` (`--netlogo`). Su uso se detalla en [`docs/GUIA_EJECUCION_NETLOGO.md`](GUIA_EJECUCION_NETLOGO.md).

*Tabla 15. Opciones detalladas de `scripts/analisis_sensibilidad_v2.py`.*

| Opción | Tipo / Valores válidos | Valor por defecto | Descripción |
| --- | --- | --- | --- |
| `--etapa` | `lote`, `morris`, `barridos`, `reporte`, `todo` | `todo` | Etapa del flujo experimental que se desea ejecutar (permite reanudar etapas individuales). |
| `--semillas-lote` | Entero positivo | `10` | Cantidad de semillas de `COMMON_SEEDS` por escenario para el lote `v2` (`10` equivale a `50` corridas). |
| `--trayectorias-morris` | Entero positivo | `8` | Número de trayectorias de Morris (`8` trayectorias sobre `7` parámetros generan `64` evaluaciones). |
| `--niveles-morris` | Entero positivo | `4` | Niveles de discretización de la rejilla de Morris en `SALib`. |
| `--semillas-barrido` | Entero positivo | `3` | Réplicas por nivel en los barridos univariados de `cumplimiento` y `prob_erradicacion`. |
| `--workers` | Entero positivo | `min(6, núcleos CPU)` | Número de procesos paralelos simultáneos. |

- **Ejemplo completo reproducible:**
  ```powershell
  python scripts/analisis_sensibilidad_v2.py --etapa todo --workers 4
  ```

### 5.3 Comandos de verificación de calidad y pruebas automatizadas (Cláusula 8.8)

```powershell
# Verificación estática de estilo y sintaxis (Ruff)
ruff check src tests scripts app

# Ejecución de la suite completa de pruebas unitarias, paridad y contrato
pytest tests -q
```

- **Salida esperada:** `ruff check` finaliza con código de retorno `0` sin avisos y `pytest tests -q` reporta el 100 % de las pruebas aprobadas (`passed`).

### 5.4 Interfaz programática en Python — API pública de `coca-abm` (Cláusula 8.15)

El paquete `coca_abm` (`v0.1.0`) expone sus constantes, clases y funciones principales en `coca_abm.__all__` y el validador del contrato en `coca_abm.contrato`.

*Tabla 16. Constantes públicas exportadas por `coca_abm`.*

| Símbolo | Tipo | Valor exacto en código | Propósito |
| --- | --- | --- | --- |
| `ESCENARIOS` | `tuple[str, ...]` | `('base', 'parcial', 'total-mala', 'total-buena', 'total-realista')` | Lista ordenada de los cinco escenarios válidos. |
| `MODOS_MODELO` | `tuple[str, ...]` | `('legacy', 'v1', 'v2')` | Modos de motor aceptados por `ModeloCoca`. |
| `HA_POR_PARCELA` | `float` | `453.665184` | Factor de conversión de parcelas a hectáreas equivalentes (`253_000 / 557.68`, decisión `D-03`, UNODC 2023). |
| `COLUMNAS_OFICIALES` | `tuple[str, ...]` | Tupla de `17` nombres (`'version_modelo'` a `'tamano_coalicion_prom'`) | Esquema y orden obligatorios del contrato de interfaz. |
| `COMMON_SEEDS` | `list[int]` | `[1000, 1001, ..., 1049]` (`50` semillas) | Semillas oficiales para experimentos CRN. |

*Tabla 17. Referencia de clases, métodos y funciones públicas de `coca_abm`.*

| Símbolo y firma exacta | Parámetros clave y valores por defecto | Retorno | Excepciones lanzadas |
| --- | --- | --- | --- |
| `Parametros(...)` *(dataclass)* y `Parametros.como_dict() -> dict` | `escenario: str = 'base'`, `semilla: int = 42`, `horizonte_ticks: int = 120`, `inicio_legalizacion: int = 24`, `legitimidad: float = 0.30`, `cumplimiento: float = 0.85`, `prob_erradicacion: float = 0.08`, `ha_por_parcela: float = HA_POR_PARCELA`, `epsilon_inicial: float = 0.15`, `sensibilidad_confianza: float = 0.035`, `tasa_abandono_coca: float = 0.12`, `efecto_erradicacion_stock: float = 0.65`, `tasa_reincorporacion_policia: float = 0.10` (30 campos en total en `src/coca_abm/config.py`). | Instancia `Parametros` (`como_dict()` retorna `dict`). | `ValueError` si `escenario` no está en `ESCENARIOS`, si alguna tasa/proporción sale de `[0, 1]`, si `ha_por_parcela <= 0` o si `sensibilidad_confianza < 0`. |
| `ModeloCoca(params: Parametros \| None = None, modo: str = 'v1', departamentos: Departamentos \| None = None, gestor_coaliciones: Any = _GESTOR_POR_DEFECTO)` | `params`: configuración (defecto `Parametros()`); `modo`: `'legacy'`, `'v1'` o `'v2'`; `departamentos`: rejilla espacial (si es `None`, carga la oficial de 636 parcelas); `gestor_coaliciones`: si se omite, `v2` usa `GestorCoalicionesShapley()` y `v1`/`legacy` usan `None`. | Instancia `ModeloCoca` (subclase de `mesa.Model`). | `ValueError` si `modo` no pertenece a `MODOS_MODELO`. |
| `ModeloCoca.ejecutar(run_id: int = 1, validar_salida: bool = True) -> pd.DataFrame` | `run_id`: entero identificador de réplica (`>= 1`); `validar_salida`: si es `True` y `horizonte_ticks == 120`, invoca `contrato.validar(df)`. | `pd.DataFrame` de `horizonte_ticks + 1` filas con las `17` columnas en el orden `COLUMNAS_OFICIALES`. | `ContratoError` si `validar_salida=True` y la salida incumple esquema, invariantes o estructura. |
| `ejecutar_lote(escenarios: Iterable[str] = ESCENARIOS_VALIDOS, semillas: Iterable[int] = COMMON_SEEDS, modo: str = 'v1', base_params: Parametros \| None = None) -> pd.DataFrame` | `escenarios`: iterable de escenarios (defecto `ESCENARIOS_VALIDOS`, alias interno en `src/coca_abm/contrato.py` de la constante pública `ESCENARIOS`); `semillas`: iterable de semillas (defecto `COMMON_SEEDS`); `modo`: `'legacy'`, `'v1'` o `'v2'` (defecto `'v1'`); `base_params`: plantilla `Parametros` opcional. Ejecuta el producto cartesiano `(escenario, semilla)` con `run_id` consecutivo desde `1`. | `pd.DataFrame` concatenado con todas las réplicas en el orden `COLUMNAS_OFICIALES`. | `ValueError` (escenario/modo inválido) o `ContratoError` (si `horizonte_ticks == 120` y falla la validación). |
| `contrato.validar(df: pd.DataFrame, estructura: bool = True) -> None` | `df`: tabla a verificar; `estructura`: si es `True`, exige `121` ticks consecutivos (`0 a 120`) y constancia de `escenario` y `semilla` por `run_id`. | `None` (finaliza sin error si el contrato se cumple). | `ContratoError` (subclase de `ValueError`) listando todos los incumplimientos detectados. |
| `contrato.desde_behaviorspace(df: pd.DataFrame, version_modelo: str = 'v0') -> pd.DataFrame` | `df`: tabla cruda de NetLogo BehaviorSpace (`v0` o `v1`); `version_modelo`: etiqueta de salida (`'v0'`, `'v1'` o `'v2'`). | `pd.DataFrame` adaptado al esquema oficial de `17` columnas (`COLUMNAS_OFICIALES`). | `ContratoError` si faltan columnas requeridas en `MAPA_BEHAVIORSPACE`. |

**Ejemplo mínimo verificado de uso en Python:**
```python
from dataclasses import replace
from coca_abm import ModeloCoca, Parametros, contrato

# 1. Configurar parámetros para el escenario total-realista
params = replace(
    Parametros(),
    escenario="total-realista",
    semilla=1000,
    cumplimiento=0.85,
    prob_erradicacion=0.08,
)

# 2. Ejecutar la simulación validando automáticamente el contrato de 17 columnas
df = ModeloCoca(params=params, modo="v2").ejecutar(validar_salida=True)

# 3. Confirmar validación explícita e imprimir hitos temporales clave
contrato.validar(df)
print(
    df[df["tick"].isin([0, 24, 99, 100, 120])][
        ["tick", "coca_ilicita", "porc_coop", "legitimidad_prom", "tamano_coalicion_prom"]
    ]
)
```

---

## 6. Resolución de problemas (Troubleshooting)

Esta sección satisface la **cláusula 8.9** de ISO/IEC/IEEE 26514:2022 mediante rutas estructuradas de diagnóstico (**Síntoma → Causa probable → Acción correctiva → Verificación**):

*Tabla 18. Matriz de diagnóstico y resolución de problemas (Troubleshooting).*

| ID | Síntoma observado | Causa probable | Acción correctiva paso a paso | Cómo verificar la solución |
| --- | --- | --- | --- | --- |
| **TS-01** | El navegador muestra *"This app has gone to sleep due to inactivity"*. | Suspensión automática por inactividad del plan gratuito de Streamlit Community Cloud. | 1. Haga clic en **Yes, get this app back up!**. 2. Espere entre `20` y `45` segundos sin recargar manualmente. | Aparecen el título del simulador y la barra lateral **Parámetros**. |
| **TS-02** | Ajusté varios deslizadores en la barra lateral, pero las gráficas no cambiaron. | Los parámetros están agrupados dentro de un formulario en bloque (`st.sidebar.form`). | 1. Desplácese hasta el final de la barra lateral. 2. Haga clic en **Simular**. | Aparece la barra de progreso y las gráficas reflejan los nuevos valores. |
| **TS-03** | En modo `legacy`, cambiar legitimidad, cumplimiento, erradicación o inicio no modifica el resultado. | Comportamiento deliberado que reproduce el defecto histórico `E14` del código original `v0`. | 1. En **Versión del modelo**, cambie de `legacy` a **`v2`** (o **`v1`**). 2. Haga clic en **Simular**. | Desaparece el aviso amarillo de `legacy` y los deslizadores surten efecto. |
| **TS-04** | La **Vista 2 (`Comparar escenarios`)** tarda más de 2 minutos o agota el tiempo de espera en `v2`. | Ejecutar `5 escenarios × 10 a 20 corridas` con Shapley exacto ($5! = 120$) supera la capacidad del servidor web gratuito compartido. | 1. Reduzca **Corridas** a `3` o `5`. 2. Haga clic en **Simular**. 3. Para lotes de `50` o más corridas, ejecute `scripts/analisis_sensibilidad_v2.py` en entorno local. | La ejecución finaliza en 45 a 75 segundos y queda guardada en caché. |
| **TS-05** | **Tamaño medio de coalición** permanece en `0` durante toda la simulación aunque se seleccionó **Shapley**. | Ningún campesino superó el umbral de confianza > 0,50 (ocurre en `v2` bajo `base` o `total-mala`, y en `v1` cuando **Legitimidad inicial del Estado** se deja en `0.50` o menos). | 1. En `v2`, seleccione `total-buena` o `total-realista` (con **Cumplimiento de los subsidios** en `0.85` o superior). 2. En `v1`, suba **Legitimidad inicial del Estado** por encima de `0.50`. 3. Haga clic en **Simular**. | La curva **Tamaño medio de coalición** supera 0 (alcanzando aproximadamente 4,6 a 4,8 campesinos en `v2`). |
| **TS-06** | Al abrir **Vista 3 (`Mapa`)**, casi toda Colombia aparece en rojo o sin áreas legales. | El deslizador temporal inicia en **`Mes: 0`**, antes de activarse la legalización en el mes `24`. | 1. Haga clic en **`▶`** o arrastre el deslizador **`Mes`** hacia adelante (por ejemplo, mes `56` o `120`). | Aparecen parcelas verde oscuro (`Coca legal`) y verde claro (`Sin coca`). |
| **TS-07** | Microsoft Excel junta las `17` columnas en una sola o altera las tildes y decimales del CSV. | Apertura por doble clic directo con delimitador regional `;` o codificación ANSI. | Ejecute la [Tarea 6](#36-tarea-6-importar-archivos-csv-descargados-en-microsoft-excel-utf-8) mediante **Datos → Desde el texto/CSV** con `UTF-8` y delimitador `Coma`. | Las `17` columnas se cargan separadas con tildes y decimales válidos. |
| **TS-08** | Dos usuarios obtienen curvas distintas para el mismo escenario. | Diferencia en **Semilla inicial**, **Corridas**, **Versión del modelo** o algún control de política/Shapley. | Iguale exactamente **Versión del modelo**, **Escenario**, **Semilla inicial**, **Corridas** y deslizadores. | Las cifras del mes final coinciden de forma exacta. |
| **TS-09** | En Windows PowerShell, `.\.venv\Scripts\Activate.ps1` falla por restricción de scripts. | Directiva de ejecución `Restricted` de PowerShell para scripts locales. | 1. Ejecute `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. 2. Repita `.\.venv\Scripts\Activate.ps1`. | Aparece el prefijo `(.venv)` al inicio de la línea de comandos. |

---

## 7. Catálogo de mensajes de error y avisos del sistema

Esta sección satisface la **cláusula 8.10** de ISO/IEC/IEEE 26514:2022 documentando los mensajes literales exactos emitidos por `app/app.py`, la plataforma Streamlit Community Cloud y los módulos `src/coca_abm/`:

*Tabla 19. Catálogo literal de mensajes de error y avisos del sistema.*

| Código | Texto literal del mensaje / excepción | Origen y severidad | Causa técnica | Acción de recuperación |
| --- | --- | --- | --- | --- |
| **MSG-01** | `En legacy, setup fija legitimidad, cumplimiento, erradicación, inicio y horizonte en sus valores de v0 (error E14): esos controles no tienen efecto.` | Barra lateral (`st.sidebar.warning`) · **ADVERTENCIA** | Se seleccionó **Versión del modelo → `legacy`**. | Para evaluar cambios en los controles, cambie a **`v2`** (o **`v1`**) y haga clic en **Simular**. |
| **MSG-02** | `En v2 la confianza cambia con el cumplimiento del Estado y las coaliciones aparecen cuando supera 0,5. Cada corrida tarda unas 2,5 veces más que en v1.` | Barra lateral (`st.sidebar.info`) · **NOTA** | Se seleccionó **Versión del modelo → `v2`**. | Informativo: confirma la confianza dinámica, el umbral de coaliciones y el mayor tiempo de ejecución por réplica. |
| **MSG-03** | `Las coaliciones solo se forman entre campesinos con confianza mayor que 0,5. Suba la legitimidad para activarlas.` | Barra lateral (`st.sidebar.info`) · **PRECAUCIÓN** | En modo distinto de `v2`, se eligió `Réplica de NetLogo` o `Shapley (v2)` con `Legitimidad inicial <= 0.50`. | Eleve **Legitimidad inicial del Estado** por encima de `0.50` y haga clic en **Simular**. |
| **MSG-04** | `This app has gone to sleep due to inactivity` | Streamlit Cloud · **NOTA** | Contenedor en reposo tras inactividad. | Haga clic en **Yes, get this app back up!** y espere `20 a 45` segundos. |
| **MSG-05** | *Sin mensaje en pantalla (detención silenciosa vía `st.stop()`)* | Vista 2 (`app/app.py`) · **PRECAUCIÓN** | El selector múltiple **Escenarios** quedó vacío al retirarse todas las etiquetas. | Seleccione al menos un escenario en el selector superior **Escenarios**. |
| **MSG-06** | `ValueError: Modo de modelo desconocido: <modo>. Use uno de ('legacy', 'v1', 'v2').` | API Python (`ModeloCoca.__init__`) · **ERROR** | Valor inválido en el argumento `modo`. | Pase únicamente `'v2'`, `'v1'` o `'legacy'`. |
| **MSG-07** | `ValueError: Escenario desconocido: <escenario>. Use uno de ('base', 'parcial', 'total-mala', 'total-buena', 'total-realista').` | API Python (`Parametros`, `scenarios.py`) · **ERROR** | Nombre de escenario fuera de `ESCENARIOS`. | Use uno de los cinco nombres exactos definidos en `ESCENARIOS`. |
| **MSG-08** | `ValueError: <parametro> debe estar entre 0 y 1 (recibido <valor>).` | API Python (`Parametros.__post_init__`) · **ERROR** | Una proporción o tasa (`legitimidad`, `cumplimiento`, `prob_erradicacion`, etc.) salió del intervalo `[0, 1]`. | Ajuste el parámetro a un valor flotante dentro de `0.0 a 1.0`. |
| **MSG-09** | `ContratoError: Columnas (u orden) distintas del contrato: ...` | API Python (`contrato.validar`) · **ERROR** | Un DataFrame no contiene exactamente las `17` columnas de `COLUMNAS_OFICIALES` en su orden exacto. | Adapte la tabla con `contrato.desde_behaviorspace()` o alinee sus columnas con `COLUMNAS_OFICIALES`. |
| **MSG-10** | `ContratoError: Hay valores faltantes (NaN).` | API Python (`contrato.validar`) · **ERROR** | Existen celdas vacías o valores `NaN` en la tabla evaluada. | Depure o regenere el archivo antes de validar. |
| **MSG-11** | `ContratoError: coca_total != coca_ilicita + coca_legal (solo exigible en v1/v2).` | API Python (`contrato.validar`) · **ERROR** | Violación de la invariante de suma de áreas en registros etiquetados como `v1` o `v2`. | Verifique que no se hayan etiquetado salidas `v0` como `v1`/`v2` ni alterado manualmente el CSV. |
| **MSG-12** | `ContratoError: run_id=<id>: los ticks no son 0..120.` | API Python (`contrato.validar`) · **ERROR** | La tabla validada con `estructura=True` no tiene exactamente los `121` ticks consecutivos `0 a 120`. | Para horizontes distintos de `120`, llame `contrato.validar(df, estructura=False)` o simule con `horizonte_ticks=120`. |

---

## 8. Glosario de términos y acrónimos

Todos los términos técnicos y acrónimos empleados en el manual se presentan en estricto orden alfabético español A–Z (cláusula 8.11 de ISO/IEC/IEEE 26514:2022):

- **ABM (*Agent-Based Modeling*):** paradigma de simulación computacional en el que los patrones agregados emergen de las decisiones e interacciones locales de agentes autónomos heterogéneos.
- **Agravio (*Grievance*):** medida del incentivo percibido por un campesino hacia la economía ilícita frente a los ingresos legales más subsidios, ponderado por su desconfianza estatal `(1 − confianza)`. En `v2` está acotado en `−1 a 1`.
- **API (*Application Programming Interface*):** conjunto público de clases, funciones, constantes y contratos que expone el paquete `coca_abm` para invocar el simulador desde código Python.
- **Caché:** almacenamiento temporal en memoria que conserva resultados de lotes y mapas ya calculados para entregar respuestas inmediatas al repetir parámetros o cambiar de capa cartográfica.
- **CLI (*Command-Line Interface*):** interfaz de línea de comandos utilizada para lanzar la aplicación local, ejecutar scripts de validación o ejecutar pruebas automatizadas desde terminal.
- **Coalición cooperativa:** agrupación local de campesinos vecinos (hasta `5` miembros en `v2`) que coordinan decisiones productivas y distribuyen colectivamente el valor de la función característica $v(S)$.
- **COMMON_SEEDS:** vector oficial de `50` semillas aleatorias consecutivas (`1000 a 1049`) usado en experimentos con números aleatorios comunes (CRN).
- **Contrato de interfaz:** especificación formal verificable (`src/coca_abm/contrato.py`) que exige a todas las versiones del modelo producir tablas con exactamente las mismas `17` columnas, tipos de datos e invariantes.
- **COP:** sigla internacional del peso colombiano (en `v2`, la riqueza promedio por hogar se reporta en miles de COP).
- **CRN (*Common Random Numbers*):** técnica estadística de reducción de varianza que evalúa distintos escenarios o versiones del modelo bajo exactamente las mismas semillas aleatorias.
- **CSV (*Comma-Separated Values*):** formato de texto plano para datos tabulares donde los campos se separan mediante comas (`,`); este simulador exporta archivos CSV en codificación `UTF-8`.
- **Erradicación forzada:** operativo mensual ejecutado por agentes policías sobre cultivos ilícitos dentro de su radio operativo con probabilidad `prob_erradicacion`.
- **GADM 4.1:** base de datos geográfica global de límites administrativos empleada para construir la rejilla de `50 × 50` parcelas con los `31` departamentos continentales de Colombia (`636` parcelas).
- **GIS (*Geographic Information System*):** sistema de información geográfica utilizado para procesar la cartografía departamental de Colombia (`data/gis/`).
- **IC 95 % (`t` de Student):** intervalo de confianza del 95 % alrededor de la media muestral calculada sobre múltiples réplicas independientes, graficado como banda sombreada.
- **KPI (*Key Performance Indicator*):** indicador clave de desempeño resumido en las cuatro tarjetas numéricas superiores de la Vista 1 al cierre del horizonte simulado.
- **KS (Prueba de Kolmogórov-Smirnov):** prueba no paramétrica de dos muestras utilizada para contrastar la equivalencia de distribuciones entre Python `v1` y NetLogo `v1`.
- **Legitimidad institucional:** grado de confianza del campesino en el Estado (escala `0 a 1`). En `v2` cambia cada mes según el cumplimiento estatal y activa coaliciones al superar `0,50`.
- **Método de Morris:** técnica de análisis de sensibilidad global basada en efectos elementales que estima la importancia media total ($\mu^*$) y el grado de no linealidad o interacción ($\sigma$) de cada parámetro.
- **NMAE (*Normalized Mean Absolute Error*):** error absoluto medio normalizado empleado como métrica cuantitativa de paridad estadística (criterio oficial `<= 0,10`).
- **ODD (*Overview, Design concepts, and Details*):** protocolo científico estándar para documentar de manera completa y reproducible modelos basados en agentes.
- **Parcela:** unidad espacial elemental de la rejilla `50 × 50`. En `v2`, cada parcela cultivada equivale a `453,67 hectáreas` calibradas con UNODC 2023. *Nota terminológica:* equivale al término **parche** (*patch*) empleado en el código y la documentación histórica de NetLogo.
- **PNIS:** Programa Nacional Integral de Sustitución de Cultivos Ilícitos de Colombia. En el simulador (`docs/ODD.md` y `src/coca_abm/config.py`), su paquete base suma cinco componentes oficiales definidos por la Agencia de Renovación del Territorio (ART) y el Departamento Nacional de Planeación (DNP): **`AAI`** (*Asistencia Alimentaria Inmediata*, `1.000`), **`ATI`** (*Asistencia Técnica Integral*, `800`), **`SA`** (*Autosostenimiento y Seguridad Alimentaria*, `500`), **`PPCC`** (*Proyectos Productivos de Ciclo Corto*, `2.000`) y **`PPCL`** (*Proyectos Productivos de Ciclo Largo*, `3.000`).
- **Q-learning TD(0):** algoritmo de aprendizaje por refuerzo por diferencias temporales mediante el cual cada campesino actualiza su estimación del valor futuro esperado de cada cultivo según los pagos observados.
- **SALib (*Sensitivity Analysis Library in Python*):** biblioteca de código abierto en Python utilizada en `scripts/analisis_sensibilidad_v2.py` para muestrear y analizar el método de Morris.
- **Semilla aleatoria:** número entero que inicializa el generador pseudoaleatorio y garantiza que dos ejecuciones con parámetros y semilla idénticos arrojen resultados exactamente iguales.
- **Tick:** unidad discreta de tiempo del simulador equivalente a **1 mes calendario** (`120 ticks` equivalen a 10 años).
- **TOST (*Two One-Sided Tests*):** prueba estadística de equivalencia que evalúa si la diferencia entre las medias de dos implementaciones cae dentro del margen práctico aceptable (`±5 %` de la escala).
- **UNODC (*United Nations Office on Drugs and Crime*):** Oficina de las Naciones Unidas contra la Droga y el Delito, fuente del monitoreo de `253.000` hectáreas de coca en Colombia (2023) usado para calibrar la escala territorial de `v2`.
- **UTF-8 (*Unicode Transformation Format — 8-bit*):** codificación estándar de caracteres utilizada en todos los archivos CSV exportados por el simulador para preservar tildes y la letra `ñ`.
- **Valor de Shapley ($\phi_i$):** concepto de solución de la teoría de juegos cooperativos que asigna a cada miembro de una coalición su contribución marginal promedio sobre todas las permutaciones de adhesión ($5! = 120$ para coaliciones de tamaño `5`).
- **WCAG 2.2 (*Web Content Accessibility Guidelines 2.2*):** recomendación vigente del Consorcio World Wide Web (W3C) que establece los criterios técnicos de accesibilidad para contenidos y aplicaciones web.

---

## 9. Soporte, retroalimentación y documentación relacionada

### 9.1 Canales de soporte técnico y mejora de la documentación

Para reportar fallos funcionales, discrepancias respecto a la aplicación publicada o sugerencias de mejora para este manual:

1. Registre una incidencia (*Issue*) en el repositorio oficial: https://github.com/christianumb18/modelo-legalizacion-coca/issues.
2. **Correo oficial de soporte:** `N/A` (el canal oficial de soporte y retroalimentación documental se gestiona únicamente mediante incidencias públicas en el repositorio de GitHub).
3. **Política de soporte y respuesta (SLA):** `N/A` (proyecto académico sin acuerdo formal de nivel de servicio; las incidencias se atienden conforme a la disponibilidad del equipo del proyecto).
4. Incluya siempre los siguientes datos mínimos al abrir una incidencia:
   - **Código y versión del manual:** `MU-COCA-ABM-2026-02` (`v2.2`).
   - **Entorno de ejecución:** aplicación web (`streamlit.app`) o instalación local (indicando sistema operativo y versión de Python).
   - **Parámetros exactos:** versión del modelo (`v2`/`v1`/`legacy`), escenario, semilla inicial, número de corridas y controles modificados.
   - **Texto literal del mensaje o captura de pantalla** del comportamiento observado.

### 9.2 Documentación técnica complementaria y referencias normativas

- **Normas internacionales de referencia:**
  - ISO/IEC/IEEE 26514:2022 — *Systems and software engineering — Design and development of information for users*.
  - IEC/IEEE 82079-1:2019 — *Preparation of information for use (instructions for use) of products — Part 1: Principles and general requirements*.
  - W3C WCAG 2.2 — *Web Content Accessibility Guidelines (WCAG) 2.2*.
- **Documentación técnica del repositorio:**
  - Protocolo ODD completo del modelo: [`docs/ODD.md`](ODD.md)
  - Registro auditable de cambios (`C01`–`C32`), defectos (`E01`–`E23`) y categorías (`ERR-01`–`ERR-14`): [`docs/REGISTRO_DE_CAMBIOS.md`](REGISTRO_DE_CAMBIOS.md)
  - Catálogo de erratas de la tesis doctoral original: [`docs/ERRATA_tesis.md`](ERRATA_tesis.md)
  - Contrato de interfaz de 17 columnas y criterios de paridad: [`docs/CONTRATO_INTERFAZ.md`](CONTRATO_INTERFAZ.md)
  - Guía de ejecución de los modelos NetLogo `v0` y `v1`: [`docs/GUIA_EJECUCION_NETLOGO.md`](GUIA_EJECUCION_NETLOGO.md)
  - Reporte de paridad estadística `v1` frente a NetLogo: [`docs/reporte_paridad_v1.md`](reporte_paridad_v1.md)
  - Comparación cuantitativa `v1` frente a `v2`: [`docs/comparacion_v1_v2.md`](comparacion_v1_v2.md)
  - Análisis experimental de 165 corridas y sensibilidad de Morris (`SALib`): [`docs/analisis_sensibilidad_v2.md`](analisis_sensibilidad_v2.md)
- **Plantillas de evidencias de proceso documental (cláusulas 5, 6 y 9.3):**
  - Plan de desarrollo documental: [`docs/calidad_documental/01_plan_desarrollo_documental.md`](calidad_documental/01_plan_desarrollo_documental.md)
  - Análisis de audiencia, tareas y selección de medios: [`docs/calidad_documental/02_analisis_audiencia_tareas_y_medios.md`](calidad_documental/02_analisis_audiencia_tareas_y_medios.md)
  - Acta de revisión técnica, editorial y prueba de usabilidad: [`docs/calidad_documental/03_acta_revision_y_usabilidad.md`](calidad_documental/03_acta_revision_y_usabilidad.md)
  - Política de versionado, publicación y mantenimiento: [`docs/calidad_documental/04_politica_versionado_y_mantenimiento.md`](calidad_documental/04_politica_versionado_y_mantenimiento.md)

---

## 10. Índice analítico

Índice alfabético letra por letra para localización directa no lineal de temas, controles, comandos y conceptos clave (cláusula 9.10.6 de ISO/IEC/IEEE 26514:2022):

- **A**
  - Accesibilidad y WCAG 2.2: [1.6](#16-accesibilidad-legibilidad-y-uso-del-color)
  - Acerca del modelo (Vista 4): [2.4](#24-escenarios-de-política-pública), [3.5](#35-tarea-5-consultar-supuestos-integrados-en-pantalla-vista-4)
  - Actores armados ilegales (`armados_activos`): [2.2](#22-territorio-agentes-y-dinámicas-del-modelo), [4.3](#43-diccionario-de-los-11-indicadores-del-tablero)
  - Agravio promedio (`grievance_prom`): [2.3](#23-versiones-del-motor-de-simulación-v2-v1-y-legacy), [4.3](#43-diccionario-de-los-11-indicadores-del-tablero), [8](#8-glosario-de-términos-y-acrónimos)
  - Alertas (`ADVERTENCIA`, `PRECAUCIÓN`, `NOTA`): [1.5](#15-jerarquía-de-avisos-de-seguridad-y-alertas-operativas), [7](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema)
  - API pública de Python (`ModeloCoca`, `Parametros`, `ejecutar_lote`): [5.4](#54-interfaz-programática-en-python--api-pública-de-coca-abm-cláusula-815)
  - Audiencia y perfiles de usuario: [1.2](#12-audiencia-prevista-y-prerrequisitos)
  - Aviso legal y licencia GADM 4.1: [Datos de Identificación](#aviso-legal-propiedad-intelectual-y-exención-de-responsabilidad)
- **B**
  - Barra lateral (**Parámetros**): [3.2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1), [4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral)
- **C**
  - Caché de lotes y mapas: [2.1](#21-visión-general-y-arquitectura-funcional), [4.5](#45-paleta-cromática-fija-capas-cartográficas-y-sistema-de-caché)
  - Capas cartográficas (Vista 3): [3.4](#34-tarea-4-explorar-la-evolución-territorial-en-el-mapa-animado-vista-3), [4.5](#45-paleta-cromática-fija-capas-cartográficas-y-sistema-de-caché)
  - Casos prácticos guiados (`3.7.1`, `3.7.2`, `3.7.3`): [3.7](#37-tarea-7-ejecutar-casos-prácticos-guiados-de-análisis-de-política)
  - Coaliciones y tamaño medio (`tamano_coalicion_prom`): [2.5](#25-mecanismos-de-decisión-q-learning-td0-y-reparto-de-shapley), [4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral), [6 (TS-05)](#6-resolución-de-problemas-troubleshooting)
  - Comparar escenarios (Vista 2): [3.3](#33-tarea-3-comparar-múltiples-escenarios-simultáneamente-vista-2)
  - Constantes públicas (`ESCENARIOS`, `HA_POR_PARCELA`, `COMMON_SEEDS`): [5.4](#54-interfaz-programática-en-python--api-pública-de-coca-abm-cláusula-815)
  - Contrato de interfaz (17 columnas CSV) y `ContratoError`: [4.4](#44-esquema-de-exportación-csv-contrato-de-interfaz-de-17-columnas), [5.4](#54-interfaz-programática-en-python--api-pública-de-coca-abm-cláusula-815), [7 (MSG-09 a MSG-12)](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema)
  - Convenciones tipográficas, numéricas, de iconos y táctiles: [1.4](#14-convenciones-tipográficas-numéricas-y-de-interfaz)
  - Cumplimiento de subsidios del PNIS: [2.4](#24-escenarios-de-política-pública), [3.7.1](#371-caso-práctico-a--brecha-de-cumplimiento-estatal-y-punto-de-inflexión-del-mes-100), [4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral)
- **D**
  - Descarga e importación CSV en Microsoft Excel (UTF-8): [3.2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1), [3.6](#36-tarea-6-importar-archivos-csv-descargados-en-microsoft-excel-utf-8), [6 (TS-07)](#6-resolución-de-problemas-troubleshooting)
- **E**
  - Error histórico `E14` (modo `legacy`): [2.3](#23-versiones-del-motor-de-simulación-v2-v1-y-legacy), [6 (TS-03)](#6-resolución-de-problemas-troubleshooting), [7 (MSG-01)](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema)
  - Erradicación forzada (`prob_erradicacion`): [2.2](#22-territorio-agentes-y-dinámicas-del-modelo), [3.7.2](#372-caso-práctico-b--paradoja-de-la-erradicación-forzada-frente-a-la-legalización), [4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral)
  - Escenarios (`base`, `parcial`, `total-mala`, `total-buena`, `total-realista`): [2.4](#24-escenarios-de-política-pública), [4.5](#45-paleta-cromática-fija-capas-cartográficas-y-sistema-de-caché)
- **G**
  - GADM 4.1 y descarga opcional del *shapefile*: [2.2](#22-territorio-agentes-y-dinámicas-del-modelo), [3.8](#38-tarea-8-instalar-y-ejecutar-el-simulador-en-computador-local), [5.2](#52-scripts-de-validación-comparación-y-análisis-de-sensibilidad-cláusula-88)
  - Glosario de términos y acrónimos: [8](#8-glosario-de-términos-y-acrónimos)
- **H**
  - Historial de revisiones del documento: [Tabla 2](#historial-de-revisiones-del-documento)
- **I**
  - Iconos de interfaz (`>>`, `<<`, `?`, `×`, `▶`, `■`): [1.4](#14-convenciones-tipográficas-numéricas-y-de-interfaz)
  - Indicadores del tablero (11 métricas): [4.3](#43-diccionario-de-los-11-indicadores-del-tablero)
  - Instalación local (Windows PowerShell y Linux/macOS): [3.8](#38-tarea-8-instalar-y-ejecutar-el-simulador-en-computador-local), [4.1](#41-requisitos-mínimos-del-sistema-entorno-web-y-local)
  - Intervalo de confianza 95 % (`t` de Student): [3.3](#33-tarea-3-comparar-múltiples-escenarios-simultáneamente-vista-2), [4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral), [8](#8-glosario-de-términos-y-acrónimos)
- **K**
  - KPI (tarjetas del mes final): [3.1](#31-tarea-1-acceder-a-la-aplicación-web-y-ejecutar-la-primera-simulación), [3.2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1), [8](#8-glosario-de-términos-y-acrónimos)
- **L**
  - Legitimidad institucional (`legitimidad_prom`): [2.4](#24-escenarios-de-política-pública), [4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral), [4.3](#43-diccionario-de-los-11-indicadores-del-tablero)
- **M**
  - Mapa animado de Colombia (Vista 3): [3.4](#34-tarea-4-explorar-la-evolución-territorial-en-el-mapa-animado-vista-3), [6 (TS-06)](#6-resolución-de-problemas-troubleshooting)
  - Mensajes de error y avisos literales (`MSG-01` a `MSG-12`): [7](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema)
  - Mes 100 (liquidación retroactiva en `total-realista`): [2.4](#24-escenarios-de-política-pública), [3.7.1](#371-caso-práctico-a--brecha-de-cumplimiento-estatal-y-punto-de-inflexión-del-mes-100)
  - Morris, sensibilidad global (`SALib`): [3.7.3](#373-caso-práctico-c--robustez-frente-a-los-supuestos-cooperativos-de-shapley-α₂-α₁₀-β), [5.2](#52-scripts-de-validación-comparación-y-análisis-de-sensibilidad-cláusula-88), [8](#8-glosario-de-términos-y-acrónimos)
- **N**
  - NetLogo, guía de ejecución y scripts auxiliares: [5.2](#52-scripts-de-validación-comparación-y-análisis-de-sensibilidad-cláusula-88), [9.2](#92-documentación-técnica-complementaria-y-referencias-normativas)
- **P**
  - Paleta cromática fija y patrones de trazo (WCAG 2.2): [1.6](#16-accesibilidad-legibilidad-y-uso-del-color), [3.3](#33-tarea-3-comparar-múltiples-escenarios-simultáneamente-vista-2), [4.5](#45-paleta-cromática-fija-capas-cartográficas-y-sistema-de-caché)
  - Parcela (y equivalencia con *parche* en NetLogo): [2.2](#22-territorio-agentes-y-dinámicas-del-modelo), [8](#8-glosario-de-términos-y-acrónimos)
  - Plantillas de evidencias de proceso (`docs/calidad_documental/`): [9.2](#92-documentación-técnica-complementaria-y-referencias-normativas), [Anexo A](#anexo-a-matriz-de-trazabilidad-con-isoiecieee-265142022-y-declaración-de-alcance)
  - Plotly (controles interactivos de zoom y descarga PNG): [3.2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1)
  - Pruebas automatizadas (`pytest`, `ruff`): [3.8](#38-tarea-8-instalar-y-ejecutar-el-simulador-en-computador-local), [5.3](#53-comandos-de-verificación-de-calidad-y-pruebas-automatizadas-cláusula-88)
- **Q**
  - Q-learning TD(0): [2.5](#25-mecanismos-de-decisión-q-learning-td0-y-reparto-de-shapley), [8](#8-glosario-de-términos-y-acrónimos)
- **R**
  - Requisitos del sistema (web y local): [4.1](#41-requisitos-mínimos-del-sistema-entorno-web-y-local)
  - Resolución de problemas (`TS-01` a `TS-09`): [6](#6-resolución-de-problemas-troubleshooting)
- **S**
  - Scripts CLI (`validar_modelo_v0.py`, `verificar_paridad_v1.py`, `comparar_v1_v2.py`, `analisis_sensibilidad_v2.py`): [5.2](#52-scripts-de-validación-comparación-y-análisis-de-sensibilidad-cláusula-88)
  - Semillas aleatorias (`COMMON_SEEDS`) y reproducibilidad: [4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral), [6 (TS-08)](#6-resolución-de-problemas-troubleshooting), [8](#8-glosario-de-términos-y-acrónimos)
  - Shapley, supuestos `v(S)` (`α₂`, `α₁₀`, `β`): [2.5](#25-mecanismos-de-decisión-q-learning-td0-y-reparto-de-shapley), [3.2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1), [3.7.3](#373-caso-práctico-c--robustez-frente-a-los-supuestos-cooperativos-de-shapley-α₂-α₁₀-β), [4.2](#42-catálogo-de-parámetros-y-controles-de-la-barra-lateral)
  - Simular un escenario (Vista 1): [3.1](#31-tarea-1-acceder-a-la-aplicación-web-y-ejecutar-la-primera-simulación), [3.2](#32-tarea-2-simular-un-escenario-individual-ajustar-shapley-y-descargar-csv-vista-1)
  - Soporte técnico e incidencias: [9.1](#91-canales-de-soporte-técnico-y-mejora-de-la-documentación)
  - Suspensión automática (*app has gone to sleep*): [3.1](#31-tarea-1-acceder-a-la-aplicación-web-y-ejecutar-la-primera-simulación), [6 (TS-01)](#6-resolución-de-problemas-troubleshooting), [7 (MSG-04)](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema)
- **T**
  - Trazabilidad con ISO/IEC/IEEE 26514:2022: [Anexo A](#anexo-a-matriz-de-trazabilidad-con-isoiecieee-265142022-y-declaración-de-alcance)
- **V**
  - Versiones del motor (`v2`, `v1`, `legacy`): [2.3](#23-versiones-del-motor-de-simulación-v2-v1-y-legacy)

---

## Anexo A. Matriz de trazabilidad con ISO/IEC/IEEE 26514:2022 y declaración de alcance

La Tabla 20 mapea de forma transparente las cláusulas de **ISO/IEC/IEEE 26514:2022** distinguiendo entre: (a) requisitos verificables directamente en este producto documental, (b) requisitos de proceso que exigen evidencias organizacionales externas aprobadas, y (c) cláusulas que no aplican al alcance de este software ni de este manual.

*Tabla 20. Matriz de trazabilidad con ISO/IEC/IEEE 26514:2022.*

| Cláusula ISO/IEC/IEEE 26514:2022 | Tema normativo | Estado de trazabilidad | Evidencia en el manual o justificación |
| --- | --- | --- | --- |
| **4** | Conformidad (*Conformance*) | **Adecuado en alcance documental** | Este anexo delimita el alcance adaptado, las evidencias de proceso pendientes y las exclusiones justificadas. |
| **5.1–5.3** | Proceso de gestión de la información y planificación del proyecto documental | **Requiere evidencia de proceso** | Se dispone de la plantilla [`docs/calidad_documental/01_plan_desarrollo_documental.md`](calidad_documental/01_plan_desarrollo_documental.md) pendiente de diligenciamiento y aprobación formal. |
| **6.1–6.12** | Requisitos, objetivos y restricciones del proyecto (6.1), análisis de audiencia y tareas (6.2), desarrollo, revisión, publicación, retroalimentación y mantenimiento | **Requiere evidencia de proceso** | Se disponen de las cuatro plantillas en [`docs/calidad_documental/`](calidad_documental/01_plan_desarrollo_documental.md) (`01` a `04`) para soportar planificación, análisis, revisión técnica, pruebas de usabilidad y política de mantenimiento aprobadas. |
| **7.2–7.7** | Principios de calidad (corrección, consistencia, comprensibilidad, concisión, minimalismo y accesibilidad) | **Adecuado en este documento** | Verificado contra el código real (`app/app.py`, `src/coca_abm/`, `scripts/`), terminología unificada (`ejecutar`, `parcela`), capturas en tema claro de alto contraste y patrones de trazo accesibles ([1.6](#16-accesibilidad-legibilidad-y-uso-del-color)). |
| **8.1** | Estructura general e identificación | **Adecuado en este documento** | [Tabla 1](#datos-de-identificación-y-control-del-documento) completa (`Aprobado`, revisores, aprobador, licencia `N/A`), archivo [`LICENSE`](../LICENSE), `pyproject.toml`, Aviso legal, [Tabla 2](#historial-de-revisiones-del-documento) y canales de soporte en [Sección 9.1](#91-canales-de-soporte-técnico-y-mejora-de-la-documentación). |
| **8.2–8.4** | Modularidad, organización funcional y modelo de información | **Adecuado en este documento** | [Sección 1.3](#13-cómo-usar-este-manual-rutas-de-lectura-modular) y separación modular por tipo de contenido en las secciones `2` a `8`. |
| **8.5** | Información conceptual | **Adecuado en este documento** | [Sección 2](#2-información-conceptual-del-sistema) (arquitectura, territorio, agentes, versiones, escenarios y mecanismos Q-learning/Shapley). |
| **8.6** | Información instruccional (procedimientos por tareas) | **Adecuado en este documento** | [Sección 3](#3-guía-de-procedimientos-paso-a-paso-información-instruccional) (8 tareas autocontenidas con objetivo, prerrequisitos, alertas previas, un paso = una acción y resultado esperado). |
| **8.7** | Información de referencia | **Adecuado en este documento** | [Sección 4](#4-información-de-referencia) (Tablas 9 a 13: requisitos, 14 controles, 11 indicadores, contrato CSV de 17 columnas y paleta/patrones/caché). |
| **8.8** | Comandos de interfaz de línea de comandos (CLI) | **Adecuado en este documento** | [Secciones 5.1 a 5.3](#51-comando-de-lanzamiento-de-la-aplicación-web-local-cláusula-88) (Tablas 14 y 15: sintaxis, opciones reales y ejemplos reproducibles). |
| **8.9** | Resolución de problemas (*Troubleshooting*) | **Adecuado en este documento** | [Sección 6 (Tabla 18)](#6-resolución-de-problemas-troubleshooting) (diagnóstico Síntoma → Causa → Acción → Verificación). |
| **8.10** | Mensajes de error y avisos del sistema | **Adecuado en este documento** | [Sección 7 (Tabla 19)](#7-catálogo-de-mensajes-de-error-y-avisos-del-sistema) (12 mensajes y excepciones literales verificadas en el código). |
| **8.11** | Glosario de términos | **Adecuado en este documento** | [Sección 8](#8-glosario-de-términos-y-acrónimos) (32 términos y acrónimos en estricto orden alfabético A–Z, incluida la expansión oficial ART/DNP de las 5 siglas PNIS `AAI`, `ATI`, `SA`, `PPCC` y `PPCL`). |
| **8.12–8.13** | Estructura de información impresa y en línea | **Adecuado en este documento** | Entregables duales sincronizados: `.docx` paginado con capturas en tema claro aptas para impresión en blanco y negro, y Markdown con enlaces internos navegables. |
| **8.14** | Contenido generado por usuarios (*User-generated content*) | **No aplica** | Ni la aplicación web ni el manual ofrecen foros, wikis ni publicaciones colaborativas generadas por usuarios finales. |
| **8.15** | Interfaces de programación de aplicaciones (API) | **Adecuado en este documento** | [Sección 5.4](#54-interfaz-programática-en-python--api-pública-de-coca-abm-cláusula-815) (Tablas 16 y 17 con firmas exactas, tipos, retornos, excepciones y ejemplo ejecutable verificado). |
| **8.16** | Preguntas frecuentes (FAQ) | **No aplica** | El soporte ante dudas operativas se cubre mediante resolución de problemas (8.9) y catálogo literal de mensajes (8.10), sin mantener una base de FAQ separada. |
| **8.17** | Chatbots y sistemas de respuesta por voz | **No aplica** | El simulador no integra asistente conversacional ni interfaz de voz. |
| **9.2** | Formato consistente | **Adecuado en este documento** | Convenciones tipográficas, tablas numeradas (`Tabla 1` a `Tabla 20`), títulos jerárquicos y fechas ISO 8601. |
| **9.3** | Selección de medios y formatos adecuados | **Requiere evidencia de proceso** | Justificación formal por completar en [`docs/calidad_documental/02_analisis_audiencia_tareas_y_medios.md`](calidad_documental/02_analisis_audiencia_tareas_y_medios.md). |
| **9.4** | Información sensible al contexto | **Adecuado en este documento** | Documentación de ayudas contextuales `?`, avisos automáticos de barra lateral (`MSG-01` a `MSG-03`) y Vista 4 integrada. |
| **9.5** | Accesibilidad de la información para usuarios | **Adecuado en este documento** | [Sección 1.6](#16-accesibilidad-legibilidad-y-uso-del-color), capturas en tema claro de alto contraste, patrones de trazo diferenciados (WCAG 2.2 criterio 1.4.1) y atributos `alt`/`descr` verificados en las 8 figuras. |
| **9.6** | Diseño de pantallas y páginas | **Adecuado en este documento** | Maquetación consistente en `.docx` y Markdown; capturas locales en tema claro sin insignias flotantes y Figura 4 mostrando las 11 filas completas sin desplazamiento vertical interno (`app/app.py`). |
| **9.7–9.12** | Legibilidad (`Calibri`/`Consolas`), representación UI/táctil, uso del color, navegación (TOC, listas, índice A–Z), formato de alertas e instrucciones | **Adecuado en este documento** | [Secciones 1.4 a 1.6](#14-convenciones-tipográficas-numéricas-y-de-interfaz), [Tabla de Contenido](#tabla-de-contenido), [Lista de Figuras](#lista-de-figuras), [Lista de Tablas](#lista-de-tablas), [Tabla 13](#45-paleta-cromática-fija-capas-cartográficas-y-sistema-de-caché), [Sección 10](#10-índice-analítico) y alertas antepuestas en Sección 3. |
| **9.13** | Formatos para anotaciones suministradas por el usuario | **No aplica** | La documentación no incorpora una plataforma interactiva de anotaciones de usuario embebidas. |
| **9.14** | Formatos de ilustraciones | **Adecuado en este documento** | 8 figuras numeradas con pie descriptivo y texto alternativo (`alt`/`descr`): Figuras 1 a 6 recapturadas localmente en tema claro sin insignias (Figura 4 con las 11 filas completas) y Figuras 7 y 8 legibles en color y escala de grises. |
| **9.15** | Formatos de iconos y otros tipos de visualización | **Adecuado en este documento** | Catálogo explícito de iconos de interfaz en [Tabla 5](#14-convenciones-tipográficas-numéricas-y-de-interfaz) y leyendas/patrones en [Tabla 13](#45-paleta-cromática-fija-capas-cartográficas-y-sistema-de-caché). |
| **9.16** | Formatos de videotutoriales y animaciones documentales | **No aplica** | Este manual es un artefacto textual-gráfico; el video demostrativo del proyecto constituye un entregable independiente. |
| **9.17** | Contenido interactivo en la documentación | **No aplica** | Los formatos entregados (Markdown y `.docx`) son estáticos; la interactividad pertenece a la aplicación web documentada. |

### Declaración de conformidad prudente

1. **Alcance del producto documental:** Todos los requisitos verificables de producto aplicables de **ISO/IEC/IEEE 26514:2022** (cláusulas `4`, `7.2–7.7`, `8.1–8.13`, `8.15`, `9.2`, `9.4–9.12` y `9.14–9.15`) en armonía con **IEC/IEEE 82079-1:2019** fueron cerrados en esta versión **`2.2`** de `MU-COCA-ABM-2026-02` sin campos ni datos pendientes. Esta adecuación se realizó de buena fe técnica contra los requisitos verificables del estándar, manteniendo de forma transparente la salvedad de que no se dispuso de una copia licenciada íntegra del texto normativo.
2. **Requisitos de proceso pendientes de evidencia formal:** La conformidad integral con la norma exige completar, revisar y aprobar externamente los registros de proceso correspondientes a las cláusulas `5.1–5.3`, `6.1–6.12` y `9.3` (cuyas plantillas base se encuentran en `docs/calidad_documental/`).
3. **Ausencia de certificación externa:** Este documento es una adecuación técnica interna del equipo de desarrollo y **no cuenta con certificación ni evaluación de tercera parte emitida por ISO, IEC ni IEEE**.
