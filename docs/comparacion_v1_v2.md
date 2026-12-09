# Comparación cuantitativa entre Python `v1` y Python `v2`

Proyecto: Modelo híbrido de legalización regulada de la coca en Colombia  
Semillas evaluadas: `10` por escenario (`COMMON_SEEDS = 1000..1009`, `50` corridas en `v1` y `50` corridas en `v2`, 121 ticks por corrida)  
Factor de conversión `D-03`: `HA_POR_PARCELA = 453.665184` ha/parcela (`253.000 ha / 557,68 parcelas` en el tick 24 de `referencia_v1_5x50.csv`)

## 1. Diseño experimental y tiempos de ejecución

- Ambos modos comparten exactamente la misma cartografía departamental (`data/referencia/departamentos_netlogo_50x50.csv`, 636 parches de Colombia, 20 en Nariño y 16 en Cauca), las mismas poblaciones iniciales (`994` campesinos, `69` policías y `500` grupos armados) y las mismas semillas oficiales de `coca_abm.contrato.COMMON_SEEDS`.
- Tiempo de cómputo del lote: **340.1 s** en `v1` y **861.6 s** en `v2` (el costo adicional en `v2` proviene del cálculo exacto del valor de Shapley sobre `5! = 120` permutaciones en las coaliciones cooperativas activas).
- Todas las corridas aprobaron sin excepciones la validación automática de `coca_abm.contrato.validar` (17 columnas oficiales, rangos acotados e invariante `coca_total == coca_ilicita + coca_legal` en los 121 ticks).

## 2. Estado final en el tick 120 (media ± IC 95 %)

### 2.1 Indicadores de área cultivada y cooperación

En `v1` las áreas se expresan en parcelas (se muestra entre paréntesis su equivalente en hectáreas multiplicado por `HA_POR_PARCELA`); en `v2` las áreas se reportan directamente en hectáreas (`D-03`).

| Escenario | `coca_ilicita` `v1` (parcelas / ha eq.) | `coca_ilicita` `v2` (ha) | `coca_legal` `v2` (ha) | `porc_coop` `v1` (%) | `porc_coop` `v2` (%) |
| --- | --- | --- | --- | --- | --- |
| `base` | 636.0 (288 531 ha) | 281 182 ± 4 220 | 0 ± 0 | 18.0 ± 2.0 | 14.9 ± 3.7 |
| `parcial` | 600.0 (272 199 ha) | 281 011 ± 3 940 | 988 ± 333 | 22.5 ± 2.6 | 16.2 ± 3.3 |
| `total-mala` | 0.0 (0 ha) | 70 460 ± 24 008 | 217 345 ± 24 160 | 100.0 ± 0.0 | 76.8 ± 8.0 |
| `total-buena` | 0.0 (0 ha) | 47 656 ± 15 148 | 239 968 ± 15 304 | 100.0 ± 0.0 | 84.5 ± 5.1 |
| `total-realista` | 0.0 (0 ha) | 51 833 ± 18 233 | 236 289 ± 18 292 | 100.0 ± 0.0 | 82.9 ± 6.2 |

### 2.2 Indicadores institucionales, coalicionales, económicos y de conflicto (tick 120)

| Escenario | `legitimidad_prom` `v1` → `v2` | `tamano_coalicion_prom` `v1` → `v2` | `armados_activos` `v1` → `v2` | `grievance_prom` `v1` → `v2` | `riqueza_prom` `v2` (miles COP) | `presencia_ilicita` `v1` → `v2` |
| --- | --- | --- | --- | --- | --- | --- |
| `base` | 0.30 → **0.183 ± 0.000** | 0.00 → **0.00 ± 0.00** | 500.0 → **500.0 ± 0.0** | -139 → **+0.199** | 2 427 287 ± 33 377 | 1.000 → **0.983** |
| `parcial` | 0.30 → **0.202 ± 0.001** | 0.00 → **0.00 ± 0.00** | 500.0 → **485.7 ± 2.6** | 362 378 → **+0.160** | 2 437 349 ± 24 607 | 1.000 → **0.982** |
| `total-mala` | 0.30 → **0.156 ± 0.005** | 0.00 → **0.00 ± 0.00** | 37.3 → **95.1 ± 13.2** | 7 090 771 → **-0.145** | 4 650 108 ± 436 614 | 1.000 → **0.530** |
| `total-buena` | 0.30 → **0.675 ± 0.006** | 0.00 → **4.78 ± 0.02** | 37.0 → **43.5 ± 4.5** | 6 926 227 → **-0.088** | 7 118 170 ± 615 772 | 1.000 → **0.249** |
| `total-realista` | 0.30 → **0.621 ± 0.011** | 0.00 → **4.76 ± 0.02** | 32.3 → **53.6 ± 8.9** | 6 704 263 → **-0.103** | 6 069 500 ± 547 880 | 1.000 → **0.311** |

## 3. Hitos dinámicos clave

1. **Línea base previa a la política (tick 24):** antes de `inicio_legalizacion = 24`, los cinco escenarios evolucionan de forma idéntica para cada semilla, alcanzando `216 943` ha de coca ilícita y `21.2 %` de cooperación en `v2` (frente a `560.30` parcelas ≈ `254 189` ha en `v1`).
2. **Eliminación del salto por decreto en el tick 24 (`ERR-03`):** mientras que en `v1` los tres escenarios `total-*` saltan mecánicamente a `100,0 %` de cooperación y `0` parcelas ilícitas en el tick 25 sin importar el cumplimiento estatal, en `v2` la adopción legal emerge gradualmente según los incentivos reales (`total-mala < total-realista <= total-buena`) y persiste coca ilícita residual cuando el cumplimiento es incompleto (`0,60` en `total-mala`).
3. **Punto de inflexión del tick 100 en `total-realista` (`ERR-02`):** al liquidar en el tick 100 los subsidios retenidos durante los ticks 24–99 y elevar `cumplimiento_actual` de `0,85` a `1,00`:  
   - `riqueza_prom` sube de `4 547 224` (tick 99) a `4 669 678` miles de COP (tick 101);  
   - `legitimidad_prom` salta de `0.469` (tick 99) a `0.545` (tick 101), impulsando el tamaño medio de coalición de `1.44` a `1.99` miembros.

## 4. Síntesis de mejoras estructurales verificadas en `v2`

- **`ERR-02` (`E04`):** acumulación mensual de la fracción impaga `(1 - cumplimiento_actual)` para cooperadores en parches habilitados y desembolso retroactivo en el tick 100 de `total-realista` con efecto directo en riqueza, confianza y coaliciones.
- **`ERR-03` (`E05`) y `D-03`:** separación entre habilitación territorial (`entorno.legalizado`) y elección individual de cultivo (`cacao`, `coca_legal`, `coca_ilicita`), expresando las áreas en hectáreas equivalentes calibradas con UNODC (253 000 ha).
- **`ERR-04` (`E03`):** acople de `stock_coca` y `stock_cacao` a los cultivadores activos del parche (crecimiento con siembra activa y decaimiento por abandono/sustitución y erradicación) y decaimiento de `presencia_ilicita`, evitando la saturación uniforme del territorio.
- **`ERR-07` (`E06`, `C25`) y `ERR-08` (`E02`):** activación por defecto de `GestorCoalicionesShapley` alimentada por `confianza` dinámica en `[0, 1]`, de modo que las cooperativas emergen endógenamente cuando el cumplimiento supera el umbral de credibilidad (`confianza > 0,5`) partiendo de `legitimidad = 0,30`.
- **`ERR-09` (`E10`, `E18`):** unificación de precios, costos semestrales y subsidios PNIS a miles de COP mensuales por hogar (`MESES_POR_SEMESTRE = 6`), eliminación de subsidios fuera del programa, riqueza estrictamente positiva y `grievance` acotado en `[-1, 1]`.
- **`ERR-10` (`E11`):** política individual `PoliticaQLearningLineal` con actualización semi-gradiente TD(0) normalizada sobre `(s, a, r, s')`, exploración `epsilon`-greedy decreciente y bono UCB sobre acciones poco visitadas, manteniendo los pesos acotados sin recortes artificiales.
- **`ERR-12` (`E13`, `E20`) y `ERR-14` (`E12`):** probabilidad de desmovilización con signo positivo de legitimidad local, techo territorial de 636 parches, desmovilización circunscrita a zonas con legalización activa, reincorporación parcial a la policía (`10 %`), patrullaje policial espacial y descuento efectivo del stock erradicado.
