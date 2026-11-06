# Validación estadística de Python `legacy` frente a NetLogo `v0`

Proyecto: Modelo híbrido de legalización de la coca en Colombia (NetLogo → Python)  
Generado con `python scripts/validar_modelo_v0.py`

## 1. Diseño de la verificación

- **Referencia NetLogo `v0`:** `data/referencia/referencia_v0_5x30.csv` (5 escenarios × 30 semillas, 121 filas por corrida).
- **Réplica Python (`modo="legacy"`):** `ModeloCoca` ejecutado sobre los 5 escenarios con `n = 30` semillas (`1..30`), tiempo total de cómputo **451.6 s**.
- **Por qué la comparación es distribucional:** NetLogo utiliza el Mersenne Twister de la JVM y el orden propio de `ask`, mientras que Python utiliza `numpy.random.Generator` (PCG64). La equivalencia entre implementaciones se evalúa sobre la distribución entre réplicas en los ticks de control `24, 60, 100 y 120` (`docs/CONTRATO_INTERFAZ.md`, secciones 2 y 3).

## 2. Resumen ejecutivo por escenario

| escenario | ks_principales_t120 | ks_principales_global | nmae_aprobados | nmae_maximo | ks_tasa_220 | tost_tasa_220 |
| --- | --- | --- | --- | --- | --- | --- |
| base | 5/5 | 5/5 | 11/11 | 0.0217 | 100 | 90.9091 |
| parcial | 5/5 | 5/5 | 11/11 | 0.0217 | 100 | 90.9091 |
| total-mala | 5/5 | 5/5 | 11/11 | 0.0217 | 100 | 88.6364 |
| total-buena | 5/5 | 5/5 | 11/11 | 0.0217 | 100 | 88.6364 |
| total-realista | 5/5 | 5/5 | 11/11 | 0.0217 | 100 | 88.6364 |

- **Contraste Kolmogorov-Smirnov global (220 pares escenario × indicador × tick):** **220/220** no rechazan igualdad de distribución con $\alpha = 0{,}05$ (tasa de rechazo global: **0.00 %**, umbral máximo permitido en el contrato: 10 %).
- **Criterio de `CLAUDE.md` ($\ge 3$ de 5 indicadores principales con KS $p \ge 0{,}05$):** cumplido en los **5 escenarios**.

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
