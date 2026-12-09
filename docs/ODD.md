# Descripción ODD del modelo

Protocolo ODD (Overview, Design concepts, Details), según Grimm et al. (2020). Describe el modelo NetLogo v0; las diferencias de la versión en Python se anotan en cada sección y en el registro de cambios.

Responsables: secciones 1 a 3, I1; secciones 4 a 7, I2.

En este documento, "el código" es `netlogo/Legalizacion_Coca_Colombia_v0.nlogo`. Los identificadores E01–E20 remiten a los errores documentados en `docs/REGISTRO_DE_CAMBIOS.md` y `docs/ERRATA_tesis.md`.

## 1. Propósito y patrones

### 1.1 Propósito

El modelo explora cómo distintas políticas de legalización regulada de la coca afectan, en un horizonte de 10 años, cuatro dimensiones del problema en Colombia:

- el área de cultivos de coca ilícita y legal;
- la cooperación de los campesinos con la economía legal (cacao o coca legal);
- la legitimidad del Estado ante los campesinos;
- la permanencia de los grupos armados ilegales.

Es un modelo híbrido con tres componentes:

1. **Simulación basada en agentes** sobre un mapa de Colombia por departamentos. Hay campesinos, policías y grupos armados.
2. **Teoría de juegos.** Los campesinos juegan un dilema cooperativo con sus vecinos. La tesis plantea además coaliciones con función característica v(S) y reparto por valor de Shapley, pero el código no las ejecuta (E06).
3. **Aprendizaje por refuerzo.** La decisión de cultivo se toma con una aproximación lineal de Q-learning.

El modelo compara cinco escenarios. La política se activa en el tick 24 (`inicio_legalizacion`):

| Escenario | Parches legalizados | Cumplimiento del Estado (`cumplimiento`) |
| --- | --- | --- |
| base | Ninguno | 0,85 (sin cambio) |
| parcial | Nariño y Cauca | 0,85 (sin cambio) |
| total-mala | Todos | 0,60 |
| total-buena | Todos | 1,0 |
| total-realista | Todos | Según la tesis, 0,85 con pago de los subsidios atrasados en el tick 100. En el código pasa a 1,0 en el tick 24, igual que total-buena (E04). |

`cumplimiento` es la fracción de los subsidios del PNIS que el Estado paga efectivamente.

### 1.2 Patrones

Los patrones sirven para juzgar si el modelo reproduce lo esperado. Se distinguen los que reporta la tesis de los que produce v0 por sus errores. Estos últimos solo sirven para validar la réplica legacy en Python, no como comportamiento deseado de v1 o v2.

| Patrón | Tesis | v0 (150 corridas, tick 120) | Causa en v0 |
| --- | --- | --- | --- |
| El área de coca alcanza una meseta | Meseta de 2.500 parcelas | Base y parcial ≈ 2.500 parcelas ilícitas | Los stocks crecen de forma logística sin depender de las decisiones ni de la cosecha (E03): todos los parches superan el umbral de 0,7 |
| La legalización total elimina la coca ilícita | Esperado | 0 parcelas ilícitas desde el tick 24 en los tres escenarios totales | Todos los parches quedan legalizados y el estado del campesino se fuerza a `coca_legal` (E05) |
| La cooperación sube con la legalización | Esperado | 44 % en base y parcial; 100 % en los totales | Mecánica en los totales (E05) |
| Los grupos armados se desmovilizan con la legalización | Esperado | 500 en base y parcial; 36 ± 1,7 en los totales | La desmovilización solo corre si hay legalización, y los desmovilizados se convierten en policías (E13) |
| La calidad del cumplimiento importa | total-buena > total-realista > total-mala | Los tres totales dan los mismos indicadores; solo difieren el agravio y la riqueza | Legitimidad fija (E02) y pago atrasado inactivo (E04) |
| La legalización parcial reduce la coca en Nariño y Cauca | Esperado | Parcial igual a base | El departamento se borra al inicializar (E01) |

Cifras reportadas en la Tabla 11 de la tesis (dos cortes temporales por celda, sin tick explícito en el original): coca ilícita 275 / 300 en `base`, 1.250 / 2.500 en `parcial` y 50→0 o 250→0 en `total-*`; cooperación 32 / 30 % en `base`, 42 / 40 % en `parcial`, 40 / 35 % en `total-mala` y `total-buena`, y 70 / 100 % en `total-realista`; legitimidad 0,30 / 0,30 en Tabla 11 (aunque el texto menciona 0,35 en `parcial` y 0,60 en `total-buena`); armados activos 500 / 500 en `base` y `parcial`, y reducción de 250 a 100, 50 y 0 en `total-mala`, `total-buena` y `total-realista`.

## 2. Entidades, variables de estado y escalas

### 2.1 Entidades

| Entidad | Tipo en NetLogo | Cantidad inicial | Papel |
| --- | --- | --- | --- |
| Parche | `patches` | 2.500 (50 × 50) | Parcela de terreno con stocks de cultivo, violencia y presencia ilícita |
| Campesino | `breed campesinos` | 994 | Decide qué cultivar (cacao, coca ilícita o coca legal), juega el dilema con sus vecinos y aprende |
| Policía | `breed policias` | 69 | Erradica la coca ilícita de los campesinos cercanos |
| Grupo armado | `breed armados` | 500 | Eleva la violencia y la presencia ilícita a su alrededor; puede desmovilizarse |
| Observador | variables globales | 1 | Parámetros de la política, precios, pesos del aprendizaje e indicadores |

Las variables `vecinos` (campesinos dentro de `vision`) y las coaliciones (listas de campesinos) son colectivos, no entidades propias. Las coaliciones nunca se forman (E06).

### 2.2 Variables de los parches

| Variable | Tipo | Valor inicial | Significado |
| --- | --- | --- | --- |
| `stock_coca` | real ≥ 0 | U[0; 0,5), más bonos por departamento y violencia | Biomasa de coca, sin unidades. El parche cuenta como parcela con coca si supera 0,7 |
| `stock_cacao` | real ≥ 0 | U[0; 0,5) | Biomasa de cacao |
| `capacidad` | real | 100 + entero U{0..49}; con departamento, 100 + 100 · `stock_coca` | Capacidad de carga del crecimiento logístico. Como vale unos 100, los stocks crecen hasta 100–150 (E18) |
| `presencia_ilicita` | real [0, 1] | U[0; 0,5) | Presencia de economías ilícitas; la elevan los armados |
| `violencia_level` | real [0, 1] | N(0,3; 0,25) × multiplicador del departamento, acotada a [0, 1] | Nivel de violencia. Sin departamento (v0, por E01) no se acota en la inicialización |
| `legalizado` | booleano | falso | Verdadero si la política legalizó el parche |
| `departamento` | texto | `NAME_1` del shapefile | En v0 queda "" en todos los parches (E01). Fuera de Colombia `gis:apply-coverage` deja NaN (E16) |
| `economia_alternativa` | real [0, 1) | U[0; 1) | No interviene en ninguna regla |

Multiplicadores de violencia por departamento: Nariño 1,8; Cauca 1,6; Putumayo 1,5; Norte de Santander 1,4; Antioquia 1,2; el resto 1,0. Bonos de coca inicial, multiplicados por U[0; 1): Nariño 0,9; Cauca 0,8; Putumayo 0,7; Norte de Santander 0,6; Antioquia 0,5. La tabla `dept_coca_mult` se define pero no se usa.

### 2.3 Variables de los campesinos

| Variable | Valor inicial | Significado |
| --- | --- | --- |
| `estado` | "cacao" | Cultivo actual: "cacao", "coca_ilicita" o "coca_legal" |
| `estado_anterior` | "cacao" | Estado del tick anterior; nunca se actualiza (E17) |
| `riqueza` | U[0; 1) × 100 | Riqueza acumulada, en unidades del modelo |
| `aversion_riesgo` | U[0; 1) | Peso del riesgo percibido; se imita del vecino más rico |
| `confianza` | `legitimidad` (0,30) | Confianza en el Estado; nunca cambia (E02) |
| `grievance` | — | Agravio: diferencia relativa entre el ingreso ilícito y el legal más subsidios, ponderada por la desconfianza |
| `net_risk` | — | Riesgo neto: aversión × riesgo de erradicación y violencia |
| `ingreso_legal`, `ingreso_ilicito`, `subsidios` | — | Ingresos del tick según precios, stocks y cumplimiento |
| `pago` | 0 | Pago del dilema con los vecinos en el tick |
| `vecinos` | campesinos en radio `vision` (3) | Con quiénes juega el dilema |
| `q-cacao`, `q-coca` | 0 | Valores Q individuales; se actualizan pero no intervienen en la decisión (E11) |
| `alpha`, `gamma` | 0,1; 0,9 | Tasa de aprendizaje y factor de descuento |
| `state-features` | — | [agravio, riesgo neto, vecinos / 20], entrada de la aproximación lineal |
| `coalicion_id` | 0 | Coalición a la que pertenece; siempre 0 (E06) |

Los policías y los armados no tienen variables propias, solo su posición.

### 2.4 Variables globales

**Parámetros de la interfaz** (valores por defecto en `src/coca_abm/config.py`): `escenario`, `semilla` (42), `num-campesinos` (994), `num-policias` (69), `num-armados` (500), `prob_eradication` (0,08), `cumplimiento` (0,85), `legitimidad` (0,30), `vision` (3), `inicio_legalizacion` (24), `simulation_horizon_ticks` (120), `objetivo_coca` (253) y `exportar_imagenes?`. `setup` vuelve a fijar varios de ellos, así que los deslizadores no tienen efecto (E14).

**Constantes fijadas en `setup`:**
- Precios en COP: hoja de coca 2.164, pasta 2.164.216, clorhidrato 80.000.000 y cacao 2.450. Costo de procesamiento: 500.000.
- Subsidios del PNIS: AAI 1.000, ATI 800, SA 500, PPCC 2.000 y PPCL 3.000.
- Dinámica: `tasa_crecimiento` 0,09, `violencia_sd` 0,25, `umbral_movimiento` 0,40, `impuesto_legal` 0,15 y `scale_factor` 100.
- No intervienen en ninguna regla: `umbral_rebelion` 0,10, `periodo_PDCA` 20 y `subsidy_PPC`.

**Estado compartido:**
- `weights-cacao` y `weights-coca`: pesos de la aproximación lineal, matrices de 1 × 3 que empiezan en 0,1. Son globales y los comparten todos los campesinos (E11).
- `legalizacion`: verdadero desde la activación de la política.

**Indicadores:** `total_coca_ilicita_area`, `total_coca_legal_area`, `total_coca_area` (E19), `porcentaje_coop`, `legitimidad_promedio`, `grievance_promedio`, `riqueza_promedio`, `num-armados-activos`, `transiciones_acumuladas` (E08, E17) y `erradicaciones_tick`.

### 2.5 Escalas

- **Espacio.** Rejilla de 50 × 50 parches (`pxcor` y `pycor` de -25 a 24), con bordes que se envuelven (configuración por defecto de NetLogo).
  - El shapefile GADM 4.1 de departamentos se proyecta con `gis:set-world-envelope`, que conserva la proporción de aspecto. Por eso el mundo cubre de -4,23 a 15,91 de latitud y de -84,41 a -64,27 de longitud.
  - Cada parche mide unos 0,40° de lado, unos 45 km, es decir, cerca de 2.000 km² (200.000 ha).
  - 636 parches caen dentro de Colombia, unos 1,28 millones de km², frente a 1,14 millones reales.
  - El modelo no usa esa área física: sus indicadores cuentan parches ("parcelas").
- **Tiempo.** Un tick es un mes. Cada corrida dura 120 ticks (10 años). La legalización se activa en el tick 24, y el pago atrasado de total-realista debería ocurrir en el tick 100 (E04).

> **Diferencias en Python.** El entorno (`src/coca_abm/environment.py`, C12) guarda cada variable de parche en una matriz NumPy de 50 × 50, con la misma rejilla de departamentos que exporta NetLogo. En el modo `corregido`, fuera de Colombia las variables quedan en NaN y no cuentan como territorio, lo que corrige E01 y E16. El modo `legacy` reproduce v0.

## 3. Visión general de procesos y su secuencia

### 3.1 Inicialización (resumen)

`setup` fija los parámetros y las constantes y fija la semilla (`random-seed semilla`). Luego llama, en este orden:

1. `setup-gis`: carga el shapefile y asigna `departamento` con `gis:apply-coverage`.
2. `setup-world`: dibuja el mapa.
3. `setup-patches`: inicializa las variables de parche y borra el departamento (E01).
4. `setup-agentes`: crea los agentes en parches con departamento. Como no queda ninguno por E01, los ubica al azar en todo el mundo.

El detalle está en la sección 5.

### 3.2 Secuencia de un tick (`go`)

Cada `ask` recorre a los agentes en orden aleatorio. Las actualizaciones son asíncronas: cada agente ve los cambios de los que actuaron antes en el mismo tick.

1. **Decaimiento de violencia (1).** En cada parche, `violencia_level` ← 0,95 · `violencia_level` + N(0; `violencia_sd` / 5), acotada a [0, 1].
2. **Fin de la corrida.** Si `ticks` ≥ `simulation_horizon_ticks`, se cierran los archivos y la corrida termina.
3. **Activación de la política.** Si `ticks` = `inicio_legalizacion` y el escenario no es base, se ejecuta `activar-legalizacion`: se marcan los parches legalizados y se ajusta `cumplimiento`.
4. **Crecimiento.** En cada parche, crecimiento logístico de `stock_coca` y `stock_cacao` (tasa 0,09, límite `capacidad`), más otros dos decaimientos de violencia de 0,95 (E07).
5. **Primera ronda de campesinos.** Cada campesino:
   1. suma transiciones de ilícito a legal (E08, E17);
   2. calcula su agravio (`calcular-grievance`) y su riesgo (`calcular-riesgo`);
   3. decide el cultivo (`decidir-cultivo`, con la aproximación lineal de pesos globales), y en un parche legalizado su estado se fuerza a `coca_legal` (E05);
   4. juega el dilema con sus vecinos (`jugar-dilema`): calcula su pago y, con probabilidad 0,25, imita la aversión al riesgo del vecino más rico;
   5. cosecha y se mueve (`cosechar-y-mover`): suma el pago a su riqueza, actualiza `q-cacao` o `q-coca` y, con probabilidad 0,40, salta a un parche con departamento. En v0 no existe ninguno por E01, así que **los campesinos nunca se mueven**.
6. **Armados (movimiento).** Cada armado gira al azar y avanza un parche; si el destino no tiene departamento, retrocede. En v0 todos los parches tienen `departamento = ""` (E01), así que **los armados siempre vuelven a su parche**. Luego, en un radio de 2, suben la presencia ilícita (+0,05) y la violencia (+0,1 × multiplicador + ruido).
7. **Segunda ronda de campesinos.** Se repiten los pasos 5.2 a 5.5 (E07).
8. **Armados (efecto local).** En su propio parche suben la presencia ilícita (+0,05) y la violencia (+0,1).
9. **Choque de violencia.** Si la violencia del parche supera 0,7, con probabilidad 0,05 el campesino pierde su riqueza (E09: debería perder el 10 %) y su agravio sube 0,05.
10. **Erradicación y subsidios.** Cada policía elige un campesino con coca ilícita en un radio de 2 y lo pasa a cacao. Los policías no se mueven (E12). Después se suman los subsidios de los campesinos que cooperan.
11. **Indicadores y salida.** `actualizar-indicadores` calcula las áreas, la cooperación, la riqueza y la legitimidad. `append-csv` escribe la fila del CSV por corrida y `actualizar-colores` colorea el mapa.
12. **Sobrescritura del área.** `total_coca_area` ← suma de `stock_coca` de todos los parches (E19).
13. **Desmovilización.** Solo si hay legalización. Cada armado se desmoviliza con probabilidad 0,002 + 0,018 · (1 − parches ilícitos / 300) + 0,01 · (1 − confianza media de los campesinos en un radio de 5). El desmovilizado se convierte en policía (E13).
14. `tick`. BehaviorSpace registra las métricas después de este paso.

Procedimientos que existen pero nunca se llaman: `formar-coaliciones` (E06), `evaluar-politica` (E02) y `analizar-sensibilidad` (E15).

**Consecuencia espacial en v0.** Por E01 ningún agente cambia de parche en toda la corrida: los campesinos y los armados se quedan donde los ubicó `setup-agentes`, y los policías nunca se mueven (E12). La dinámica espacial se reduce a las vecindades iniciales.

## 4. Conceptos de diseño

### 4.1 Principios básicos

El modelo articula tres enfoques teóricos sobre la transición de economías ilícitas a legales:

1. **Agravio relativo e incentivos institucionales** (inspirado en Epstein, 2002): cada campesino contrasta el retorno potencial de la coca ilícita con la suma de ingresos legales y transferencias estatales del PNIS, ponderado por su desconfianza hacia el Estado (`1 - confianza`).
2. **Dilema social en vecindad y acción colectiva:** la rentabilidad de optar por cultivos legales (`cacao` o `coca_legal`) frente a `coca_ilicita` depende de cuántos vecinos cooperan o desertan en el radio `vision`. Aunque el marco teórico de la tesis plantea un juego cooperativo con función característica $v(S)$, reparto por valor de Shapley y verificación del núcleo, en `v0` dicho bloque nunca se invoca (E06).
3. **Aprendizaje por refuerzo con aproximación lineal:** la elección entre `cacao` y `coca_ilicita` compara dos funciones lineales de valor de acción evaluadas sobre tres características locales (`grievance`, `net_risk` y densidad vecinal).

### 4.2 Emergencia

En el diseño conceptual deberían emerger la trayectoria territorial de sustitución, el porcentaje de cooperación y el ritmo de desmovilización armada. En `v0`, sin embargo, buena parte de las salidas agregadas está determinada de forma mecánica por errores del código original:

- el área con coca crece de manera exógena hasta saturar los 2.500 parches sin intervención de las decisiones campesinas ni de la erradicación (E03);
- en los escenarios `total-*`, desde el tick 24 todos los parches pasan a `legalizado = true`, la coca ilícita cae a 0 por definición y el estado de los campesinos se fija en `coca_legal` elevando la cooperación al 100 % (E05);
- la legitimidad permanece constante en 0,30 (E02) y el conteo de transiciones en 0 (E17);
- sí emergen de la interacción local y del aprendizaje la fracción de cooperación en `base` y `parcial` (≈ 44 % al tick 120), la dispersión de riqueza y agravio entre semillas, y la secuencia aleatoria de erradicaciones policiales.

### 4.3 Adaptación

Los campesinos adaptan su comportamiento por tres vías:

1. eligen su cultivo (`estado`) comparando las aproximaciones lineales `q-cacao-approx` y `q-coca-approx`, salvo imposición directa de `coca_legal` en parches legalizados (E05);
2. adoptan, con probabilidad 0,25 por ronda, la `aversion_riesgo` del vecino con mayor `riqueza` dentro de su radio de visión;
3. intentan reubicarse con probabilidad `umbral_movimiento` (0,40) hacia un parche con departamento válido (inactivo en `v0` por E01).

Los grupos armados intentan desplazarse un parche en dirección aleatoria cada tick (también anulado en `v0` por E01) y, cuando `legalizacion = true`, pueden desmovilizarse y pasar a `policias` (E13). Los policías mantienen posición fija y erradican de forma reactiva (E12).

### 4.4 Objetivos

Los campesinos buscan incrementar el retorno económico de cada ciclo descontando implícitamente el riesgo percibido, aunque no optimizan una función de utilidad intertemporal explícita: la elección es codiciosa (*greedy*) respecto a los valores estimados `q-cacao-approx` y `q-coca-approx`, con empate resuelto hacia `coca_ilicita`. Policías y grupos armados siguen reglas de comportamiento sin función objetivo explícita.

### 4.5 Aprendizaje

En `v0` coexisten dos esquemas de aprendizaje por refuerzo desacoplados (E11):

1. **Aproximación lineal global (`decidir-cultivo`), que gobierna la decisión:** dos vectores de pesos de dimensión $1 \times 3$, `weights-cacao` y `weights-coca`, inicializados en 0,1 y **compartidos por los 994 campesinos**. En cada turno del agente se actualizan con tasa $\alpha = 0{,}1$ usando la recompensa escalada del turno previo (`pago / scale_factor`), sin término de estado siguiente ($\gamma = 0$ efectivo en la regla lineal), sin exploración ($\varepsilon = 0$) y con recorte componente a componente en $[-100, 100]$.
2. **Q-learning tabular individual (`cosechar-y-mover`), sin efecto en la decisión:** cada campesino actualiza `q-cacao` o `q-coca` con $\alpha = 0{,}1$, $\gamma = 0{,}9$ y recompensa `pago - net_risk`, pero ninguna regla posterior lee esas dos variables.

> **Diferencias en Python.** En `modo="v2"` (`PoliticaQLearningLineal` en `src/coca_abm/learning.py`, `ERR-10`), cada campesino mantiene sus propios vectores lineales de dimensión 4 sobre `[1, grievance, net_risk, densidad_vecinal]` para `"cacao"`, `"coca_legal"` y `"coca_ilicita"`, elige mediante exploración $\varepsilon$-greedy decreciente con bono UCB sobre acciones poco visitadas (sin imponer `"coca_legal"` por decreto en zonas legalizadas, `ERR-03`) y actualiza sus pesos al cierre del turno sobre `(s, a, r, s')` con paso semi-gradiente TD(0) normalizado ($\gamma = 0{,}9$) sin recorte artificial en $\pm 100$.

### 4.6 Predicción

La predicción de retornos futuros es implícita: en la regla activa proviene del producto interno entre los pesos globales y `state-features`, mientras que la anticipación descontada $\gamma \max(Q_{\text{cacao}}, Q_{\text{coca}})$ solo se calcula en la actualización tabular inactiva (E11).

### 4.7 Percepción

- **Campesinos:** leen sin error las variables de su parche actual (`stock_coca`, `stock_cacao`, `capacidad`, `presencia_ilicita`, `violencia_level`, `legalizado`), el parámetro global `cumplimiento`, el estado y la riqueza de `campesinos in-radius effective_vision` (radio 3, que en NetLogo **incluye al propio agente**), y los pesos globales `weights-cacao` y `weights-coca`.
- **Policías:** detectan a los campesinos con `estado = "coca_ilicita"` en radio 2.
- **Grupos armados:** leen el `departamento` del parche destino al moverse y, durante la desmovilización, observan el conteo global de parches con coca ilícita y la confianza media de los campesinos en radio 5 (usando `legitimidad` global si no hay ninguno cercano, C09).

### 4.8 Interacción

- **Campesino–campesino:** juego simultáneo por vecindad en radio 3 (con pagos proporcionales al número de cooperadores `num_C` y desertores `num_D`) e imitación social de `aversion_riesgo` hacia el vecino más rico.
- **Policía–campesino:** erradicación directa en radio 2, cambiando `estado` de `"coca_ilicita"` a `"cacao"`.
- **Armado–entorno–campesino:** interacción indirecta mediada por los parches; los armados incrementan `presencia_ilicita` y `violencia_level` en radio 2 y en su parche actual, lo que eleva `net_risk` y dispara choques de pérdida patrimonial sobre los campesinos ubicados en parches con `violencia_level > 0,7`.

### 4.9 Estocasticidad

Toda la aleatoriedad proviene de un único generador inicializado con `random-seed semilla` (C03). Interviene en:

- la asignación inicial de stocks, capacidades, presencia ilícita y violencia normal en los parches, así como la posición, riqueza y aversión al riesgo iniciales de los agentes;
- el orden aleatorio de ejecución de `ask patches`, `ask campesinos`, `ask armados` y `ask policias` en cada tick;
- las ramas de procesamiento ilícito en `calcular-grievance` (probabilidad 0,10 de clorhidrato y 0,35 de pasta más clorhidrato frente a hoja);
- el ruido normal de violencia en parches, la imitación vecinal (0,25), la decisión de migrar (0,40) y la elección uniforme de destino o de objetivo de erradicación (`one-of`);
- el choque de violencia (probabilidad 0,05 cuando `violencia_level > 0,7`) y la probabilidad de desmovilización de cada armado.

### 4.10 Colectivos

El único colectivo operativo en `v0` es el conjunto local `vecinos` de cada campesino (`campesinos in-radius 3`, incluido el propio agente). La lista global `coaliciones` y el identificador `coalicion_id` pertenecen al diseño de cooperativas, pero `formar-coaliciones` nunca se invoca y sobrescribe `tamano_coalicion_promedio` con 0 al finalizar (E06).

Si se invocara, formaría coaliciones entre vecinos con `confianza > 0,5` que aún no pertenecen a ninguna. Como la confianza queda fija en `legitimidad` = 0,30 (E02), tampoco se formaría ninguna. Además, la coalición toma a todos los vecinos elegibles, sin tope de tamaño (E22), y la lista se vacía sin reiniciar `coalicion_id` (E21).

> **Diferencias en Python.** `src/coca_abm/cooperative.py` ofrece dos gestores de coaliciones para `ModeloCoca(gestor_coaliciones=...)`, que se forman en cada tick antes del dilema. `GestorCoalicionesNetLogo` replica `formar-coaliciones` con sus errores (C24). `GestorCoalicionesShapley` (v2, C25) agrega un tope de 5 miembros y reparte por valor de Shapley de la v(S) de la tesis. En `v1` solo hay coaliciones si el parámetro `legitimidad` supera 0,5 (E14 corregido); en `modo="v2"`, `GestorCoalicionesShapley` queda activo por defecto y se enciende de manera endógena cuando la `confianza` dinámica de los campesinos supera 0,5 (`ERR-07` y `ERR-08`), aun partiendo de `legitimidad = 0,30`.

### 4.11 Observación

En cada corrida, BehaviorSpace registra en el tick 0 (tras `setup`) y al cierre de cada uno de los 120 pasos (tras `tick`) doce métricas: `total_coca_ilicita_area`, `total_coca_legal_area`, `total_coca_area` (sobrescrita como suma de stocks en `go`, E19), `porcentaje_coop`, `legitimidad_promedio`, `grievance_promedio`, `num-armados-activos`, `riqueza_promedio`, `transiciones_acumuladas`, `erradicaciones_tick`, `mean [violencia_level] of patches` y `mean [presencia_ilicita] of patches`. En paralelo, `append-csv` escribe un archivo individual de 120 filas antes de `tick` donde `coca_total` conserva el conteo de parcelas. Para unificar salidas entre NetLogo y Python se adoptó el esquema de 17 columnas definido en `docs/CONTRATO_INTERFAZ.md` y validado por `src/coca_abm/contrato.py`.

## 5. Inicialización

El procedimiento `setup` ejecuta los pasos siguientes para un `escenario` y una `semilla` dados:

1. **Reinicio y tablas regionales:** llama a `clear-all`, fija `violencia_sd = 0,25` y construye las tablas `dept_violencia_mult` (Nariño 1,8; Cauca 1,6; Putumayo 1,5; Norte de Santander 1,4; Antioquia 1,2; `"Colombia"` 1,0) y `dept_coca_mult` (definida pero nunca consultada).
2. **Semilla y parámetros globales:** aplica `random-seed semilla` (C03) y asigna precios, subsidios PNIS, tasas y horizontes. En `v0` estas asignaciones pisan los deslizadores `legitimidad` (0,30), `prob_eradication` (0,08), `cumplimiento` (0,85), `vision` (3), `inicio_legalizacion` (24), `objetivo_coca` (253) y `simulation_horizon_ticks` (120) (E14). Las matrices globales `weights-cacao` y `weights-coca` ($1 \times 3$) se inicializan con 0,1 en sus tres entradas.
3. **Carga cartográfica (`setup-gis`):** intenta leer `gadm41_COL_1.shp`, ajusta la envolvente del mundo conservando la proporción de aspecto (`gis:set-world-envelope`) y transfiere el atributo `NAME_1` a la variable de parche `departamento` mediante `gis:apply-coverage` (`gis_ok = true`, C04). En la rejilla de $50 \times 50$, 636 parches reciben nombre de departamento (31 departamentos; Nariño 20 y Cauca 16) y los 1.864 parches fuera de Colombia reciben `NaN` numérico, no cadena vacía (E16). Si la carga falla, redimensiona el mundo a $41 \times 41$ (`-20..20`) y asigna `departamento = "Colombia"` a todos los parches.
4. **Inicialización de parches (`setup-patches`):** en cada parche asigna `stock_coca` $\sim U[0; 0{,}5)$, `stock_cacao` $\sim U[0; 0{,}5)$, `capacidad` $= 100 + U\{0,\dots,49\}$, `presencia_ilicita` $\sim U[0; 0{,}5)$, `economia_alternativa` $\sim U[0; 1)$, `legalizado = false` y `violencia_level` $\sim N(0{,}3;\, 0{,}25)$. En `v0`, la línea `set departamento ""` (E01) borra el atributo antes del condicional `if departamento != ""`, impidiendo que se apliquen los multiplicadores de violencia, el recorte de violencia a $[0, 1]$, los bonos departamentales de coca y el ajuste `capacidad = 100 + 100 · stock_coca`.
5. **Creación de agentes (`setup-agentes`):** crea 994 `campesinos`, 69 `policias` y 500 `armados`. Cada uno busca `one-of patches with [departamento != ""]`; al estar vacío en `v0` por E01, todos se ubican con coordenadas continuas uniformes `(random-xcor, random-ycor)` sobre los 2.500 parches. Cada campesino inicia con `riqueza` $\sim 100 \cdot U[0; 1)$, `aversion_riesgo` $\sim U[0; 1)$, `confianza = legitimidad` (0,30), `estado = "cacao"`, `estado_anterior = "cacao"`, `pago = 0`, `vecinos = campesinos in-radius 3`, `q-cacao = 0`, `q-coca = 0`, `alpha = 0,1`, `gamma = 0,9` y `coalicion_id = 0`.
6. **Indicadores iniciales y reloj:** inicializa en 0 los acumuladores e indicadores globales (salvo `legitimidad_promedio = 0,30` y `num-armados-activos = 500`, sin invocar `actualizar-indicadores`, por lo que en el tick 0 `porcentaje_coop` y `riqueza_promedio` se reportan como 0), ejecuta `reset-ticks` y abre el CSV individual de la corrida.

> **Diferencias en Python.** `Entorno.crear` (`src/coca_abm/environment.py`) reproduce exactamente `v0` en modo `"legacy"` y aplica los multiplicadores regionales sobre los 636 parches válidos dejando `NaN` fuera de Colombia en modo `"corregido"` (`v1`). En `ModeloCoca` (`src/coca_abm/model.py`), el modo `"v1"` conserva los parámetros recibidos en `Parametros` sin sobrescribirlos (corrige E14), ubica agentes solo en `celdas_validas()` y calcula los indicadores reales del estado inicial en el tick 0.

## 6. Datos de entrada

El modelo no consume series temporales exógenas durante la simulación; toda la entrada externa se carga en `setup`:

- **Cartografía administrativa:** shapefile GADM 4.1 de Colombia nivel 1 (`gadm41_COL_1.shp` y archivos asociados `.shx`, `.dbf`, `.prj`, `.cpg`), campo `NAME_1`. No se redistribuye en el repositorio por licencia; se obtiene con `python scripts/descargar_shapefile.py`.
- **Rejilla departamental precalculada para Python:** `data/referencia/departamentos_netlogo_50x50.csv` (generada con `scripts/exportar_rejilla_netlogo.py` en NetLogo 6.4.0), que almacena únicamente `(pxcor, pycor, departamento)` para garantizar que NetLogo y Python operen sobre los mismos 636 parches territoriales (C12).

## 7. Submodelos

### 7.1 Crecimiento de cultivos y dinámica base de violencia (`go`)

Al inicio de cada tick, en cada parche la violencia decae con perturbación gaussiana acotada:

$$V_p \leftarrow \min\!\big(1,\; \max(0,\; 0{,}95\,V_p + \varepsilon_p)\big), \qquad \varepsilon_p \sim N(0,\, \sigma_v / 5)$$

con $\sigma_v = \text{violencia\_sd} = 0{,}25$. Después de evaluar la activación de política, `stock_coca` ($S_c$) y `stock_cacao` ($S_k$) siguen un crecimiento logístico independiente de los agentes (E03) con tasa $r = 0{,}09$ y techo $K_p = \text{capacidad}$:

$$S \leftarrow \min\!\left(K_p,\; S + r\,S\left(1 - \frac{S}{K_p}\right)\right)$$

En `v0` se aplican a continuación dos multiplicaciones adicionales $V_p \leftarrow \min(1,\, 0{,}95\,V_p)$ en el mismo tick, produciendo una atenuación efectiva de $0{,}95^3 \approx 0{,}857$ antes de la acción armada (E07; corregido a un único decaimiento en `v1`).

> **Diferencias en Python (`v2`).** En `modo="v2"` (`paso_violencia_base` y `paso_stocks_v2` en `src/coca_abm/economy.py`, `ERR-04`), `presencia_ilicita` decae también en cada tick (`× 0,85`) para evitar su saturación irreversible en 1,0 cuando los grupos armados se retiran; `stock_coca` crece únicamente en los parches con cultivadores activos de coca y decae por abandono (`tasa_abandono_coca = 0,12`) o sustitución activa hacia cacao; y `coca_ilicita`, `coca_legal` y `coca_total` se expresan en hectáreas equivalentes mediante `HA_POR_PARCELA = 453,665184` (`D-03`), separando la fracción legal por la proporción de cultivadores legales en cada parche.

### 7.2 Agravio e ingresos (`calcular-grievance`)

Para un campesino ubicado en el parche $p$ con stock de coca $S_c$, stock de cacao $S_k$ y capacidad $K_p$:

1. **Ingresos ilícitos candidatos:**
   - hoja: $I_{\text{hoja}} = \dfrac{S_c \cdot P_{\text{hoja}}}{K_p}$;
   - pasta: $I_{\text{pasta}} = \dfrac{S_c \cdot 10{,}3 \cdot P_{\text{pasta}}}{\max(1, K_p)} - c_{\text{proc}} \cdot S_c$ (donde el segundo término no se divide por $K_p$, volviendo muy negativo el retorno cuando $S_c \to K_p$, E18);
   - clorhidrato: con probabilidad 0,10, $I_{\text{hcl}} = \dfrac{S_c \cdot 1{,}03 \cdot P_{\text{hcl}}}{\max(1, K_p)} - 2\,c_{\text{proc}}$; en caso contrario $0$.
   Con probabilidad 0,35 el agente toma $I_{\text{ilícito}} = I_{\text{pasta}} + I_{\text{hcl}}$ y con probabilidad 0,65 toma $I_{\text{ilícito}} = I_{\text{hoja}}$.
2. **Ingreso legal y subsidios:** $I_{\text{legal}} = \dfrac{S_k \cdot P_{\text{cacao}}}{\max(1, K_p)}$ y $\text{subsidios} = (1000 + 800 + 500 + 2000 + 3000) \cdot \text{cumplimiento} \cdot \text{scale\_factor}$, asignados en `v0` a todo campesino sin condicionar a legalización ni cooperación (E10). Si el parche está legalizado y `estado = "coca_legal"`, el ingreso ilícito neto de impuesto pasa al legal: $I_{\text{legal}} \leftarrow I_{\text{legal}} + (1 - \tau)\,I_{\text{ilícito}}$ ($\tau = 0{,}15$) e $I_{\text{ilícito}} \leftarrow 0$.
3. **Índice de agravio:**

$$\text{grievance} = \frac{I_{\text{ilícito}} - (I_{\text{legal}} + \text{subsidios})}{I_{\text{ilícito}} + 1}\,(1 - \text{confianza})$$

> **Diferencias en Python (`v2`).** En `modo="v2"` (`calcular_ingresos_y_agravio` en `src/coca_abm/economy.py`, `ERR-09`), precios en COP/kg se llevan a miles de COP y tanto el rendimiento de pasta/clorhidrato como el paquete semestral PNIS se mensualizan (`MESES_POR_SEMESTRE = 6`), normalizando el costo de procesamiento por la productividad del parche, eliminando el factor extra `scale_factor` en `subsidios`, restringiendo los subsidios a campesinos cooperadores dentro de parches habilitados y acotando el agravio de forma simétrica en $[-1, 1]$ mediante $(I_{\text{ilíc}} - I_{\text{leg,disp}}) / (I_{\text{ilíc}} + I_{\text{leg,disp}} + 1) \cdot (1 - \text{confianza})$.

### 7.3 Riesgo percibido (`calcular-riesgo`)

Si `legalizacion = true` y el parche actual está `legalizado`, el riesgo de arresto es 0; en caso contrario:

$$\text{riesgo\_arresto} = p_{\text{errad}}\,(1 - \text{presencia\_ilicita}_p) + 0{,}2\,\text{violencia\_level}_p, \qquad \text{net\_risk} = \text{aversion\_riesgo} \cdot \text{riesgo\_arresto}$$

> **Diferencias en Python (`v2`).** En `modo="v2"` (`ERR-03`), los cultivos legales (`"cacao"` y `"coca_legal"`) tienen `net_risk = 0`, mientras que quien mantiene `"coca_ilicita"` dentro de un parche legalizado conserva riesgo positivo de fiscalización estatal.

### 7.4 Decisión de cultivo y actualización lineal (`decidir-cultivo`)

1. Recalcula `calcular-grievance` y `calcular-riesgo` (sobrescribiendo la llamada inmediata anterior en `go`) y construye el vector de características $\mathbf{f} = [\text{grievance},\; \text{net\_risk},\; |\text{vecinos}| / 20]^\top$.
2. Evalúa $Q_{\text{cacao}} = \mathbf{w}_{\text{cacao}} \cdot \mathbf{f}$ y $Q_{\text{coca}} = \mathbf{w}_{\text{coca}} \cdot \mathbf{f}$. Asigna `"cacao"` si $Q_{\text{cacao}} > Q_{\text{coca}}$ y `"coca_ilicita"` en caso contrario.
3. Si `legalizacion = true` y el parche está `legalizado`, fuerza `estado = "coca_legal"` (E05).
4. Si `estado_anterior = "coca_ilicita"` y el nuevo `estado` es `"cacao"` o `"coca_legal"`, incrementa `transiciones_tick` (inoperante en `v0` porque `estado_anterior` nunca cambia desde `"cacao"`, E17; en `v1` se guarda `estado_anterior` al inicio del turno y el acumulado se suma una vez por tick fuera del bucle, corrigiendo E08 y E17).
5. Con recompensa escalada $r = \text{pago} / \text{scale\_factor}$ (proveniente de la ronda previa), calcula el error $\delta = r - Q_a$, actualiza el vector global correspondiente $\mathbf{w}_a \leftarrow \text{clip}(\mathbf{w}_a + \alpha\,\delta\,\mathbf{f},\, -100,\, 100)$ y deja compartido el nuevo peso para el siguiente campesino del turno (E11).

### 7.5 Dilema cooperativo e imitación (`jugar-dilema`)

1. Actualiza `vecinos` como `campesinos in-radius effective_vision` (radio 3 sobre toro $50 \times 50$, incluyendo al propio agente). Cuenta cooperadores $n_C$ (`cacao` o `coca_legal`) y desertores $n_D$ (`coca_ilicita`).
2. Como `coalicion_id = 0` en todos los agentes (E06), ejecuta siempre la rama individual:
   - si el agente coopera (`C`): $\text{pago} = n_C \cdot (I_{\text{legal}} + \text{subsidios}) \cdot \text{scale\_factor}$ (segunda multiplicación por `scale_factor`, E10);
   - si el agente deserta (`D`): $\text{pago} = \big(n_C \cdot I_{\text{ilícito}} + 0{,}5\,n_D \cdot I_{\text{ilícito}}\big) \cdot \text{scale\_factor}$.
3. Identifica entre `vecinos` a quienes alcanzan la `riqueza` máxima, elige uno al azar (`mejor`) y con probabilidad 0,25 copia su `aversion_riesgo`.

La rama en coalición (`coalicion_id > 0`), que nunca se ejecuta en `v0`, calcula un beneficio total de la coalición y lo reparte según la contribución. Pero `mi_coalicion with [action_mia = "C"]` y `sum [contribucion] of mi_coalicion` leen las variables locales del campesino que calcula, así que cada miembro cobra el beneficio total entre n² (E23). Si ese pago queda bajo el 90 % del pago individual $n_C \cdot (I_{\text{legal}} + \text{subsidios}) \cdot \text{scale\_factor} + 0{,}5\,n_D \cdot I_{\text{ilícito}} \cdot \text{scale\_factor}$, la coalición se disuelve y el campesino cobra el pago individual.

> **Diferencias en Python.** Con `GestorCoalicionesShapley` (C25), cada miembro cobra su valor de Shapley de $v(S) = \sum_{i \in S}\big[b_i + (\alpha_2 X_{2i} + \alpha_{10} X_{10i})\,|b_i|\big] + B(S) - E(S)$, donde $b_i$ es su pago individual del dilema; $X_{2i}$ es `economia_alternativa` de su parche y $X_{10i}$ su riqueza normalizada; $B(S)$ es la prima por cero desvíos y $E(S)$ la sanción esperada de los miembros ilícitos. Se conserva la regla de salida de NetLogo. Los supuestos y el impacto están en el registro (C25).

### 7.6 Cosecha, Q tabular y movimiento (`cosechar-y-mover`)

Suma `pago` a `riqueza`, define $\text{recompensa} = \text{pago} - \text{net\_risk}$ y actualiza `q-cacao` (si `estado = "cacao"`) o `q-coca` (en otro caso) mediante $Q \leftarrow Q + \alpha\big(\text{recompensa} + \gamma \max(Q_{\text{cacao}}, Q_{\text{coca}}) - Q\big)$ (sin lectura posterior, E11). Luego, con probabilidad `umbral_movimiento` (0,40), selecciona al azar un parche con `departamento != ""` y `pcolor != black`, se traslada a su centro y recalcula `vecinos`. En `v0` ese conjunto de destino es vacío por E01; en `v1` contiene los 636 parches de Colombia.

### 7.7 Grupos armados, choque de violencia y desmovilización (`go`, `desmovilizacion-armados`)

1. **Movimiento y difusión (ronda 1):** cada armado gira un ángulo entero uniforme en $\{0,\dots,359\}$, avanza 1 unidad y retrocede si el parche destino tiene `departamento = ""` (siempre retrocede en `v0` por E01). Sobre los parches en radio 2 incrementa `presencia_ilicita` en $+0{,}05$ (tope 1) y `violencia_level` en $+0{,}1 \cdot \text{mult}_{\text{depto}} + N(0, \sigma_v)$ (tope superior 1).
2. **Refuerzo local (ronda 2):** en su propio parche suma de nuevo $+0{,}05$ a `presencia_ilicita` y $+0{,}1$ a `violencia_level` (tope 1).
3. **Choque sobre campesinos:** si `violencia_level > 0,7` en el parche del campesino, con probabilidad 0,05 su agravio aumenta $+0{,}05$ y su riqueza pasa a $\max(0,\; \text{riqueza} - \text{riqueza} \cdot 0{,}1 \cdot \text{scale\_factor})$, lo que en `v0` la anula a 0 (E09; en `v1` se resta únicamente el 10 %, `0,10 · riqueza`).
4. **Desmovilización (`desmovilizacion-armados`):** si `legalizacion = true`, calcula una vez por tick el número de parches ilícitos $C_{\text{ilíc}} = \text{count patches with } [\text{stock\_coca} > 0{,}7 \text{ and not legalizado}]$ (C10) y para cada armado evalúa:

$$p_{\text{desmov}} = 0{,}002 + 0{,}018\left(1 - \frac{C_{\text{ilíc}}}{300}\right) + 0{,}01\,(1 - \bar{L}_{r \le 5})$$

   donde $\bar{L}_{r \le 5}$ es el promedio de `confianza` de los campesinos en radio 5 (o `legitimidad` global si no hay ninguno, C09). En `base` y `parcial`, cuando $C_{\text{ilíc}} > 450$, $p_{\text{desmov}} < 0$ (E20; acotada a $[0, 1]$ en `v1`). Si un uniforme $U[0, 1) < p_{\text{desmov}}$, el armado cambia su raza a `policias` en la misma coordenada (E13).

> **Diferencias en Python (`v2`).** En `modo="v2"` (`ERR-12`), la desmovilización solo se evalúa en parches con `legalizado = true`, emplea el techo territorial de 636 parches de Colombia, corrige el signo de la legitimidad local ($+0{,}015\,\bar{L}_{r \le 5}$) y reincorpora únicamente una fracción `tasa_reincorporacion_policia = 0,10` de los desmovilizados a la policía.

### 7.8 Erradicación policial y activación de escenarios (`erradicacion-y-subsidios`, `activar-legalizacion`)

- **Erradicación:** cada policía busca `one-of campesinos in-radius 2 with [estado = "coca_ilicita"]` y, si existe, cambia su `estado` a `"cacao"` y suma 1 a `erradicaciones_tick`. En `v0` esto ocurre con probabilidad 1 ignorando `prob_eradication` (E12); en `v1` cada policía actúa condicionado a $U[0, 1) < \text{prob\_eradication}$.
- **Activación de políticas (`activar-legalizacion`):** cuando `ticks = inicio_legalizacion` (24) y `escenario != "base"`, fija `legalizacion = true`. En `parcial` marca `legalizado = true` en los parches de Nariño y Cauca (0 en `v0` por E01; 36 en `v1`); en los tres `total-*` marca todos los parches del territorio. Luego ajusta `cumplimiento` a 0,60 en `total-mala` y a 1,0 en `total-buena` (y también en `total-realista` dentro de `v0`, dejando inalcanzable la condición `ticks = 100`, E04; en `v1`, `total-realista` conserva 0,85 hasta el tick 99 y sube a 1,0 cuando `ticks = 100` en `go`).

> **Diferencias en Python.** La arquitectura en `src/coca_abm/` separa las fórmulas deterministas de ingresos, agravio, riesgo, dilema, crecimiento y confianza (`economy.py`), las reglas de aprendizaje (`learning.py`), las políticas por escenario (`scenarios.py`), el juego cooperativo (`cooperative.py`), las tres clases de agentes Mesa (`agents/`) y el orquestador (`model.py`), manteniendo tres modos explícitos: `modo="legacy"` (réplica de `v0` verificada contra `data/referencia/referencia_v0_5x30.csv`), `modo="v1"` (cableado corregido con paridad estadística verificada contra `data/referencia/referencia_v1_5x50.csv`) y `modo="v2"` (mejoras estructurales: patrullaje policial espacial y descuento del 65 % del `stock_coca` al erradicar, evolución endógena de `confianza` en $[0, 1]$ y liquidación retroactiva en el tick 100 de los subsidios retenidos en `total-realista`, `ERR-02`, `ERR-08` y `ERR-14`).
