# Modelo de legalización regulada de la coca en Colombia

Migración a Python, validación y análisis de datos de un modelo de simulación basada en agentes (ABM + teoría de juegos cooperativos + Q-learning) sobre la legalización regulada de la coca en Colombia. Incluye una aplicación web para ejecutar y comparar escenarios.

**Aplicación publicada:** https://modelo-legalizacion-coca-colombia.streamlit.app/

Práctica Empresarial II, Programa de Ingeniería de Software, Universidad Manuela Beltrán, 2026.

## Estado

| Componente | Estado |
| --- | --- |
| Modelo NetLogo reconstruido (v0) | Listo: corre los 5 escenarios, probado en NetLogo 6.4.0 |
| Modelo NetLogo corregido (v1) | Listo: `netlogo/Legalizacion_Coca_Colombia_v1.nlogo` |
| Datos de referencia | Listos: v0 (150 corridas) y v1 (250 corridas) en `data/referencia/` |
| Registro de cambios | En curso: `docs/REGISTRO_DE_CAMBIOS.md` |
| Documento ODD | Listo: `docs/ODD.md` |
| Modelo en Python (Mesa) | Listo en modos `legacy` (validado contra v0), `v1` (paridad con NetLogo v1) y `v2`: `src/coca_abm/` |
| Juego cooperativo (coaliciones, Shapley) | Listo: `src/coca_abm/cooperative.py` |
| Mejoras estructurales (v2) | Listo: C27–C31, comparación en `docs/comparacion_v1_v2.md` |
| Análisis en lote y sensibilidad de Morris | Listo: `docs/analisis_sensibilidad_v2.md` (C32) |
| Aplicación web | Publicada en Streamlit Community Cloud: https://modelo-legalizacion-coca-colombia.streamlit.app/ (código en `app/`) |

## Estructura

```
netlogo/            Modelos NetLogo v0 (código de la tesis) y v1 (corregido)
data/gis/           Shapefile de departamentos (no se versiona; ver scripts/)
data/referencia/    Corridas de referencia de v0 y v1 y rejilla de departamentos de NetLogo
docs/               Registro de cambios, ODD, contrato de interfaz, errata, validación y guía de NetLogo
src/coca_abm/       Modelo en Python (Mesa)
tests/              Pruebas automatizadas (pytest)
notebooks/          Análisis exploratorio y figuras
app/                Aplicación web
scripts/            Utilidades (descarga del shapefile, etc.)
```

## Primeros pasos

Requisitos: Python 3.12 o superior, Git y, para el modelo original, NetLogo 6.4.0.

```bash
git clone https://github.com/christianumb18/modelo-legalizacion-coca.git
cd modelo-legalizacion-coca
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
python scripts/descargar_shapefile.py   # descarga GADM 4.1 nivel 1 y lo copia a data/gis y netlogo/
pytest
```

El shapefile de GADM no se sube al repositorio porque su licencia no permite redistribuirlo. El script lo descarga de gadm.org. También se puede descargar a mano: ver `data/gis/README.md`.

## Versiones del modelo

| Versión | Qué es | Dónde |
| --- | --- | --- |
| v0 | El código entregado en la tesis, con los cambios mínimos para compilar, correr los cinco escenarios y ser reproducible. Conserva a propósito los errores de lógica del original | `netlogo/...v0.nlogo` y Python `modo="legacy"` |
| v1 | v0 con las correcciones de cableado acordadas en `docs/CONTRATO_INTERFAZ.md` | `netlogo/...v1.nlogo` y Python `modo="v1"` |
| v2 | Mejoras estructurales: decisión libre en zonas legalizadas, confianza dinámica, stocks según las decisiones, Q-learning individual, escalas monetarias y coaliciones con Shapley | Solo en Python, `modo="v2"` |

Cada cambio y cada error está documentado en `docs/REGISTRO_DE_CAMBIOS.md`. La guía para correr NetLogo está en `docs/GUIA_EJECUCION_NETLOGO.md`.

## Uso del modelo en Python

```python
from dataclasses import replace

from coca_abm import ModeloCoca, Parametros
from coca_abm.cooperative import GestorCoalicionesShapley

p = replace(Parametros(), escenario="total-realista", semilla=1000, legitimidad=0.6)
df = ModeloCoca(params=p, modo="v1", gestor_coaliciones=GestorCoalicionesShapley()).ejecutar()
print(df[df["tick"] == 120])
```

`ejecutar()` devuelve una fila por tick (0 a 120) con las 17 columnas del contrato de interfaz. `ejecutar_lote()` corre varios escenarios y semillas.

## Forma de trabajo

- **Ramas:** `main` siempre estable. Cada tarea va en su propia rama (`feature/entorno-espacial`, `fix/E01-departamento`) y entra a `main` por pull request revisado por el otro integrante.
- **Registro de cambios:** toda modificación al comportamiento del modelo agrega una fila en `docs/REGISTRO_DE_CAMBIOS.md` (qué, por qué, impacto en los escenarios y cómo se verificó), como pidió el supervisor.
- **Pruebas:** `pytest` debe pasar y `ruff check` debe quedar limpio antes de abrir un pull request.
- **Datos:** los resultados de corridas grandes no se suben, salvo los conjuntos de referencia acordados.

## Integrantes

| Integrante | Responsabilidades |
| --- | --- |
| Christian David Garzón Pinilla (I1) | Reconstrucción NetLogo, entorno espacial, juego cooperativo, aplicación web |
| Juan Camilo López (I2) | Documento ODD, agentes y reglas en Python, validación del modelo, análisis de datos |
