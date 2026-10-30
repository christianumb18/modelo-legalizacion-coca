# Modelo de legalización regulada de la coca en Colombia

Migración a Python, validación y análisis de datos de un modelo de simulación basada en agentes (ABM + teoría de juegos cooperativos + Q-learning) sobre la legalización regulada de la coca en Colombia. Incluye una aplicación web para ejecutar y comparar escenarios.

Práctica Empresarial II, Programa de Ingeniería de Software, Universidad Manuela Beltrán, 2026.

## Estado

| Componente | Estado |
| --- | --- |
| Modelo NetLogo reconstruido (v0) | Listo: corre los 5 escenarios, probado en NetLogo 6.4.0 |
| Datos de referencia (150 corridas) | Listos: `data/referencia/` |
| Registro de cambios | En curso: `docs/REGISTRO_DE_CAMBIOS.md` |
| Documento ODD | Listo: `docs/ODD.md` |
| Modelo en Python (Mesa) | Pendiente: `src/coca_abm/` |
| Aplicación web | Pendiente: `app/` |

## Estructura

```
netlogo/            Modelo NetLogo v0 reconstruido a partir del código de la tesis
data/gis/           Shapefile de departamentos (no se versiona; ver scripts/)
data/referencia/    Corridas de referencia del modelo v0 (5 escenarios x 30 semillas)
docs/               Registro de cambios, guía de NetLogo y documento ODD
src/coca_abm/       Modelo en Python (Mesa)
tests/              Pruebas automatizadas (pytest)
notebooks/          Análisis exploratorio y figuras
app/                Aplicación web
scripts/            Utilidades (descarga del shapefile, etc.)
```

## Primeros pasos

Requisitos: Python 3.12 o superior, Git y, para el modelo original, NetLogo 6.4.0.

```bash
git clone <url-del-repositorio>
cd modelo-legalizacion-coca
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
python scripts/descargar_shapefile.py   # descarga GADM 4.1 nivel 1 y lo copia a data/gis y netlogo/
pytest
```

El shapefile de GADM no se sube al repositorio porque su licencia no permite redistribuirlo. El script lo descarga de gadm.org. También se puede descargar a mano: ver `data/gis/README.md`.

## Modelo NetLogo v0

`netlogo/Legalizacion_Coca_Colombia_v0.nlogo` es el código entregado en la tesis, con los cambios mínimos para compilar, correr los cinco escenarios y ser reproducible. Los errores de lógica del original se conservan a propósito. Todo está documentado en `docs/REGISTRO_DE_CAMBIOS.md`, y la guía de ejecución está en `docs/GUIA_EJECUCION_NETLOGO.md`.

## Forma de trabajo

- **Ramas:** `main` siempre estable. Cada tarea va en su propia rama (`feature/entorno-espacial`, `fix/E01-departamento`) y entra a `main` por pull request revisado por el otro integrante.
- **Registro de cambios:** toda modificación al comportamiento del modelo agrega una fila en `docs/REGISTRO_DE_CAMBIOS.md` (qué, por qué, impacto en los escenarios y cómo se verificó), como pidió el supervisor.
- **Pruebas:** `pytest` debe pasar antes de abrir un pull request.
- **Datos:** los resultados de corridas grandes no se suben, salvo los conjuntos de referencia acordados.

## Integrantes

| Integrante | Responsabilidades |
| --- | --- |
| Christian David Garzón Pinilla (I1) | Reconstrucción NetLogo, entorno espacial, juego cooperativo, aplicación web |
| Juan Camilo López (I2) | Documento ODD, agentes y reglas en Python, validación del modelo, análisis de datos |
