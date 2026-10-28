# Descripción ODD del modelo

Protocolo ODD (Overview, Design concepts, Details), según Grimm et al. (2020). Describe el modelo NetLogo v0; las diferencias de la versión en Python se anotan en cada sección y en el registro de cambios.

Responsables: secciones 1 a 3, I1; secciones 4 a 7, I2.

En este documento, "el código" es `netlogo/Legalizacion_Coca_Colombia_v0.nlogo`. Los identificadores E01–E19 remiten a los errores documentados en `docs/REGISTRO_DE_CAMBIOS.md`.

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

_Por completar con las cifras de la tesis (`ProyectoBase/`) para cada patrón esperado._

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

_Pendiente._ Emergencia, adaptación (Q-learning), objetivos, aprendizaje, predicción, percepción, interacción (dilema con vecinos), estocasticidad, colectivos (coaliciones), observación.

## 5. Inicialización

_Pendiente._ Base: `setup`, `setup-gis`, `setup-patches`, `setup-agentes`.

## 6. Datos de entrada

_Pendiente._ Shapefile GADM 4.1 nivel 1.

## 7. Submodelos

_Pendiente._ Agravio, riesgo, decisión de cultivo, dilema, cosecha y movimiento, erradicación, desmovilización, legalización.
