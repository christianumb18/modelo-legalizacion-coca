# Contrato de interfaz NetLogo ↔ Python

Proyecto: Modelo híbrido de legalización de la coca en Colombia (NetLogo → Python)
Práctica Empresarial II, Universidad Manuela Beltrán, 2026
Estado: propuesta para revisión por chat y pull request (24 oct. 2026)

En este documento dejo definida la interfaz común entre NetLogo y Python para que podamos avanzar en paralelo sin depender de coincidir en horario. Una vez lo revisemos por chat y quede integrado en `main`, cualquier ajuste posterior al esquema o a las semillas lo hacemos por pull request con revisión del otro. La implementación en código de estas reglas está en [`src/coca_abm/contrato.py`](../src/coca_abm/contrato.py).

## 0. Punto de partida en el repositorio

Resumen de lo que encontré al revisar `main` (commit `f35c09e`, 24 oct. 2026):

| # | Estado actual | Archivo de referencia |
| --- | --- | --- |
| H1 | Las corridas de referencia son **150** (5 escenarios × 30 semillas, semillas 1 a 30), con 121 filas por corrida (ticks 0 a 120). | `data/referencia/referencia_v0_5x30.csv`, `tests/test_datos_referencia.py` |
| H2 | La tabla de BehaviorSpace ya incluye `[run number]`, `escenario`, `semilla`, `[step]` y 12 métricas (17 columnas crudas, con dos auxiliares que no hacen parte del esquema final). | Encabezado del CSV y `<experiment name="referencia_5x30">` |
| H3 | `random-seed 42` ya quedó reemplazado por `random-seed semilla` en C03, así que solo hace falta fijar el rango oficial de semillas para `v1` y `v2`. | `netlogo/Legalizacion_Coca_Colombia_v0.nlogo`, línea 123 (`setup`) |
| H4 | `append-csv` (el CSV individual de cada corrida) se ejecuta dentro de `go` antes de `tick` y antes de sobrescribir `total_coca_area`: escribe 120 filas (ticks 0 a 119), sin el estado inicial, y deja `coca_total` como conteo. En cambio, la tabla de BehaviorSpace registra 121 filas y guarda `total_coca_area` como suma de stocks (E19). | `to append-csv`, `to go` |
| H5 | Para completar la trazabilidad sin alterar las 13 columnas que ya escribe `append-csv`, reutilizo `semilla` y `run_id` (`[run number]` en BehaviorSpace) y agrego `version_modelo` y `tamano_coalicion_prom` (a partir de `tamano_coalicion_promedio`). | `src/coca_abm/contrato.py` |
| H6 | En `README.md` la tabla "Integrantes" tiene un reparto preliminar distinto al que propongo en la sección 4 para dividir limpiamente NetLogo/ODD y Python/web. Cuando lo confirmemos por chat, actualizamos `README.md`. | `README.md`, sección "Integrantes" |
| H7 | En `src/coca_abm/` por ahora estaba `config.py`; en esta rama sumo `contrato.py` con el validador antes de escribir el motor en Python. | `src/coca_abm/` |

## 1. Esquema único de salida CSV (17 columnas)

Separador `,`, punto decimal `.`, codificación UTF-8, encabezado en la primera fila, una fila por corrida y por tick. Cada corrida oficial tiene **121 filas** (`tick` = 0 a 120): el tick 0 se registra justo después de `setup`, y cada tick *t* se registra al cerrar la *t*-ésima ejecución de `go` (después de `tick`).

| # | Columna | Tipo | Rango válido | Unidad | Fórmula en NetLogo (v0 y v1) |
| --- | --- | --- | --- | --- | --- |
| 1 | `version_modelo` | str | `v0`, `v1`, `v2` | — | Constante de la corrida. |
| 2 | `escenario` | str | `base`, `parcial`, `total-mala`, `total-buena`, `total-realista` | — | Variable de interfaz `escenario`. |
| 3 | `run_id` | int | ≥ 1 | — | `behaviorspace-run-number`. Orden oficial: escenario externo (en el orden de la fila 2), semilla interna. Así, `run_id = 50·i_escenario + (semilla − 1000) + 1`. |
| 4 | `semilla` | int | ≥ 0 (oficial: 1000 a 1049) | — | Deslizador `semilla` (C03). |
| 5 | `tick` | int | 0 a 120 | mes | `ticks` (1 tick = 1 mes). |
| 6 | `coca_ilicita` | float | ≥ 0 | v0, v1: parcelas · v2: ha | `count patches with [stock_coca > 0.7 and not legalizado]` |
| 7 | `coca_legal` | float | ≥ 0 | igual | `count patches with [legalizado = true and stock_coca > 0.7]` |
| 8 | `coca_total` | float | ≥ 0 | igual | v1, v2: `coca_ilicita + coca_legal` (invariante). v0: `sum [stock_coca] of patches` (E19; suma de stocks, no conteo). |
| 9 | `porc_coop` | float | 0 a 100 | % | `100 × count campesinos with [estado = "cacao" or estado = "coca_legal"] / count campesinos` |
| 10 | `legitimidad_prom` | float | 0 a 1 | índice | `mean [confianza] of campesinos` |
| 11 | `grievance_prom` | float | sin cota en v0 y v1 (rango en v0: ver `docs/auditoria_150_corridas.md`) | índice | `mean [grievance] of campesinos` |
| 12 | `armados_activos` | int | ≥ 0 | agentes | `count armados` |
| 13 | `riqueza_prom` | float | sin cota en v0 y v1 | unidades del modelo | `mean [riqueza] of campesinos / scale_factor` |
| 14 | `transiciones_acum` | int | ≥ 0, no decreciente | agentes | Acumulado de campesinos que pasan de `coca_ilicita` a `cacao` o `coca_legal` (en v0 vale siempre 0 por E17). |
| 15 | `violencia_prom` | float | 0 a 1 | índice | v0: `mean [violencia_level] of patches` (incluye parches fuera de Colombia, E16). **v1, v2: solo `patches with [departamento != ""]`** (decisión D-02). |
| 16 | `presencia_ilicita_prom` | float | 0 a 1 | índice | Igual que 15 con `presencia_ilicita`. |
| 17 | `tamano_coalicion_prom` | float | 0 a 12 | agentes | `tamano_coalicion_promedio`. En v0 y v1 vale 0 (E06). En v2: media de \|S\| de las coaliciones activas (0 si no hay). |

**Columnas heredadas de `append-csv` (13):** 5, 2, 6, 9, 10, 11, 12, 8, 7, 13, 14, 15 y 16.
**Columnas agregadas (4):** `version_modelo`, `run_id`, `semilla`, `tamano_coalicion_prom`.

### 1.1 Unidades: parcelas frente a hectáreas

- En `v0` y `v1` las áreas están en **parcelas** (un parche del mundo de 50 × 50 = 2.500 parches, o 41 × 41 = 1.681 en el respaldo rectangular). El texto de la tesis alterna entre "ha" y "parcelas", pero el código solo cuenta parches.
- En el código no existe un factor de conversión a hectáreas: `objetivo_coca = 253` alude a las 253 000 ha de UNODC 2023 indicadas por el supervisor, mientras que la serie en parcelas llega a 2.500.
- En `v2` las columnas 6 a 8 se expresarán en **hectáreas equivalentes** (`ha = parcelas × HA_POR_PARCELA`), calibrando `HA_POR_PARCELA` en `src/coca_abm/config.py` para que el área inicial con coca sume 253 000 ha (decisión D-03).
- La unidad queda determinada por `version_modelo`, de modo que no hace falta agregar una columna 18.

### 1.2 Reglas del validador

`coca_abm.contrato.validar(df)` rechaza un archivo si cambian los nombres o el orden de las columnas, si hay valores faltantes (`NaN`), si algún tipo o rango no coincide con la tabla, si `escenario` o `version_modelo` tienen valores no previstos, si en `v1` o `v2` no se cumple `coca_total = coca_ilicita + coca_legal`, o si una corrida no trae los ticks 0 a 120 consecutivos con una sola semilla y escenario. Por su parte, `validar_cobertura_oficial(df, version)` comprueba que estén las 250 corridas completas.

### 1.3 Adaptador de v0

`coca_abm.contrato.desde_behaviorspace(df, "v0")` transforma la tabla actual de BehaviorSpace al esquema de 17 columnas (`[run number] → run_id`, `[step] → tick`, `total_coca_ilicita_area → coca_ilicita`, etc.) y descarta `exportar_imagenes?` y `erradicaciones_tick`. Para que el mismo adaptador sirva en `v1`, conviene mantener en BehaviorSpace esos mismos 12 indicadores más `tamano_coalicion_promedio`.

## 2. Protocolo de 50 semillas comunes

- **Semillas oficiales:** `COMMON_SEEDS = list(range(1000, 1050))`, enteros consecutivos e iguales para los 5 escenarios, es decir, **250 corridas por versión** y por implementación (NetLogo `v1`, Python `v1` y luego Python `v2`).
- **Por qué no usar 1..30:** `data/referencia/` (`v0`, semillas 1 a 30) se conserva intacto como línea base. Usar 1000..1049 evita confundir archivos de `v0` con corridas nuevas y sube el tamaño muestral a n = 50.
- **En NetLogo:** como `setup` ya usa `random-seed semilla` (C03), en el experimento `referencia_v1_5x50` de BehaviorSpace basta definir `<steppedValueSet variable="semilla" first="1000" step="1" last="1049"/>`, dejando `escenario` como variable externa y `repetitions="1"`, sin que `setup` sobrescriba `semilla`.
- **En Python:** crear `rng = np.random.default_rng(semilla)` una sola vez al iniciar la corrida y pasarlo explícitamente a cada submodelo (sin `np.random.seed`, módulo `random` ni generadores globales).
- **Alcance de compartir semillas entre escenarios:** la misma semilla garantiza **las mismas condiciones iniciales** hasta el tick 24. A partir de ahí cada política activa ramas distintas (por ejemplo, `desmovilizacion-armados` solo corre cuando `legalizacion = true`), por lo que el consumo del generador se separa y las comparaciones entre escenarios deben tratarse como muestras independientes.
- **Comparación entre NetLogo y Python:** NetLogo usa el Mersenne Twister de la JVM y el orden aleatorio propio de `ask`, mientras que NumPy usa PCG64. Aunque ambos reciban `1000..1049`, no van a producir la misma trayectoria semilla a semilla; la equivalencia se evalúa sobre la distribución de las 50 corridas por escenario ([Axtell et al., 1996](https://doi.org/10.1007/BF01299065); [Wilensky y Rand, 2007](https://www.jasss.org/10/4/2.html)).
- **Nota frente a la tesis:** el documento de la tesis menciona "120 corridas por escenario (semilla aleatoria 42)", mientras que `data/referencia/` tiene 30 semillas distintas por escenario (H1). Con este acuerdo dejamos fijadas 50 semillas reproducibles de aquí en adelante.

## 3. Criterio de paridad (NetLogo v1 ↔ Python v1)

La comparación entre NetLogo `v1` y Python `v1` se evalúa en los **ticks de control 24, 60, 100 y 120** sobre los 11 indicadores numéricos de las columnas 6 a 16 (`tamano_coalicion_prom` sigue en 0 en `v1`), comparando cada escenario con n = 50 corridas por implementación. Sean $\bar{x}_{NL}(t)$ y $\bar{x}_{PY}(t)$ las medias entre semillas en el tick $t$.

**Nivel 1 — Funciones deterministas.** Con entradas fijas (y ramas aleatorias controladas), `calcular-grievance`, `calcular-riesgo`, el crecimiento logístico y la actualización de pesos deben coincidir con error absoluto menor a $10^{-6}$.

**Nivel 2 — Series completas (estadístico).** Se verifican tres criterios complementarios:

1. **NMAE ≤ 10 %** por escenario e indicador:

$$\text{NMAE}_m = \frac{1}{121}\sum_{t=0}^{120}\frac{|\bar{x}_{NL}(t)-\bar{x}_{PY}(t)|}{E_m}$$

   donde $E_m$ es la `escala` definida en `contrato.COLUMNAS` (coca: 2.500; `porc_coop`: 100; `legitimidad_prom`, `violencia_prom` y `presencia_ilicita_prom`: 1; `armados_activos`: 500). Para indicadores sin cota fija (`grievance_prom`, `riqueza_prom`, `transiciones_acum`), $E_m = \max_t\bar{x}_{NL}(t)-\min_t\bar{x}_{NL}(t)$ (o $\max(|\bar{x}_{NL}|,1)$ si la serie es constante).
2. **Prueba de equivalencia TOST** (dos pruebas *t* unilaterales de Welch) en cada tick de control, con margen $\Delta = 0.05\,E_m$ (`TOST_MARGEN_RELATIVO`) y $p<0.05$:

   ```python
   from statsmodels.stats.weightstats import ttost_ind
   p, _, _ = ttost_ind(x_nl, x_py, low=-delta, upp=delta, usevar="unequal")
   ```

   Si ambas muestras tienen varianza cero, se da por válido cuando $|\bar{x}_{NL}-\bar{x}_{PY}|\le\Delta$.
3. **Kolmogorov-Smirnov** (`scipy.stats.ks_2samp`) en los ticks de control, esperando $p\ge0.05$. Como son $5\times4\times11=220$ contrastes, se admite hasta un **10 %** de rechazos globales siempre que ningún par (indicador, escenario) falle en más de 2 de los 4 ticks de control. KS se usa como diagnóstico de forma, no como prueba única de equivalencia.

Si algún indicador se sale de estos márgenes, en vez de relajar el umbral documentamos la causa (orden de actualización, redondeo o consumo de números aleatorios) en `docs/reporte_paridad_v1.md` y corregimos donde corresponda.

## 4. Reparto de trabajo, coordinación asíncrona y flujo Git

Como tenemos horarios muy distintos y toda la coordinación la llevamos por chat, propongo separar el repositorio por carpetas claras para que ninguno bloquee al otro esperando respuestas en vivo.

> **Nota sobre `README.md` (H6).** Si estamos de acuerdo con esta división, actualizamos la tabla "Integrantes" del `README.md` en el mismo PR para que coincida.

| Integrante | Carpetas y entregables principales (50 %) | Revisa PRs de |
| --- | --- | --- |
| **Christian (I1)** | `netlogo/` (`v0` congelado y `v1` corregido), corridas de BehaviorSpace con las 50 semillas (`data/referencia_v1/`), secciones 1–3 y consolidación de `docs/ODD.md`, y mantenimiento de `docs/REGISTRO_DE_CAMBIOS.md` | `src/`, `tests/`, `scripts/`, `app/` |
| **Juan Camilo (I2)** | `src/` (Python `v1` para validación cruzada y `v2` con juego cooperativo/Shapley, Q-learning y sensibilidad), `tests/`, `scripts/` de auditoría, automatización de pruebas, secciones 4–7 de `docs/ODD.md` y `app/` (aplicación web apta para móvil) | `netlogo/` y `docs/` |

**Fronteras en el repositorio:**
- Cada uno edita sus carpetas y cualquier cambio entra por pull request revisado por el otro.
- `data/referencia/` (`v0`) queda en solo lectura como evidencia base.
- Documentos compartidos (`README.md`, `docs/ERRATA_tesis.md`, `docs/CONTRATO_INTERFAZ.md`, `docs/ODD.md`) se modifican por PR.

**Protocolo de coordinación asíncrona (chat + GitHub):**
- **Por chat:** avisos puntuales al abrir un PR, consultas rápidas sobre parámetros o decisiones pendientes (`D-01` a `D-05`) y aviso cuando quede subido un lote nuevo como `data/referencia_v1/`.
- **En GitHub:** toda decisión que afecte resultados queda escrita en el PR y en `docs/REGISTRO_DE_CAMBIOS.md`. Así cualquiera puede revisar y aprobar en su propio horario con el contexto completo.

**Ramas y commits (alineado con `README.md`):**
- `main` siempre estable; ramas cortas por tarea: `feat/<tema>`, `fix/<ERR-XX>-<tema>`, `docs/<tema>`.
- Integración por *squash merge* tras revisión del otro integrante y con `pytest` pasando en local.
- Formato sugerido de commit: `tipo(ámbito): resumen [ERR-XX]` (`feat`, `fix`, `docs`, `test`, `chore`). Ejemplo: `fix(netlogo): conservar departamento tras setup-gis [ERR-01]`.

**Plantilla para la descripción de los pull requests:**

```markdown
## Qué cambia
## Por qué (referencia [ERR-XX] / [Cxx] / [Exx])
## Impacto en los 5 escenarios (corridas antes y después: experimento y semillas)
## Archivos compartidos o fuera de mi frente que toca
## Verificación
- [ ] pytest pasa completo
- [ ] Fila agregada en docs/REGISTRO_DE_CAMBIOS.md (si cambia el modelo)
- [ ] CSV de salida validado con coca_abm.contrato.validar
```

## 5. Checklist de acuerdos para cerrar por chat y PR

Dejo esta lista para que la revises cuando tengas tiempo y me confirmes por chat (o directamente en los comentarios del PR) si estás de acuerdo o si ajustamos algún punto:

**1. Revisión de las 150 corridas de `v0` (`docs/auditoria_150_corridas.md`)**
- [ ] Revisados los resultados sobre `data/referencia/`: las 150 corridas tienen variabilidad efectiva entre las 30 semillas, `legitimidad_prom` permanece en 0,30, `parcial` coincide con `base` en coca ilícita/legal y `total-buena` es idéntica a `total-realista` semilla a semilla.
- [ ] Documentada la diferencia frente al texto de la tesis ("120 corridas con semilla 42" frente a 30 semillas por escenario en `v0`).

**2. Esquema CSV de 17 columnas y 50 semillas**
- [ ] De acuerdo con los nombres y el orden de las 17 columnas (sección 1), manteniendo `semilla`.
- [ ] De acuerdo con registrar el tick 0 tras `setup` y cada tick *t* después de `tick` (121 filas por corrida).
- [ ] De acuerdo con promediar `violencia_prom` y `presencia_ilicita_prom` solo sobre parches dentro de Colombia (`departamento != ""`) a partir de `v1` (D-02).
- [ ] De acuerdo con unificar `coca_total = coca_ilicita + coca_legal` en `v1` (corrigiendo E19).
- [ ] De acuerdo con usar las semillas `1000..1049` (`referencia_v1_5x50`, escenario externo y semilla interna).

**3. Alcance de correcciones para NetLogo `v1` (solo cableado, sin cambiar ecuaciones económicas)**
- [ ] 1. `[ERR-01]` Conservar `departamento` tras `setup-gis` (E01) y limpiar a `""` los parches con `0` fuera de Colombia (E16).
- [ ] 2. `[ERR-05]` Dejar un solo ciclo de campesinos y un solo decaimiento de violencia por tick en `go` (E07).
- [ ] 3. `[ERR-06]` Actualizar `estado_anterior` y mover la suma de `transiciones_acumuladas` fuera del bucle por agente (E08, E17).
- [ ] 4. `[ERR-04]` Dejar una única definición de `total_coca_area` como conteo de parcelas (E19).
- [ ] 5. `[ERR-02]` Mover la condición del tick 100 de `total-realista` a `go` conservando `cumplimiento = 0.85` hasta el tick 99 (E04).
- [ ] 6. `[ERR-13]` Corregir el choque de violencia para restar el 10 % de la riqueza sin multiplicar por `scale_factor` (E09).
- [ ] 7. `[ERR-14]` Incorporar `prob_eradication` dentro de `erradicacion-y-subsidios` (E12).
- [ ] 8. `[ERR-11]` Quitar en `setup` las reasignaciones fijas que pisan los deslizadores de la interfaz (E14).
- [ ] 9. `[ERR-12]` Acotar la probabilidad de desmovilización a `[0, 1]` y revisar `coca_ilicita_max` (nuevo hallazgo propuesto como E20).
- [ ] 10. Ajustar la salida CSV al esquema de 17 columnas y correr el lote `referencia_v1_5x50`.
- [ ] Confirmado que los cambios estructurales quedan para Python `v2`: `ERR-03` (E05), `ERR-07` (E06, juego cooperativo y Shapley), `ERR-08` (E02, legitimidad dinámica), `ERR-09` (E10 y E18, escalas monetarias), `ERR-10` (E11, Q-learning individual) y la dinámica de stocks de `ERR-04` (E03).

**4. Cierre de esta fase**
- [ ] Aprobados este contrato y `docs/ERRATA_tesis.md` para integrar la rama `feat/fase1-auditoria-y-contratos` en `main`.
- [ ] Acordado el reparto de la sección 4 para actualizar `README.md` (D-05) y fecha estimada para tener `data/referencia_v1/`.

## 6. Decisiones abiertas por confirmar en chat

| ID | Tema | Propuesta | Quién lo ejecuta |
| --- | --- | --- | --- |
| D-01 | Nombres de las 4 columnas nuevas | `version_modelo`, `run_id`, `semilla`, `tamano_coalicion_prom` | Ambos |
| D-02 | Promediar violencia y presencia ilícita solo en parches de Colombia | Sí, en `v1` y `v2`, dejando nota del cambio frente a `v0` en el registro | Christian (I1) en NetLogo / Juan Camilo (I2) en Python |
| D-03 | Factor parcelas → hectáreas (`HA_POR_PARCELA`) | Calibrarlo en `v2` con la referencia de 253 000 ha (UNODC) | Juan Camilo (I2) |
| D-04 | Versión oficial de NetLogo para corridas por lotes | Mantener **NetLogo 6.4.0** en todas las corridas oficiales (evitar mezclar con NetLogo 7) | Christian (I1) |
| D-05 | Ajuste de la tabla de integrantes en `README.md` | Adoptar el reparto 50/50 de la sección 4 | Ambos |
