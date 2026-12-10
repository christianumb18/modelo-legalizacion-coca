# Análisis experimental en lote y sensibilidad global de Morris (`v2`)

Proyecto: Modelo híbrido de legalización regulada de la coca en Colombia  
Versión evaluada: `ModeloCoca(..., modo='v2')` con `GestorCoalicionesShapley` activo  
Cobertura experimental: **50 corridas** en el lote oficial de los 5 escenarios (`10` semillas de `COMMON_SEEDS`), **64 evaluaciones** de sensibilidad global de Morris (`SALib`, 7 parámetros) y **51 corridas** de barridos univariados de política (**165 corridas completas** en total).

## 1. Diseño experimental

Este análisis reemplaza el procedimiento inoperante `analizar-sensibilidad` de NetLogo (`E15` / `ERR-11`) por tres experimentos reproducibles ejecutados mediante `scripts/analisis_sensibilidad_v2.py` sobre `src/coca_abm/analisis.py`:

1. **Lote multi-escenario (`50` corridas):** los cinco escenarios (`base`, `parcial`, `total-mala`, `total-realista`, `total-buena`) sobre las semillas oficiales `1000..1009`, validando las 17 columnas e invariantes del contrato en cada corrida y estimando media ± IC 95 % (`t` de Student).
2. **Sensibilidad global de Morris con `SALib` (`64` evaluaciones):** diseño de efectos elementales sobre `total-realista` con `7` parámetros (política PNIS, erradicación, legitimidad inicial, dinámica de confianza, abandono de cultivos y parámetros cooperativos de Shapley `alfa_coop` y `beta` de `C25`), empleando números aleatorios comunes (CRN) por trayectoria para aislar el efecto paramétrico del ruido estocástico. Se analiza tanto el **tick 99** (régimen sostenido del parámetro `cumplimiento` antes del ajuste del tick 100) como el **tick 120** (equilibrio final tras la liquidación retroactiva).
3. **Barridos dirigidos de política (`51` corridas, `3` semillas por nivel):** variación controlada de `cumplimiento` en `[0,00; 1,00]` (`total-realista`) y de `prob_erradicacion` en `[0,00; 0,20]` (`base` frente a `total-realista`).

## 2. Resultados del lote oficial de 50 corridas (`v2`, tick 120)

| Escenario | `coca_ilicita` (ha) | Cambio vs. base | `coca_legal` (ha) | `porc_coop` (%) | `legitimidad_prom` | `armados_activos` | `tamano_coalicion` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `base` | 281 182 ± 4 871 | — | 0 ± 0 | 14.9 ± 4.3 | 0.183 ± 0.000 | 500.0 ± 0.0 | 0.00 ± 0.00 |
| `parcial` | 281 011 ± 4 547 | -0.1 % | 988 ± 384 | 16.2 ± 3.8 | 0.202 ± 0.001 | 485.7 ± 3.0 | 0.00 ± 0.00 |
| `total-mala` | 70 460 ± 27 709 | -74.9 % | 217 345 ± 27 885 | 76.8 ± 9.2 | 0.156 ± 0.005 | 95.1 ± 15.2 | 0.00 ± 0.00 |
| `total-buena` | 47 656 ± 17 483 | -83.1 % | 239 968 ± 17 664 | 84.5 ± 5.9 | 0.675 ± 0.007 | 43.5 ± 5.2 | 4.78 ± 0.02 |
| `total-realista` | 51 833 ± 21 044 | -81.6 % | 236 289 ± 21 112 | 82.9 ± 7.2 | 0.621 ± 0.013 | 53.6 ± 10.3 | 4.76 ± 0.03 |

![Trayectorias v2 con bandas de IC 95 %](figuras/v2_trayectorias_escenarios.png)

### Hallazgos del lote

- **Separación monótona por cumplimiento estatal:** la legalización total reduce la coca ilícita de forma progresiva según el cumplimiento real (`total-mala` −75 %, `total-realista` −82 %, `total-buena` −83 %), sin saltos artificiales al 100 % ni anulación automática en el tick 24.
- **Activación endógena de las coaliciones de Shapley:** únicamente los escenarios con cumplimiento alto (`total-buena` y `total-realista` tras el pago retroactivo del tick 100) cruzan el umbral `legitimidad > 0,50` y consolidan cooperativas de ≈ 4,76–4,78 miembros.
- **Efecto regional acotado de `parcial`:** restringir la legalización a Nariño y Cauca (36 de 636 parches) genera desmovilización localizada (`485,7` frente a `500` en `base`) y mejora marginal de confianza (`0,202` frente a `0,183`), pero no logra alterar la trayectoria agregada nacional de la coca ilícita.

## 3. Análisis de sensibilidad global de Morris (`SALib`)

### 3.1 Espacio de parámetros evaluados

| Parámetro | Descripción | Rango evaluado |
| --- | --- | --- |
| `cumplimiento` | Cumplimiento PNIS | `[0.40, 1.00]` |
| `prob_erradicacion` | Prob. erradicación | `[0.02, 0.20]` |
| `legitimidad` | Legitimidad inicial | `[0.15, 0.65]` |
| `sensibilidad_confianza` | Sensibilidad de confianza | `[0.01, 0.06]` |
| `tasa_abandono_coca` | Tasa de abandono de coca | `[0.04, 0.20]` |
| `alfa_coop` | Pesos cooperativos (α₂ = α₁₀) | `[0.00, 0.25]` |
| `beta` | Prima cooperativa B(S) (β) | `[0.00, 0.30]` |

### 3.2 Índices de Morris en el tick 99 (régimen de cumplimiento sostenido)

Para cada indicador se reportan $\mu^*$ (importancia global media absoluta) con su intervalo de confianza bootstrap del 95 % (`± IC 95 %`), $\mu$ (dirección neta del efecto) y $\sigma$ (grado de no linealidad o interacción con otros parámetros).

#### Coca ilícita (`coca_ilicita`, Hectáreas equiv.)

| Rango | Parámetro | $\mu^* \pm \text{IC } 95\%$ | $\mu$ | $\sigma$ | $\sigma / \mu^*$ |
| --- | --- | --- | --- | --- | --- |
| 1 | `prob_erradicacion` (Prob. erradicación) | **65 836 ± 15 886** | -65836 | 24 162 | 0.37 |
| 2 | `legitimidad` (Legitimidad inicial) | **50 279 ± 34 536** | -33791 | 65 574 | 1.30 |
| 3 | `cumplimiento` (Cumplimiento PNIS) | **40 723 ± 24 588** | -40277 | 38 537 | 0.95 |
| 4 | `tasa_abandono_coca` (Tasa de abandono de coca) | **21 852 ± 9 902** | +2440 | 27 968 | 1.28 |
| 5 | `sensibilidad_confianza` (Sensibilidad de confianza) | **13 681 ± 9 811** | -2097 | 21 280 | 1.56 |
| 6 | `beta` (Prima cooperativa B(S) (β)) | **8 657 ± 16 377** | -8657 | 24 486 | 2.83 |
| 7 | `alfa_coop` (Pesos cooperativos (α₂ = α₁₀)) | **6 104 ± 11 158** | +6104 | 16 371 | 2.68 |

#### Cooperación campesina (`porc_coop`, % de campesinos)

| Rango | Parámetro | $\mu^* \pm \text{IC } 95\%$ | $\mu$ | $\sigma$ | $\sigma / \mu^*$ |
| --- | --- | --- | --- | --- | --- |
| 1 | `prob_erradicacion` (Prob. erradicación) | **23.48 ± 5.16** | +23.48 | 7.79 | 0.33 |
| 2 | `legitimidad` (Legitimidad inicial) | **17.15 ± 11.93** | +11.60 | 22.45 | 1.31 |
| 3 | `cumplimiento` (Cumplimiento PNIS) | **13.47 ± 8.39** | +13.13 | 13.37 | 0.99 |
| 4 | `tasa_abandono_coca` (Tasa de abandono de coca) | **7.09 ± 3.66** | -1.92 | 9.34 | 1.32 |
| 5 | `sensibilidad_confianza` (Sensibilidad de confianza) | **3.57 ± 3.17** | +1.11 | 6.22 | 1.74 |
| 6 | `beta` (Prima cooperativa B(S) (β)) | **3.04 ± 5.74** | +3.04 | 8.59 | 2.83 |
| 7 | `alfa_coop` (Pesos cooperativos (α₂ = α₁₀)) | **2.23 ± 3.90** | -2.23 | 5.71 | 2.57 |

#### Legitimidad institucional (`legitimidad_prom`, Confianza media [0–1])

| Rango | Parámetro | $\mu^* \pm \text{IC } 95\%$ | $\mu$ | $\sigma$ | $\sigma / \mu^*$ |
| --- | --- | --- | --- | --- | --- |
| 1 | `cumplimiento` (Cumplimiento PNIS) | **0.492 ± 0.083** | +0.492 | 0.125 | 0.25 |
| 2 | `sensibilidad_confianza` (Sensibilidad de confianza) | **0.102 ± 0.079** | +0.026 | 0.160 | 1.56 |
| 3 | `legitimidad` (Legitimidad inicial) | **0.056 ± 0.056** | +0.056 | 0.084 | 1.50 |
| 4 | `prob_erradicacion` (Prob. erradicación) | **0.017 ± 0.007** | +0.017 | 0.010 | 0.61 |
| 5 | `tasa_abandono_coca` (Tasa de abandono de coca) | **0.004 ± 0.003** | -0.002 | 0.005 | 1.41 |
| 6 | `alfa_coop` (Pesos cooperativos (α₂ = α₁₀)) | **0.002 ± 0.002** | -0.002 | 0.003 | 2.10 |
| 7 | `beta` (Prima cooperativa B(S) (β)) | **0.000 ± 0.000** | -0.000 | 0.001 | 2.83 |

#### Grupos armados activos (`armados_activos`, Agentes activos)

| Rango | Parámetro | $\mu^* \pm \text{IC } 95\%$ | $\mu$ | $\sigma$ | $\sigma / \mu^*$ |
| --- | --- | --- | --- | --- | --- |
| 1 | `cumplimiento` (Cumplimiento PNIS) | **83.25 ± 19.70** | -83.25 | 29.60 | 0.36 |
| 2 | `legitimidad` (Legitimidad inicial) | **36.00 ± 21.05** | -36.00 | 31.49 | 0.87 |
| 3 | `prob_erradicacion` (Prob. erradicación) | **30.75 ± 10.47** | -30.75 | 16.33 | 0.53 |
| 4 | `sensibilidad_confianza` (Sensibilidad de confianza) | **23.25 ± 15.32** | -2.62 | 34.02 | 1.46 |
| 5 | `tasa_abandono_coca` (Tasa de abandono de coca) | **7.88 ± 3.13** | -1.88 | 9.44 | 1.20 |
| 6 | `beta` (Prima cooperativa B(S) (β)) | **2.81 ± 5.32** | -2.81 | 7.95 | 2.83 |
| 7 | `alfa_coop` (Pesos cooperativos (α₂ = α₁₀)) | **2.25 ± 3.13** | -1.12 | 5.24 | 2.33 |

#### Tamaño medio de coalición (`tamano_coalicion_prom`, Miembros (Shapley))

| Rango | Parámetro | $\mu^* \pm \text{IC } 95\%$ | $\mu$ | $\sigma$ | $\sigma / \mu^*$ |
| --- | --- | --- | --- | --- | --- |
| 1 | `cumplimiento` (Cumplimiento PNIS) | **1.37 ± 1.75** | +1.37 | 2.68 | 1.96 |
| 2 | `sensibilidad_confianza` (Sensibilidad de confianza) | **0.90 ± 1.71** | +0.90 | 2.55 | 2.83 |
| 3 | `legitimidad` (Legitimidad inicial) | **0.02 ± 0.03** | -0.00 | 0.04 | 2.14 |
| 4 | `tasa_abandono_coca` (Tasa de abandono de coca) | **0.01 ± 0.02** | -0.01 | 0.03 | 2.28 |
| 5 | `prob_erradicacion` (Prob. erradicación) | **0.01 ± 0.02** | -0.01 | 0.03 | 2.83 |
| 6 | `alfa_coop` (Pesos cooperativos (α₂ = α₁₀)) | **0.01 ± 0.02** | +0.01 | 0.03 | 2.83 |
| 7 | `beta` (Prima cooperativa B(S) (β)) | **0.00 ± 0.00** | +0.00 | 0.00 | 0.00 |

![Sensibilidad global de Morris v2](figuras/v2_morris_sensibilidad.png)

### 3.3 Resumen comparativo en el tick 120 (top 3 parámetros por indicador)

| Indicador (tick 120) | 1.º parámetro ($\mu^*$) | 2.º parámetro ($\mu^*$) | 3.º parámetro ($\mu^*$) |
| --- | --- | --- | --- |
| `coca_ilicita` | `prob_erradicacion` (68 465) | `legitimidad` (51 524) | `cumplimiento` (39 500) |
| `porc_coop` | `prob_erradicacion` (23.28) | `legitimidad` (17.60) | `cumplimiento` (13.96) |
| `legitimidad_prom` | `cumplimiento` (0.237) | `sensibilidad_confianza` (0.169) | `legitimidad` (0.062) |
| `armados_activos` | `cumplimiento` (62.25) | `legitimidad` (32.62) | `prob_erradicacion` (27.94) |
| `tamano_coalicion_prom` | `cumplimiento` (3.32) | `sensibilidad_confianza` (2.20) | `prob_erradicacion` (0.29) |

### 3.4 Interpretación de la sensibilidad global y robustez de los supuestos `C25`

- **Parámetros más influyentes:** en `coca_ilicita` el grupo más influyente lo forman `prob_erradicacion`, `legitimidad`, `cumplimiento` ($\mu^*$ entre 40 723 y 65 836 ha); sus intervalos de confianza se traslapan, así que con 8 trayectorias no se establece un orden estricto entre ellos. `cumplimiento` domina `legitimidad_prom` ($\mu^* = 0.492$, $\mu = +0.492$) y es también el parámetro más influyente en `armados_activos` ($\mu^* = 83.2$).
- **No linealidad e interacciones (`σ / μ*`):** los valores elevados de $\sigma$ en `cumplimiento` y `legitimidad` reflejan el umbral no lineal de `confianza > 0,50` que enciende las coaliciones cooperativas y retroalimenta la cooperación y la desmovilización.
- **Sensibilidad a los supuestos de Shapley (`C25`):** en `coca_ilicita`, `alfa_coop` ($\mu^* = 6 104$ ha, rango 7) y `beta` ($\mu^* = 8 657$ ha, rango 6) están entre los parámetros de menor influencia y sus intervalos incluyen valores cercanos a cero. Esto indica que la jerarquía de escenarios de `v2` no depende de los pesos cooperativos asumidos en `C25` dentro de los rangos evaluados.

## 4. Barridos univariados de política (`ERR-11`)

### 4.1 Barrido sobre `cumplimiento` en `total-realista` (tick 99, media ± IC 95 %)

| `cumplimiento` | `coca_ilicita` (ha) | `porc_coop` (%) | `legitimidad_prom` | `tamano_coalicion` | `armados_activos` |
| --- | --- | --- | --- | --- | --- |
| `0.00` | 199 807 ± 26 428 | 34.6 ± 9.7 | 0.075 ± 0.003 | 0.00 ± 0.00 | 233.3 ± 29.6 |
| `0.25` | 151 610 ± 22 119 | 50.2 ± 10.0 | 0.070 ± 0.003 | 0.00 ± 0.00 | 185.7 ± 19.0 |
| `0.50` | 104 645 ± 48 637 | 65.1 ± 17.8 | 0.070 ± 0.004 | 0.00 ± 0.00 | 159.7 ± 22.9 |
| `0.60` | 92 261 ± 51 398 | 68.9 ± 16.8 | 0.153 ± 0.007 | 0.00 ± 0.00 | 153.0 ± 35.8 |
| `0.75` | 79 995 ± 41 786 | 74.2 ± 14.1 | 0.339 ± 0.008 | 0.00 ± 0.00 | 114.7 ± 42.3 |
| `0.85` | 65 977 ± 31 854 | 78.1 ± 8.4 | 0.466 ± 0.011 | 1.83 ± 3.99 | 87.7 ± 30.4 |
| `1.00` | 56 343 ± 35 453 | 81.1 ± 10.9 | 0.654 ± 0.012 | 4.80 ± 0.04 | 81.3 ± 15.8 |

![Barrido de cumplimiento PNIS](figuras/v2_barrido_cumplimiento.png)

### 4.2 Barrido sobre `prob_erradicacion` al tick 120 (`base` vs. `total-realista`)

| `prob_erradicacion` | `coca_ilicita` `base` (ha) | `coca_ilicita` `total-realista` (ha) | `legitimidad` `base` | `legitimidad` `total-realista` | `porc_coop` `total-realista` (%) |
| --- | --- | --- | --- | --- | --- |
| `0.00` | 286 263 ± 7 889 | 100 793 ± 96 411 | 0.195 ± 0.000 | 0.591 ± 0.055 | 66.2 ± 34.4 |
| `0.04` | 287 170 ± 3 381 | 88 945 ± 100 245 | 0.189 ± 0.001 | 0.599 ± 0.058 | 69.8 ± 32.8 |
| `0.08` | 285 053 ± 3 443 | 66 576 ± 30 393 | 0.183 ± 0.001 | 0.613 ± 0.021 | 78.0 ± 10.8 |
| `0.14` | 280 668 ± 12 050 | 60 348 ± 71 735 | 0.174 ± 0.002 | 0.618 ± 0.037 | 82.0 ± 21.7 |
| `0.20` | 264 638 ± 44 072 | 26 912 ± 91 942 | 0.164 ± 0.001 | 0.636 ± 0.055 | 91.2 ± 31.8 |

![Barrido de prob_erradicacion](figuras/v2_barrido_erradicacion.png)

## 5. Conclusiones analíticas

1. **La legalización con cumplimiento pesa más que la erradicación:** en todos los niveles de `prob_erradicacion` evaluados (`0,00`–`0,20`), `total-realista` mantiene mucha menos coca ilícita que `base` (entre `26 912` y `100 793` ha frente a `264 638`–`287 170` ha) y una legitimidad mucho mayor (`0,591`–`0,636` frente a `0,164`–`0,195`). Dentro de cada escenario, en cambio, el efecto de subir la erradicación sobre la coca ilícita no es estadísticamente distinguible con `3` semillas por nivel (por ejemplo, `26 912 ± 91 942` ha en `total-realista` y `264 638 ± 44 072` ha en `base` con `0,20`). Lo que sí es claro es que en `base` la erradicación erosiona la legitimidad (de `0,195` a `0,164`, −15,6 %) sin desmovilizar a ninguno de los `500` grupos armados, y que en `total-realista` el `cumplimiento` es el que construye legitimidad, desmovilización y coaliciones cooperativas.
2. **Umbral no lineal de activación cooperativa y ausencia de salto por decreto (`ERR-03`):** en el barrido de `cumplimiento` al tick 99, con `cumplimiento = 0,00` persisten `199 807` ha ilícitas y la legitimidad cae a `0,075`; al aumentar el cumplimiento la coca ilícita desciende monótonamente hasta `56 343` ha y las coaliciones de Shapley se activan de forma endógena a partir de `cumplimiento ≥ 0,85` (cruce del umbral `confianza > 0,50`).
3. **Robustez frente a los supuestos cooperativos (`C25`):** en el análisis de Morris, `alfa_coop` y `beta` ocupan los puestos `6` y `7` en coca ilícita, cooperación y armados activos, con intervalos que incluyen valores cercanos a cero. Dentro de los rangos evaluados, el ordenamiento de escenarios y las conclusiones de política pública de `v2` no dependen de los parámetros asumidos de `v(S)`.

## 6. Limitaciones

- **Barridos con `3` semillas por nivel:** con tan pocas réplicas el valor crítico de la `t` de Student es alto (`4.30`) y los IC 95 % son anchos, sobre todo en `total-realista`. Sirven para comparar escenarios, pero no para medir el efecto de un nivel frente al siguiente dentro de un mismo escenario.
- **Morris con `8` trayectorias:** los intervalos de $\mu^*$ de los parámetros más influyentes se traslapan, por lo que su orden dentro del grupo no es concluyente.
- **Gráficas:** las bandas de IC 95 % se recortan al rango posible de cada indicador (por ejemplo, 0 ha o 100 % de cooperación), así que pueden verse más estrechas que los valores de las tablas.
- **Trabajo futuro:** subir a 10 semillas por nivel y 20 trayectorias (`--semillas-barrido 10 --trayectorias-morris 20`, unas 215 corridas más) para precisar ambos resultados.
