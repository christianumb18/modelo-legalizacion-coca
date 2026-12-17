# Informe Técnico Final — Modelo de Legalización Regulada de la Coca en Colombia

**Código del documento:** `IT-COCA-ABM-2026-01`  
**Versión del documento:** `1.0`  
**Fecha de publicación:** `2026-12-17`  
**Institución:** Universidad Manuela Beltrán — Facultad de Ingeniería, Programa de Ingeniería de Software (Práctica Empresarial II, línea de analítica de datos)  
**Autores:** Christian David Garzón Pinilla · Juan Camilo López Larrotta

---

## Datos de identificación y control del documento

*Tabla 1. Control del documento.*

| Campo | Valor |
| --- | --- |
| Código del documento | `IT-COCA-ABM-2026-01` |
| Título | Informe Técnico Final — Modelo de Legalización Regulada de la Coca en Colombia |
| Versión del documento | `1.0` |
| Estado | `En revisión` |
| Fecha de publicación | `2026-12-17` |
| Objeto del informe | Modelo híbrido de la tesis "Modelo de inteligencia computacional para la legalización de cultivos ilícitos en Colombia, a partir de la teoría de juegos cooperativos" |
| Versiones evaluadas | `v0` (código original reconstruido), `v1` (correcciones de cableado) y `v2` (mejoras estructurales) |
| Documentos complementarios | `docs/MANUAL_DE_USUARIO.md` (`MU-COCA-ABM-2026-02`) y `docs/MANUAL_TECNICO.md` (`MT-COCA-ABM-2026-01`) |
| Aplicación publicada | https://modelo-legalizacion-coca-colombia.streamlit.app/ |
| Repositorio | https://github.com/christianumb18/modelo-legalizacion-coca |
| Autores | Christian David Garzón Pinilla · Juan Camilo López Larrotta |
| Revisores técnicos | Ingeniero Julian Silva · Ingeniero Hector Vargas |
| Idioma | Español de Colombia (`es-CO`) |

### Historial de revisiones

*Tabla 2. Historial de revisiones.*

| Versión | Fecha | Autores | Descripción |
| --- | --- | --- | --- |
| `1.0` | `2026-12-17` | Christian David Garzón Pinilla · Juan Camilo López Larrotta | Emisión inicial: diagnóstico del modelo recibido, correcciones, mejoras, validación, resultados de los cinco escenarios, sensibilidad, cumplimiento de objetivos y recomendaciones. |

---

## Tabla de contenido

- Resumen ejecutivo
- 1. Introducción
- 2. El modelo recibido
- 3. Diagnóstico del código original
- 4. Metodología
- 5. Versión v1: correcciones de cableado y validación
- 6. Versión v2: mejoras estructurales
- 7. Resultados de los cinco escenarios en v2
- 8. Comparación con las conclusiones de la tesis
- 9. Análisis de sensibilidad
- 10. Aplicación web
- 11. Cumplimiento de los objetivos específicos
- 12. Limitaciones
- 13. Conclusiones y recomendaciones
- 14. Referencias
- Anexos

---

## Resumen ejecutivo

La práctica recibió el código NetLogo del modelo híbrido de la tesis en un documento de Word, sin archivo ejecutable. El modelo simula durante 120 meses a 994 campesinos, 69 policías y 500 grupos armados sobre el mapa de Colombia y compara cinco escenarios de política: sin legalización (`base`), legalización en Nariño y Cauca (`parcial`) y legalización total con cumplimiento estatal de 0,60 (`total-mala`), 1,00 (`total-buena`) o 0,85 con pago atrasado en el mes 100 (`total-realista`).

**Qué se encontró.** El modelo se reconstruyó y se ejecutó 150 veces. El código tiene 23 errores (E01–E23) que determinan sus resultados: la legitimidad queda fija en 0,30, el área de coca satura en todo el mapa sin importar lo que decidan los agentes, la legalización total fuerza la cooperación al 100 % por decreto, el escenario parcial no legaliza ningún parche, `total-realista` es idéntico a `total-buena` y el juego cooperativo con valor de Shapley que describe la tesis nunca se ejecuta. Los resultados que la tesis interpreta como efectos de política provienen en buena parte de esos errores.

**Qué se hizo.**

- Se migró el modelo a Python (Mesa) y se validó estadísticamente contra NetLogo: Python reproduce el código original (`v0`) con 220 de 220 pruebas Kolmogorov-Smirnov aprobadas, y la versión corregida (`v1`) con 88 de 91 pruebas informativas únicas aprobadas (96,7 %).
- Se corrigieron los errores en dos etapas. `v1` corrige el cableado sin tocar las ecuaciones y existe en NetLogo y en Python. `v2` corrige la estructura: confianza dinámica, stocks acoplados a las decisiones, Q-learning individual, escalas monetarias en pesos y hectáreas, desmovilización recalibrada y coaliciones de hasta 5 campesinos con reparto por valor de Shapley.
- Se analizaron 165 corridas de `v2` (lote de 50, Morris con 7 parámetros y barridos de política) y se publicó una aplicación web para configurar y comparar escenarios.

**Qué cambia en las conclusiones.** En `v2` los escenarios ya se distinguen por sus mecanismos y no por decreto. La legalización total reduce la coca ilícita entre 75 % y 83 % frente a `base`, en proporción al cumplimiento del Estado. Solo con cumplimiento alto la legitimidad supera 0,5 y aparecen cooperativas de casi 5 miembros. La legalización parcial en Nariño y Cauca no cambia el resultado nacional. El cumplimiento de los pagos es el parámetro que más pesa sobre la legitimidad y la desmovilización, y los pesos asumidos para la función característica v(S) son de los que menos influyen. Estos resultados comparan políticas dentro del modelo; no son pronósticos, porque el modelo no está calibrado con datos de campo.

---

## 1. Introducción

### 1.1 Propósito

Este informe presenta al supervisor y a la universidad los resultados de la práctica sobre el modelo de la tesis: el estado en que se recibió, los errores encontrados, qué se cambió, por qué y qué efecto tuvo cada cambio en los escenarios, y qué conclusiones sostiene el modelo corregido. Responde a la indicación del supervisor de mejorar el modelo, hacerlo transparente y ejecutable, y documentar siempre el cambio, su razón y su impacto.

### 1.2 Alcance

Cubre el modelo en sus tres versiones, la validación entre NetLogo y Python, los experimentos en lote, el análisis de sensibilidad y la aplicación web. No describe la construcción interna del software, que está en el Manual Técnico, ni el uso de la aplicación, que está en el Manual de Usuario. Quedaron fuera del alcance acordado el aprendizaje por refuerzo del agente Estado, la calibración con las encuestas de la tesis (no disponibles) y una aplicación móvil.

### 1.3 Documentos de respaldo

Cada cifra de este informe sale de un documento o conjunto de datos del repositorio, listados en los anexos. Los más importantes son el registro de cambios (`docs/REGISTRO_DE_CAMBIOS.md`), la errata frente a la tesis (`docs/ERRATA_tesis.md`), los reportes de validación (`docs/validacion_v0_python.md` y `docs/reporte_paridad_v1.md`), la comparación entre versiones (`docs/comparacion_v1_v2.md`) y el análisis de sensibilidad (`docs/analisis_sensibilidad_v2.md`).

---

## 2. El modelo recibido

### 2.1 Qué se entregó

Se entregaron dos documentos de Word: la tesis y el código del modelo copiado como texto. No había archivo `.nlogo`, interfaz, shapefile ni el script de "Análisis en Python" que citan las figuras de la tesis. Los deslizadores, el selector de escenario y las gráficas se reconstruyeron a partir del texto de la tesis y de una captura de la interfaz.

### 2.2 Reconstrucción (v0)

El modelo reconstruido (`netlogo/Legalizacion_Coca_Colombia_v0.nlogo`) conserva la lógica original. Solo se hicieron los cambios mínimos para que compile, corra los cinco escenarios y sea reproducible (C01–C11): unir líneas partidas por Word, hacer funcional el selector de escenario (el código lo devolvía siempre a `base`), permitir variar la semilla aleatoria, agregar un respaldo si falla el mapa y quitar ventanas, pausas y la extensión de sonido que impedían correr lotes. Con el shapefile GADM 4.1, el mundo de 50 × 50 parches tiene 636 parches dentro de Colombia; Nariño ocupa 20 y Cauca 16.

Con este modelo se generaron 150 corridas de referencia (5 escenarios × 30 semillas, NetLogo 6.4.0) y se auditaron estadísticamente.

### 2.3 Resultados del código original

*Tabla 3. Resultados de v0 al mes 120 (media de 30 semillas).*

| Escenario | Coca ilícita (parcelas) | Cooperación (%) | Legitimidad | Armados activos |
| --- | --- | --- | --- | --- |
| `base` | 2.500 | 44,0 | 0,30 | 500 |
| `parcial` | 2.500 | 44,8 | 0,30 | 500 |
| `total-mala` | 0 | 100 | 0,30 | 36 |
| `total-buena` | 0 | 100 | 0,30 | 36 |
| `total-realista` | 0 | 100 | 0,30 | 36 |

Los tres escenarios totales dan los mismos indicadores y solo difieren en el agravio, la legitimidad no se mueve y `parcial` es igual a `base`. Estos patrones llevaron al diagnóstico de la sección 3.

---

## 3. Diagnóstico del código original

La revisión del código y de las 150 corridas identificó 23 errores. Se agruparon en 14 fichas de discrepancia entre la tesis y el código (`ERR-01` a `ERR-14`), cada una con la versión que la corrige.

*Tabla 4. Discrepancias entre la tesis y el código, y versión que las corrige.*

| Ficha | Errores | Problema | Efecto en los resultados | Corrige | Gravedad |
| --- | --- | --- | --- | --- | --- |
| ERR-01 | E01, E16 | El departamento se borra después de cargar el mapa | Sin efectos regionales; `parcial` no legaliza ningún parche; cuentan celdas fuera del país | v1 | Crítica |
| ERR-02 | E04 | El pago atrasado del mes 100 nunca se ejecuta | `total-realista` = `total-buena` | v1 | Crítica |
| ERR-03 | E05 | En parches legalizados el cultivo se fuerza a coca legal | Cooperación del 100 % y coca ilícita en 0 por decreto | v2 | Crítica |
| ERR-04 | E03, E19 | Los stocks crecen solos y no dependen de las decisiones; `coca_total` tiene dos definiciones | El área satura en todo el mapa | v1 (métrica), v2 (dinámica) | Crítica |
| ERR-05 | E07 | Las decisiones se ejecutan dos veces por mes y la violencia decae tres veces | Ingresos y aprendizaje dobles | v1 | Alta |
| ERR-06 | E08, E17 | `estado_anterior` nunca se actualiza | Transiciones siempre en 0 | v1 | Alta |
| ERR-07 | E06 (y E21–E23) | `formar-coaliciones` nunca se llama | No hay coaliciones, v(S) ni Shapley | v2 | Crítica |
| ERR-08 | E02 | La confianza nunca se actualiza | Legitimidad fija en 0,30 | v2 | Alta |
| ERR-09 | E10, E18 | Subsidios para todos y escalados dos veces; ingreso de pasta negativo | Pagos enormes y riqueza negativa | v2 | Alta |
| ERR-10 | E11 | Q-learning con pesos globales, sin exploración ni estado siguiente | El aprendizaje no es individual | v2 | Alta |
| ERR-11 | E14, E15 | `setup` sobrescribe los deslizadores; la sensibilidad está rota | Variar parámetros no cambia nada | v1 | Media |
| ERR-12 | E13, E20 | Probabilidad de desmovilización negativa; los desmovilizados se vuelven policías | `base` y `parcial` nunca desmovilizan | v1 (cota), v2 (modelo) | Alta |
| ERR-13 | E09 | El evento de violencia anula la riqueza | Pérdida del 100 % en vez del 10 % | v1 | Media |
| ERR-14 | E12 | La probabilidad de erradicación no se usa y los policías no se mueven | La erradicación depende solo de la posición inicial | v1 | Media |

Tres errores del juego cooperativo (E21–E23) se descubrieron al replicar en Python el procedimiento `formar-coaliciones`, que en el original nunca se ejecuta: no reinicia los identificadores, no limita el tamaño (las coaliciones tendrían unos 15 miembros, no los 5 a 7 de la tesis) y el pago en coalición reparte mal el beneficio, de modo que cerca del 98 % de las coaliciones se disolvería en el mismo mes.

---

## 4. Metodología

### 4.1 Tres versiones del modelo

Para medir el efecto de cada corrección sin perder la referencia, el modelo se separó en tres versiones que conviven en el mismo código Python (`ModeloCoca(modo=...)`).

*Tabla 5. Versiones del modelo.*

| Versión | Qué es | Dónde existe | Para qué sirve |
| --- | --- | --- | --- |
| `v0` | Código original reconstruido, con sus errores | NetLogo y Python (`legacy`) | Demostrar que la migración reproduce el original |
| `v1` | `v0` con las correcciones de cableado, sin cambiar las ecuaciones | NetLogo y Python | Validar las correcciones en ambos motores |
| `v2` | Mejoras estructurales y juego cooperativo | Solo Python | Evaluar las políticas con mecanismos corregidos |

### 4.2 Contrato de datos

NetLogo y Python escriben la misma salida: 17 columnas por mes (escenario, semilla, coca ilícita, legal y total, cooperación, legitimidad, agravio, armados activos, riqueza, transiciones, violencia, presencia ilícita y tamaño de coalición), del mes 0 al 120. Las corridas oficiales usan las semillas 1000 a 1049. Un validador revisa el esquema, la estructura y las invariantes de cada corrida (`docs/CONTRATO_INTERFAZ.md`).

### 4.3 Criterios de validación

Como NetLogo y Python usan generadores aleatorios distintos, las trayectorias individuales no pueden coincidir; se comparan las distribuciones entre réplicas en los meses 24, 60, 100 y 120:

- **Kolmogorov-Smirnov** de dos muestras con α = 0,05: a lo sumo 10 % de rechazos y al menos 3 de 5 indicadores principales aprobados por escenario.
- **Error medio absoluto normalizado** (NMAE) de la serie media ≤ 0,10.
- **Equivalencia TOST** de Welch con margen de ±5 % de la escala del indicador.

### 4.4 Experimentos sobre v2

- Comparación `v1` frente a `v2`: 10 semillas por escenario (100 corridas).
- Lote oficial de `v2`: 50 corridas (5 escenarios × 10 semillas) con media e IC 95 % (t de Student).
- Sensibilidad global de Morris con SALib: 7 parámetros, 8 trayectorias (64 evaluaciones) sobre `total-realista`, con números aleatorios comunes e IC 95 % bootstrap de μ*.
- Barridos de política: cumplimiento entre 0 y 1 y probabilidad de erradicación entre 0 y 0,20, con 3 semillas por nivel (51 corridas).

---

## 5. Versión v1: correcciones de cableado y validación

### 5.1 Validación de la migración (Python `legacy` frente a NetLogo `v0`)

Antes de corregir nada se comprobó que Python reproduce el código original, errores incluidos.

*Tabla 6. Validación de Python legacy frente a NetLogo v0 (150 corridas por motor).*

| Criterio | Resultado |
| --- | --- |
| Kolmogorov-Smirnov | 220/220 contrastes sin rechazo (140 informativos y 80 series constantes) |
| Indicadores principales por escenario | 5/5 en los cinco escenarios (meta: ≥ 3/5) |
| NMAE | 55/55 por debajo de 0,10 (máximo 0,022) |
| TOST ±5 % | 197/220 con las escalas del contrato; 212/220 (96,4 %) con la escala empírica de `coca_total`. Los casos restantes se explican por E18 y E19 |

### 5.2 Correcciones aplicadas

*Tabla 7. Correcciones de v1 y su efecto.*

| ID | Corrección | Efecto en los escenarios |
| --- | --- | --- |
| C14 | Se conserva el departamento tras cargar el mapa; el territorio son los 636 parches de Colombia | Operan los multiplicadores regionales; `parcial` legaliza 36 parches; los agentes se mueven dentro del país |
| C15 | El pago atrasado de `total-realista` se ejecuta en el mes 100 | `total-realista` se separa de `total-buena` hasta el mes 99 |
| C16 | `coca_total` vuelve a contar parcelas; salida con las 17 columnas desde el mes 0 | La coca total al mes 120 es 636, no ≈ 300.000 |
| C17 | Una sola ronda de decisiones y un solo decaimiento de violencia por mes | La violencia sube a ≈ 0,86 en `base` |
| C18 | Se registran las transiciones de cultivo | Transiciones acumuladas ≈ 15.000 en `base` (antes 0) |
| C19 | `setup` respeta los deslizadores | Los parámetros se pueden variar en experimentos |
| C20 | Probabilidad de desmovilización acotada a [0, 1] | Sin cambio numérico (una probabilidad negativa equivalía a 0) |
| C21 | El evento de violencia resta el 10 % de la riqueza | La riqueza deja de anularse |
| C22 | Cada policía erradica con la probabilidad configurada | Menos erradicaciones por mes |
| C23 | Lote oficial de 250 corridas de NetLogo `v1` | Referencia para la paridad |

### 5.3 Paridad entre motores y resultados

Python `v1` frente a NetLogo `v1` (250 corridas por motor): 205/220 contrastes KS sin rechazo (6,8 % de rechazos, por debajo del 10 %); al contar una sola vez las pruebas repetidas, 88 de 91 pruebas informativas únicas (96,7 %); 5/5 indicadores principales en todos los escenarios; NMAE máximo 0,026; TOST 218/220 (99,1 %).

*Tabla 8. Resultados de NetLogo v1 al mes 120 (50 semillas).*

| Escenario | Coca ilícita (parcelas) | Coca legal (parcelas) | Cooperación (%) | Legitimidad | Armados activos |
| --- | --- | --- | --- | --- | --- |
| `base` | 636 | 0 | 17,7 | 0,30 | 500 |
| `parcial` | 600 | 36 | 22,7 | 0,30 | 500 |
| `total-*` | 0 | 636 | 100 | 0,30 | 37,5 |

Las correcciones de cableado hacen que el mapa, el escenario parcial y el pago atrasado funcionen, pero no bastan: la legitimidad sigue fija, el área sigue saturando el territorio y la legalización total sigue forzando la cooperación. Corregir eso exige cambiar ecuaciones, lo que se hizo en `v2`.

---

## 6. Versión v2: mejoras estructurales

*Tabla 9. Mejoras de v2: qué se cambió, por qué y qué efecto tuvo.*

| ID | Qué se cambió | Por qué | Efecto en los escenarios |
| --- | --- | --- | --- |
| C27 | Precios, costos y subsidios PNIS en miles de pesos mensuales por hogar; subsidio solo para cooperadores en zonas legalizadas, proporcional al cumplimiento | Corrige E10 y E18: pagos desproporcionados, subsidios en `base` y riqueza negativa | La riqueza es positiva y comparable entre escenarios; el agravio queda acotado en [−1, 1] |
| C28 | Q-learning individual (TD(0) lineal con exploración ε decreciente y bono UCB); la legalización habilita el territorio pero cada campesino elige su cultivo | Corrige E11 y E05: aprendizaje compartido y cooperación por decreto | La adopción legal es gradual y depende de los incentivos; persiste coca ilícita si el cumplimiento es incompleto |
| C29 | Stocks de coca y cacao acoplados a los cultivadores de cada parche; áreas en hectáreas (253.000 ha calibradas al mes 24, dato de referencia de UNODC) | Corrige E03: el área saturaba sin importar las decisiones | El área responde a las decisiones; los resultados se leen en hectáreas |
| C30 | Confianza dinámica según cumplimiento, cooperación, violencia y erradicación; acumulación de subsidios atrasados y pago retroactivo en el mes 100 | Corrige E02 y completa E04 | La legitimidad se mueve y separa los escenarios totales |
| C25 | Coaliciones de hasta 5 campesinos con confianza > 0,5 y reparto por valor de Shapley de la v(S) de la tesis | Corrige E06, E22 y E23: el juego cooperativo no operaba | Aparecen cooperativas de ≈ 4,8 miembros en `total-buena` y `total-realista` |
| C31 | Desmovilización con techo de 636 parches y efecto positivo de la legitimidad local; solo en zonas legalizadas; 10 % de los desmovilizados se reincorpora a la policía; patrullaje y erradicación que reduce el stock | Corrige E13, E20 y E12 | Hay desmovilización en `parcial` (485,7 armados) y diferenciada entre escenarios totales |
| C32 | Lote, sensibilidad de Morris y barridos de política en Python | Corrige E15: la sensibilidad de NetLogo no funcionaba | Permite medir qué parámetros importan (sección 9) |

La función característica implementada es la de la tesis: v(S) = Σ[bᵢ + (α₂X₂ᵢ + α₁₀X₁₀ᵢ)·|bᵢ|] + B(S) − E(S), donde bᵢ es el pago individual, X₂ᵢ la economía alternativa del parche, X₁₀ᵢ la riqueza relativa, B(S) la prima de la coalición y E(S) el costo esperado de erradicación. La tesis no da valores para α₂, α₁₀ y β; se asumió 0,1 para los tres y la sección 9 muestra que los resultados no dependen de ese supuesto. El módulo se verificó con 45 pruebas, entre ellas el caso de libro v(A)=4, v(B)=3, v(C)=2, v(AB)=10, v(AC)=8, v(BC)=7, v(ABC)=15, cuyo valor de Shapley es A = 6,1667, B = 5,1667 y C = 3,6667.

Cada mejora tiene su fila en el registro de cambios con la evidencia de verificación. `v2` tarda unas 2,5 veces más que `v1` por el aprendizaje individual y el cálculo exacto de Shapley.

---

## 7. Resultados de los cinco escenarios en v2

### 7.1 Estado al mes 120

*Tabla 10. Resultados de v2 al mes 120 (media ± IC 95 %, 10 semillas).*

| Escenario | Coca ilícita (ha) | Cambio vs. `base` | Coca legal (ha) | Cooperación (%) | Legitimidad | Armados activos | Tamaño de coalición |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `base` | 281.182 ± 4.871 | — | 0 | 14,9 ± 4,3 | 0,183 | 500,0 | 0,00 |
| `parcial` | 281.011 ± 4.547 | −0,1 % | 988 ± 384 | 16,2 ± 3,8 | 0,202 | 485,7 ± 3,0 | 0,00 |
| `total-mala` | 70.460 ± 27.709 | −74,9 % | 217.345 ± 27.885 | 76,8 ± 9,2 | 0,156 ± 0,005 | 95,1 ± 15,2 | 0,00 |
| `total-realista` | 51.833 ± 21.044 | −81,6 % | 236.289 ± 21.112 | 82,9 ± 7,2 | 0,621 ± 0,013 | 53,6 ± 10,3 | 4,76 ± 0,03 |
| `total-buena` | 47.656 ± 17.483 | −83,1 % | 239.968 ± 17.664 | 84,5 ± 5,9 | 0,675 ± 0,007 | 43,5 ± 5,2 | 4,78 ± 0,02 |

![Trayectorias de los cinco escenarios en v2 con IC 95 %](figuras/v2_trayectorias_escenarios.png)

*Figura 1. Trayectorias de los indicadores en v2 con bandas de IC 95 % (lote de 50 corridas).*

### 7.2 Lectura de los resultados

1. **Antes de la política los escenarios son idénticos.** Hasta el mes 24 los cinco escenarios siguen la misma trayectoria con cada semilla: 216.943 ha ilícitas y 21,2 % de cooperación.
2. **La legalización total reduce la coca ilícita según el cumplimiento.** El orden `total-mala` < `total-realista` ≤ `total-buena` aparece en todos los indicadores. Con cumplimiento de 0,60 quedan 70.460 ha ilícitas; con cumplimiento pleno, 47.656 ha. Ya no hay un salto al 100 % de cooperación en el mes 25.
3. **La legitimidad decide las cooperativas.** Solo `total-buena` y `total-realista` superan 0,5 de confianza y forman coaliciones de casi 5 miembros. En `total-mala` la legitimidad cae por debajo de la de `base` (0,156 frente a 0,183): legalizar sin pagar lo prometido erosiona la confianza aunque reduzca la coca ilícita.
4. **El pago atrasado del mes 100 tiene efecto visible.** En `total-realista`, entre los meses 99 y 101 la legitimidad pasa de 0,469 a 0,545 y el tamaño medio de coalición de 1,44 a 1,99 miembros.
5. **La legalización parcial no cambia el resultado nacional.** Legalizar 36 de 636 parches desmoviliza a unos 14 grupos y sube un poco la confianza, pero la coca ilícita nacional baja solo 0,1 %.
6. **La desmovilización depende de la legitimidad.** Quedan 43,5 armados en `total-buena` frente a 95,1 en `total-mala`.

---

## 8. Comparación con las conclusiones de la tesis

La Tabla 11 de la tesis presenta dos valores por celda sin indicar el mes. La comparación siguiente usa el mes 120 en las tres versiones.

*Tabla 11. Tesis frente a las tres versiones del modelo.*

| Indicador | Escenario | Tesis | v0 | v1 | v2 |
| --- | --- | --- | --- | --- | --- |
| Coca ilícita | `base` | 275 / 300 | 2.500 parcelas | 636 parcelas | 281.182 ha |
| Coca ilícita | `total-*` | 50 / 0, 50 / 0 y 250 / 0 | 0 | 0 | 47.656 a 70.460 ha |
| Cooperación (%) | `base` | 32 / 30 | 44,0 | 17,7 | 14,9 |
| Cooperación (%) | `total-realista` | 70 / 100 | 100 | 100 | 82,9 |
| Legitimidad | `base` | 0,30 (texto: 0,25) | 0,30 | 0,30 | 0,18 |
| Legitimidad | `total-buena` | 0,30 (texto: 0,60) | 0,30 | 0,30 | 0,68 |
| Armados activos | `total-*` | 250 / 100, 250 / 50 y 250 / 0 | 36 | 37,5 | 43,5 a 95,1 |
| Tamaño de coalición | `total-buena` | 5 a 7 (texto) | 0 | 0 | 4,8 |

Qué se mantiene y qué cambia:

- **Se mantiene** la conclusión central de la tesis: la legalización con cumplimiento estatal reduce la coca ilícita, aumenta la cooperación y la legitimidad, favorece la desmovilización y permite cooperativas campesinas.
- **Cambia el mecanismo.** En el código original esos efectos venían de errores: la cooperación del 100 % se imponía por decreto y la legitimidad no se movía. En `v2` salen de las decisiones de los agentes, y la legitimidad de 0,60 y las coaliciones de 5 a 7 miembros que el texto de la tesis menciona aparecen de forma endógena (0,68 y 4,8 con tope de 5).
- **Cambia la magnitud.** La legalización total no elimina la coca ilícita: queda entre 17 % y 25 % del nivel de `base`.
- **Cambia la lectura de `total-mala`.** En la tesis su cooperación es menor que la de los demás totales; en `v0` y `v1` es idéntica a ellos. En `v2` se separa, y además su legitimidad termina por debajo de la de `base`.
- **La legalización parcial** no tiene efecto nacional en ninguna versión: en `v0` porque no legaliza nada (E01) y en `v2` porque 36 parches son una fracción pequeña del territorio.

---

## 9. Análisis de sensibilidad

### 9.1 Morris

Se evaluaron siete parámetros sobre `total-realista`. La Tabla 12 resume los tres más influyentes por indicador al mes 99, antes del pago retroactivo.

*Tabla 12. Parámetros más influyentes según Morris (mes 99).*

| Indicador | 1.º | 2.º | 3.º | Menos influyentes |
| --- | --- | --- | --- | --- |
| Coca ilícita | `prob_erradicacion` (65.836 ha) | `legitimidad` inicial (50.279) | `cumplimiento` (40.723) | `beta` y `alfa_coop` |
| Cooperación | `prob_erradicacion` (23,5) | `legitimidad` inicial (17,2) | `cumplimiento` (13,5) | `beta` y `alfa_coop` |
| Legitimidad | `cumplimiento` (0,492) | `sensibilidad_confianza` (0,102) | `legitimidad` inicial (0,056) | `alfa_coop` y `beta` |
| Armados activos | `cumplimiento` (83,3) | `legitimidad` inicial (36,0) | `prob_erradicacion` (30,8) | `beta` y `alfa_coop` |

![Sensibilidad global de Morris en v2](figuras/v2_morris_sensibilidad.png)

*Figura 2. Índices de Morris por indicador en v2.*

- El **cumplimiento** domina la legitimidad y la desmovilización, con efecto positivo y casi lineal en la legitimidad.
- En la coca ilícita, los intervalos de los tres primeros parámetros se traslapan: con 8 trayectorias no se puede ordenarlos entre sí.
- Los pesos de v(S) (`alfa_coop` y `beta`) quedan en los últimos lugares con intervalos que incluyen valores cercanos a cero. **El orden de los escenarios no depende de los valores asumidos para v(S).**
- Las razones σ/μ* altas en cumplimiento y legitimidad reflejan el umbral de confianza de 0,5 que enciende las coaliciones.

### 9.2 Barridos de política

![Barrido de cumplimiento PNIS](figuras/v2_barrido_cumplimiento.png)

*Figura 3. Efecto del cumplimiento sobre los indicadores de total-realista (mes 99).*

- **Cumplimiento (mes 99):** al pasar de 0 a 1, la coca ilícita baja de 199.807 a 56.343 ha y la cooperación sube de 34,6 % a 81,1 %. La legitimidad se mantiene cerca de 0,07 hasta un cumplimiento de 0,50 y sube a partir de 0,60 (0,654 con cumplimiento pleno); las coaliciones aparecen desde 0,85.
- **Erradicación (mes 120):** con cualquier nivel de erradicación entre 0 y 0,20, `total-realista` mantiene mucha menos coca ilícita que `base` (de 26.912 a 100.793 ha frente a 264.638 a 287.170 ha). En `base`, más erradicación reduce la legitimidad de 0,195 a 0,164 sin desmovilizar a ninguno de los 500 grupos armados. Con 3 semillas por nivel, el efecto de la erradicación dentro de un mismo escenario no es estadísticamente distinguible.

![Barrido de probabilidad de erradicación](figuras/v2_barrido_erradicacion.png)

*Figura 4. Efecto de la erradicación en base y total-realista (mes 120).*

---

## 10. Aplicación web

La aplicación está publicada en https://modelo-legalizacion-coca-colombia.streamlit.app/ (Streamlit Community Cloud, se actualiza con cada cambio en la rama principal). Permite elegir la versión del modelo (`v2`, `v1` o `legacy`), configurar 12 parámetros, correr cualquiera de los cinco escenarios con varias semillas y comparar 11 indicadores con media e IC 95 %, además de ver el mapa por departamento y descargar los resultados en CSV. Al abrirla muestra lotes precalculados para que la primera consulta sea inmediata. Su uso está descrito en el Manual de Usuario.

---

## 11. Cumplimiento de los objetivos específicos

*Tabla 13. Objetivos específicos, metas y resultados.*

| Objetivo | Meta | Resultado | Evidencia |
| --- | --- | --- | --- |
| Reconstruir el modelo NetLogo ejecutable | Modelo que corra los 5 escenarios | `v0` y `v1` ejecutables; 400 corridas de referencia | `netlogo/`, `data/referencia/` |
| Documento ODD y datos de referencia | ODD completo y corridas de referencia | ODD completo; 150 corridas `v0` auditadas y 250 de `v1` | `docs/ODD.md`, `docs/auditoria_150_corridas.md` |
| Réplica en Python validada | KS con α = 0,05 en ≥ 3 de 5 indicadores | 5 de 5 en todos los escenarios, en `v0` y en `v1` | `docs/validacion_v0_python.md`, `docs/reporte_paridad_v1.md` |
| Corrección de errores | Errores corregidos y documentados | E01–E23 corregidos en `v1` o `v2`, cada uno con su fila | `docs/REGISTRO_DE_CAMBIOS.md`, `docs/ERRATA_tesis.md` |
| Juego cooperativo | Coaliciones de hasta 5, v(S) y Shapley con ≥ 5 casos de prueba | Implementado; 45 pruebas, incluido el caso de libro | `src/coca_abm/cooperative.py`, `tests/test_cooperative.py` |
| Análisis de corridas | ≥ 50 corridas | Lote de 50 corridas de `v2` y 165 en total | `docs/analisis_sensibilidad_v2.md` |
| Sensibilidad de Morris | ≥ 4 parámetros con media e IC 95 % | 7 parámetros con μ*, μ, σ e IC 95 % bootstrap | `docs/analisis_sensibilidad_v2.md` |
| Aplicación web desplegada | ≥ 5 parámetros, 5 escenarios, ≥ 4 indicadores, URL pública | 12 parámetros, 5 escenarios, 11 indicadores, URL pública | Aplicación publicada; `tests/test_tablero.py` |

---

## 12. Limitaciones

- **Sin calibración con datos de campo.** Las encuestas de la tesis no estaban disponibles. La única referencia externa es el área de 253.000 ha usada para convertir parcelas en hectáreas. Los resultados sirven para comparar políticas entre sí dentro del modelo, no para predecir hectáreas reales.
- **Supuestos de v(S).** La tesis no da valores para α₂, α₁₀ y β. Se asumió 0,1 y Morris muestra que su influencia es baja, pero el supuesto no se contrastó con datos.
- **Precisión del análisis.** El lote de `v2` usa 10 semillas por escenario, Morris 8 trayectorias y los barridos 3 semillas por nivel. Los intervalos son anchos, sobre todo en `total-realista`, y el orden de los parámetros más influyentes en la coca ilícita no es concluyente.
- **Cartografía aproximada.** El mundo de 50 × 50 deja 636 parches en Colombia; Bogotá y San Andrés no ocupan ningún parche. Python usa la rejilla exportada de NetLogo, de modo que ambos motores comparten el mismo territorio.
- **`v2` no tiene contraparte en NetLogo.** Su validez descansa en las pruebas automatizadas (250) y en que hereda el motor de `v1`, validado contra NetLogo.
- **Agente Estado sin aprendizaje.** El cumplimiento es un parámetro fijo por escenario; el Estado no reacciona a los resultados.

---

## 13. Conclusiones y recomendaciones

### 13.1 Conclusiones

1. **El código entregado no producía los resultados que la tesis le atribuye por los mecanismos que describe.** La legitimidad fija, la cooperación por decreto, el área saturada y la ausencia del juego cooperativo venían de errores del código, no de la dinámica de los agentes.
2. **La migración a Python es fiel.** Python reproduce el código original y la versión corregida con pruebas estadísticas formales, lo que permite atribuir cada diferencia posterior a un cambio documentado.
3. **El modelo corregido sostiene la conclusión central de la tesis con otra magnitud.** La legalización total con cumplimiento reduce la coca ilícita entre 75 % y 83 %, sin eliminarla.
4. **El cumplimiento del Estado es la variable de política decisiva.** Determina la legitimidad, la desmovilización y la formación de cooperativas. Legalizar sin cumplir reduce la coca ilícita pero deja la legitimidad por debajo de la línea base.
5. **La teoría de juegos cooperativos ya opera en el modelo.** Las coaliciones con reparto de Shapley aparecen solo cuando hay confianza, y sus parámetros no alteran el orden de los escenarios.
6. **La legalización limitada a Nariño y Cauca no basta** para cambiar el resultado nacional.

### 13.2 Recomendaciones

**Para usar el modelo:**

- Usar `v2` para comparar políticas y conservar `v0` y `v1` solo como referencia de validación.
- Presentar los resultados como comparaciones entre escenarios con sus intervalos de confianza, no como pronósticos de hectáreas.
- Registrar cualquier cambio futuro en `docs/REGISTRO_DE_CAMBIOS.md` y regenerar los resultados precalculados de la aplicación.

**Para continuar el trabajo:**

- Calibrar el modelo con datos departamentales de cultivos (por ejemplo, el monitoreo anual de UNODC y SIMCI) y, si se consiguen, con las encuestas de la tesis.
- Subir a 10 semillas por nivel en los barridos y a 20 trayectorias en Morris (unas 215 corridas más) para precisar el orden de los parámetros.
- Estimar α₂, α₁₀ y β de v(S) con datos de organizaciones campesinas.
- Modelar el agente Estado con aprendizaje para estudiar cumplimientos que cambian en el tiempo.
- Evaluar escenarios de legalización regional más amplios que Nariño y Cauca para encontrar el tamaño mínimo con efecto nacional.

---

## 14. Referencias

- Grimm, V. et al. (2020). The ODD protocol for describing agent-based and other simulation models: A second update to improve clarity, replication, and structural realism. *Journal of Artificial Societies and Social Simulation*, 23(2), 7.
- Herman, J. y Usher, W. (2017). SALib: An open-source Python library for sensitivity analysis. *Journal of Open Source Software*, 2(9), 97.
- Kazil, J., Masad, D. y Crooks, A. (2020). Utilizing Python for agent-based modeling: The Mesa framework. En *Social, Cultural, and Behavioral Modeling* (pp. 308–317). Springer.
- Morris, M. D. (1991). Factorial sampling plans for preliminary computational experiments. *Technometrics*, 33(2), 161–174.
- Shapley, L. S. (1953). A value for n-person games. En H. W. Kuhn y A. W. Tucker (Eds.), *Contributions to the Theory of Games II* (pp. 307–317). Princeton University Press.
- Sutton, R. S. y Barto, A. G. (2018). *Reinforcement Learning: An Introduction* (2.ª ed.). MIT Press.
- Wilensky, U. (1999). *NetLogo*. Center for Connected Learning and Computer-Based Modeling, Northwestern University.

---

## Anexos

*Tabla 14. Documentos y datos de respaldo en el repositorio.*

| Anexo | Ubicación | Contenido |
| --- | --- | --- |
| A | `docs/REGISTRO_DE_CAMBIOS.md` | Cada cambio (C01–C32) con qué, por qué, impacto y verificación |
| B | `docs/ERRATA_tesis.md` | Fichas ERR-01 a ERR-14 y comparación con la Tabla 11 de la tesis |
| C | `docs/ODD.md` | Protocolo ODD del modelo |
| D | `docs/auditoria_150_corridas.md` | Auditoría de las 150 corridas de `v0` |
| E | `docs/validacion_v0_python.md` | Validación de Python `legacy` frente a NetLogo `v0` |
| F | `docs/reporte_paridad_v1.md` | Paridad de Python `v1` frente a NetLogo `v1` |
| G | `docs/comparacion_v1_v2.md` | Comparación cuantitativa entre `v1` y `v2` |
| H | `docs/analisis_sensibilidad_v2.md` | Lote, Morris y barridos de `v2` |
| I | `docs/CONTRATO_INTERFAZ.md` | Esquema de 17 columnas, semillas y criterios de paridad |
| J | `data/referencia/` | Corridas de referencia de NetLogo `v0` y `v1` |
| K | `docs/MANUAL_TECNICO.md` | Arquitectura, diseño y mantenimiento del software |
| L | `docs/MANUAL_DE_USUARIO.md` | Uso de la aplicación, la línea de comandos y la biblioteca |
