# Guía de ejecución del modelo v0

## 1. Preparar la carpeta

1. Instale **NetLogo 6.4.0** (ccl.northwestern.edu/netlogo). Las extensiones que usa el modelo (gis, csv, table, profiler, rnd, matrix) vienen incluidas.
2. Descargue el shapefile ejecutando `python scripts/descargar_shapefile.py` desde la raíz del repositorio. Deja los cinco archivos `gadm41_COL_1.*` en `netlogo/`, junto al modelo. Para descargarlo a mano, ver `data/gis/README.md`.
3. Abra `netlogo/Legalizacion_Coca_Colombia_v0.nlogo` con NetLogo 6.4.0.
4. Use una carpeta local con permisos de escritura, no una carpeta en solo lectura. Cada corrida crea un CSV.

Si el shapefile no carga, el Centro de Comandos muestra "GIS falló: usando fallback rectangular" y el modelo sigue con un mundo de 41 × 41 parches. Es el comportamiento esperado.

## 2. Prueba manual (verificación del objetivo 1)

Para cada escenario: elija el escenario, deje `semilla` en 42, pulse **setup** y luego **go**. La corrida termina sola en el tick 120.

| Escenario | Termina en el tick 120 sin errores | Observaciones |
| --- | --- | --- |
| base | ☐ | |
| parcial | ☐ | |
| total-mala | ☐ | |
| total-buena | ☐ | |
| total-realista | ☐ | |

**Comportamientos esperados en v0** (vienen de los errores pendientes del registro, no de la reconstrucción):

- **parcial** se comporta casi igual que **base**, porque el departamento se borra (E01) y no se legaliza ningún parche.
- En los escenarios **total-***, la coca ilícita cae a 0 en el tick 24 y la cooperación sube al 100 % (E05).
- **total-buena** y **total-realista** dan resultados idénticos con la misma semilla (E04).
- La legitimidad promedio se mantiene en 0,30 (E02).
- Las transiciones acumuladas siempre valen 0 (E17) y la riqueza promedio termina negativa en los escenarios totales (E18).
- Los valores no tienen por qué coincidir con los de la tesis. La referencia es el código entregado.

## 3. Corridas de referencia (BehaviorSpace)

1. Herramientas → **BehaviorSpace**.
2. Primero ejecute **prueba_rapida_5x2** (10 corridas) para medir cuánto tarda cada una. Con el shapefile real tardó unos 28 s por corrida con 2 hilos, así que las 150 corridas pueden tomar entre 30 y 70 minutos según los núcleos del equipo.
3. Luego ejecute **referencia_5x30** (150 corridas: 5 escenarios × semillas 1 a 30).
4. En la ventana de ejecución marque **Table output**, desmarque *Spreadsheet output* y use tantas corridas en paralelo como núcleos tenga el equipo.
5. Desmarque *Update view* y *Update plots and monitors* para que corra más rápido.
6. Guarde el archivo como `referencia_v0_5x30.csv`. Es la entrada para la validación del modelo en Python. La versión ya generada está en `data/referencia/`.

Indicadores registrados en cada tick: coca ilícita, coca legal, coca total, % de cooperación, legitimidad promedio, agravio (grievance) promedio, armados activos, riqueza promedio, transiciones acumuladas, erradicaciones del tick, violencia promedio y presencia ilícita promedio.

Además, cada corrida escribe su propio CSV (`<escenario>_<número de corrida>_data.csv`), igual que el modelo original.

También se puede correr sin abrir NetLogo, desde una terminal en la carpeta de instalación:

```
NetLogo_Console --headless --model "Legalizacion_Coca_Colombia_v0.nlogo" --experiment referencia_5x30 --table referencia_v0_5x30.csv --threads 4
```

## 4. Si algo falla

| Síntoma | Causa probable | Qué hacer |
| --- | --- | --- |
| Error al abrir el archivo | Versión de NetLogo distinta | Use NetLogo 6.4.0 |
| "Nothing named X has been defined" | Falta un control de la interfaz | Reportarlo con el nombre de la variable |
| Error de GIS al hacer setup | Shapefile incompleto o en otra carpeta | Verifique los cinco archivos. Si persiste, el respaldo rectangular permite seguir |
| "No se pudo crear el archivo CSV" | Carpeta sin permisos de escritura | Mueva el modelo a una carpeta local |

Cualquier ajuste adicional al código se agrega como una nueva fila en `REGISTRO_DE_CAMBIOS.md`.
