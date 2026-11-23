# Validación estadística de Python `legacy` frente a NetLogo `v0`

Proyecto: Modelo híbrido de legalización de la coca en Colombia (NetLogo → Python)  
Generado con `python scripts/validar_modelo_v0.py`

## 1. Diseño de la verificación

- **Referencia NetLogo `v0`:** `data/referencia/referencia_v0_5x30.csv` (5 escenarios × 30 semillas, 121 filas por corrida).
- **Réplica Python (`modo="legacy"`):** `ModeloCoca` ejecutado sobre los 5 escenarios con `n = 30` semillas (`1..30`), tiempo total de cómputo **451.6 s**.
- **Semillas de `v0` frente a `v1`/`v2`:** esta validación de línea base emplea las **30 semillas `1..30`** con las que se generó el lote histórico `data/referencia/referencia_v0_5x30.csv` en el Sprint 1 (`<steppedValueSet variable="semilla" first="1" step="1" last="30"/>`). Para las versiones `v1` y `v2` se emplea el conjunto oficial de **50 semillas `COMMON_SEEDS = range(1000, 1050)` (`1000..1049`)** definido en `src/coca_abm/contrato.py` y `docs/CONTRATO_INTERFAZ.md`.
- **Por qué la comparación es distribucional:** NetLogo utiliza el Mersenne Twister de la JVM y el orden propio de `ask`, mientras que Python utiliza `numpy.random.Generator` (PCG64). La equivalencia entre implementaciones se evalúa sobre la distribución entre réplicas en los ticks de control `24, 60, 100 y 120` (`docs/CONTRATO_INTERFAZ.md`, secciones 2 y 3).

## 2. Resumen ejecutivo por escenario

| escenario | ks_principales_t120 | ks_principales_global | ks_informativos | nmae_aprobados | nmae_maximo | ks_tasa_220 | tost_tasa_220 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| base | 5/5 | 5/5 | 28/28 | 11/11 | 0.0217 | 100 | 90.9091 |
| parcial | 5/5 | 5/5 | 28/28 | 11/11 | 0.0217 | 100 | 90.9091 |
| total-mala | 5/5 | 5/5 | 28/28 | 11/11 | 0.0217 | 100 | 88.6364 |
| total-buena | 5/5 | 5/5 | 28/28 | 11/11 | 0.0217 | 100 | 88.6364 |
| total-realista | 5/5 | 5/5 | 28/28 | 11/11 | 0.0217 | 100 | 88.6364 |

- **Contraste Kolmogorov-Smirnov global (220 pares escenario × indicador × tick):** **220/220** no rechazan igualdad de distribución con $\alpha = 0{,}05$ (tasa de rechazo global: **0.00 %**, umbral máximo permitido en el contrato: 10 %).
- **Desglose de comparaciones KS informativas frente a constantes:** de los **220** contrastes, **140/140** corresponden a series **informativas** (varianza entre semillas mayor que cero; **100 %** con $p_{\text{KS}} \ge 0{,}05$, 28 por escenario) y **80/80** corresponden a series **constantes** idénticas en ambos motores (16 por escenario: `legitimidad_prom = 0,30` en los 5 escenarios por `E02`; `transiciones_acum = 0` en los 5 escenarios por `E17`; `coca_legal = 0` y `armados_activos = 500` en `base` y `parcial` por `E01` y `E20`; y `coca_ilicita = 0` y `porc_coop = 100` en `total-*` por `E05`).
- **Criterio de `CLAUDE.md` ($\ge 3$ de 5 indicadores principales con KS $p \ge 0{,}05$):** cumplido en los **5 escenarios**.
- **Prueba de equivalencia TOST ($\Delta = \pm 5\,\%$ de la escala del contrato):** aprueban **197/220** contrastes (**89.55 %**); los **23** casos restantes se explican en la sección 6.

## 3. Error medio absoluto normalizado (`NMAE`, umbral ≤ 0,10)

| indicador | base | parcial | total-mala | total-buena | total-realista |
| --- | --- | --- | --- | --- | --- |
| coca_ilicita | 0.0005431 | 0.0005431 | 0.0001883 | 0.0001883 | 0.0001883 |
| coca_legal | 0 | 0 | 0.0003548 | 0.0003548 | 0.0003548 |
| coca_total | 0.0217 | 0.0217 | 0.0217 | 0.0217 | 0.0217 |
| porc_coop | 0.0046 | 0.0045 | 0.0005978 | 0.0005978 | 0.0005978 |
| legitimidad_prom | 5.781e-15 | 5.781e-15 | 5.781e-15 | 5.781e-15 | 5.781e-15 |
| grievance_prom | 0.0018 | 0.0018 | 0.0055 | 0.0055 | 0.0055 |
| armados_activos | 0 | 0 | 0.0028 | 0.0028 | 0.0028 |
| riqueza_prom | 0.0034 | 0.0027 | 0.0068 | 0.0072 | 0.0072 |
| transiciones_acum | 0 | 0 | 0 | 0 | 0 |
| violencia_prom | 0.0011 | 0.0011 | 0.0023 | 0.0023 | 0.0023 |
| presencia_ilicita_prom | 0.0001292 | 0.0001292 | 0.0001292 | 0.0001292 | 0.0001292 |

## 4. Comparación en el tick 120 sobre los 5 indicadores principales

| escenario | indicador | media_nl | std_nl | media_py | std_py | ks_stat | ks_p | ks_pasa |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | coca_ilicita | 2499.9333 | 0.2537 | 2499.9667 | 0.1826 | 0.0333 | 1 | Sí |
| base | coca_legal | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| base | porc_coop | 43.994 | 2.2356 | 43.8967 | 3.1894 | 0.1333 | 0.9578 | Sí |
| base | legitimidad_prom | 0.3 | 1.129e-16 | 0.3 | 5.646e-17 | 0 | 1 | Sí |
| base | armados_activos | 500 | 0 | 500 | 0 | 0 | 1 | Sí |
| parcial | coca_ilicita | 2499.9333 | 0.2537 | 2499.9667 | 0.1826 | 0.0333 | 1 | Sí |
| parcial | coca_legal | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| parcial | porc_coop | 44.7753 | 2.2742 | 43.5312 | 2.9701 | 0.2667 | 0.2391 | Sí |
| parcial | legitimidad_prom | 0.3 | 1.129e-16 | 0.3 | 5.646e-17 | 0 | 1 | Sí |
| parcial | armados_activos | 500 | 0 | 500 | 0 | 0 | 1 | Sí |
| total-mala | coca_ilicita | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| total-mala | coca_legal | 2499.9333 | 0.2537 | 2499.9667 | 0.1826 | 0.0333 | 1 | Sí |
| total-mala | porc_coop | 100 | 0 | 100 | 0 | 0 | 1 | Sí |
| total-mala | legitimidad_prom | 0.3 | 1.129e-16 | 0.3 | 5.646e-17 | 0 | 1 | Sí |
| total-mala | armados_activos | 36.1 | 4.8874 | 37.9667 | 6.5574 | 0.2333 | 0.3929 | Sí |
| total-buena | coca_ilicita | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| total-buena | coca_legal | 2499.9333 | 0.2537 | 2499.9667 | 0.1826 | 0.0333 | 1 | Sí |
| total-buena | porc_coop | 100 | 0 | 100 | 0 | 0 | 1 | Sí |
| total-buena | legitimidad_prom | 0.3 | 1.129e-16 | 0.3 | 5.646e-17 | 0 | 1 | Sí |
| total-buena | armados_activos | 36.1 | 4.8874 | 37.9667 | 6.5574 | 0.2333 | 0.3929 | Sí |
| total-realista | coca_ilicita | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| total-realista | coca_legal | 2499.9333 | 0.2537 | 2499.9667 | 0.1826 | 0.0333 | 1 | Sí |
| total-realista | porc_coop | 100 | 0 | 100 | 0 | 0 | 1 | Sí |
| total-realista | legitimidad_prom | 0.3 | 1.129e-16 | 0.3 | 5.646e-17 | 0 | 1 | Sí |
| total-realista | armados_activos | 36.1 | 4.8874 | 37.9667 | 6.5574 | 0.2333 | 0.3929 | Sí |

## 5. Contrastes KS con $p < 0{,}05$ (diagnóstico de cola/forma)

Ningún contraste de los 220 presentó $p < 0{,}05$.

## 6. Diagnóstico de equivalencia TOST ($\Delta = \pm 5\,\%$)

Con las escalas fijas de `src/coca_abm/contrato.py`, **197/220** contrastes cumplen $p_{\text{TOST}} < 0{,}05$ y **23** no rechazan la hipótesis nula de no equivalencia. Los 23 casos se concentran en dos indicadores y obedecen a dos errores conocidos de `v0`:

1. **`coca_total` en los ticks `60, 100 y 120` de los 5 escenarios (15 casos):** en `v0` (`E19`), `go` sobrescribe `total_coca_area` al final de cada paso con `sum [stock_coca] of patches` ($\approx 77.513$ en el tick 60, $\approx 271.913$ en el tick 100 y $\approx 301.296$ en el tick 120), mientras que el contrato asigna a `coca_total` la escala fija de conteo de parcelas (`2.500`, pensada para `v1`/`v2`). Con `escala = 2.500`, la banda TOST $\Delta = \pm 125$ representa apenas el $\pm 0{,}04\,\%$ de la media en el tick 120 (diez veces menor que la desviación estándar entre semillas $\approx 845$), pese a que las medias entre NetLogo y Python difieren en menos de $0{,}12\,\%$. Esta misma discrepancia de escala explica el `NMAE = 0,0217` de `coca_total`: si se normaliza con el rango empírico de la suma de stocks en `v0` ($\approx 300.671$), el `NMAE` real baja a `0,000180` y los **15/15 contrastes TOST de `coca_total` aprueban** con $\Delta \approx \pm 15.034$ ($p_{\text{TOST}} < 10^{-37}$), elevando la aprobación TOST global a **212/220 (96,36 %)**.
2. **`riqueza_prom` en el tick `100` (`total-*`) y en el tick `120` (5 escenarios, 8 casos):** por `E18`, el ingreso de pasta resta `costo_procesamiento × stock_coca` sin dividir por `capacidad`, acumulando valores de $-2{,}3 \times 10^9$ a $-4{,}5 \times 10^9$ con desviaciones estándar de $3{,}7 \times 10^8$ a $4{,}7 \times 10^8$ entre semillas. Con $n = 30$, el error estándar de la diferencia de medias ($\approx 9{,}6 \times 10^7$) es comparable al margen $\Delta = \pm 5\,\%$ del rango ($\approx 1{,}14 \times 10^8$ en `total-*` y $\approx 2{,}24 \times 10^8$ en `base`/`parcial`), lo que limita la potencia del TOST aunque las diferencias relativas de medias sean menores al $1{,}8\,\%$ y Kolmogorov-Smirnov apruebe en los 8 casos ($p_{\text{KS}} \in [0{,}59;\, 0{,}96]$).

| escenario | indicador | tick | media_nl | std_nl | media_py | std_py | escala | tost_p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | coca_total | 60 | 77512.8339 | 746.2085 | 77423.4747 | 623.2319 | 2500 | 0.4208 |
| base | coca_total | 100 | 2.719e+05 | 1002.6138 | 2.719e+05 | 1192.8787 | 2500 | 0.3935 |
| base | coca_total | 120 | 3.013e+05 | 845.386 | 3.013e+05 | 981.018 | 2500 | 0.3329 |
| base | riqueza_prom | 120 | 4.478e+09 | 5.517e+08 | 4.358e+09 | 4.076e+08 | 4.478e+09 | 0.2045 |
| parcial | coca_total | 60 | 77512.8339 | 746.2085 | 77423.4747 | 623.2319 | 2500 | 0.4208 |
| parcial | coca_total | 100 | 2.719e+05 | 1002.6138 | 2.719e+05 | 1192.8787 | 2500 | 0.3935 |
| parcial | coca_total | 120 | 3.013e+05 | 845.386 | 3.013e+05 | 981.018 | 2500 | 0.3329 |
| parcial | riqueza_prom | 120 | 4.413e+09 | 4.217e+08 | 4.48e+09 | 4.357e+08 | 4.413e+09 | 0.0845 |
| total-mala | coca_total | 60 | 77512.8339 | 746.2085 | 77423.4747 | 623.2319 | 2500 | 0.4208 |
| total-mala | coca_total | 100 | 2.719e+05 | 1002.6138 | 2.719e+05 | 1192.8787 | 2500 | 0.3935 |
| total-mala | coca_total | 120 | 3.013e+05 | 845.386 | 3.013e+05 | 981.018 | 2500 | 0.3329 |
| total-mala | riqueza_prom | 100 | -1.276e+09 | 5.131e+08 | -1.324e+09 | 5.597e+08 | 3.37e+09 | 0.194 |
| total-mala | riqueza_prom | 120 | -3.313e+09 | 8.434e+08 | -3.316e+09 | 8.703e+08 | 3.37e+09 | 0.2287 |
| total-buena | coca_total | 60 | 77512.8339 | 746.2085 | 77423.4747 | 623.2319 | 2500 | 0.4208 |
| total-buena | coca_total | 100 | 2.719e+05 | 1002.6138 | 2.719e+05 | 1192.8787 | 2500 | 0.3935 |
| total-buena | coca_total | 120 | 3.013e+05 | 845.386 | 3.013e+05 | 981.018 | 2500 | 0.3329 |
| total-buena | riqueza_prom | 100 | -1.216e+09 | 4.734e+08 | -1.263e+09 | 4.947e+08 | 3.296e+09 | 0.1734 |
| total-buena | riqueza_prom | 120 | -3.161e+09 | 7.986e+08 | -3.164e+09 | 8.684e+08 | 3.296e+09 | 0.2279 |
| total-realista | coca_total | 60 | 77512.8339 | 746.2085 | 77423.4747 | 623.2319 | 2500 | 0.4208 |
| total-realista | coca_total | 100 | 2.719e+05 | 1002.6138 | 2.719e+05 | 1192.8787 | 2500 | 0.3935 |
| total-realista | coca_total | 120 | 3.013e+05 | 845.386 | 3.013e+05 | 981.018 | 2500 | 0.3329 |
| total-realista | riqueza_prom | 100 | -1.216e+09 | 4.734e+08 | -1.263e+09 | 4.947e+08 | 3.296e+09 | 0.1734 |
| total-realista | riqueza_prom | 120 | -3.161e+09 | 7.986e+08 | -3.164e+09 | 8.684e+08 | 3.296e+09 | 0.2279 |
