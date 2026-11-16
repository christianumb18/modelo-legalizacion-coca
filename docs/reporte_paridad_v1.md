# Reporte de paridad estadística entre Python `v1` y NetLogo `v1`

Proyecto: Modelo híbrido de legalización de la coca en Colombia (NetLogo → Python)  
Generado con `python scripts/verificar_paridad_v1.py`

## 1. Diseño de la verificación

- **Referencia NetLogo `v1`:** `data/referencia/referencia_v1_5x50.csv` (5 escenarios × 50 semillas oficiales `1000..1049`, 121 filas por corrida = 30.250 filas, generado con `netlogo/Legalizacion_Coca_Colombia_v1.nlogo`, `C14`–`C23`).
- **Implementación Python (`modo="v1"`):** `ModeloCoca` ejecutado sobre los 5 escenarios con `n = 50` semillas oficiales (`COMMON_SEEDS = 1000..1049`), tiempo total de cómputo **1084.7 s**.
- **Alcance de `v1` (`docs/CONTRATO_INTERFAZ.md`, sección 4):** ambos motores aplican las mismas correcciones de flujo y cableado sobre el modelo original (`ERR-01`, `ERR-02`, `ERR-04`, `ERR-05`, `ERR-06`, `ERR-11`, `ERR-12` en cota `[0, 1]`, `ERR-13` y `ERR-14`) sobre los 636 parches de Colombia (`data/referencia/departamentos_netlogo_50x50.csv`), sin alterar las ecuaciones económicas base (cuyos cambios estructurales corresponden a `v2`).
- **Criterios de aceptación (sección 3 del contrato):** (1) `NMAE <= 0,10` sobre la serie media de 121 ticks; (2) prueba de dos muestras de Kolmogorov-Smirnov (`ks_2samp`, $\alpha = 0{,}05$) en los ticks `24, 60, 100 y 120` con a lo sumo 10 % de rechazos globales y al menos 3 de 5 indicadores principales aprobados por escenario; (3) prueba de equivalencia TOST de Welch ($\Delta = \pm 5\,\%$ de la escala, $\alpha = 0{,}05$).

## 2. Resumen ejecutivo por escenario

| escenario | ks_principales_t120 | ks_principales_global | ks_informativos | nmae_aprobados | nmae_maximo | ks_tasa_220 | tost_tasa_220 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| base | 5/5 | 5/5 | 26/28 | 11/11 | 0.0039 | 95.4545 | 100 |
| parcial | 5/5 | 5/5 | 27/28 | 11/11 | 0.0261 | 97.7273 | 95.4545 |
| total-mala | 5/5 | 5/5 | 26/30 | 11/11 | 0.005 | 90.9091 | 100 |
| total-buena | 5/5 | 5/5 | 26/30 | 11/11 | 0.005 | 90.9091 | 100 |
| total-realista | 5/5 | 5/5 | 26/30 | 11/11 | 0.005 | 90.9091 | 100 |

- **Contraste Kolmogorov-Smirnov global (220 pares escenario × indicador × tick):** **205/220** no rechazan igualdad de distribución con $\alpha = 0{,}05$ (tasa de rechazo global: **6.82 %**, umbral máximo permitido en el contrato: 10 %).
- **Desglose de comparaciones KS informativas frente a constantes:** de los **220** contrastes, **146** corresponden a series **informativas** (con varianza no nula entre semillas), de las cuales aprueban **131/146** (**89.73 %**), y **74/74** corresponden a series **constantes** en ambos motores (`legitimidad_prom = 0,30` en los 5 escenarios por `E02`; `coca_legal = 0` y `armados_activos = 500` en `base`; `coca_legal = 36` y `armados_activos = 500` en `parcial` desde el tick 60; `coca_ilicita = 0` y `porc_coop = 100` en `total-*` por `E05`; `coca_ilicita`/`coca_total` saturadas en `636` desde el tick 60; y `presencia_ilicita_prom = 1,0` en los ticks `60, 100 y 120`).
- **Tolerancia numérica en series constantes (`atol = 1e-9`):** en NetLogo `v1`, `mean [confianza] of campesinos` sobre 994 agentes con `confianza = 0,3` produce en la JVM el flotante IEEE-754 `0.3000000000000056`, mientras que Python produce `0.3`. Tratar como constantes las series con desviación respecto de su primer elemento menor a `1e-9` evita 20 falsos rechazos de `ks_2samp` por ruido de último bit.
- **Criterio de `CLAUDE.md` ($\ge 3$ de 5 indicadores principales con KS $p \ge 0{,}05$):** cumplido con **5/5** indicadores principales en los **5 escenarios**.
- **Prueba de equivalencia TOST ($\Delta = \pm 5\,\%$ de la escala del contrato):** aprueban **218/220** contrastes (**99.09 %**).

## 3. Error medio absoluto normalizado (`NMAE`, umbral ≤ 0,10)

| indicador | base | parcial | total-mala | total-buena | total-realista |
| --- | --- | --- | --- | --- | --- |
| coca_ilicita | 0.0003769 | 0.0003777 | 0.0002783 | 0.0002783 | 0.0002783 |
| coca_legal | 0 | 1.521e-06 | 9.851e-05 | 9.851e-05 | 9.851e-05 |
| coca_total | 0.0003769 | 0.0003769 | 0.0003769 | 0.0003769 | 0.0003769 |
| porc_coop | 0.0039 | 0.0041 | 0.0006575 | 0.0006575 | 0.0006575 |
| legitimidad_prom | 5.607e-15 | 5.607e-15 | 5.607e-15 | 5.607e-15 | 5.607e-15 |
| grievance_prom | 0.002 | 0.0261 | 0.0042 | 0.0041 | 0.004 |
| armados_activos | 0 | 0 | 0.0014 | 0.0016 | 0.0017 |
| riqueza_prom | 0.0018 | 0.002 | 0.001 | 0.0008689 | 0.001 |
| transiciones_acum | 0.0037 | 0.0028 | 0.005 | 0.005 | 0.005 |
| violencia_prom | 0.0016 | 0.0015 | 0.0017 | 0.0017 | 0.0017 |
| presencia_ilicita_prom | 5.48e-05 | 5.145e-05 | 6.884e-05 | 6.925e-05 | 7.151e-05 |

## 4. Comparación en el tick 120 sobre los 5 indicadores principales

| escenario | indicador | media_nl | std_nl | media_py | std_py | ks_stat | ks_p | ks_pasa |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | coca_ilicita | 636 | 0 | 636 | 0 | 0 | 1 | Sí |
| base | coca_legal | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| base | porc_coop | 17.7384 | 3.6028 | 17.5171 | 2.8308 | 0.12 | 0.8693 | Sí |
| base | legitimidad_prom | 0.3 | 0 | 0.3 | 5.607e-17 | 0 | 1 | Sí |
| base | armados_activos | 500 | 0 | 500 | 0 | 0 | 1 | Sí |
| parcial | coca_ilicita | 600 | 0 | 600 | 0 | 0 | 1 | Sí |
| parcial | coca_legal | 36 | 0 | 36 | 0 | 0 | 1 | Sí |
| parcial | porc_coop | 22.6922 | 3.1634 | 21.9517 | 3.5566 | 0.2 | 0.2719 | Sí |
| parcial | legitimidad_prom | 0.3 | 0 | 0.3 | 5.607e-17 | 0 | 1 | Sí |
| parcial | armados_activos | 500 | 0 | 500 | 0 | 0 | 1 | Sí |
| total-mala | coca_ilicita | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| total-mala | coca_legal | 636 | 0 | 636 | 0 | 0 | 1 | Sí |
| total-mala | porc_coop | 100 | 0 | 100 | 0 | 0 | 1 | Sí |
| total-mala | legitimidad_prom | 0.3 | 0 | 0.3 | 5.607e-17 | 0 | 1 | Sí |
| total-mala | armados_activos | 37.46 | 6.3478 | 35.98 | 5.2274 | 0.18 | 0.3959 | Sí |
| total-buena | coca_ilicita | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| total-buena | coca_legal | 636 | 0 | 636 | 0 | 0 | 1 | Sí |
| total-buena | porc_coop | 100 | 0 | 100 | 0 | 0 | 1 | Sí |
| total-buena | legitimidad_prom | 0.3 | 0 | 0.3 | 5.607e-17 | 0 | 1 | Sí |
| total-buena | armados_activos | 37.46 | 6.3478 | 36.66 | 5.4045 | 0.16 | 0.5487 | Sí |
| total-realista | coca_ilicita | 0 | 0 | 0 | 0 | 0 | 1 | Sí |
| total-realista | coca_legal | 636 | 0 | 636 | 0 | 0 | 1 | Sí |
| total-realista | porc_coop | 100 | 0 | 100 | 0 | 0 | 1 | Sí |
| total-realista | legitimidad_prom | 0.3 | 0 | 0.3 | 5.607e-17 | 0 | 1 | Sí |
| total-realista | armados_activos | 37.46 | 6.3478 | 35.36 | 6.5862 | 0.22 | 0.1786 | Sí |

## 5. Diagnóstico de los contrastes KS con $p < 0{,}05$ y alineación de `vecinos`

Durante la revisión cruzada del PR #6 se detectó una diferencia preliminar de $\approx -0{,}8\,\%$ en `transiciones_acum` en `base` (y de $\approx -6\,\%$ en `riqueza_prom` en los primeros ticks). El análisis paso a paso entre `netlogo/Legalizacion_Coca_Colombia_v1.nlogo` y `src/coca_abm/` identificó dos particularidades del ciclo de vida de `vecinos` en NetLogo:

1. **Instante de actualización de `vecinos` en el ciclo por agente:** en NetLogo, `decidir-cultivo` lee `let num_vecinos count vecinos` sobre el conjunto guardado al final de `cosechar-y-mover` del tick anterior (o en `setup-agentes` en el tick 1), antes de que se desplacen los agentes posteriores del turno aleatorio; solo vuelve a ejecutar `set vecinos campesinos in-radius effective_vision` al entrar a `jugar-dilema` y al cerrar `cosechar-y-mover`. Alinear este ciclo en `Campesino` deja además `campesino.vecinos` actualizado al cierre de cada tick para `formar_coaliciones` (`v2`).
2. **Efecto del origen `(0, 0)` durante `create-campesinos` en `setup-agentes`:** NetLogo crea primero las 994 tortugas en `(0, 0)` (`pxcor = 0, pycor = 0`, dentro de Colombia) y ejecuta luego el bloque de inicialización tortuga por tortuga; mientras el campesino $k$ ejecuta `move-to` y `set vecinos campesinos in-radius effective_vision`, los $994 - 1 - k$ campesinos restantes permanecen en `(0, 0)`. Los campesinos ubicados a distancia $\le 3$ del origen los incluyen en su `count vecinos` del tick 1, desplazando ligeramente la primera actualización de las matrices compartidas `weights-cacao` y `weights-coca` (`E11`).

Al incorporar ambos mecanismos en `modo="v1"`, `transiciones_acum` en `base` pasa Kolmogorov-Smirnov y TOST en los ticks 24, 100 y 120, y `riqueza_prom` aprueba en todos los ticks iniciales. Los pocos contrastes con $p_{\text{KS}} < 0{,}05$ que restan en el lote completo se listan a continuación (todos con diferencias relativas de medias menores al 1 % y con `NMAE <= 0,006`):

| escenario | indicador | tick | media_nl | media_py | ks_stat | ks_p | nmae_serie |
| --- | --- | --- | --- | --- | --- | --- | --- |
| base | transiciones_acum | 60 | 7653.24 | 7596.6 | 0.32 | 0.0115 | 0.0037 |
| base | violencia_prom | 24 | 0.8589 | 0.8622 | 0.32 | 0.0115 | 0.0016 |
| parcial | violencia_prom | 24 | 0.8589 | 0.8622 | 0.32 | 0.0115 | 0.0015 |
| total-mala | transiciones_acum | 60 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-mala | transiciones_acum | 100 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-mala | transiciones_acum | 120 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-mala | violencia_prom | 24 | 0.8589 | 0.8622 | 0.32 | 0.0115 | 0.0017 |
| total-buena | transiciones_acum | 60 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-buena | transiciones_acum | 100 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-buena | transiciones_acum | 120 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-buena | violencia_prom | 24 | 0.8589 | 0.8622 | 0.32 | 0.0115 | 0.0017 |
| total-realista | transiciones_acum | 60 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-realista | transiciones_acum | 100 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-realista | transiciones_acum | 120 | 4788.28 | 4761.42 | 0.28 | 0.0392 | 0.005 |
| total-realista | violencia_prom | 24 | 0.8589 | 0.8622 | 0.32 | 0.0115 | 0.0017 |

## 6. Diagnóstico de equivalencia TOST ($\Delta = \pm 5\,\%$)

Con `ERR-04` corregido en `v1` (`coca_total = coca_ilicita + coca_legal` en parcelas, sin la sobrescritura con la suma de stocks `E19`), `coca_total` aprueba el **100 %** de las pruebas TOST en los 5 escenarios (`NMAE = 0,00038`), y con `n = 50` semillas también `riqueza_prom` aprueba los 20 contrastes TOST. En total aprueban **218/220** contrastes TOST (**99.09 %**):

Los únicos **2** casos con $p_{\text{TOST}} \ge 0{,}05$ corresponden a `grievance_prom` en el escenario `parcial` (ticks 100 y 120). En `parcial`, solo los 36 parches de Nariño y Cauca ($36/636 \approx 5{,}66\,\%$ del territorio) están legalizados; en ellos `estado = "coca_legal"` transfiere el ingreso de pasta negativo (`E18`) a `ingreso_legal` y fija `ingreso_ilicito = 0`, generando un agravio individual del orden de $+6{,}8 \times 10^6$ frente a $\approx -136$ en los 600 parches restantes. La fluctuación binomial en el número de campesinos ubicados sobre esos 36 parches en cada tick produce una desviación estándar entre semillas de $1{,}1 \times 10^5$ a $1{,}6 \times 10^5$ (con error estándar de la diferencia $\approx 2{,}8 \times 10^4$, superior al margen $\Delta = \pm 2{,}46 \times 10^4$), pese a que las medias entre NetLogo `v1` y Python `v1` difieren en menos de $1{,}5\,\%$ y Kolmogorov-Smirnov aprueba en ambos ticks ($p_{\text{KS}} = 0{,}72$ en el tick 100 y $p_{\text{KS}} = 0{,}87$ en el tick 120):

| escenario | indicador | tick | media_nl | std_nl | media_py | std_py | escala | tost_p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| parcial | grievance_prom | 100 | 3.84e+05 | 1.228e+05 | 3.782e+05 | 1.554e+05 | 4.916e+05 | 0.2513 |
| parcial | grievance_prom | 120 | 3.833e+05 | 1.144e+05 | 3.796e+05 | 1.135e+05 | 4.916e+05 | 0.1807 |
