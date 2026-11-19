# Aplicación web

Tablero en Streamlit para configurar el modelo, correr los escenarios y compararlos.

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

Versión del modelo (v1 o legacy), escenario, número de corridas y semilla inicial, legitimidad, cumplimiento, probabilidad de erradicación, mes de inicio de la legalización, meses a simular, mecanismo de coaliciones (ninguno, réplica de NetLogo o Shapley) y los supuestos α₂, α₁₀ y β de v(S).

Los parámetros se aplican con el botón **Simular**. Los resultados quedan en caché: repetir una configuración ya corrida es inmediato.

## Organización

`app/app.py` solo tiene la interfaz. La lógica (corridas en paralelo, intervalos de confianza, mapas por mes y formato de números) está en `src/coca_abm/tablero.py` y se prueba en `tests/test_tablero.py`.

En Windows, las corridas en paralelo crean procesos que vuelven a importar `app.py`; por eso la aplicación está dentro de `main()` con la guarda `if __name__ == "__main__"`.
