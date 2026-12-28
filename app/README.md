# Aplicación web

Tablero en Streamlit para configurar el modelo, correr los escenarios y compararlos.

Publicada en https://modelo-legalizacion-coca-colombia.streamlit.app/

## Correr en local

```bash
pip install -e ".[app]"
streamlit run app/app.py
```

Se abre en http://localhost:8501.

## Vistas y experiencia de usuario

La aplicación utiliza un tema claro editorial de alto contraste WCAG 2.2 AA (`.streamlit/config.toml`), cabecera *Hero* con chips de estado en tiempo real, guía colapsable de inicio rápido en 3 pasos y **navegación horizontal superior** entre sus cuatro vistas:

- **Simular escenario:** 4 tarjetas KPI del mes final, interpretación ejecutiva determinista de los resultados, 4 pestañas temáticas que cubren los 11 indicadores con líneas verticales de hitos (`m24` y `m100`), exportación CSV/JSON y vista previa de datos en meses hito.
- **Comparar escenarios:** 3 tarjetas de hallazgos comparativos al cierre, curvas superpuestas con color fijo y patrón de trazo único por escenario (WCAG 2.2) agrupadas en pestañas, y tabla completa de 11 filas × 5 escenarios (media ± IC 95 %).
- **Mapa territorial:** selector horizontal de 4 capas, leyenda accesible Okabe-Ito integrada, barra de 4 KPI territoriales, mapa animado 50 × 50 con tooltip departamental y tabla de departamentos con mayor cultivo al cierre.
- **Acerca del modelo:** documentación integrada organizada en 3 pestañas (*Escenarios y política*, *Versiones y metodología* y *Reproducibilidad y docs*).

### Modo claro / Modo oscuro (WCAG 2.2 AA)

El botón **Modo oscuro** / **Modo claro**, a la derecha de la navegación superior, alterna el tema en 1 clic y sin límite (`claro → oscuro → claro…`). Es solo presentación (`st.session_state["tema_ui"]`): no cambia `llave_lote()`, no vuelve a simular, no altera los CSV/JSON exportados y se conserva al pulsar **Restablecer valores**, aplicar un preset, cambiar de vista o cargar un JSON.

- Los tokens de ambos temas viven en `TEMAS_UI` (`src/coca_abm/tablero.py`) y alimentan el CSS, las gráficas Plotly y el mapa animado (fondos, ejes, `hoverlabel`, hitos, `colorbar`, botones ▶/■ y deslizador).
- Contraste verificado en `tests/test_tablero.py`: textos ≥ 4,5:1 y las 5 series de escenario ≥ 3,0:1 en ambos temas (en oscuro se usan variantes luminosas de la misma paleta, conservando los patrones de trazo).
- Las tablas (vista previa, mes 120 y departamentos) son tablas HTML accesibles que siguen el tema activo, en lugar de `st.dataframe` (que se pinta en `<canvas>` con el tema inicial).

## Parámetros (divulgación progresiva)

La aplicación abre por defecto en versión **`v2`** (`MODO_POR_DEFECTO = "v2"`, carga instantánea
desde `app/precalculado/lote_v2.csv.gz`). La barra lateral separa lo esencial de lo avanzado:

- **Acceso inmediato (arriba):** **Presets demostrativos de país en 1 clic** (Colombia 2023 UNODC, Escenario reducido 150.000 ha y Alta presión armada), las 4 palancas principales (**Escenario**, **Legitimidad**, **Cumplimiento**, **Erradicación**), el selector **Departamentos de parcial** (31 departamentos continentales con resumen en vivo de parcelas/% del territorio y atajos **Base (2)** y **5 enclaves**) y los botones **Simular** y **Restablecer valores**.
- **Cinco bloques avanzados cerrados por defecto (con contador de cambios):** **Opciones de simulación y versión** (`v2`/`v1`/`legacy`, corridas, semilla, mes de inicio y horizonte), **Territorio y población** (campesinos, policías, grupos armados, visión y hectáreas de referencia nacional en `v2`), **Precios, impuesto y subsidios PNIS** (`AAI`/`ATI`/`SA`/`PPCC`/`PPCL`), **Dinámica y aprendizaje** (entorno + ajustes exclusivos de `v2`) y **Juegos cooperativos (Shapley)** (`mecanismo`, `α₂`, `α₁₀`, `β`).
- **Trazabilidad JSON:** bloque **Guardar / cargar escenario (JSON)** validado (`coca-abm-config-v1`, límite 100 KB, UTF-8 con o sin BOM, versión de esquema, versión del paquete, marca UTC y huella SHA-256).

Los parámetros se aplican con el botón **Simular**. Los resultados quedan en caché LRU protegida con
bloqueo de hilos (`@st.cache_resource`, `MAX_LOTES = 20`), reutilizando además subconjuntos de las 5
semillas precalculadas; los CSV descargados (`utf-8-sig`) asignan `run_id` consecutivo conforme a
`coca_abm.contrato.validar()`.

## Publicación en Streamlit Community Cloud

La app se publica desde la rama `main`; cada cambio que entra a `main` la actualiza sola.

1. Entrar a https://share.streamlit.io con la cuenta de GitHub dueña del repositorio (`christianumb18`) y autorizar el acceso. Streamlit exige permisos de administrador, y en un repositorio personal solo los tiene el dueño.
2. **Create app** › **Deploy a public app from GitHub**: repositorio `christianumb18/modelo-legalizacion-coca`, rama `main`, archivo principal `app/app.py`.
3. En **Advanced settings**, elegir **Python 3.12**.
4. **Deploy**. La primera instalación tarda unos minutos.

Cómo está preparada:

- `app/requirements.txt` tiene solo lo que la app importa. Streamlit Cloud lo usa en lugar de `pyproject.toml`. El paquete `coca_abm` se carga desde `src/` (ver el inicio de `app.py`), así que no se instalan geopandas, rasterio ni SALib.
- `app/precalculado/` trae ya corridos los 5 escenarios × 5 semillas (1000–1004) con la configuración inicial de cada versión. Lo que el visitante ve al abrir sale de ahí al instante; cualquier otra configuración se calcula en el momento.
- El número de procesos en paralelo sale del límite de CPU del contenedor (`procesos_disponibles` en `tablero.py`). Se puede fijar con el secreto o variable de entorno `COCA_PROCESOS`.

Si cambia el comportamiento del modelo, hay que regenerar los resultados guardados:

```bash
python scripts/precalcular_app.py
```

La prueba `test_precalculados_coinciden_con_el_modelo` falla si quedaron desactualizados.

## Organización

`app/app.py` solo tiene la interfaz. La lógica (corridas en paralelo, intervalos de confianza, mapas por mes y formato de números) está en `src/coca_abm/tablero.py` y se prueba en `tests/test_tablero.py`.

En Windows, las corridas en paralelo crean procesos que vuelven a importar `app.py`; por eso la aplicación está dentro de `main()` con la guarda `if __name__ == "__main__"`.
