# Revisión cuantitativa de `data/referencia/`

Reporte generado con `python scripts/auditar_referencia.py` a partir de las corridas de BehaviorSpace de `v0`.

## 1. Inventario

- Archivos de BehaviorSpace leídos: referencia_v0_5x30.csv
- Archivos omitidos (no son tablas de BehaviorSpace): resumen_referencia_v0.csv
- Corridas totales: **150**
- Ticks por corrida: [121] (tick 0 a 120)

| Escenario | Corridas | Semillas |
| --- | --- | --- |
| base | 30 | 1..30 (30 distintas) |
| parcial | 30 | 1..30 (30 distintas) |
| total-buena | 30 | 1..30 (30 distintas) |
| total-mala | 30 | 1..30 (30 distintas) |
| total-realista | 30 | 1..30 (30 distintas) |

## 2. Columnas frente al contrato de 17 columnas

- Columnas crudas en el archivo (17): `[run number]`, `escenario`, `semilla`, `exportar_imagenes?`, `[step]`, `total_coca_ilicita_area`, `total_coca_legal_area`, `total_coca_area`, `porcentaje_coop`, `legitimidad_promedio`, `grievance_promedio`, `num-armados-activos`, `riqueza_promedio`, `transiciones_acumuladas`, `erradicaciones_tick`, `mean [violencia_level] of patches`, `mean [presencia_ilicita] of patches`
- Columnas del archivo que NO pasan al contrato: `exportar_imagenes?`, `erradicaciones_tick`
- Columnas del contrato que NO existen en el archivo: `version_modelo`, `tamano_coalicion_prom` (`run_id` y `semilla` salen de `[run number]` y `semilla`).
- Esquema objetivo (17): `version_modelo`, `escenario`, `run_id`, `semilla`, `tick`, `coca_ilicita`, `coca_legal`, `coca_total`, `porc_coop`, `legitimidad_prom`, `grievance_prom`, `armados_activos`, `riqueza_prom`, `transiciones_acum`, `violencia_prom`, `presencia_ilicita_prom`, `tamano_coalicion_prom`

## 3. Variabilidad entre réplicas

| escenario | corridas | trayectorias_distintas | pares_tick_metrica_con_std_positiva | pares_tick_metrica_totales | clon_determinista |
| --- | --- | --- | --- | --- | --- |
| base | 30 | 30 | 1,080 | 1,452 | False |
| parcial | 30 | 30 | 1,080 | 1,452 | False |
| total-mala | 30 | 30 | 984 | 1,452 | False |
| total-buena | 30 | 30 | 984 | 1,452 | False |
| total-realista | 30 | 30 | 984 | 1,452 | False |

Desviación estándar entre réplicas (n = réplicas por escenario) en los ticks de auditoría:

**coca_ilicita**

| escenario | std t0 | std t24 | std t60 | std t100 | std t120 |
| --- | --- | --- | --- | --- | --- |
| base | 0 | 17.506 | 4.7755 | 1.0063 | 0.2537 |
| parcial | 0 | 17.506 | 4.7755 | 1.0063 | 0.2537 |
| total-mala | 0 | 17.506 | 0 | 0 | 0 |
| total-buena | 0 | 17.506 | 0 | 0 | 0 |
| total-realista | 0 | 17.506 | 0 | 0 | 0 |

**porc_coop**

| escenario | std t0 | std t24 | std t60 | std t100 | std t120 |
| --- | --- | --- | --- | --- | --- |
| base | 0 | 2.2541 | 2.3336 | 3.2968 | 2.2356 |
| parcial | 0 | 2.2541 | 2.6231 | 2.6222 | 2.2742 |
| total-mala | 0 | 2.2541 | 0 | 0 | 0 |
| total-buena | 0 | 2.2541 | 0 | 0 | 0 |
| total-realista | 0 | 2.2541 | 0 | 0 | 0 |

**legitimidad_prom**

| escenario | std t0 | std t24 | std t60 | std t100 | std t120 |
| --- | --- | --- | --- | --- | --- |
| base | 5.646e-17 | 1.129e-16 | 1.129e-16 | 1.129e-16 | 1.129e-16 |
| parcial | 5.646e-17 | 1.129e-16 | 1.129e-16 | 1.129e-16 | 1.129e-16 |
| total-mala | 5.646e-17 | 1.129e-16 | 1.129e-16 | 1.129e-16 | 1.129e-16 |
| total-buena | 5.646e-17 | 1.129e-16 | 1.129e-16 | 1.129e-16 | 1.129e-16 |
| total-realista | 5.646e-17 | 1.129e-16 | 1.129e-16 | 1.129e-16 | 1.129e-16 |

**armados_activos**

| escenario | std t0 | std t24 | std t60 | std t100 | std t120 |
| --- | --- | --- | --- | --- | --- |
| base | 0 | 0 | 0 | 0 | 0 |
| parcial | 0 | 0 | 0 | 0 | 0 |
| total-mala | 0 | 0 | 12.0916 | 6.9913 | 4.8874 |
| total-buena | 0 | 0 | 12.0916 | 6.9913 | 4.8874 |
| total-realista | 0 | 0 | 12.0916 | 6.9913 | 4.8874 |

**riqueza_prom**

| escenario | std t0 | std t24 | std t60 | std t100 | std t120 |
| --- | --- | --- | --- | --- | --- |
| base | 0 | 7.813e+05 | 3.434e+07 | 2.959e+08 | 5.517e+08 |
| parcial | 0 | 7.813e+05 | 3.332e+07 | 2.099e+08 | 4.217e+08 |
| total-mala | 0 | 7.813e+05 | 4.126e+07 | 5.131e+08 | 8.434e+08 |
| total-buena | 0 | 7.813e+05 | 3.47e+07 | 4.734e+08 | 7.986e+08 |
| total-realista | 0 | 7.813e+05 | 3.47e+07 | 4.734e+08 | 7.986e+08 |

**transiciones_acum**

| escenario | std t0 | std t24 | std t60 | std t100 | std t120 |
| --- | --- | --- | --- | --- | --- |
| base | 0 | 0 | 0 | 0 | 0 |
| parcial | 0 | 0 | 0 | 0 | 0 |
| total-mala | 0 | 0 | 0 | 0 | 0 |
| total-buena | 0 | 0 | 0 | 0 | 0 |
| total-realista | 0 | 0 | 0 | 0 | 0 |

La tabla completa (std, mínimo, máximo, IQR y media) está en `docs/auditoria_150_corridas.csv`, sección `varianza`.

## 4. Colapso entre escenarios

`max_abs_dif_medias`: máximo en el tiempo de |media A - media B|. `max_abs_dif_pareada`: máximo en el tiempo y entre semillas de |A - B| con la misma semilla.

| escenario | contraparte | metrica | n | max_abs_dif_medias | max_abs_dif_pareada | trayectorias_identicas |
| --- | --- | --- | --- | --- | --- | --- |
| base | parcial | coca_ilicita | 30 | 0 | 0 | True |
| base | parcial | coca_legal | 30 | 0 | 0 | True |
| base | parcial | coca_total | 30 | 2.91e-10 | 1.804e-09 | False |
| base | parcial | porc_coop | 30 | 1.8779 | 14.5875 | False |
| base | parcial | legitimidad_prom | 30 | 0 | 0 | True |
| base | parcial | grievance_prom | 30 | 329.6895 | 2,591.3362 | False |
| base | parcial | armados_activos | 30 | 0 | 0 | True |
| base | parcial | riqueza_prom | 30 | 9.928e+07 | 1.698e+09 | False |
| base | parcial | transiciones_acum | 30 | 0 | 0 | True |
| base | parcial | violencia_prom | 30 | 0.0042 | 0.0328 | False |
| base | parcial | presencia_ilicita_prom | 30 | 5.551e-16 | 1.998e-15 | False |
| base | parcial | erradicaciones_tick | 30 | 1.1333 | 10 | False |
| total-buena | total-mala | coca_ilicita | 30 | 0 | 0 | True |
| total-buena | total-mala | coca_legal | 30 | 0 | 0 | True |
| total-buena | total-mala | coca_total | 30 | 0 | 0 | True |
| total-buena | total-mala | porc_coop | 30 | 0 | 0 | True |
| total-buena | total-mala | legitimidad_prom | 30 | 0 | 0 | True |
| total-buena | total-mala | grievance_prom | 30 | 2.044e+05 | 2.044e+05 | False |
| total-buena | total-mala | armados_activos | 30 | 0 | 0 | True |
| total-buena | total-mala | riqueza_prom | 30 | 1.517e+08 | 3.586e+08 | False |
| total-buena | total-mala | transiciones_acum | 30 | 0 | 0 | True |
| total-buena | total-mala | violencia_prom | 30 | 0 | 0 | True |
| total-buena | total-mala | presencia_ilicita_prom | 30 | 0 | 0 | True |
| total-buena | total-mala | erradicaciones_tick | 30 | 0 | 0 | True |
| total-buena | total-realista | coca_ilicita | 30 | 0 | 0 | True |
| total-buena | total-realista | coca_legal | 30 | 0 | 0 | True |
| total-buena | total-realista | coca_total | 30 | 0 | 0 | True |
| total-buena | total-realista | porc_coop | 30 | 0 | 0 | True |
| total-buena | total-realista | legitimidad_prom | 30 | 0 | 0 | True |
| total-buena | total-realista | grievance_prom | 30 | 0 | 0 | True |
| total-buena | total-realista | armados_activos | 30 | 0 | 0 | True |
| total-buena | total-realista | riqueza_prom | 30 | 0 | 0 | True |
| total-buena | total-realista | transiciones_acum | 30 | 0 | 0 | True |
| total-buena | total-realista | violencia_prom | 30 | 0 | 0 | True |
| total-buena | total-realista | presencia_ilicita_prom | 30 | 0 | 0 | True |
| total-buena | total-realista | erradicaciones_tick | 30 | 0 | 0 | True |
| total-mala | total-realista | coca_ilicita | 30 | 0 | 0 | True |
| total-mala | total-realista | coca_legal | 30 | 0 | 0 | True |
| total-mala | total-realista | coca_total | 30 | 0 | 0 | True |
| total-mala | total-realista | porc_coop | 30 | 0 | 0 | True |
| total-mala | total-realista | legitimidad_prom | 30 | 0 | 0 | True |
| total-mala | total-realista | grievance_prom | 30 | 2.044e+05 | 2.044e+05 | False |
| total-mala | total-realista | armados_activos | 30 | 0 | 0 | True |
| total-mala | total-realista | riqueza_prom | 30 | 1.517e+08 | 3.586e+08 | False |
| total-mala | total-realista | transiciones_acum | 30 | 0 | 0 | True |
| total-mala | total-realista | violencia_prom | 30 | 0 | 0 | True |
| total-mala | total-realista | presencia_ilicita_prom | 30 | 0 | 0 | True |
| total-mala | total-realista | erradicaciones_tick | 30 | 0 | 0 | True |

## 5. Evidencias puntuales (medias entre réplicas)

| escenario | coca_ilicita_t23 | coca_ilicita_t24 | coca_ilicita_t25 | coca_ilicita_t120 | coca_total_t120 | porc_coop_t23 | porc_coop_t25 | porc_coop_t120 | legitimidad_min | legitimidad_max | armados_t120 | riqueza_t120 | grievance_t120 | transiciones_max | erradicaciones_total_media |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | 2,017.7333 | 2,055.7667 | 2,092.6 | 2,499.9333 | 3.013e+05 | 41.2207 | 40.4594 | 43.994 | 0.3 | 0.3 | 500 | 4.478e+09 | -142.0819 | 0 | 7,847.3667 |
| parcial | 2,017.7333 | 2,055.7667 | 2,092.6 | 2,499.9333 | 3.013e+05 | 41.2207 | 40.4594 | 44.7753 | 0.3 | 0.3 | 500 | 4.413e+09 | -141.3125 | 0 | 7,848.0667 |
| total-mala | 2,017.7333 | 2,055.7667 | 0 | 0 | 3.013e+05 | 41.2207 | 100 | 100 | 0.3 | 0.3 | 36.1 | -3.313e+09 | 6.07e+06 | 0 | 1,574.2333 |
| total-buena | 2,017.7333 | 2,055.7667 | 0 | 0 | 3.013e+05 | 41.2207 | 100 | 100 | 0.3 | 0.3 | 36.1 | -3.161e+09 | 5.865e+06 | 0 | 1,574.2333 |
| total-realista | 2,017.7333 | 2,055.7667 | 0 | 0 | 3.013e+05 | 41.2207 | 100 | 100 | 0.3 | 0.3 | 36.1 | -3.161e+09 | 5.865e+06 | 0 | 1,574.2333 |
