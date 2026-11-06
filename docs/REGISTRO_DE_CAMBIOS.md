# Registro de cambios del modelo

Proyecto: Modelo híbrido de legalización de la coca en Colombia (NetLogo → Python)
Práctica Empresarial II, Universidad Manuela Beltrán, 2026

Este registro documenta, por indicación del supervisor, **qué se cambió, por qué y qué impacto tiene sobre los escenarios**. Toda modificación al modelo debe agregarse aquí antes de integrarse.

## Versiones

| Versión | Archivo | Descripción | Fecha |
| --- | --- | --- | --- |
| Original | `ProyectoBase/Código Modelo Hibrido Final.docx` | Código entregado en Word, sin archivo `.nlogo` ni interfaz | Recibido oct. 2026 |
| v0 | `Legalizacion_Coca_Colombia_v0.nlogo` | Reconstrucción ejecutable: lógica original más los cambios mínimos para compilar, correr los cinco escenarios y ser reproducible | 21 oct. 2026 |
| v1 | `src/coca_abm/` (Python) y NetLogo `v1` | Réplica validada del motor (`legacy`) y correcciones de flujo y cableado (`v1`) | Sprints 2 y 3 |

## Cambios aplicados en v0

En el código, cada cambio está marcado con su identificador, por ejemplo `;; [C03]`.

| ID | Qué se cambió | Por qué | Impacto en los escenarios |
| --- | --- | --- | --- |
| C01 | Se unieron líneas que Word partió, incluidas cadenas de texto dentro de `user-message` y comentarios. | Con los saltos de línea dentro de cadenas el código no compila. | Ninguno. Solo sintaxis. |
| C02 | Se eliminó `set escenario "base"` de `setup`. | Sobrescribía el selector: cualquier escenario elegido en la interfaz o en BehaviorSpace se ejecutaba como "base". | **Alto.** Sin este cambio no es posible correr los escenarios parcial, total-mala, total-buena ni total-realista. |
| C03 | `random-seed 42` pasó a `random-seed semilla`, con un deslizador `semilla` (valor por defecto 42). | Con semilla fija todas las corridas son idénticas y no hay variabilidad para calcular promedios ni intervalos de confianza. | Con `semilla = 42` se conserva la secuencia aleatoria original. Variando la semilla se obtienen réplicas independientes. |
| C04 | Se agregó la bandera `gis_ok`. `setup-world` y `setup-patches` solo dibujan el mapa si el shapefile cargó. | El respaldo rectangular previsto en `setup-gis` no funcionaba: si el shapefile fallaba, `gis:fill` se ejecutaba sobre un mapa vacío y el modelo se detenía con error. | Ninguno sobre la dinámica. Permite correr el modelo sin shapefile, como indicó el supervisor. |
| C05 | Los `user-message` de `setup` y `setup-gis` se cambiaron por `print`. | `user-message` abre una ventana que detiene la ejecución y bloquea las corridas por lotes de BehaviorSpace. | Ninguno. Los mensajes aparecen en el Centro de Comandos. Los botones de exportación conservan su `user-message`. |
| C06 | Se quitó la extensión `sound` y las tres llamadas a `sound:play-note`. | La extensión no carga en equipos sin MIDI (servidores, ejecución sin interfaz): el modelo ni siquiera compila. Se detectó al probar el modelo en modo headless. Los sonidos eran solo decorativos. | Ninguno sobre resultados. |
| C07 | Se eliminó `wait 0.3` en la desmovilización de armados. | Pausaba toda la simulación 0,3 s por cada armado desmovilizado, lo que multiplica el tiempo de las corridas por lotes. | Ninguno sobre resultados. |
| C08 | Se eliminaron `profiler:start`, `profiler:stop` y `show profiler:report`. | Herramienta de depuración que imprimía un reporte cada 10 ticks. | Ninguno sobre resultados. |
| C09 | En la desmovilización, si un armado no tiene campesinos a 5 parches o menos, se usa `legitimidad` como legitimidad local. | `mean` de un conjunto vacío detiene el modelo con error. | Mínimo. Solo afecta a armados aislados, que antes provocaban un error. |
| C10 | El conteo de parches con coca ilícita en `desmovilizacion-armados` se calcula una vez por tick y no una vez por armado. | Rendimiento: recorrer 2.500 parches por cada uno de 500 armados en cada tick. | Ninguno. El valor es el mismo para todos los armados dentro del tick. |
| C11 | Se eliminó `clear-all-plots` de `export-graphics` y `guardar-todo-ahora`. La exportación final de imágenes depende del interruptor `exportar_imagenes?`. | Las gráficas se borraban justo antes de exportarlas, por lo que las imágenes salían vacías. En BehaviorSpace no se necesitan imágenes. | Ninguno sobre resultados. Las imágenes exportadas ahora muestran las curvas. |

## Elementos reconstruidos (no estaban en el código)

| Elemento | Valor usado | Fuente |
| --- | --- | --- |
| Variables de interfaz | `num-campesinos` 994, `num-policias` 69, `num-armados` 500, `prob_eradication` 0,08, `cumplimiento` 0,85, `legitimidad` 0,30, `vision` 3, `inicio_legalizacion` 24, `simulation_horizon_ticks` 120, `objetivo_coca` 253 | Tesis (sección de interfaz) y captura de la interfaz original |
| Selector de escenario | base, parcial, total-mala, total-buena, total-realista | Tesis y captura |
| Gráficas | "Dinámica de áreas", "Riqueza y legitimidad", "Coca Area Over Time", "Desmovilización de grupos armados" | Nombres exactos que usa `export-plot` en el código |
| Tamaño del mundo | 50 × 50 parches (-25 a 24), parche de 9 px | Supuesto respaldado por las pruebas: con el shapefile real el área satura en 2.500 parcelas, la misma meseta que reporta la tesis |
| Shapefile | GADM 4.1, Colombia, nivel 1 (`gadm41_COL_1.shp`) | Indicación del supervisor |
| Experimentos BehaviorSpace | `referencia_5x30` (5 escenarios × 30 semillas) y `prueba_rapida_5x2` | Plan de trabajo |

## Errores pendientes (se conservan en v0)

Estos errores de la lógica original **se mantienen a propósito en v0**. Así, las corridas de referencia representan el comportamiento del código entregado. Se corregirán en la versión en Python, cada uno con su propia fila en este registro y una comparación de resultados antes y después.

| ID | Error | Efecto observado o esperado |
| --- | --- | --- |
| E01 | `setup-patches` ejecuta `set departamento ""` en todos los parches después de cargar el GIS. | No se aplican los multiplicadores por departamento. Los agentes se ubican al azar, incluso fuera del mapa, y quedan inmóviles toda la corrida (`cosechar-y-mover` no halla destino y `armados` ejecutan siempre `back 1`). El escenario parcial no legaliza ningún parche. |
| E02 | La `confianza` de los campesinos nunca se actualiza y `evaluar-politica` nunca se llama. | La legitimidad promedio queda fija en 0,30 en todos los escenarios. |
| E03 | Los stocks de coca crecen igual sin importar la decisión de los campesinos, y la cosecha no los consume. | El área de coca mide la saturación del crecimiento logístico, no el comportamiento de los agentes. |
| E04 | El pago atrasado del tick 100 (total-realista) está dentro de `activar-legalizacion`, que solo se ejecuta en el tick 24. | Total-realista y total-buena tienen los mismos parámetros. |
| E05 | En parches legalizados el estado se fuerza a `coca_legal` sin decisión del agente. | La cooperación sube de forma mecánica al legalizar. |
| E06 | `formar-coaliciones` nunca se llama y termina con `set tamano_coalicion_promedio 0`. | La teoría de juegos cooperativos no opera: no hay coaliciones, v(S) ni valor de Shapley. |
| E07 | Las decisiones de los campesinos se ejecutan dos veces por tick en `go`. | Los ingresos y el aprendizaje se acumulan el doble por tick. |
| E08 | `transiciones_acumuladas` suma el contador del tick una vez por campesino. | Las transiciones acumuladas se sobrestiman. |
| E09 | El evento de violencia resta `riqueza × 0,1 × 100`. | La riqueza del campesino afectado cae a 0 en lugar de bajar 10 %. |
| E10 | Los subsidios se asignan a todos los campesinos (incluidos los ilícitos y el escenario base) y se multiplican dos veces por `scale_factor`. | Pagos de magnitud muy alta que saturan los pesos del aprendizaje en ±100. |
| E11 | Los pesos del Q-learning son globales (los comparten todos los agentes), no hay exploración y no se usa el estado siguiente. `q-cacao` y `q-coca` no intervienen en la decisión. | El aprendizaje no es individual y puede quedar atascado en una sola acción. |
| E12 | Los policías no se mueven, y `prob_eradication` solo entra en el cálculo del riesgo, no en la erradicación. | La erradicación depende solo de la posición inicial de los policías. |
| E13 | El desmovilizado se convierte en policía (`set breed policias`). | Cada desmovilización aumenta la fuerza de erradicación. |
| E14 | `setup` vuelve a fijar `legitimidad`, `cumplimiento`, `prob_eradication`, `vision`, `inicio_legalizacion`, `objetivo_coca` y `simulation_horizon_ticks`. | Los deslizadores de esos parámetros no tienen efecto. Variarlos en BehaviorSpace no cambia nada. |
| E15 | `analizar-sensibilidad` arma un comando inválido y `setup` reinicia los parámetros que intenta variar. | El procedimiento de sensibilidad no funciona. Se reemplazará por SALib en Python. |
| E16 | Con GIS, `gis:apply-coverage` no deja en "" los parches fuera de Colombia: les asigna el número NaN (en NetLogo 6.4.0 y 7.0.4), y `departamento != ""` es verdadero para ellos. | Hoy queda oculto por E01. Al corregir E01, los parches fuera del país contarían como territorio (con el shapefile real, 1.864 de 2.500 parches). En Python lo corrige el modo `corregido` del entorno (C12). |
| E17 | `estado_anterior` se asigna al crear el campesino y nunca se actualiza. | Las transiciones de ilícito a legal nunca se cuentan: `transiciones_acumuladas` siempre vale 0. Detectado en las corridas de prueba. |
| E18 | El ingreso por pasta resta `costo_procesamiento × stock_coca`, y el stock crece hasta 100–150. | El ingreso ilícito se vuelve muy negativo y, en los escenarios totales, la riqueza promedio termina negativa (del orden de −2 × 10⁹). Detectado en las corridas de prueba. |
| E19 | `actualizar-indicadores` calcula `total_coca_area` como conteo de parches con stock > 0,7, pero al final de `go` se sobrescribe con la suma de los stocks. | El CSV por corrida guarda el conteo, mientras que la gráfica "Coca Area Over Time" y la métrica de BehaviorSpace registran la suma (decenas o cientos de miles). **En `referencia_v0_5x30.csv`, `total_coca_area` es suma de stocks, no parcelas.** Detectado en la verificación manual. |
| E20 | En `desmovilizacion-armados`, la probabilidad usa `coca_ilicita_max = 300` sin acotar a `[0, 1]`. | Cuando hay más de 350 parches ilícitos (como en `base` y `parcial`, donde superan 2.000 desde el tick 24), la probabilidad resulta negativa (≈ −0,096) y nunca ocurre una desmovilización (`ERR-12`). |

## Pruebas realizadas a v0

Pruebas ejecutadas con NetLogo 6.4.0 en modo headless (sin interfaz) el 21 de octubre de 2026.

| Prueba | Configuración | Resultado |
| --- | --- | --- |
| Compilación y ejecución de los cinco escenarios | Experimento `prueba_rapida_5x2` (10 corridas, 120 ticks), sin shapefile | Las 10 corridas terminan sin errores. Unos 13 s por corrida con 2 hilos. |
| Respaldo rectangular | Sin archivos `gadm41_COL_1.*` en la carpeta | Se activa el respaldo (mundo de 41 × 41) y la simulación continúa (C04). |
| Rama GIS | Shapefile de prueba con el formato de GADM (campo `NAME_1`, UTF-8, nombres como "Nariño") | Carga sin errores (`gis_ok = true`). Los nombres con tilde se leen bien: 156 parches quedan asignados a Nariño cuando se omite E01. |
| Efecto de E01 en el escenario parcial | Mismo shapefile, 30 ticks | Con el código original: 0 parches legalizados. Sin la línea de E01: 312 parches legalizados (Nariño y Cauca). |
| Shapefile real GADM 4.1 (22 oct. 2026) | `gadm41_COL_1` descargado de gadm.org, mundo de 50 × 50 | Carga sin errores. Sin la línea de E01 se identifican 31 departamentos: Bogotá D.C. y San Andrés son demasiado pequeños para ocupar un parche. Solo 636 de 2.500 parches caen dentro de Colombia (los otros 1.864 confirman E16). Nariño ocupa 20 parches y Cauca 16, así que el escenario parcial legalizaría 36. |
| `prueba_rapida_5x2` con shapefile real | 10 corridas, 120 ticks, 2 hilos | Las 10 corridas terminan sin errores, en unos 28 s por corrida. El área de coca satura en 2.500 parcelas, igual que la meseta que reporta la tesis. Eso respalda el supuesto de un mundo de 50 × 50. |

| Verificación manual en la interfaz (22 oct. 2026) | Los 5 escenarios con semilla 42 hasta el tick 120, con el shapefile real, en NetLogo 7 | Los cinco terminan sin errores. El mapa y las cuatro gráficas se ven correctamente. Coincide con lo esperado: parcial igual a base; en los totales, coca ilícita en 0 desde el tick 24, cooperación del 100 % y 29 armados al final. Total-buena y total-realista dan valores idénticos (agravio 5.743.051,9 y riqueza −3,5 × 10⁹); total-mala solo difiere en agravio y riqueza. Policías: 540 = 69 iniciales + 471 desmovilizados (E13). |

Valores finales en el tick 120 con el respaldo rectangular (semillas 1 y 2). Con el shapefile real el patrón es el mismo: 2.500 parcelas en lugar de 1.681, cooperación del 42–45 % en base y parcial, y 39–44 armados al final en los escenarios totales.

| Escenario | Coca ilícita (parcelas) | Coca legal (parcelas) | % cooperación | Legitimidad | Armados activos | Transiciones |
| --- | --- | --- | --- | --- | --- | --- |
| base | 1.681 / 1.681 | 0 / 0 | 26,8 / 28,2 | 0,30 / 0,30 | 500 / 500 | 0 / 0 |
| parcial | 1.681 / 1.681 | 0 / 0 | 27,4 / 24,6 | 0,30 / 0,30 | 500 / 500 | 0 / 0 |
| total-mala | 0 / 0 | 1.681 / 1.681 | 100 / 100 | 0,30 / 0,30 | 37 / 33 | 0 / 0 |
| total-buena | 0 / 0 | 1.681 / 1.681 | 100 / 100 | 0,30 / 0,30 | 37 / 33 | 0 / 0 |
| total-realista | 0 / 0 | 1.681 / 1.681 | 100 / 100 | 0,30 / 0,30 | 37 / 33 | 0 / 0 |

Estos valores confirman los errores pendientes: legitimidad fija (E02), área que satura en todos los parches (E03, 1.681 = 41 × 41), total-buena igual a total-realista (E04), cooperación forzada al 100 % (E05), parcial igual a base (E01) y transiciones siempre en 0 (E17).

## Cambios en la versión en Python (v1)

| ID | Qué se cambió | Por qué | Impacto en los escenarios | Verificado con |
| --- | --- | --- | --- | --- |
| C12 | Entorno espacial en `src/coca_abm/environment.py`: una matriz NumPy de 50 × 50 por variable de parche. Los departamentos salen de `data/referencia/departamentos_netlogo_50x50.csv`, exportado desde NetLogo con `scripts/exportar_rejilla_netlogo.py`. Tres modos: `legacy` (conserva E01 y E16), `legacy_sin_e01` (conserva E16) y `corregido` (corrige E01 y E16: fuera de Colombia los parches quedan en NaN y sin departamento, y no cuentan como territorio). | Primer componente del modelo en Python. Se usa la rejilla de NetLogo, y no una rasterización propia, para que NetLogo v1 y Python v1 tengan el mismo territorio (paridad del contrato de interfaz). `gis:set-world-envelope` conserva la proporción de aspecto, así que la longitud efectiva va de -84,41 a -64,27. La rasterización propia por área (`rasterizar_departamentos`) incluye los 636 parches de NetLogo y 37 más de borde, y asigna otro departamento en 5 parches repartidos casi a la mitad; no se encontró una regla que reproduzca `gis:apply-coverage` celda por celda. | En el modo corregido, 1.864 de 2.500 parches dejan de contar como territorio (agentes y promedios solo sobre 636 parches, D-02) y el escenario parcial legaliza 36 parches (Nariño 20, Cauca 16) en lugar de 0. El modo `legacy` mantiene el comportamiento de v0. | `tests/test_environment.py` (14 pruebas). Exportación headless el 27 oct. 2026 con NetLogo 6.4.0 y 7.0.4, con resultado idéntico: 636 parches dentro, Nariño 20, Cauca 16, 31 departamentos. Fuera de Colombia, NaN en ambas versiones (E16). |
| C13 | Agentes, reglas económicas, aprendizaje, escenarios y orquestador Mesa en `src/coca_abm/` (`economy.py`, `learning.py`, `scenarios.py`, `agents/` y `model.py`) con dos modos: `legacy` (réplica exacta de `v0`) y `v1` (correcciones de cableado acordadas en `docs/CONTRATO_INTERFAZ.md`: E01/E16 con movilidad activa en los 636 parches de Colombia, E04 pago atrasado en `total-realista` en el tick 100, E07 una sola ronda de campesinos y un solo decaimiento de violencia por tick, E08/E17 actualización de `estado_anterior` y conteo de transiciones fuera del bucle, E09 choque de violencia del 10 %, E12 uso de `prob_erradicacion` al erradicar, E14 respeto a parámetros y `cumplimiento_actual`, E19 `coca_total = coca_ilicita + coca_legal` y E20 probabilidad de desmovilización acotada a `[0, 1]`). | Completar la migración base a Python sobre Mesa 3.5 conservando un modo `legacy` verificable frente a las 150 corridas de NetLogo `v0` antes de activar mejoras estructurales (`v2`), y dejar preparado el punto de acople `gestor_coaliciones` para `cooperative.py`. | **En `legacy` vs NetLogo `v0`:** reproduce las 5 trayectorias de referencia (en `base` al tick 120: coca ilícita 2.500 vs 2.499,9; cooperación 43,9 % vs 44,0 %; en `total-*`: 0 ilícitas, 100 % cooperación y 38,0 vs 36,1 armados). **En `v1` (semillas 1000–1002, tick 120):** `parcial` se separa de `base` (600 ilícitas + 36 legales = 636 parcelas y 19,0 % de cooperación frente a 636 ilícitas y 13,0 % en `base`); `total-realista` conserva `cumplimiento = 0,85` hasta el tick 99 (`grievance_prom` al tick 60: 1,79 × 10⁶ frente a 1,71 × 10⁶ en `total-buena` y 1,92 × 10⁶ en `total-mala`) y sube a 1,0 en el tick 100; `transiciones_acum` deja de valer 0 (≈ 14.926 en `base`, 15.798 en `parcial` y 4.765 en `total-*`); `violencia_prom` sube a 0,87 en `base` y 0,61 en `total-*` al concentrar agentes en Colombia y eliminar el triple decaimiento. | `scripts/validar_modelo_v0.py` → `docs/validacion_v0_python.{md,csv}` (150 corridas `legacy` vs NetLogo `v0`: **220/220** pruebas Kolmogorov-Smirnov con `p >= 0,05`, **5/5** indicadores principales aprobados en los 5 escenarios y `NMAE` máximo de 0,0217 ≤ 0,10) y pruebas en `tests/test_economy_learning.py`, `tests/test_agents_scenarios.py` y `tests/test_model.py`. |

## Cambios en NetLogo v1

`netlogo/Legalizacion_Coca_Colombia_v1.nlogo` parte de v0 y aplica las correcciones de cableado acordadas en la sección 4 de `docs/CONTRATO_INTERFAZ.md`, sin cambiar las ecuaciones económicas. En el código cada cambio está marcado con `[V1-ERR-xx]`, la ficha de `docs/ERRATA_tesis.md`. v0 queda sin cambios. El efecto de cada corrección no se midió por separado: el efecto conjunto está en C23.

| ID | Qué se cambió | Por qué | Impacto en los escenarios | Verificado con |
| --- | --- | --- | --- | --- |
| C14 | `[V1-ERR-01]` Se quitó `set departamento ""` de `setup-patches`. Tras `gis:apply-coverage`, los parches con NaN pasan a "" (`is-string?`). Un conjunto global `territorio` (636 parches) delimita la legalización total, la desmovilización y los indicadores (D-02). | Corrige E01 y E16. | Se aplican los multiplicadores por departamento, el escenario parcial legaliza 36 parches, los agentes se ubican y se mueven solo dentro de Colombia y las áreas se cuentan sobre 636 parches en lugar de 2.500. | `tests/test_netlogo_v1.py` (código y lote C23) |
| C15 | `[V1-ERR-02]` El pago atrasado de total-realista (`cumplimiento_actual` = 1,0) se movió de `activar-legalizacion` a `go`, en el tick 100. Total-realista conserva 0,85 hasta el tick 99. | Corrige E04: la condición del tick 100 nunca se cumplía. | Total-realista queda entre total-mala y total-buena hasta el tick 99 (agravio al tick 99: 6,35 × 10⁶ frente a 6,27 y 6,47 × 10⁶) y se iguala a total-buena después. Los pagos retroactivos acumulados quedan para v2. | Ídem |
| C16 | `[V1-ERR-04]` `total_coca_area` es el conteo de parcelas (ilícitas + legales); se quitó la suma de stocks al final de `go`. `setup` calcula los indicadores del tick 0. El CSV por corrida usa las 17 columnas del contrato y se escribe después de `tick`, del tick 0 al 120. | Corrige E19 y alinea la salida con el contrato. | `coca_total` vuelve a estar en parcelas (636 al tick 120, no ≈ 300.000). El tick 0 registra el estado inicial real (≈ 39 parcelas con coca y 100 % de cooperación) en lugar de ceros. | Ídem |
| C17 | `[V1-ERR-05]` Una sola ronda de campesinos y un solo decaimiento de violencia por tick en `go`. | Corrige E07. | Las decisiones y el aprendizaje ocurren una vez por tick. La violencia ya no se atenúa ×0,95³ y sube a ≈ 0,86 en base (0,63 en los totales al tick 120). | Ídem |
| C18 | `[V1-ERR-06]` `decidir-cultivo` guarda `estado_anterior` antes de decidir, y las transiciones del tick se suman una sola vez, después del bucle. | Corrige E17 y E08. | `transiciones_acum` deja de valer 0: ≈ 15.000 en base, 16.200 en parcial y 4.800 en los totales al tick 120. | Ídem |
| C19 | `[V1-ERR-11]` `setup` ya no pisa `legitimidad`, `prob_eradication`, `cumplimiento`, `vision`, `inicio_legalizacion`, `objetivo_coca` ni `simulation_horizon_ticks`. `activar-legalizacion` cambia `cumplimiento_actual`, inicializado desde el deslizador. El deslizador `semilla` admite hasta 100.000. | Corrige E14. Sin la copia, el `cumplimiento` de una corrida pasaría a la siguiente en BehaviorSpace. El máximo anterior (1.000) no admitía las semillas 1000–1049. | Ninguno con los valores por defecto (los experimentos los fijan explícitamente). Los deslizadores ya tienen efecto. | Ídem |
| C20 | `[V1-ERR-12]` La probabilidad de desmovilización se acota a [0, 1]; `coca_ilicita_max` se mantiene en 300. | E20. | Ninguno numérico: una probabilidad negativa ya equivalía a 0 y el máximo es 0,03. Con legalización total quedan 37,5 ± 6,4 armados al tick 120 (36,1 en v0). | Ídem |
| C21 | `[V1-ERR-13]` El choque de violencia resta el 10 % de la riqueza (antes ×`scale_factor`, que la anulaba). | Corrige E09. | El campesino afectado pierde el 10 % en lugar de toda su riqueza. La riqueza promedio sigue negativa por E18. | Ídem |
| C22 | `[V1-ERR-14]` Cada policía erradica con probabilidad `prob_eradication` (0,08). | Corrige E12 (`prob_eradication` no se usaba al erradicar). | Menos erradicaciones por tick. Como la erradicación pasa campesinos de coca ilícita a cacao, probablemente contribuye, junto con C14 y C17, a la menor cooperación en base (17,7 % frente a 44 % en v0); no se midió por separado. | Ídem |
| C23 | Experimentos `referencia_v1_5x50` (250 corridas, semillas 1000–1049) y `prueba_rapida_v1_5x2`, con métricas de violencia y presencia ilícita sobre el territorio. Lote oficial en `data/referencia/referencia_v1_5x50.csv` (formato del contrato), generado con `scripts/correr_referencia_v1.py`. `contrato.desde_behaviorspace` acepta los nombres de métrica de v1. | Punto 10 de la sección 4 del contrato: referencia para la paridad con Python v1. | **Efecto conjunto al tick 120 (50 semillas):** base 636 parcelas ilícitas y 17,7 % de cooperación (v0: 2.500 y 44 %); parcial 600 ilícitas + 36 legales y 22,7 % (v0: igual a base); totales 636 legales, 100 % y 37,5 armados (v0: 2.500, 100 % y 36,1). La legitimidad sigue fija en 0,30 (E02). | NetLogo 6.4.0 sin interfaz, 30 oct. 2026: 250 corridas en 8 min con 12 hilos; el lote cumple esquema, invariantes y cobertura (`contrato.validar` y `validar_cobertura_oficial`) |

## Plantilla para nuevos cambios

| ID | Qué se cambió | Por qué | Impacto en los escenarios | Verificado con |
| --- | --- | --- | --- | --- |
| Cxx | | | | Corridas antes y después (experimento, semillas) |
