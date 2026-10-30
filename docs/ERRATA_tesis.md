# Discrepancias entre la tesis y el código original (NetLogo v0)

Proyecto: Modelo híbrido de legalización de la coca en Colombia (NetLogo → Python)
Práctica Empresarial II, Universidad Manuela Beltrán, 2026
Estado: acordado en PR #1 y actualizado (29 oct. 2026)

En este documento consolido las diferencias entre lo que describe el capítulo de la tesis y lo que realmente ejecuta `netlogo/Legalizacion_Coca_Colombia_v0.nlogo`, cruzando la lectura línea por línea del código con las estadísticas de las 150 corridas de `data/referencia/`.

## Organización del documento

- **Relación con el registro de cambios.** Las fichas `ERR-01` a `ERR-14` agrupan los errores `E01` a `E19` ya documentados por Christian en [`docs/REGISTRO_DE_CAMBIOS.md`](REGISTRO_DE_CAMBIOS.md), más un hallazgo adicional en la probabilidad de desmovilización (`ERR-12`, propuesto como `E20`). Los ajustes de compilación `C01` a `C11` ya están en el registro y no se repiten aquí.
- **Líneas de código.** Todas las referencias corresponden a `netlogo/Legalizacion_Coca_Colombia_v0.nlogo` tal como quedó congelado en `main`.
- **Evidencia numérica y pruebas.** Las cifras provienen de [`docs/auditoria_150_corridas.md`](auditoria_150_corridas.md) (generado con `scripts/auditar_referencia.py`). Cada ficha cuenta con pruebas automatizadas en `tests/test_errata_evidencia_v0.py` que fijan el comportamiento actual de `v0`.
- **Separación entre `v1` y `v2`.** En `v1` (tanto en NetLogo como en Python) corregimos únicamente errores de flujo y cableado **sin cambiar ecuaciones económicas ni de decisión**, para poder validar la equivalencia entre ambos motores. En `v2` (Python) abordamos las mejoras estructurales del modelo. Por eso en `v1` algunos efectos mecánicos de `total-*` siguen presentes de forma deliberada y documentada.
- **Pruebas futuras.** En cada ficha dejo indicados los nombres de las pruebas de corrección que iremos agregando a medida que implementemos `v1` y `v2`.

## Resumen de hallazgos

| ID | Descripción corta | Equivalencia en registro | Versión objetivo | Impacto |
| --- | --- | --- | --- | --- |
| ERR-01 | `departamento` se borra tras cargar el GIS; `parcial` no legaliza parches y cuentan celdas fuera del país | E01, E16 | v1 | Crítico |
| ERR-02 | La condición del tick 100 de `total-realista` nunca se alcanza; `total-realista` da igual que `total-buena` | E04 | v1 | Crítico |
| ERR-03 | En `total-*` la cooperación sube a 100 % y la coca ilícita cae a 0 por definición en el tick 24 | E05 | v2 | Crítico |
| ERR-04 | Los stocks crecen de forma exógena hasta saturar en 2.500 y `coca_total` tiene dos definiciones distintas | E03, E19 | v1 (métrica) y v2 (dinámica) | Crítico |
| ERR-05 | El ciclo de los campesinos se ejecuta dos veces por tick y la violencia decae tres veces | E07 | v1 | Alto |
| ERR-06 | `estado_anterior` nunca se actualiza y `transiciones_acumuladas` se suma dentro del bucle | E08, E17 | v1 | Alto |
| ERR-07 | `formar-coaliciones` nunca se llama; no hay función característica $v(S)$, Shapley ni núcleo | E06 | v2 | Crítico |
| ERR-08 | `confianza` queda fija desde `setup` y `evaluar-politica` no se invoca | E02 | v2 | Alto |
| ERR-09 | Escalas monetarias inconsistentes (subsidios activos en `base` e ingreso de pasta muy negativo) | E10, E18 | v2 | Alto |
| ERR-10 | Pesos de Q-learning globales, sin exploración y con variables por agente que no deciden | E11 | v2 | Alto |
| ERR-11 | `setup` sobrescribe los deslizadores y el procedimiento de sensibilidad reinicia los parámetros | E14, E15 | v1 | Medio |
| ERR-12 | Probabilidad de desmovilización negativa en `base`/`parcial` y conversión directa en policías | E13 y **nuevo (E20)** | v1 | Alto |
| ERR-13 | El evento de violencia resta 10 veces la riqueza (la lleva a 0 en vez de bajar 10 %) | E09 | v1 | Medio |
| ERR-14 | `prob_eradication` no entra en la erradicación efectiva y los policías permanecen fijos | E12 | v1 | Medio |

## Comparación general: Tabla 11 de la tesis frente a las 150 corridas de v0

La Tabla 11 del documento de la tesis ("Comparación de escenarios", que presenta dos valores por celda sin indicar los ticks exactos) muestra diferencias marcadas frente a las medias obtenidas en el tick 120 sobre las 150 corridas reproducibles de `v0`:

| Indicador | Escenario | Tesis (Tabla 11) | Datos v0 (tick 120, media de 30 semillas) |
| --- | --- | --- | --- |
| Coca ilícita (parcelas) | base | 275 / 300 | 2.499,9 |
| Coca ilícita (parcelas) | parcial | 1250 / 2500 | 2.499,9 |
| Coca ilícita (parcelas) | total-* | 50 / 0, 50 / 0, 250 / 0 | 0 |
| % cooperación | base | 32 / 30 | 44,0 |
| % cooperación | parcial | 42 / 40 | 44,8 |
| % cooperación | total-mala, total-buena | 40 / 35 | 100 |
| % cooperación | total-realista | 70 / 100 | 100 |
| Legitimidad promedio | todos | 0,30 / 0,30 | 0,30 (fija por ERR-08) |
| Armados activos | base y parcial | 500 / 500 | 500 |
| Armados activos | total-mala, total-buena, total-realista | 250/100, 250/50, 250/0 | 36,1 en los tres (ERR-12) |

Otras diferencias entre el texto de la tesis y el código recibido:
- El texto menciona "120 corridas por escenario (semilla aleatoria 42)". Con semilla fija todas las réplicas serían iguales; en `data/referencia/` contamos con 30 corridas por escenario (semillas 1 a 30) gracias al ajuste C03 (`random-seed semilla`), con 30 trayectorias distintas por escenario.
- En la discusión de resultados se mencionan "250 ha" y legitimidad de 0,25 en `base`, así como legitimidad de 0,60 y coaliciones de tamaño 5 a 7 en `total-buena`. Con el código original el área satura en 2.500 parcelas, la legitimidad queda fija en 0,30 y no se forman coaliciones.
- El texto habla de "ciclos semestrales", mientras que en el código cada tick representa un mes (120 ticks = 10 años).
- Se mezclan "hectáreas" y "parcelas" sin factor de conversión en el código, y las figuras citan un "Análisis en Python" cuyo script no venía entre los archivos base.
- Tanto la legitimidad plana en 0,30 como la caída inmediata de la coca ilícita en `total-*` se interpretan en el texto como resultados de política, cuando en realidad provienen directamente de `ERR-08` y `ERR-03`.

---

## ERR-01. El departamento se borra después de cargar el GIS (E01, E16)

**(a) Ubicación.** `setup-patches`, línea 242: `set departamento ""`. En `setup` se ejecuta `setup-gis` (línea 164) antes de `setup-patches` (línea 166). Además, `gis:apply-coverage` (línea 199) asigna `NaN` numérico —y no `""`— a los parches fuera de Colombia en NetLogo 6.4.0 y 7.0.4 (E16).

**(b) Tesis frente a código.** La tesis plantea multiplicadores regionales de violencia y coca (Nariño 1,8; Cauca 1,6; Putumayo 1,5; Norte de Santander 1,4; Antioquia 1,2) y define el escenario `parcial` sobre Nariño y Cauca. Al vaciarse `departamento`, la condición `if departamento != ""` (línea 244) nunca entra y `activar-legalizacion` (línea 430) no marca ningún parche. Como consecuencia adicional, ningún campesino encuentra parche destino en `cosechar-y-mover` y todo grupo armado retrocede en `go`, dejando inmóviles a todos los agentes durante la corrida completa.

**(c) Evidencia en datos.** Con la misma semilla, `coca_ilicita` y `coca_legal` en `parcial` son exactamente iguales a las de `base` en los ticks 24, 60 y 120 (diferencia máxima 0 en la sección 4 de la auditoría). En las pruebas documentadas en `docs/REGISTRO_DE_CAMBIOS.md` con el shapefile real se verificó que 636 de los 2.500 parches caen dentro de Colombia, con 20 parches en Nariño y 16 en Cauca.

**(d) Corrección prevista.**
- **v1:** quitar `set departamento ""` en `setup-patches`, limpiar con `if not is-string? departamento [ set departamento "" ]` los parches fuera de Colombia tras `gis:apply-coverage`, y restringir tanto la ubicación de agentes como los promedios `violencia_prom` y `presencia_ilicita_prom` a los parches con `departamento != ""` (implementado en Python con `data/referencia/departamentos_netlogo_50x50.csv` y el modo `corregido` de `environment.py`, C12).
- **v2:** mantener la misma rejilla compartida (`data/referencia/departamentos_netlogo_50x50.csv`) para conservar exactamente el mismo mapa discreto entre NetLogo y Python.

**(e) Pruebas.** Actuales: `test_err01_departamento_se_borra_despues_de_cargar_el_gis`, `test_err01_err04_base_y_parcial_tienen_la_misma_coca_semilla_a_semilla`. Para `v1`: `test_v1_parcial_legaliza_solo_nariño_y_cauca` y `test_v1_agentes_solo_en_parches_con_departamento`.

## ERR-02. Condición inalcanzable del tick 100 en `total-realista` (E04)

**(a) Ubicación.** `activar-legalizacion`, líneas 434 a 444. El bloque `if escenario = "total-realista" and ticks = 100` (línea 441) está dentro de un procedimiento que `go` solo invoca cuando `ticks = inicio_legalizacion` (línea 308, tick 24). Además, en la línea 435 `total-realista` recibe `cumplimiento = 1.0`, igual que `total-buena`, y `pago_subsidios_atrasados` nunca se utiliza.

**(b) Tesis frente a código.** La tesis plantea en `total-realista` un cumplimiento inicial menor seguido de pagos retroactivos en el tick 100 como punto de inflexión. En el código esa transición nunca ocurre.

**(c) Evidencia en datos.** `total-buena` y `total-realista` producen exactamente los mismos valores semilla a semilla en las 12 métricas evaluadas (diferencia máxima 0). Por su parte, `total-mala` solo se diferencia de ambos en `grievance_prom` (diferencia máxima de medias de $2{,}04 \times 10^5$) y `riqueza_prom` ($1{,}52 \times 10^8$).

**(d) Corrección prevista.**
- **v1:** dejar en `activar-legalizacion` que `total-realista` conserve el `cumplimiento` del deslizador (0,85) y mover a `go` la condición `if escenario = "total-realista" and ticks = 100 [ set cumplimiento 1.0 ]`.
- **v2:** conectar el cumplimiento con la actualización de confianza (ERR-08) y con los pagos de la coalición (ERR-07), para que el cambio del tick 100 se refleje también en la legitimidad y en las decisiones de cultivo.

**(e) Pruebas.** Actuales: `test_err02_rama_del_tick_100_esta_dentro_de_activar_legalizacion`, `test_err02_total_buena_y_total_realista_son_identicas_semilla_a_semilla`. Para `v1`: `test_v1_total_realista_cumplimiento_085_hasta_tick_99_y_100_despues`.

## ERR-03. Cooperación forzada e indicador de coca ilícita por decreto en `total-*` (E05)

**(a) Ubicación.** `activar-legalizacion` asigna `legalizado = true` a todos los parches en los escenarios totales (línea 432). Luego `decidir-cultivo` ejecuta `if legalizacion and [legalizado] of patch-here [ set estado "coca_legal" ]` (línea 581), y `actualizar-indicadores` calcula la coca ilícita como `stock_coca > 0.7 and not legalizado` (línea 540).

**(b) Tesis frente a código.** La tesis interpreta la reducción de coca ilícita (> 90 %) y el aumento de la cooperación como respuesta adaptativa de los agentes. En el código ambos saltos ocurren de manera automática en el tick 24 al cambiar la etiqueta del parche.

**(c) Evidencia en datos.** En los tres escenarios `total-*`, `coca_ilicita = 0` y `porc_coop = 100` en las 30 semillas durante todos los ticks del 25 al 120, mientras que en el tick 23 la media de coca ilícita iba en 2.017,7 parcelas y la cooperación en 41,2 %.

**(d) Corrección prevista (v2).** Separar la habilitación normativa del territorio (`zona_habilitada`) de la decisión productiva real del campesino (`cacao`, `coca_legal` o `coca_ilicita`), midiendo la coca ilícita según la actividad no acogida al programa. En `v1` se conserva el comportamiento original para no alterar la lógica antes de validar la paridad.

**(e) Pruebas.** Actuales: `test_err03_cooperacion_forzada_e_indicador_tautologico`, `test_err03_en_los_totales_la_coca_ilicita_es_cero_y_la_cooperacion_100_desde_el_tick_25`. Para `v2`: `test_v2_total_con_cumplimiento_cero_no_anula_la_coca_ilicita` y `test_v2_cooperacion_menor_a_100_con_cumplimiento_060`.

## ERR-04. Stocks desconectados de los agentes y doble definición de `coca_total` (E03, E19)

**(a) Ubicación.** `stock_coca` y `stock_cacao` solo cambian en `go` (líneas 312 a 315, ecuación logística con $r = 0{,}09$); ningún procedimiento de los agentes modifica esos stocks. Por otro lado, `total_coca_area` se calcula como conteo de parches en `actualizar-indicadores` (línea 539), pero al final de `go` se sobrescribe con `sum [stock_coca] of patches` (línea 365).

**(b) Tesis frente a código.** La tesis plantea que el área cultivada responde a la sustitución voluntaria y a la erradicación, tomando como referencia 253 000 ha (`objetivo_coca = 253`). En el código el stock crece al mismo ritmo en todos los escenarios hasta ocupar el mapa completo.

**(c) Evidencia en datos.** (1) Hasta el tick 24 `coca_ilicita` es idéntica en los cinco escenarios para cada semilla. (2) En `base` y `parcial` converge a 2.499,9 parcelas (de 2.500 posibles en la grilla 50 × 50). (3) En `referencia_v0_5x30.csv`, `coca_total` llega a $3{,}01 \times 10^5$ en el tick 120 porque BehaviorSpace lee el valor sobrescrito con la suma de stocks (E19), mientras que `append-csv` (línea 394) escribe solo 120 filas (ticks 0 a 119) antes del `tick`.

**(d) Corrección prevista.**
- **v1:** fijar `coca_total = coca_ilicita + coca_legal` (en parcelas) y registrar las 121 filas después de `tick` incluyendo el estado inicial tras `setup` (sección 1 de `docs/CONTRATO_INTERFAZ.md`).
- **v2:** vincular la evolución de `stock_coca` y `stock_cacao` a la decisión de cultivo, cosecha y erradicación de los agentes, y calibrar `HA_POR_PARCELA` con la referencia de 253 000 ha.

**(e) Pruebas.** Actuales: `test_err04_ningun_procedimiento_de_agentes_modifica_los_stocks`, `test_err04_total_coca_area_se_define_de_dos_formas`, `test_err04_la_coca_satura_en_2500_parcelas_y_coca_total_es_suma_de_stocks`, `test_err04_la_coca_de_cada_semilla_es_la_misma_en_todos_los_escenarios_hasta_el_tick_24`. Para `v1`/`v2`: `contrato.validar` (invariante de suma) y `test_v2_erradicar_reduce_stock_coca`.

## ERR-05. Doble ejecución de campesinos y triple decaimiento de violencia por tick (E07)

**(a) Ubicación.** En `go` la secuencia completa `calcular-grievance`, `calcular-riesgo`, `decidir-cultivo`, `jugar-dilema` y `cosechar-y-mover` aparece en dos bloques `ask campesinos` seguidos (líneas 321–331 y 344–350). A su vez, `violencia_level` se multiplica por 0,95 tres veces por tick (líneas 301, 316 y 317).

**(b) Tesis frente a código.** El modelo teórico define una decisión por periodo y un factor de atenuación de 0,95 por paso, pero el código aplica dos rondas de decisión/cosecha y un factor efectivo de $0{,}95^3 \approx 0{,}857$.

**(c) Evidencia.** Inspección directa de `go`: cada mes simulado acumula el doble de pagos y actualizaciones de pesos.

**(d) Corrección prevista (v1).** Dejar un único bloque `ask campesinos` y una sola actualización `violencia_level * 0.95` por tick, registrando en `docs/REGISTRO_DE_CAMBIOS.md` el efecto sobre las curvas respecto a `v0`.

**(e) Pruebas.** Actual: `test_err05_go_ejecuta_dos_veces_el_ciclo_del_campesino_y_decae_violencia_tres_veces`. Para `v1`: `test_v1_una_decision_por_campesino_por_tick` y `test_v1_violencia_decae_una_vez_por_tick`.

## ERR-06. `estado_anterior` estático y conteo de transiciones dentro del bucle (E08, E17)

**(a) Ubicación.** `estado_anterior` se inicializa en `"cacao"` en `setup-agentes` (línea 273) y nunca vuelve a actualizarse. Además, `set transiciones_acumuladas transiciones_acumuladas + transiciones_tick` está dentro de `ask campesinos` (línea 325).

**(b) Tesis frente a código.** La tesis analiza cambios porcentuales en las transiciones de cultivos ilícitos hacia opciones legales, pero al permanecer `estado_anterior = "cacao"` la condición `estado_anterior = "coca_ilicita"` jamás se activa; si se activara, el bucle la sumaría cientos de veces en el mismo tick.

**(c) Evidencia en datos.** `transiciones_acum = 0` en las 18.150 filas de `referencia_v0_5x30.csv`.

**(d) Corrección prevista (v1).** Actualizar `set estado_anterior estado` al comienzo de la decisión de cada campesino y sumar `transiciones_tick` a `transiciones_acumuladas` una sola vez por tick fuera de `ask campesinos`.

**(e) Pruebas.** Actuales: `test_err06_estado_anterior_nunca_se_actualiza_y_el_acumulado_esta_dentro_del_bucle`, `test_err06_transiciones_acumuladas_siempre_cero`. Para `v1`: `test_v1_diez_transiciones_forzadas_suman_diez`.

## ERR-07. Ausencia efectiva del juego cooperativo y del valor de Shapley (E06)

**(a) Ubicación.** `formar-coaliciones` (líneas 410 a 425) no es llamado desde `setup` ni desde `go`, y su última línea reescribe `set tamano_coalicion_promedio 0` (línea 424). En `jugar-dilema`, la rama `ifelse coalicion_id > 0` (línea 476) nunca se ejecuta y referencia una variable local (`action_mia`) dentro de `of mi_coalicion`. Tampoco están implementados $v(S)$, el valor de Shapley ni condiciones de estabilidad del núcleo.

**(b) Tesis frente a código.** El marco central de la tesis propone coaliciones campesinas con función característica $v(S) = \sum [P_L q_i - c_i + \alpha_{10}X_{10} + \alpha_2 X_2] + B(S) + E(S)$ (Tabla 9) y reparto mediante el valor de Shapley. En la práctica, `v0` solo ejecuta un dilema del prisionero por vecindad.

**(c) Evidencia.** `coalicion_id` permanece en 0 durante toda la corrida y `tamano_coalicion_promedio` vale siempre 0, frente al tamaño de 5 a 7 que menciona el texto de la tesis.

**(d) Corrección prevista (v2).** Implementar en Python cooperativas locales de 3 a 12 productores por departamento con la función característica de la Tabla 9, cálculo exacto de Shapley hasta $|S| \le 10$ (y aproximación por muestreo de permutaciones de [Castro et al., 2009](https://doi.org/10.1016/j.cor.2008.04.004) si supera ese tamaño) y verificación de racionalidad individual. En `v1` se mantiene en 0 para conservar comparabilidad con NetLogo.

**(e) Pruebas.** Actual: `test_err07_formar_coaliciones_nunca_se_invoca_y_termina_en_cero`. Para `v2`: `test_v2_shapley_eficiencia`, `test_v2_shapley_jugador_nulo_y_simetria`, `test_v2_juego_de_4_jugadores_con_shapley_conocido`.

## ERR-08. Legitimidad constante durante toda la simulación (E02)

**(a) Ubicación.** `confianza` solo recibe valor en `setup-agentes` (`set confianza legitimidad`, línea 271). El procedimiento `evaluar-politica` (línea 549) nunca se llama y, aunque se llamara, modifica la global `legitimidad` sin propagarla a `confianza`.

**(b) Tesis frente a código.** En varias secciones la tesis describe aumentos de legitimidad según el escenario (0,35 en `parcial`, 0,60 en `total-buena`), mientras que en la Tabla 11 aparece 0,30 en todos los escenarios interpretado como rigidez institucional.

**(c) Evidencia en datos.** `legitimidad_prom` vale exactamente 0,30 en las 18.150 filas (la desviación estándar de $\approx 10^{-16}$ corresponde únicamente a precisión de punto flotante).

**(d) Corrección prevista (v2).** Hacer que `confianza` evolucione en cada tick dentro de $[0, 1]$ en función del cumplimiento efectivo de pagos, la erradicación sin sustitución previa y la violencia en el entorno del agente.

**(e) Pruebas.** Actuales: `test_err08_confianza_solo_se_asigna_en_setup_y_evaluar_politica_no_se_llama`, `test_err08_la_legitimidad_es_constante_en_0_3`. Para `v2`: `test_v2_legitimidad_tiene_varianza_temporal` y `test_v2_total_buena_supera_a_total_mala_en_legitimidad`.

## ERR-09. Desbalance de escalas monetarias en agravio, subsidios y pasta (E10, E18)

**(a) Ubicación.** En `calcular-grievance` (línea 455) los subsidios se calculan como `(…) * cumplimiento * scale_factor` para todos los campesinos, incluso en `base` y aunque cultiven coca ilícita. En la línea 449 se resta `costo_procesamiento * stock_coca` sin dividir por `capacidad` (a diferencia del ingreso bruto, que sí va dividido por `capacidad`). Después, `jugar-dilema` vuelve a multiplicar pagos por `scale_factor` (líneas 478–491).

**(b) Tesis frente a código.** Los subsidios representan transferencias condicionadas tipo PNIS comparables con el ingreso agropecuario del hogar. En el código, cada agente recibe $(1000+800+500+2000+3000) \times 0{,}85 \times 100 = 620.500$ desde el escenario `base`, frente a ingresos agrícolas de orden $10^1$ a $10^3$.

**(c) Evidencia en datos.** En el tick 120 el agravio medio es $-142{,}1$ en `base` (dominado por el subsidio incondicional) y salta a $+5{,}87 \times 10^6$ en `total-buena` (porque `ingreso_ilicito` pasa a 0 y el denominador `ingreso_ilicito + 1` cae a 1). La riqueza promedio termina en $+4{,}48 \times 10^9$ en `base` y en $-3{,}16 \times 10^9$ en `total-buena`.

**(d) Corrección prevista (v2).** Unificar todas las partidas monetarias en una misma unidad mensual por hogar, condicionar los subsidios a estar en zona habilitada y cooperando, normalizar el costo de procesamiento por `capacidad` y acotar el índice de agravio.

**(e) Pruebas.** Actuales: `test_err09_subsidios_sin_condicion_de_legalizacion_y_pasta_sin_dividir_por_capacidad`, `test_err09_el_agravio_y_la_riqueza_tienen_escalas_incoherentes`, `test_err09_subsidio_de_un_campesino_en_base_es_620500`. Para `v2`: `test_v2_subsidios_cero_en_base` y prueba por propiedades con `grievance` acotado en $[-1, 1]$.

## ERR-10. Implementación de Q-learning compartida y sin exploración (E11)

**(a) Ubicación.** `decidir-cultivo` (líneas 569 a 602) usa dos matrices globales `weights-cacao` y `weights-coca` compartidas por los 994 campesinos, recortadas en $\pm 100$ (líneas 600–601), sin término de exploración ($\varepsilon = 0$) y actualizadas antes de conocer la recompensa del turno actual ni el estado siguiente. En paralelo, `cosechar-y-mover` actualiza atributos individuales `q-cacao` y `q-coca` (líneas 503–508) que nunca se leen para decidir.

**(b) Tesis frente a código.** La tesis plantea aprendizaje por refuerzo individual con $\alpha = 0{,}1$ y $\gamma = 0{,}9$. En el código todos los agentes comparten un único vector de pesos que además se satura rápidamente en $\pm 100$ debido a las escalas de `ERR-09`.

**(c) Evidencia.** Verificación estática sobre `decidir-cultivo` y `cosechar-y-mover`.

**(d) Corrección prevista (v2).** Pasar a aproximación lineal TD(0) individual por agente con características escaladas, recompensas normalizadas, exploración $\varepsilon$-greedy decreciente y actualización al final del paso $(s, a, r, s')$, eliminando las variables duplicadas.

**(e) Pruebas.** Actual: `test_err10_q_learning_global_sin_exploracion_y_con_variables_muertas`. Para `v2`: `test_v2_entorno_estacionario_converge_a_la_accion_optima` y `test_v2_pesos_acotados_sin_recorte_forzado`.

## ERR-11. Sobrescritura de parámetros en `setup` y análisis de sensibilidad inoperante (E14, E15)

**(a) Ubicación.** `setup` (líneas 124 a 149) vuelve a fijar por código `legitimidad`, `cumplimiento`, `prob_eradication`, `vision`, `inicio_legalizacion`, `objetivo_coca` y `simulation_horizon_ticks`, anulando cualquier cambio hecho en los deslizadores o en BehaviorSpace. Por esa misma razón, `analizar-sensibilidad` (líneas 646 a 669) reinicia los valores que intenta explorar al invocar `setup`. En cuanto a la semilla, la línea 123 ya usa `random-seed semilla` gracias a C03 (en el documento original estaba fija en `42`).

**(b) Tesis frente a código.** Con `setup` pisando los parámetros no es posible obtener la variación de `cumplimiento` que reporta la sección de sensibilidad de la tesis.

**(c) Evidencia.** Verificación estática en `setup` y comprobación en `docs/auditoria_150_corridas.md` (sección 3) de que las 150 corridas de `v0` sí tienen variabilidad efectiva entre las semillas 1 a 30 gracias a C03.

**(d) Corrección prevista.** En **v1**, retirar de `setup` las asignaciones que pisan controles de interfaz, copiar `cumplimiento` en una variable interna `cumplimiento_actual` para no arrastrar cambios entre corridas de BehaviorSpace, ampliar el máximo del deslizador `semilla` y usar el vector oficial `1000..1049` (sección 2 del contrato). En **v2**, ejecutar el análisis de sensibilidad desde Python con `SALib` (método de Morris y barridos sobre `cumplimiento` y `prob_eradication`).

**(e) Pruebas.** Actual: `test_err11_setup_reescribe_los_sliders_y_la_sensibilidad_reinicia_los_parametros`. Para `v1`: `test_v1_slider_cumplimiento_cambia_el_resultado` y `test_v1_misma_semilla_misma_serie`.

## ERR-12. Probabilidad negativa en desmovilización y paso directo a policías (E13 y propuesta E20)

**(a) Ubicación.** `desmovilizacion-armados` (líneas 371 a 392) calcula la probabilidad por tick como `0.002 + 0.018 * (1 - coca_ilicita_actual / 300) + 0.01 * (1 - legitimidad_local)` fijando `coca_ilicita_max = 300` (línea 374), aunque el conteo de parches con coca llega a 2.500. Cuando la condición se cumple, ejecuta `set breed policias` (línea 385).

**(b) Tesis frente a código.** La tesis plantea que la reducción de economías ilícitas y la legitimidad incentivan la desmovilización gradual. En el código cada desmovilizado pasa a engrosar la policía erradicadora y la fórmula no está acotada al intervalo $[0, 1]$.

**(c) Evidencia en datos (hallazgo adicional propuesto como E20).** En `base` y `parcial`, con $\approx 2.056$ parches de coca ilícita en el tick 24 y legitimidad 0,30, la fórmula da $0{,}002 + 0{,}018 \times (1 - 2055{,}77 / 300) + 0{,}007 = -0{,}096 < 0$: nunca ocurre una sola desmovilización y `armados_activos` se queda exactamente en 500 en todas las semillas. En cambio, en `total-*`, como `coca_ilicita_actual` cae a 0 por decreto en el tick 24 (ERR-03), la probabilidad queda fija en $0{,}002 + 0{,}018 + 0{,}007 = 0{,}027$ durante los 96 ticks restantes. El valor esperado $500 \times (1 - 0{,}027)^{96} = 36{,}1$ coincide con la media observada en las corridas (36,1 con desviación de 4,9), lo que muestra que esa caída proviene de aplicar una tasa constante durante 96 pasos.

**(d) Corrección prevista.**
- **v1:** acotar la probabilidad a $[0, 1]$ con `max 0 (min 1 …)` manteniendo `coca_ilicita_max = 300` para limitarse a ajustes de cableado, y recalibrar ese denominador en `v2`.
- **v2:** separar el retiro efectivo de actores armados de una fracción parametrizable de reincorporación institucional, vinculada a la legitimidad local dinámica (ERR-08) y al techo real de parches con coca en Colombia.

**(e) Pruebas.** Actuales: `test_err12_desmovilizacion_convierte_en_policias_con_probabilidad_sin_acotar`, `test_err12_en_base_y_parcial_la_probabilidad_de_desmovilizar_es_negativa`, `test_err12_en_los_totales_los_armados_siguen_500_por_0_973_elevado_a_96`. Para `v1`/`v2`: propiedad `0 <= prob_desmovilizacion <= 1`.

## ERR-13. Choque de violencia que anula el 100 % de la riqueza (E09)

**(a) Ubicación.** `go`, línea 357: `set riqueza max list 0 (riqueza - (riqueza * 0.1 * scale_factor))`. Como `scale_factor = 100`, resta $10 \times \text{riqueza}$ y el `max` con 0 deja al campesino sin riqueza acumulada.

**(b) Tesis frente a código.** El factor `0.1` apunta a una pérdida del 10 % ante eventos de violencia, distorsionada al multiplicarse por `scale_factor`.

**(c) Evidencia.** Verificación estática en `go`.

**(d) Corrección prevista (v1).** Dejar `riqueza - (riqueza * 0.10)` sin `scale_factor`.

**(e) Pruebas.** Actual: `test_err13_el_choque_de_violencia_resta_riqueza_por_diez_por_escala`. Para `v1`: `test_v1_choque_de_violencia_resta_diez_por_ciento`.

## ERR-14. `prob_eradication` ausente en la erradicación efectiva y policías estáticos (E12)

**(a) Ubicación.** En `erradicacion-y-subsidios` (líneas 519 a 535) cada policía fuerza el cambio de cultivo de un campesino ilícito en radio 2 con probabilidad 1. La variable `prob_eradication` solo se usa en `calcular-riesgo` (línea 466), y los policías no cambian de posición en toda la corrida.

**(b) Tesis frente a código.** El parámetro `prob_eradication = 0,08` figura como probabilidad operativa de erradicación, pero en la práctica solo entra en la percepción subjetiva de riesgo.

**(c) Evidencia en datos.** En `base`, con 69 policías fijos, el número de erradicaciones por tick se mantiene cerca del tope de 69 (7.847 erradicaciones acumuladas en promedio por corrida; consistente con lo ya anotado en E12 de `docs/REGISTRO_DE_CAMBIOS.md`).

**(d) Corrección prevista.** En **v1**, condicionar la acción de cada policía a `random-float 1 < prob_eradication`. En **v2**, descontar además el stock erradicado en el parche (ERR-04) e incorporar patrullaje espacial.

**(e) Pruebas.** Actuales: `test_err14_la_erradicacion_ignora_prob_eradication_y_los_policias_no_se_mueven`, `test_err14_los_policias_erradican_casi_el_maximo_posible_por_tick`. Para `v1`: `test_v1_prob_eradication_cero_no_erradica`.

---

## Aspectos pendientes de contrastar

- **Efecto aislado de `ERR-05`, `ERR-13` y `ERR-14`.** En esta fase `v0` se mantiene congelado como referencia, así que el cambio cuantitativo de esos tres ajustes lo mediremos directamente al correr `v1`.
- **Script de gráficas de la tesis.** Las figuras del documento original mencionan un procesamiento en Python que no venía incluido en los insumos entregados, por lo que no es posible verificar cómo se construyeron esas tablas agregadas.
- **Factor hectáreas por parcela (`HA_POR_PARCELA`).** Queda acordado bajo la decisión D-03 de `docs/CONTRATO_INTERFAZ.md` para calibrarlo en `v2` sobre el corte del tick 24 de `v1` (253 000 ha UNODC).
