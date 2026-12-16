# Política de Versionado, Publicación y Mantenimiento Documental

> **Propósito de esta plantilla:** Establecer los procedimientos de control de configuración, publicación, retroalimentación de usuarios, mantenimiento continuo y retiro de versiones obsoletas de la información para usuarios, como evidencia de proceso para las **cláusulas 6.6, 6.7, 6.9, 6.10, 6.11 y 6.12** de **ISO/IEC/IEEE 26514:2022**.

---

## 1. Control del documento

| Campo | Valor |
| --- | --- |
| **Código de evidencia** | `EV-DOC-04` |
| **Documento gobernado** | `MU-COCA-ABM-2026-02` — Manual de Usuario (`coca-abm`) |
| **Cláusulas que sustenta** | ISO/IEC/IEEE 26514:2022 — Cláusulas 6.6, 6.7, 6.9, 6.10, 6.11 y 6.12 |
| **Fecha de vigencia** | `[PENDIENTE: AAAA-MM-DD]` |
| **Responsable de configuración** | `[PENDIENTE: nombre completo y rol]` |
| **Aprobador institucional** | `[PENDIENTE: nombre completo y cargo]` |

---

## 2. Esquema de versionado y control de cambios (Cláusulas 6.6 y 6.7)

- **Identificador único del manual:** `MU-COCA-ABM-2026-02`.
- **Convención de numeración (`MAYOR.MENOR`):**
  - Incremento **MAYOR** (`X.0`): cambios estructurales de arquitectura documental, adición de nuevas vistas/modos del software o actualización de norma aplicable.
  - Incremento **MENOR** (`X.Y`): correcciones técnicas, actualización de capturas, aclaraciones de procedimientos, glosario o mensajes del sistema sin cambio de arquitectura.
- **Sincronización con el código fuente:** todo *Pull Request* que modifique controles de `app/app.py`, el contrato de `src/coca_abm/contrato.py` o argumentos CLI de `scripts/` debe evaluar y actualizar en la misma iteración `docs/MANUAL_DE_USUARIO.md` y regenerar `docs/Manual_de_Usuario_Simulador_Coca_Colombia.docx`.
- **Respaldo de fuentes y generador:** `[PENDIENTE: definir ubicación definitiva versionada del script generador .docx dentro del repositorio y política de etiquetado Git]`.

---

## 3. Procedimiento de publicación y distribución (Cláusula 6.9)

1. Confirmar el cierre de hallazgos críticos y mayores en `03_acta_revision_y_usabilidad.md`.
2. Actualizar versión y fecha ISO 8601 (`AAAA-MM-DD`) en la Tabla 1 y Tabla 2 del manual.
3. Regenerar `docs/Manual_de_Usuario_Simulador_Coca_Colombia.docx` desde la fuente Markdown y ejecutar la verificación automática de enlaces, XML y textos alternativos (`descr`).
4. Publicar mediante *Pull Request* revisado hacia la rama `main` de https://github.com/christianumb18/modelo-legalizacion-coca.
5. Distribuir la copia aprobada a los canales institucionales definidos: `[PENDIENTE: aula virtual / repositorio institucional UMB / entrega formal]`.

---

## 4. Gestión de retroalimentación y soporte al usuario (Cláusulas 6.10 y 6.11)

- **Canal técnico principal:** https://github.com/christianumb18/modelo-legalizacion-coca/issues
- **Correo institucional de soporte y retroalimentación:** `[PENDIENTE: correo oficial del equipo o facultad]`
- **Tiempo objetivo de respuesta inicial (SLA):** `[PENDIENTE: p. ej. 5 días hábiles durante vigencia académica]`
- **Clasificación de incidencias documentales:**
  - *Prioridad alta:* error factual que induce mala interpretación analítica o impide completar una tarea.
  - *Prioridad media:* captura desactualizada, parámetro menor desfasado o falta de claridad en un paso.
  - *Prioridad baja:* mejoras tipográficas, sugerencias de casos prácticos adicionales o ampliación del glosario.

---

## 5. Revisión periódica y archivo de versiones obsoletas (Cláusula 6.12)

- **Frecuencia de revisión programada:** `[PENDIENTE: p. ej. al cierre de cada semestre académico o con cada nueva versión menor del paquete coca-abm]`.
- **Política de archivo y retiro:** las versiones anteriores quedan trazadas en el historial de Git y se identifican explícitamente en la Tabla 2 (Historial de revisiones) para evitar el uso accidental de manuales obsoletos.
- **Horizonte de mantenimiento del proyecto:** `[PENDIENTE: definir periodo de soporte activo tras la finalización de Práctica Empresarial II]`.

---

## 6. Registro de aprobación

| Rol | Nombre completo | Fecha (`AAAA-MM-DD`) | Firma / Aprobación |
| --- | --- | --- | --- |
| Elaboró | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` |
| Aprobó | `[PENDIENTE]` | `[PENDIENTE]` | `[PENDIENTE]` |
