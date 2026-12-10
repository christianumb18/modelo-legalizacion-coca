# Aplicación web

Tablero en Streamlit para configurar el modelo, correr los escenarios y compararlos.

Publicada en https://modelo-legalizacion-coca-colombia.streamlit.app/

## Correr en local

```bash
pip install -e ".[app]"
streamlit run app/app.py
```

Se abre en http://localhost:8501.

## Vistas

- **Simular un escenario:** indicadores del escenario elegido con su intervalo de confianza del 95 % sobre las corridas.
- **Comparar escenarios:** los escenarios elegidos superpuestos, un gráfico por indicador, y la tabla del último mes (media ± IC 95 %).
- **Mapa:** estado de la coca, violencia, presencia ilícita o campesinos ilícitos en cada parcela, animado mes a mes.
- **Acerca del modelo:** escenarios y versiones.

## Parámetros

Versión del modelo (v2, v1 o legacy), escenario, número de corridas y semilla inicial, legitimidad, cumplimiento, probabilidad de erradicación, mes de inicio de la legalización, meses a simular, mecanismo de coaliciones (según la versión, ninguno, réplica de NetLogo o Shapley) y los supuestos α₂, α₁₀ y β de v(S).

Los parámetros se aplican con el botón **Simular**. Los resultados quedan en caché: repetir una configuración ya corrida es inmediato.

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
