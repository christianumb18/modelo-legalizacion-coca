# Análisis de Audiencia, Tareas y Selección de Medios

> **Propósito de esta plantilla:** Documentar el análisis formal de los usuarios objetivo, sus tareas críticas y la justificación de los medios y formatos seleccionados para entregar la información, como evidencia de proceso para las **cláusulas 6.2 y 9.3** de **ISO/IEC/IEEE 26514:2022**.

---

## 1. Control del documento

| Campo | Valor |
| --- | --- |
| **Código de evidencia** | `EV-DOC-02` |
| **Documento asociado** | `MU-COCA-ABM-2026-02` — Manual de Usuario (`coca-abm v0.1.0`) |
| **Cláusulas que sustenta** | ISO/IEC/IEEE 26514:2022 — Cláusulas 6.2 y 9.3 |
| **Fecha de elaboración** | `[PENDIENTE: AAAA-MM-DD]` |
| **Responsable** | `[PENDIENTE: nombre completo y rol]` |
| **Estado** | `[PENDIENTE: Borrador / Aprobado]` |

---

## 2. Análisis de perfiles de audiencia (Cláusula 6.2)

Complete con evidencia empírica o entrevistas a representantes reales de cada perfil:

| Perfil | Descripción del usuario | Nivel de dominio del dominio (política/ABM) | Nivel técnico (TI/Python) | Entorno de uso principal | Necesidades de accesibilidad identificadas | Fuente de validación |
| --- | --- | --- | --- | --- | --- | --- |
| **Perfil A — Usuario final web** | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Navegador escritorio / móvil | `[PENDIENTE]` | `[PENDIENTE: entrevista / encuesta]` |
| **Perfil B — Analista de datos** | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Navegador + Excel / Pandas | `[PENDIENTE]` | `[PENDIENTE]` |
| **Perfil C — Técnico / Desarrollador** | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Terminal local + Python | `[PENDIENTE]` | `[PENDIENTE]` |

---

## 3. Análisis de tareas de usuario (Cláusula 6.2)

| ID de tarea | Nombre de la tarea | Perfiles que la ejecutan | Frecuencia de uso | Criticidad (Alta / Media / Baja) | Conocimiento previo requerido | Riesgo operativo si falla | Sección del manual asociada |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `T-01` | Acceder a la app web y ejecutar primera simulación | A, B, C | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Sección 3.1 |
| `T-02` | Simular escenario individual, ajustar Shapley y descargar CSV | A, B | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Sección 3.2 |
| `T-03` | Comparar escenarios simultáneamente | A, B | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Sección 3.3 |
| `T-04` | Explorar el mapa animado de Colombia | A, B | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Sección 3.4 |
| `T-05` | Consultar supuestos integrados en pantalla | A, B, C | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Sección 3.5 |
| `T-06` | Importar CSV UTF-8 en Microsoft Excel | B | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Sección 3.6 |
| `T-07` | Ejecutar casos prácticos guiados | A, B | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Sección 3.7 |
| `T-08` | Instalar y ejecutar en local / scripts CLI / API | C | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` | Secciones 3.8 y 5 |

---

## 4. Selección y justificación de medios y formatos (Cláusula 9.3)

| Medio / Formato seleccionado | Audiencia principal | Justificación técnica y de usabilidad | Ventajas | Limitaciones y mitigación |
| --- | --- | --- | --- | --- |
| **Documento estructurado Word (`.docx`) / PDF** | Evaluadores institucionales, docentes, lectura fuera de línea | `[PENDIENTE: justificar requisitos de entrega académica/impresión]` | Paginación formal, encabezados, tablas e imágenes incrustadas. | `[PENDIENTE: p. ej. contraste en impresión monocroma de capturas en tema oscuro]` |
| **Markdown versionado en GitHub (`docs/MANUAL_DE_USUARIO.md`)** | Investigadores, desarrolladores y mantenimiento colaborativo | `[PENDIENTE: justificar control de versiones junto al código]` | Trazabilidad en Git, enlaces directos y búsqueda nativa. | Requiere conexión o visor Markdown local. |
| **Ayuda integrada en la interfaz (Vista 4 y tooltips `?`)** | Usuarios finales web en el punto de uso | `[PENDIENTE: justificar consulta inmediata sin salir de la app]` | Acceso contextual inmediato. | Alcance resumido; remite al manual completo. |

---

## 5. Aprobación del análisis

| Rol | Nombre completo | Fecha (`AAAA-MM-DD`) | Firma / Aprobación |
| --- | --- | --- | --- |
| Elaboró | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` |
| Aprobó | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` |
