# Manual Técnico — Simulador de Legalización Regulada de la Coca en Colombia

**Versión del documento:** `1.0`  
**Producto de software:** `coca-abm v0.1.0`  
**Fecha de publicación:** `2026-12-17`  
**Institución:** Universidad Manuela Beltrán — Facultad de Ingeniería, Programa de Ingeniería de Software (Práctica Empresarial II)  
**Autores:** Christian David Garzón Pinilla · Juan Camilo López Larrotta

---

## Datos de identificación y control del documento

*Tabla 1. Control del documento.*

| Campo | Valor |
| --- | --- |
| **Código del documento** | `MT-COCA-ABM-2026-01` |
| **Título** | Manual Técnico — Simulador de Legalización Regulada de la Coca en Colombia |
| **Versión del documento** | `1.0` |
| **Estado** | `En revisión` |
| **Fecha de publicación** | `2026-12-17` |
| **Producto de software** | Simulador de Legalización Regulada de la Coca en Colombia (`coca-abm`) |
| **Versión del software** | Paquete `coca-abm v0.1.0` · modos del motor `legacy` (`v0`), `v1` y `v2` |
| **Marco de referencia** | ISO/IEC/IEEE 15289:2019 (contenido de los productos de información del ciclo de vida), IEEE 1016-2009 (descripción del diseño de software) e ISO/IEC/IEEE 42010:2022 (descripción de arquitectura) |
| **Documento complementario** | [`docs/MANUAL_DE_USUARIO.md`](MANUAL_DE_USUARIO.md) (`MU-COCA-ABM-2026-02`) |
| **Entorno publicado** | https://modelo-legalizacion-coca-colombia.streamlit.app/ |
| **Repositorio** | https://github.com/christianumb18/modelo-legalizacion-coca |
| **Autores** | Christian David Garzón Pinilla · Juan Camilo López Larrotta |
| **Revisores técnicos** | Ingeniero Julian Silva · Ingeniero Hector Vargas |
| **Idioma** | Español de Colombia (`es-CO`) |

### Historial de revisiones

*Tabla 2. Historial de revisiones.*

| Versión | Fecha | Autores | Descripción |
| --- | --- | --- | --- |
| `1.0` | `2026-12-17` | Christian David Garzón Pinilla · Juan Camilo López Larrotta | Emisión inicial: arquitectura, diseño detallado de las tres versiones del motor, modelo de datos, aplicación web, análisis, construcción y despliegue, pruebas, mantenimiento y trazabilidad. |

---

## Tabla de contenido

- [1. Introducción](#1-introducción)
- [2. Visión general del sistema](#2-visión-general-del-sistema)
- [3. Arquitectura](#3-arquitectura)
- [4. Diseño detallado del motor de simulación](#4-diseño-detallado-del-motor-de-simulación)
- [5. Juego cooperativo: coaliciones, v(S), Shapley y núcleo](#5-juego-cooperativo-coaliciones-vs-shapley-y-núcleo)
- [6. Modelo de datos](#6-modelo-de-datos)
- [7. Aplicación web](#7-aplicación-web)
- [8. Módulo de análisis de datos](#8-módulo-de-análisis-de-datos)
- [9. Modelos NetLogo](#9-modelos-netlogo)
- [10. Construcción, instalación y despliegue](#10-construcción-instalación-y-despliegue)
- [11. Pruebas y aseguramiento de calidad](#11-pruebas-y-aseguramiento-de-calidad)
- [12. Procedimientos de mantenimiento](#12-procedimientos-de-mantenimiento)
- [13. Problemas conocidos y limitaciones técnicas](#13-problemas-conocidos-y-limitaciones-técnicas)
- [14. Trazabilidad de requisitos](#14-trazabilidad-de-requisitos)
- [15. Referencias](#15-referencias)

---

## 1. Introducción

### 1.1 Propósito

Este manual describe cómo está construido el simulador `coca-abm` y cómo se mantiene. Explica la arquitectura, el diseño interno de cada módulo, las ecuaciones de cada versión del motor, el formato de los datos, la aplicación web, las pruebas y los procedimientos para modificar, verificar y desplegar el sistema sin romper la trazabilidad con el modelo NetLogo de la tesis.

### 1.2 Alcance

Cubre el paquete Python `coca_abm` (`src/coca_abm/`), la aplicación Streamlit (`app/`), los scripts de validación y análisis (`scripts/`), los dos modelos NetLogo (`netlogo/`), los datos de referencia (`data/referencia/`) y la suite de pruebas (`tests/`). El uso de la aplicación desde la perspectiva del usuario final está en el [Manual de Usuario](MANUAL_DE_USUARIO.md) y no se repite aquí.

### 1.3 Audiencia

- Desarrolladores que continúen el proyecto o lo extiendan.
- Evaluadores técnicos que necesiten verificar cómo se implementó el modelo de la tesis.
- Responsables de operar la aplicación publicada.

Se asume conocimiento de Python 3.12, `pandas` y `numpy`, nociones de modelos basados en agentes y de Git.

### 1.4 Documentos relacionados

*Tabla 3. Documentos del repositorio que este manual referencia.*

| Documento | Contenido |
| --- | --- |
| [`docs/ODD.md`](ODD.md) | Protocolo ODD (*Overview, Design concepts, Details*) del modelo. |
| [`docs/REGISTRO_DE_CAMBIOS.md`](REGISTRO_DE_CAMBIOS.md) | Cambios `C01`–`C32` y errores `E01`–`E23`: qué se cambió, por qué, impacto y verificación. |
| [`docs/CONTRATO_INTERFAZ.md`](CONTRATO_INTERFAZ.md) | Esquema de 17 columnas, semillas comunes, criterios de paridad y decisiones `D-01`–`D-05`. |
| [`docs/ERRATA_tesis.md`](ERRATA_tesis.md) | Discrepancias entre la tesis y el código (`ERR-01`–`ERR-14`). |
| [`docs/GUIA_EJECUCION_NETLOGO.md`](GUIA_EJECUCION_NETLOGO.md) | Ejecución de NetLogo v0 y v1 y de BehaviorSpace. |
| [`docs/validacion_v0_python.md`](validacion_v0_python.md), [`docs/reporte_paridad_v1.md`](reporte_paridad_v1.md) | Validación estadística de Python frente a NetLogo. |
| [`docs/comparacion_v1_v2.md`](comparacion_v1_v2.md), [`docs/analisis_sensibilidad_v2.md`](analisis_sensibilidad_v2.md) | Resultados de v2, lote de 50 corridas, Morris y barridos. |

### 1.5 Convenciones

- `monoespaciado`: nombres de archivos, módulos, funciones, parámetros y comandos.
- **tick** = mes simulado. Una corrida completa tiene los ticks `0` a `120` (121 filas).
- Los identificadores `Exx` son errores del código original, `ERR-xx` discrepancias con la tesis, `Cxx` cambios registrados y `D-xx` decisiones del contrato de interfaz.
- Los números usan coma decimal en el texto y punto en el código.

---

## 2. Visión general del sistema

### 2.1 Contexto

El sistema parte del código NetLogo de una tesis doctoral que simula la legalización regulada de la coca en Colombia con agentes (campesinos, policías y grupos armados), aprendizaje por refuerzo y un juego cooperativo. El código se entregó en un documento de texto, sin archivo ejecutable. El proyecto lo reconstruyó en NetLogo, lo migró a Python, validó la migración, corrigió sus errores en dos etapas, implementó la teoría de juegos cooperativos que la tesis describe y el código no ejecutaba, analizó los escenarios y publicó una aplicación web.

### 2.2 Versiones del motor

*Tabla 4. Versiones del motor.*

| Versión | Dónde existe | Qué es | Parámetro |
| --- | --- | --- | --- |
| `v0` | NetLogo y Python | Código de la tesis reconstruido, con sus errores `E01`–`E23`. Referencia congelada. | `ModeloCoca(modo="legacy")` |
| `v1` | NetLogo y Python | `v0` con las correcciones de cableado `C14`–`C23`; no cambia las ecuaciones económicas. | `ModeloCoca(modo="v1")` |
| `v2` | Solo Python | Mejoras estructurales `C27`–`C31` y coaliciones con Shapley `C25`. | `ModeloCoca(modo="v2")` |

Las tres versiones conviven en el mismo código. Cada diferencia de comportamiento está detrás de una condición sobre `modo` y documentada con su identificador, de modo que cualquier resultado se puede atribuir a un cambio concreto.

### 2.3 Pila tecnológica

*Tabla 5. Tecnologías y versiones.*

| Componente | Tecnología | Versión |
| --- | --- | --- |
| Lenguaje | Python | `>= 3.12` |
| Motor de agentes | Mesa | `>= 3.5, < 4` (la app fija `3.5.1`) |
| Cálculo numérico | NumPy, SciPy, pandas | `numpy 2.5.4`, `scipy 1.18.1`, `pandas 3.1.0` en la app |
| Sensibilidad | SALib | `>= 1.5` |
| Cartografía (solo para regenerar la rejilla) | GeoPandas, rasterio | `>= 1.0`, `>= 1.3` |
| Aplicación web | Streamlit, Plotly | `1.67.0`, `7.1.0` |
| Modelo de referencia | NetLogo | `6.4.0` (decisión `D-04`) |
| Pruebas y estilo | pytest, ruff | `>= 8`, `>= 0.6` |
| Alojamiento | Streamlit Community Cloud | — |
| Control de versiones | Git y GitHub | — |

### 2.4 Estructura del repositorio

```text
app/
  app.py                    Aplicación Streamlit (interfaz)
  requirements.txt          Dependencias fijadas para Streamlit Community Cloud
  precalculado/             Lotes iniciales lote_{v1,v2,legacy}.csv.gz
data/referencia/            Corridas NetLogo v0 y v1, resumen y rejilla de departamentos
docs/                       ODD, registro de cambios, contrato, validaciones, análisis, manuales
netlogo/                    Legalizacion_Coca_Colombia_v0.nlogo y _v1.nlogo
scripts/                    Descarga de datos, lotes NetLogo, validación, comparación, análisis
src/coca_abm/
  config.py                 Parametros (dataclass) y ESCENARIOS
  environment.py            Rejilla, departamentos y variables de parche en NumPy
  agents/                   Campesino, Policia, Armado (agentes Mesa)
  economy.py                Ingresos, agravio, riesgo, stocks, confianza, desmovilización
  learning.py               Q-learning (pesos globales en v0/v1, TD(0) individual en v2)
  cooperative.py            Shapley, núcleo y gestores de coaliciones
  scenarios.py              Activación de la legalización y eventos por escenario
  model.py                  ModeloCoca (orquestador) y ejecutar_lote
  contrato.py               Esquema de 17 columnas y validador
  tablero.py                Lógica de la aplicación (lotes, caché, IC, mapas)
  analisis.py               Lote v2, Morris y barridos
tests/                      249 pruebas automatizadas
pyproject.toml              Paquete, dependencias, configuración de pytest y ruff
```

---

## 3. Arquitectura

### 3.1 Vista de componentes

```text
              ┌──────────────────────────────┐
 Usuario ───► │ app/app.py (Streamlit)       │  Interfaz: barra lateral y 4 vistas
              └──────────────┬───────────────┘
                             │ Configuracion
              ┌──────────────▼───────────────┐
              │ coca_abm.tablero             │  Lotes en paralelo, caché, IC 95 %, mapas
              └──────────────┬───────────────┘
                             │ ModeloCoca(params, modo, gestor)
 ┌───────────────────────────▼────────────────────────────────────────┐
 │ coca_abm.model.ModeloCoca  (orquestador Mesa)                      │
 │   environment ── agents ── economy ── learning ── cooperative      │
 │   scenarios                                                        │
 └───────────────────────────┬────────────────────────────────────────┘
                             │ filas de 17 columnas
              ┌──────────────▼───────────────┐
              │ coca_abm.contrato            │  Validación del esquema e invariantes
              └──────────────┬───────────────┘
                             │
        ┌────────────────────┼────────────────────────┐
        ▼                    ▼                        ▼
  CSV para el usuario   coca_abm.analisis       scripts/ de validación
  (descarga en la app)  (Morris, barridos)      (paridad con NetLogo)
```

La aplicación y los scripts solo hablan con el motor a través de `ModeloCoca` y del formato del contrato. Eso permite cambiar el motor sin tocar la interfaz, siempre que se respete el esquema de 17 columnas.

### 3.2 Dependencias entre módulos

*Tabla 6. Módulos de `coca_abm` y sus dependencias internas.*

| Módulo | Depende de | Responsabilidad |
| --- | --- | --- |
| `config` | — | Parámetros y su validación. |
| `environment` | `config` | Rejilla de 50 × 50, departamentos y matrices de parche. |
| `economy` | `config`, `environment` | Funciones puras de ingresos, agravio, riesgo, stocks, confianza y desmovilización. |
| `learning` | — | Pesos lineales y política TD(0). |
| `cooperative` | `economy` | Teoría de juegos y gestores de coaliciones. |
| `scenarios` | `config`, `environment` | Reglas de cada escenario. |
| `agents` | `economy`, `learning` | Comportamiento de los tres tipos de agente. |
| `model` | todos los anteriores, `contrato` | Orquestación del paso mensual y salida. |
| `contrato` | `config` | Esquema, adaptador de BehaviorSpace y validador. |
| `tablero` | `model`, `cooperative`, `contrato` | Servicios para la aplicación. |
| `analisis` | `model`, `contrato` | Experimentos en lote y sensibilidad. |

Las reglas económicas son funciones puras en `economy.py` que reciben los sorteos aleatorios como argumentos (`u_hcl`, `u_rama`, etc.). Así se prueban de forma aislada y el orden de consumo de números aleatorios queda explícito.

### 3.3 Vista de despliegue

```text
 GitHub (christianumb18/modelo-legalizacion-coca, rama main)
        │  cada push a main
        ▼
 Streamlit Community Cloud ── instala app/requirements.txt ── ejecuta app/app.py
        │                                                     (src/ se agrega a sys.path)
        ▼
 https://modelo-legalizacion-coca-colombia.streamlit.app/

 Equipo de desarrollo (local)
   Python 3.12 + .venv ── pytest, ruff, scripts de análisis
   NetLogo 6.4.0 sin interfaz ── scripts/correr_referencia_v1.py (llama a Java directamente)
```

### 3.4 Decisiones de diseño

*Tabla 7. Decisiones de diseño principales.*

| Decisión | Alternativa descartada | Razón |
| --- | --- | --- |
| Variables de parche como matrices NumPy; agentes como objetos Mesa | Parches como agentes Mesa | 2.500 parches por 121 ticks: las operaciones vectorizadas son mucho más rápidas y se parecen a `patches-own`. |
| Un solo código con el parámetro `modo` | Una clase por versión | Las diferencias entre versiones quedan una al lado de la otra y se comparan con las mismas semillas. |
| Rejilla de departamentos exportada desde NetLogo (`departamentos_netlogo_50x50.csv`) | Rasterizar el shapefile en Python | La rasterización propia no reproduce `gis:apply-coverage` celda por celda; con la exportación ambos motores usan exactamente el mismo territorio. |
| Contrato de 17 columnas en CSV | Un formato por herramienta | NetLogo y Python escriben lo mismo, lo que hace posible la validación estadística y simplifica la app. |
| Semillas comunes `1000`–`1049` | Semillas libres | Números aleatorios comunes entre escenarios y versiones reducen la varianza de las comparaciones. |
| Comparación distribucional (Kolmogorov-Smirnov, TOST) | Comparación corrida a corrida | NetLogo usa Mersenne Twister y Python PCG64; las trayectorias individuales no pueden coincidir. |
| Lotes iniciales precalculados en la app | Correr al abrir | En la nube una corrida tarda varios segundos; la vista inicial debe cargar al instante. |
| `app/requirements.txt` separado y fijado | Instalar el paquete completo | La app no necesita GeoPandas, rasterio, SALib ni statsmodels; menos dependencias, despliegue más rápido y reproducible. |

---

## 4. Diseño detallado del motor de simulación

### 4.1 Parámetros (`config.Parametros`)

`Parametros` es una `dataclass` con los valores por defecto de NetLogo v0. `__post_init__` rechaza escenarios desconocidos, probabilidades fuera de `[0, 1]`, `ha_por_parcela <= 0` y `sensibilidad_confianza < 0`.

*Tabla 8. Parámetros del modelo.*

| Grupo | Parámetro | Por defecto | Versiones que lo usan |
| --- | --- | --- | --- |
| Escenario | `escenario` | `"base"` | todas |
| | `semilla` | `42` | todas |
| | `horizonte_ticks` | `120` | todas (`legacy` lo fija en 120, `E14`) |
| | `inicio_legalizacion` | `24` | todas (`legacy` lo fija en 24) |
| Agentes | `num_campesinos`, `num_policias`, `num_armados` | `994`, `69`, `500` | todas |
| | `vision` | `3` | todas |
| Política | `legitimidad` | `0.30` | todas (`legacy` la fija en 0,30) |
| | `cumplimiento` | `0.85` | todas (los escenarios totales la sobrescriben) |
| | `prob_erradicacion` | `0.08` | todas |
| | `impuesto_legal` | `0.15` | todas |
| | `objetivo_coca` | `253` | todas |
| Precios (COP) | `precio_hoja_coca`, `precio_pasta_coca`, `precio_cacao`, `precio_clorhidrato`, `costo_procesamiento` | `2164`, `2.164.216`, `2450`, `80.000.000`, `500.000` | todas |
| Subsidios PNIS | `subsidios` | `AAI 1000`, `ATI 800`, `SA 500`, `PPCC 2000`, `PPCL 3000` | todas (en `v2` se leen como miles de COP por semestre) |
| Entorno | `tasa_crecimiento`, `violencia_sd`, `umbral_movimiento`, `escala` | `0.09`, `0.25`, `0.40`, `100` | todas |
| Solo `v2` | `ha_por_parcela` | `453.668...` (253.000 ha / 557,68 parcelas, `D-03`) | `v2` |
| | `epsilon_inicial` | `0.15` | `v2` |
| | `sensibilidad_confianza` | `0.035` | `v2` |
| | `tasa_abandono_coca` | `0.12` | `v2` |
| | `efecto_erradicacion_stock` | `0.65` | `v2` |
| | `tasa_reincorporacion_policia` | `0.10` | `v2` |
| Mundo | `ancho`, `alto` | `50`, `50` | todas |

En `modo="legacy"`, `ModeloCoca` construye `params_efectivos` sobrescribiendo siete parámetros con los valores fijos de `setup` (`E14`). Toda la lógica lee `params_efectivos`, nunca `params`.

### 4.2 Entorno espacial (`environment.py`)

- `Rejilla`: mundo de 50 × 50 parches con coordenadas de NetLogo (`pxcor` `-25..24`). `REJILLA_RESPALDO` (41 × 41) reproduce el respaldo rectangular de NetLogo cuando falla el GIS.
- `Departamentos`: código de departamento por celda y su catálogo. `cargar_departamentos_netlogo()` lee `data/referencia/departamentos_netlogo_50x50.csv` (636 celdas dentro de Colombia; Nariño 20, Cauca 16). Fuera de Colombia el código es `SIN_DEPARTAMENTO = -1` (corrige `E16`).
- `Entorno`: una matriz por variable de parche: `dentro`, `stock_coca`, `stock_cacao`, `capacidad`, `presencia_ilicita`, `economia_alternativa`, `violencia` y `legalizado`. `Entorno.crear()` replica `setup-patches`.
- Modos del entorno: `legacy` (todos los parches pierden el departamento, `E01`), `legacy_sin_e01` (diagnóstico) y `corregido` (`v1` y `v2`).
- Multiplicadores regionales `MULT_VIOLENCIA` (Nariño 1,8; Cauca 1,6; Putumayo 1,5; Norte de Santander 1,4; Antioquia 1,2) y `COCA_EXTRA` para el stock inicial.
- `rasterizar_departamentos()` existe para regenerar una rejilla desde el shapefile, pero el modelo usa la rejilla exportada de NetLogo.

### 4.3 Agentes (`agents/`)

*Tabla 9. Agentes y sus métodos principales.*

| Agente | Cantidad | Métodos | Comportamiento |
| --- | --- | --- | --- |
| `Campesino` | 994 | `calcular_grievance_y_riesgo`, `decidir_cultivo`, `jugar_dilema`, `cosechar_y_mover`, `ejecutar_ronda`, `recibir_choque_violencia`, `actualizar_confianza_institucional` | Decide entre cacao, coca ilícita y coca legal; juega el dilema con sus vecinos en radio `vision`; acumula riqueza, aprende y migra. |
| `Policia` | 69 | `patrullar` (solo `v2`), `erradicar` | Elige un campesino con coca ilícita en radio 2 y lo pasa a cacao, con probabilidad `prob_erradicacion` en `v1` y `v2` (en `legacy`, siempre, `E12`). En `v2` además patrulla y la erradicación reduce el stock del parche en `efecto_erradicacion_stock`. |
| `Armado` | 500 | `mover_y_difundir`, `reforzar_parche_actual`, `intentar_desmovilizar` | Eleva violencia y presencia ilícita en radio 2 y puede desmovilizarse después de la legalización. |

Para acelerar las búsquedas de vecinos, `ModeloCoca` mantiene un índice espacial: `celdas_campesinos` (campesinos por celda), cubetas de visión precalculadas y una caché de desplazamientos por radio (`_offsets_continuos`, `_offsets_centros`). La geometría es toroidal, como en NetLogo.

### 4.4 Secuencia del paso mensual (`ModeloCoca.step`)

*Tabla 10. Orden de ejecución de un tick y diferencias por versión.*

| # | Paso | `legacy` | `v1` | `v2` |
| --- | --- | --- | --- | --- |
| 1 | Decaimiento de violencia con ruido gaussiano | sí | sí | también decae la presencia ilícita |
| 2 | Activación de la legalización en `inicio_legalizacion` | sin departamentos (parcial = 0 parches, `E01`) | 36 parches en parcial | igual que `v1` |
| 3 | Evento del tick 100 en total-realista | nunca ocurre (`E04`) | cumplimiento = 1,0 | cumplimiento = 1,0 y pago retroactivo |
| 4 | Crecimiento de stocks | logístico exógeno | logístico exógeno | acoplado a los cultivadores (paso 6b) |
| 5 | Formación de coaliciones | solo si se pasa un gestor | solo si se pasa un gestor | Shapley por defecto |
| 6 | Ronda de campesinos (decidir, dilema, cosecha) | dos rondas (`E07`); transiciones sumadas por campesino (`E08`) | una ronda; transiciones sumadas una vez | una ronda |
| 6b | Stocks y régimen legal por parche | — | — | `_actualizar_stocks_y_regimen_v2` |
| 7 | Movimiento y difusión de armados | sí | sí | sí |
| 8 | Refuerzo de armados sobre su parche | sí | sí | sí |
| 9 | Choque de violencia sobre campesinos (violencia > 0,7, probabilidad 0,05) | anula la riqueza (`E09`) | resta el 10 % | resta el 10 %; agravio acotado a 1 |
| 10 | Policía: patrullaje y erradicación | sin movimiento; sin probabilidad (`E12`) | con probabilidad | patrulla, erradica y reduce el stock |
| 10b | Pago retroactivo y confianza | — | — | `actualizar_confianza_institucional` |
| 11 | Indicadores | `coca_total` = suma de stocks (`E19`) | conteo de parcelas | hectáreas equivalentes |
| 12 | Desmovilización | probabilidad sin acotar (`E20`); se vuelven policías (`E13`) | acotada a `[0, 1]`; se vuelven policías | signo corregido; se retiran y una parte se reincorpora |
| 13 | Avance del reloj | sí | sí | sí |

`ModeloCoca.ejecutar()` registra la fila del tick 0, ejecuta `step()` hasta `horizonte_ticks`, arma el `DataFrame` con las 17 columnas y, si el horizonte es 120, lo valida con `contrato.validar`. `ejecutar_lote()` corre el producto escenario × semilla con `run_id` consecutivo.

### 4.5 Ecuaciones propias de `v2`

**Subsidio mensual (`C27`).** El paquete PNIS semestral se lleva a miles de COP mensuales:

```text
subsidio_mensual = (AAI + ATI + SA + PPCC + PPCL) / 6 × cumplimiento_actual
```

Solo lo reciben los campesinos cooperadores en parches legalizados después del inicio de la legalización. La diferencia frente al pago completo se acumula en `subsidios_atrasados_acum` y se paga en el tick 100 de total-realista.

**Stocks acoplados a los cultivadores (`C29`, `economy.paso_stocks_v2`).** Con `n` cultivadores de coca en el parche y capacidad `K`:

```text
si n > 0:  r = tasa_crecimiento × min(1 + 0,25·(n − 1), 2)
           S' = S + r·S·(1 − S/K) + 0,05·min(n, 3) − 0,02·S
si n = 0:  S' = S × (1 − tasa_abandono_coca − 0,16·[hay cacao en el parche])
```

El stock de cacao sigue una regla análoga y decae un 4 % mensual sin cultivadores.

**Área en hectáreas (`D-03`).** Un parche cuenta como cultivado si `stock_coca > 0,7`. La fracción legal de cada parche legalizado se suaviza con la proporción de cultivadores legales (`f' = 0,5·f + 0,5·proporción`), y:

```text
coca_ilicita = Σ (1 − f) × ha_por_parcela      coca_legal = Σ f × ha_por_parcela
```

**Confianza institucional (`C30`, `economy.actualizar_confianza_v2`).** Relajación hacia una meta:

```text
en parche legalizado:  meta = clip(1,30·cumplimiento − 0,52 − 0,12·violencia − 0,06·[no coopera], 0,05, 0,95)
                       tasa = sensibilidad_confianza × (1,4 si coopera, 0,6 si no)
fuera de legalización: meta = clip(0,28 − 0,12·violencia, 0,05, 0,50);  tasa = 0,45 × sensibilidad_confianza
confianza' = clip(confianza + tasa·(meta − confianza) + bono_retroactivo − 0,04·[erradicado sin programa], 0, 1)
```

El bono retroactivo del tick 100 es `0,12 × min(1, atrasado / 20.000)`.

**Desmovilización (`C31`, `economy.probabilidad_desmovilizacion`).**

```text
v0/v1: p = 0,002 + 0,018·(1 − ilícitas/300) + 0,01·(1 − legitimidad_local)     (v1 acota a [0, 1])
v2:    p = clip(0,002 + 0,018·(1 − ilícitas/636) + 0,015·legitimidad_local, 0, 1)
```

**Q-learning individual (`C28`, `learning.PoliticaQLearningLineal`).** Cada campesino tiene pesos propios por acción sobre el vector `x = (1, agravio, riesgo, densidad_vecinal)`:

```text
Q(a, x) = w_a · x
acción: ε-greedy con bono UCB  c·√(ln(t + 2) / (visitas_a + 1)),  c = 0,45
TD(0):  δ = r + γ·max_a' Q(a', x') − Q(a, x),   w_a ← w_a + (α / max(‖x‖², 1))·δ·x
α = 0,12   γ = 0,9   ε: 0,15 → mínimo 0,04, factor 0,99 por paso
```

La recompensa combina el ingreso propio (65 %) y el pago vecinal o de la coalición (35 %), normalizados a `(−1, 1)` con `m / (|m| + 1800)`; la coca ilícita resta `1,2 × riesgo` y suma `0,45 × agravio`, y las demás acciones restan `0,45 × agravio`. En parches no legalizados la coca legal no está disponible.

En `legacy` y `v1` el aprendizaje usa `PesosLinealesQ`, pesos globales compartidos sin exploración ni estado siguiente (`E11`), tal como el código original.

---

## 5. Juego cooperativo: coaliciones, v(S), Shapley y núcleo

### 5.1 Núcleo de teoría de juegos

`cooperative.py` separa la teoría de juegos del modelo:

- `JuegoCooperativo(jugadores, v)`: función característica sobre hasta `MAX_JUGADORES = 5` jugadores.
- `shapley(juego)`: valor de Shapley exacto promediando las contribuciones marginales en las `n!` permutaciones (120 para 5 jugadores).
- `es_superaditivo`, `en_nucleo` y `nucleo(juego)`: el núcleo se calcula con programación lineal (`scipy.optimize.linprog`), minimizando el exceso máximo; `ResultadoNucleo.no_vacio` indica si existe un reparto estable.

Caso de prueba de referencia: `v(A)=4, v(B)=3, v(C)=2, v(AB)=10, v(AC)=8, v(BC)=7, v(ABC)=15` produce Shapley `A = 6,1667`, `B = 5,1667`, `C = 3,6667`.

### 5.2 Gestores de coaliciones

Ambos gestores se conectan con `ModeloCoca(gestor_coaliciones=...)` y se invocan una vez por tick antes de la ronda de campesinos.

*Tabla 11. Gestores de coaliciones.*

| Gestor | Versión | Formación | Reparto |
| --- | --- | --- | --- |
| `GestorCoalicionesNetLogo` (`C24`) | réplica de `v0` | Vecinos con confianza > 0,5 y sin coalición; sin tope de tamaño (`E22`). | Cada miembro cobra el beneficio total entre n² (`E23`); ≈ 98 % se disuelve en el mismo tick. |
| `GestorCoalicionesShapley` (`C25`) | `v2` por defecto | La misma regla, con tope de 5 miembros elegidos al azar. | Valor de Shapley de la v(S) de la tesis. |

**Función característica (`ParametrosShapley`).** Con `b_i` el pago individual del dilema de NetLogo:

```text
v(S) = Σ_{i∈S} [ b_i + (α₂·X₂ᵢ + α₁₀·X₁₀ᵢ)·|b_i| − E_i ] + B(S)
B(S) = β · cumplimiento · max(Σ b_i, 0) · (|S| − 1)/(5 − 1)     si ningún miembro cultiva coca ilícita
E_i  = prob_erradicacion · (1 − presencia_ilicita_i) · confianza_i · max(b_i, 0)   si i cultiva coca ilícita
X₂ᵢ  = economia_alternativa del parche;  X₁₀ᵢ = percentil de riqueza del campesino
```

`α₂ = α₁₀ = β = 0,1` son supuestos documentados (la tesis no da sus valores); el análisis de Morris muestra que tienen la menor influencia sobre los indicadores. **Regla de salida:** la coalición se disuelve si algún miembro recibiría menos que su pago individual menos el 10 % de su valor absoluto. Con `registrar_nucleo=True` el gestor también cuenta cuántas coaliciones tienen núcleo no vacío y cuántos repartos de Shapley caen en él.

En `v2` las coaliciones solo aparecen cuando la confianza supera 0,5, lo que ocurre en total-buena y total-realista (≈ 4,8 miembros en promedio).

---

## 6. Modelo de datos

### 6.1 Contrato de interfaz (`contrato.py`)

Todas las salidas del motor, de NetLogo v1 y de la aplicación usan el mismo esquema de 17 columnas, definido una sola vez en `contrato.COLUMNAS`. El diccionario completo con unidades por versión está en la sección 4.4 del Manual de Usuario.

*Tabla 12. Esquema de salida.*

| Grupo | Columnas |
| --- | --- |
| Identificación | `version_modelo` (`v0`, `v1`, `v2`), `escenario`, `run_id`, `semilla`, `tick` (0–120) |
| Indicadores | `coca_ilicita`, `coca_legal`, `coca_total`, `porc_coop`, `legitimidad_prom`, `grievance_prom`, `armados_activos`, `riqueza_prom`, `transiciones_acum`, `violencia_prom`, `presencia_ilicita_prom`, `tamano_coalicion_prom` |

Cada `Columna` declara tipo, mínimo, máximo, escala teórica (para normalizar el error en la paridad) y la variable de NetLogo de la que proviene. Constantes experimentales: `COMMON_SEEDS = 1000..1049`, `TICKS_POR_CORRIDA = 121`, ticks de control `24, 60, 100, 120`, umbrales `NMAE_MAXIMO = 0,10`, `TOST_MARGEN_RELATIVO = 0,05`, `KS_ALFA = TOST_ALFA = 0,05`.

**Validación.** `contrato.validar(df)` lanza `ContratoError` si falla alguna de estas comprobaciones:

- `errores_de_esquema`: columnas exactas y en orden, sin valores faltantes, tipos, rangos y valores válidos de escenario y versión.
- `errores_de_estructura`: ticks 0 a 120 consecutivos en cada `run_id`, con un solo escenario y una sola semilla.
- `errores_de_invariantes`: `coca_total = coca_ilicita + coca_legal` en `v1` y `v2` (`v0` lo viola a propósito, `E19`).

`desde_behaviorspace()` convierte una tabla de BehaviorSpace al esquema, y `validar_cobertura_oficial()` exige los 5 escenarios × 50 semillas de un lote oficial.

### 6.2 Conjuntos de datos

*Tabla 13. Datos del repositorio.*

| Archivo | Origen | Corridas | Filas |
| --- | --- | --- | --- |
| `data/referencia/referencia_v0_5x30.csv` | NetLogo v0, semillas 1–30 | 150 | 18.156 |
| `data/referencia/referencia_v1_5x50.csv` | NetLogo v1, semillas 1000–1049 | 250 | 30.250 |
| `data/referencia/resumen_referencia_v0.csv` | Media e IC 95 % al tick 120 de v0 | — | — |
| `data/referencia/departamentos_netlogo_50x50.csv` | Rejilla exportada de NetLogo 6.4.0 | — | 2.500 celdas |
| `docs/lote_v2_5x10_trayectorias.csv` | Python v2, semillas 1000–1009 | 50 | 7.260 |
| `app/precalculado/lote_{v1,v2,legacy}.csv.gz` | Configuración inicial de la app, semillas 1000–1004 | 75 | 9.075 |

Los datos se guardan como archivos CSV planos con el esquema del contrato; el sistema no usa una base de datos. Con unas 65.000 filas en total, pandas los procesa en memoria en menos de un segundo. Los CSV de la app se comprimen con gzip y `mtime = 0` para que el archivo sea idéntico al regenerarlo.

El shapefile GADM 4.1 no se versiona (su licencia no permite redistribuirlo): se descarga con `scripts/descargar_shapefile.py` y solo hace falta para regenerar la rejilla o abrir NetLogo con el mapa.

---

## 7. Aplicación web

### 7.1 Estructura

`app/app.py` contiene solo la interfaz. Toda la lógica que se puede probar está en `coca_abm.tablero`:

*Tabla 14. Servicios de `tablero.py`.*

| Elemento | Función |
| --- | --- |
| `Configuracion` (inmutable) | Parámetros, `modo`, mecanismo de coaliciones y `ParametrosShapley`. `modelo()` construye el `ModeloCoca`; la opción `"version"` usa Shapley en `v2` y ninguna coalición en `v1` y `legacy`. |
| `correr_lote()` | Corre escenarios × semillas, en paralelo con `ProcessPoolExecutor` si hay más de un proceso. El resultado no depende del número de procesos porque cada corrida tiene su semilla. |
| `resumen()` | Media e intervalo de confianza con t de Student por escenario y tick. |
| `indicadores(modo)` | Nombres y unidades por versión (hectáreas, miles de COP e índice −1 a 1 en `v2`). |
| `correr_con_mapas()` | Una corrida que guarda en cada tick el estado de cada parche, la violencia, la presencia ilícita y los campesinos con coca ilícita. |
| `llave_lote()`, `buscar_lote()` | Identifican un lote por su configuración; `buscar_lote` reutiliza un lote de los 5 escenarios para pedir un subconjunto. |
| `cargar_precalculados()`, `configuracion_por_defecto()` | Lotes iniciales de cada versión. |
| `procesos_disponibles()` | Procesos que se pueden usar sin pedir más CPU de la asignada. |

### 7.2 Flujo de una consulta

```text
correr(config, escenarios, semillas)
  1. ¿Está en los precalculados de la versión?             → respuesta inmediata
  2. ¿Está en la caché de la sesión (_resultados)?         → respuesta inmediata
  3. Si no: correr_lote(..., procesos=PROCESOS) con barra de progreso,
     guardar con llave_lote() y descartar los más antiguos por encima de MAX_LOTES = 20
```

- Los resultados van en un diccionario con `st.cache_resource` y no con `st.cache_data`, para poder mostrar el progreso y buscar subconjuntos.
- Los mapas usan `st.cache_data(max_entries=5)`.
- `procesos_disponibles()` usa, en orden, la variable de entorno `COCA_PROCESOS`, la afinidad de CPU y el límite del cgroup (`/sys/fs/cgroup/cpu.max`), con un máximo de 8. En Streamlit Community Cloud `os.cpu_count()` devuelve los núcleos de la máquina, no los asignados.

### 7.3 Mapa

Cada parche toma uno de cuatro estados: fuera de Colombia, sin coca, coca ilícita o coca legal, con el umbral `stock_coca > 0,7` de los indicadores de área. En `legacy` y `v1` la coca de un parche legalizado es legal. En `v2` la legalización solo habilita, y un parche se pinta legal si `fraccion_coca_legal_parche >= 0,5`, igual que los indicadores. Las capas de violencia y presencia ilícita usan `NaN` fuera del territorio.

### 7.4 Rendimiento medido

| Operación | Tiempo |
| --- | --- |
| Vista inicial (precalculada) | instantánea |
| Configuración nueva, `v1`, 2 corridas por escenario, en la nube | menos de 10 s |
| Configuración nueva, `v2`, 2 corridas por escenario, en la nube | ≈ 18 s |
| `scripts/precalcular_app.py` en local (25 corridas por versión) | `v1` 29 s, `v2` 75 s, `legacy` 25 s |

Una corrida de `v2` tarda unas 2,5 veces más que una de `v1`, por el aprendizaje individual y las coaliciones.

---

## 8. Módulo de análisis de datos

`coca_abm.analisis` y `scripts/analisis_sensibilidad_v2.py` reemplazan el procedimiento `analizar-sensibilidad` de NetLogo, que no funcionaba (`E15`, cambio `C32`).

*Tabla 15. Funciones de análisis.*

| Función | Qué hace |
| --- | --- |
| `estadisticos_ic95()` | Media, desviación, n e IC 95 % con t de Student. |
| `correr_lote_v2()` | Lote multiescenario en paralelo, con validación del contrato en cada corrida. |
| `resumir_trayectorias()`, `resumir_tick()` | Bandas de confianza por tick y tablas por escenario en un tick. |
| `construir_muestras_morris()`, `evaluar_morris_v2()`, `analizar_morris()` | Diseño de Morris con SALib sobre `total-realista`, números aleatorios comunes por trayectoria e índices `μ*`, `μ`, `σ` con IC bootstrap. |
| `correr_barrido_parametro()` | Barrido univariado de un parámetro con varias semillas por nivel. |

Parámetros del análisis de Morris: `cumplimiento [0,40; 1,00]`, `prob_erradicacion [0,02; 0,20]`, `legitimidad [0,15; 0,65]`, `sensibilidad_confianza [0,01; 0,06]`, `tasa_abandono_coca [0,04; 0,20]`, `alfa_coop [0; 0,25]` y `beta [0; 0,30]`.

```powershell
python scripts/analisis_sensibilidad_v2.py --etapa todo --workers 4
```

El script admite `--etapa` (`lote`, `morris`, `barridos`, `reporte` o `todo`), `--semillas-lote`, `--trayectorias-morris`, `--niveles-morris`, `--semillas-barrido` y `--workers`. Guarda los CSV intermedios en `docs/`, las figuras en `docs/figuras/` y el informe en `docs/analisis_sensibilidad_v2.md`. La etapa `reporte` regenera el informe desde los CSV sin volver a simular.

*Tabla 16. Otros scripts.*

| Script | Propósito |
| --- | --- |
| `descargar_shapefile.py` | Descarga GADM 4.1 a `data/gis/` y lo copia a `netlogo/`. |
| `exportar_rejilla_netlogo.py` | Exporta desde NetLogo el departamento de cada parche (`--netlogo` con la ruta de instalación). |
| `correr_referencia_v1.py` | Corre las 250 corridas de NetLogo v1 sin interfaz y las convierte al contrato (`--netlogo`, `--hilos`, `--tabla`). |
| `auditar_referencia.py` | Auditoría estadística de las 150 corridas de v0. |
| `validar_modelo_v0.py` | Validación de Python `legacy` contra NetLogo v0. |
| `verificar_paridad_v1.py` | Paridad de Python `v1` contra NetLogo v1 (250 corridas). |
| `comparar_v1_v2.py` | Comparación cuantitativa entre `v1` y `v2` (`--semillas`, `--workers`). |
| `precalcular_app.py` | Regenera los lotes iniciales de la aplicación (`--procesos`). |

---

## 9. Modelos NetLogo

- `netlogo/Legalizacion_Coca_Colombia_v0.nlogo`: el código de la tesis reconstruido con los cambios mínimos `C01`–`C11` (compila, corre los 5 escenarios, semilla configurable, sin extensión `sound`, sin `user-message` ni `wait`). Es la referencia congelada.
- `netlogo/Legalizacion_Coca_Colombia_v1.nlogo`: `v0` con las correcciones `C14`–`C23`, marcadas en el código como `[V1-ERR-xx]`.

Las corridas oficiales usan **NetLogo 6.4.0**. Los archivos no deben guardarse con NetLogo 7, que cambia el formato. Para ejecutarlos sin interfaz:

```bash
netlogo-headless.sh --model netlogo/Legalizacion_Coca_Colombia_v1.nlogo \
  --experiment referencia_v1_5x50 --table salida.csv --threads 4
```

En Windows el `.bat` de NetLogo falla con espacios en la ruta; `scripts/correr_referencia_v1.py` llama a Java directamente. Cada corrida tarda unos 28 s. La guía completa está en [`docs/GUIA_EJECUCION_NETLOGO.md`](GUIA_EJECUCION_NETLOGO.md).

---

## 10. Construcción, instalación y despliegue

### 10.1 Entorno de desarrollo

```powershell
git clone https://github.com/christianumb18/modelo-legalizacion-coca.git
cd modelo-legalizacion-coca
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[app,dev]"
```

`pyproject.toml` declara el paquete (`setuptools`, código en `src/`), sus dependencias, los extras `app` y `dev`, `pythonpath = ["src"]` para pytest y la configuración de ruff (líneas de 100 caracteres, objetivo `py312`). Solo para regenerar la rejilla o abrir NetLogo con el mapa hace falta `python scripts/descargar_shapefile.py`.

### 10.2 Aplicación en local

```powershell
streamlit run app/app.py
```

`.streamlit/config.toml` desactiva el envío de estadísticas de uso. La app agrega `src/` a `sys.path`, así que corre aunque el paquete no esté instalado.

### 10.3 Despliegue en Streamlit Community Cloud

*Tabla 17. Configuración del despliegue.*

| Parámetro | Valor |
| --- | --- |
| Repositorio y rama | `christianumb18/modelo-legalizacion-coca`, `main` |
| Archivo principal | `app/app.py` |
| Dependencias | `app/requirements.txt` (Streamlit usa el `requirements.txt` de la carpeta del archivo principal) |
| Versión de Python | La que se elige al crear la app (las pruebas del despliegue se hicieron con 3.12) |
| Secretos | ninguno |
| Cuenta | `christianumb18` (Streamlit exige permisos de administrador sobre el repositorio, que en un repositorio personal solo tiene el dueño) |

Cada `push` a `main` redespliega la aplicación. Si nadie la abre en varios días, la plataforma la suspende y la primera visita tarda unos 30 s en reactivarla. La caché de resultados vive en memoria y se pierde al reiniciar; los lotes precalculados viajan con el repositorio.

### 10.4 Flujo de trabajo con Git

- `main` es estable. Los cambios entran por *pull request* desde ramas `feature/...`, `fix/...` o `docs/...`, revisados por el otro integrante.
- Antes de cada *commit* o *pull request*: `pytest` y `ruff check` sin errores.
- Sin *force push* ni reescritura del historial. Mensajes de *commit* en español.
- Todo cambio de comportamiento del modelo agrega una fila en `docs/REGISTRO_DE_CAMBIOS.md`.

---

## 11. Pruebas y aseguramiento de calidad

### 11.1 Suite automatizada

```powershell
python -m pytest -q        # 249 pruebas, unos 3 minutos
ruff check .
```

*Tabla 18. Pruebas por archivo.*

| Archivo | Pruebas | Qué verifica |
| --- | --- | --- |
| `test_config.py` | 4 | Valores por defecto y validación de `Parametros`. |
| `test_environment.py` | 14 | Rejilla, 636 parches, departamentos, modos del entorno, `E01` y `E16`. |
| `test_economy_learning.py` | 10 | Ecuaciones económicas y aprendizaje. |
| `test_agents_scenarios.py` | 9 | Agentes y reglas de escenario. |
| `test_model.py` | 12 | Orquestador, reproducibilidad con semilla y salida. |
| `test_modelo_v2.py` | 42 | Cambios `C27`–`C31`: escalas, stocks, confianza, aprendizaje, desmovilización y orden de escenarios. |
| `test_cooperative.py` | 45 | Shapley (incluido el caso de libro), núcleo, superaditividad y ambos gestores. |
| `test_contrato_interfaz.py` | 30 | Esquema, validador, adaptador de BehaviorSpace e invariantes. |
| `test_datos_referencia.py` | 2 | Las 150 corridas de v0 tienen 121 ticks y 30 semillas por escenario. |
| `test_errata_evidencia_v0.py` | 29 | Que `legacy` reproduzca los errores documentados de v0. |
| `test_netlogo_v1.py` | 17 | Que el `.nlogo` v1 contenga las correcciones y el experimento oficial. |
| `test_paridad_v1.py` | 3 | Ciclo de vecinos de `v1`, caché espacial y que el reporte de paridad cumpla los criterios del contrato. |
| `test_analisis_sensibilidad.py` | 5 | IC, lote y Morris en tamaño reducido. |
| `test_tablero.py` | 27 | Lógica de la app, unidades, mapas, caché, procesos y `test_precalculados_coinciden_con_el_modelo`. |
| **Total** | **249** | |

### 11.2 Validación estadística entre motores

Como NetLogo y Python usan generadores aleatorios distintos, la equivalencia se evalúa sobre distribuciones entre semillas en los ticks 24, 60, 100 y 120:

- **Kolmogorov-Smirnov** de dos muestras (`α = 0,05`), con a lo sumo 10 % de rechazos y al menos 3 de 5 indicadores principales aprobados por escenario.
- **NMAE** de la serie media `<= 0,10`.
- **TOST** de Welch con margen de ±5 % de la escala del indicador.

*Tabla 19. Resultados de validación.*

| Comparación | Resultado |
| --- | --- |
| Python `legacy` frente a NetLogo v0 (150 corridas) | TOST 212/220 al usar la escala empírica de `coca_total` (96,4 %); las diferencias restantes se explican por `E19`. |
| Python `v1` frente a NetLogo v1 (250 corridas) | 88 de 91 pruebas KS informativas únicas aprobadas (96,7 %); TOST 218/220 (99,1 %). |

### 11.3 Controles de calidad adicionales

- `test_precalculados_coinciden_con_el_modelo` falla si el modelo cambia y no se regeneran los lotes de la app.
- `contrato.validar` se ejecuta en cada corrida oficial; ningún CSV fuera de esquema llega al análisis.
- Las semillas fijas permiten regenerar cualquier figura o tabla del informe con el mismo resultado.

---

## 12. Procedimientos de mantenimiento

### 12.1 Cambiar el comportamiento del modelo

1. Crear una rama desde `main`.
2. Implementar el cambio solo en la versión que corresponde. `legacy` y `v1` no se modifican salvo para corregir una diferencia con NetLogo; las mejoras van en `v2`, condicionadas a `self.modo == "v2"`.
3. Agregar una fila en `docs/REGISTRO_DE_CAMBIOS.md` con identificador, qué, por qué, impacto y cómo se verificó.
4. Agregar o ajustar pruebas en `tests/`.
5. Si cambian resultados, regenerar los lotes de la app:

   ```powershell
   python scripts/precalcular_app.py
   ```

6. Si cambia `v2`, volver a correr `scripts/comparar_v1_v2.py` y `scripts/analisis_sensibilidad_v2.py`, y actualizar los informes afectados.
7. Ejecutar `pytest` y `ruff check`, y abrir el *pull request*.

### 12.2 Agregar un parámetro

1. Agregar el campo en `Parametros` con un valor por defecto que no cambie los resultados actuales, y su validación en `__post_init__`.
2. Leerlo desde `self.params_efectivos`.
3. Si debe ser configurable en la app, agregar el control en `app/app.py` y pasarlo a `Parametros` al construir la `Configuracion`.
4. Si se incluye en Morris, agregarlo a `ETIQUETAS_PARAMETROS_MORRIS` y a los rangos del script.

### 12.3 Agregar un indicador

El esquema de 17 columnas es compartido con NetLogo. Para agregar un indicador hay que actualizar, en el mismo cambio, `contrato.COLUMNAS`, `ModeloCoca.fila_contrato`, el `.nlogo` v1 (si debe existir allí), `docs/CONTRATO_INTERFAZ.md`, `tablero.INDICADORES` y los datos de referencia o el adaptador. Si solo se necesita en la app, es preferible calcularlo en `tablero.py` a partir de las columnas existentes.

### 12.4 Agregar un escenario

1. Agregarlo a `config.ESCENARIOS`.
2. Implementar su activación en `scenarios.activar_legalizacion` y sus eventos en `scenarios.actualizar_eventos_escenario`.
3. Regenerar los precalculados y actualizar las pruebas que recorren los cinco escenarios.
4. Tener en cuenta que los datos de NetLogo solo cubren los cinco escenarios actuales.

### 12.5 Regenerar los datos de referencia de NetLogo

1. Instalar NetLogo 6.4.0 y descargar el shapefile.
2. Ejecutar `python scripts/correr_referencia_v1.py --netlogo "<ruta de NetLogo>" --hilos 4` (unas 250 × 28 s divididas entre los hilos).
3. Verificar con `python scripts/verificar_paridad_v1.py`.

### 12.6 Actualizar dependencias de la app

1. Cambiar las versiones en `app/requirements.txt`.
2. Probar en un entorno limpio con solo esas dependencias y `streamlit run app/app.py`.
3. Correr `test_tablero.py`; si cambian NumPy o pandas, comprobar que `test_precalculados_coinciden_con_el_modelo` siga pasando.

---

## 13. Problemas conocidos y limitaciones técnicas

*Tabla 20. Problemas conocidos.*

| Tema | Descripción | Recomendación |
| --- | --- | --- |
| Contenedor de desarrollo | `.devcontainer/devcontainer.json` usa la imagen de Python 3.11, mientras el paquete exige `>= 3.12`, y busca un `requirements.txt` en la raíz que no existe (está en `app/`). | Cambiar la imagen a Python 3.12 y la instalación a `pip install -r app/requirements.txt`, o retirar el contenedor si no se usa. |
| Rendimiento en la nube | Streamlit Community Cloud asigna poca CPU; un lote nuevo de 5 escenarios × 5 corridas en `v2` tarda varios minutos. | Mostrar primero la configuración inicial; usar 1 o 2 corridas para cambios en vivo. |
| Suspensión de la app | La app se suspende tras varios días sin visitas. | Abrirla unos minutos antes de una demostración. |
| `legacy` ignora controles | Reproduce `E14`: siete parámetros quedan fijos. | Es intencional; la app muestra una advertencia. |
| Legitimidad fija en `v1` | `v1` conserva `E02` (legitimidad 0,30). | Usar `v2` para estudiar la confianza. |
| Rasterización | `rasterizar_departamentos()` no reproduce `gis:apply-coverage` celda por celda. | El modelo usa la rejilla exportada de NetLogo. |
| Precisión del análisis | Morris con 8 trayectorias y barridos con 3 semillas por nivel dan intervalos anchos. | Subir a 20 trayectorias y 10 semillas (unas 215 corridas más). |
| Calibración | El modelo no está calibrado con las encuestas de la tesis, que no estaban disponibles. | Los resultados comparan políticas entre sí; no predicen hectáreas reales. |

---

## 14. Trazabilidad de requisitos

*Tabla 21. Objetivos específicos, implementación y evidencia.*

| Objetivo | Implementación | Evidencia |
| --- | --- | --- |
| Reconstruir el modelo NetLogo ejecutable | `netlogo/*_v0.nlogo`, `*_v1.nlogo` | 400 corridas en `data/referencia/`; `test_netlogo_v1.py` |
| Réplica en Python validada (KS, α = 0,05, ≥ 3 de 5 indicadores) | `model.py`, `agents/`, `economy.py`, `learning.py`, `scenarios.py` | `validacion_v0_python.md`, `reporte_paridad_v1.md`; `test_paridad_v1.py` |
| Corrección de errores | `modo="v1"` y `modo="v2"` | `REGISTRO_DE_CAMBIOS.md` (`C14`–`C31`); `test_modelo_v2.py`, `test_errata_evidencia_v0.py` |
| Juego cooperativo: coaliciones de hasta 5, v(S) y Shapley, ≥ 5 casos de prueba | `cooperative.py` | 45 pruebas en `test_cooperative.py` |
| Análisis de ≥ 50 corridas y Morris con ≥ 4 parámetros, media e IC 95 % | `analisis.py`, `scripts/analisis_sensibilidad_v2.py` | 165 corridas, Morris con 7 parámetros en `analisis_sensibilidad_v2.md` |
| Aplicación web: ≥ 5 parámetros, 5 escenarios, ≥ 4 indicadores, URL pública | `app/app.py`, `tablero.py` | 12 parámetros, 11 indicadores, URL publicada; `test_tablero.py` |

---

## 15. Referencias

- Grimm, V. et al. (2020). The ODD protocol for describing agent-based and other simulation models: A second update to improve clarity, replication, and structural realism. *Journal of Artificial Societies and Social Simulation*, 23(2), 7.
- IEEE. (2009). *IEEE Std 1016-2009, Standard for Information Technology — Systems Design — Software Design Descriptions*.
- ISO/IEC/IEEE. (2019). *ISO/IEC/IEEE 15289:2019, Systems and software engineering — Content of life-cycle information items (documentation)*.
- ISO/IEC/IEEE. (2022). *ISO/IEC/IEEE 42010:2022, Software, systems and enterprise — Architecture description*.
- Morris, M. D. (1991). Factorial sampling plans for preliminary computational experiments. *Technometrics*, 33(2), 161–174.
- Shapley, L. S. (1953). A value for n-person games. En H. W. Kuhn y A. W. Tucker (Eds.), *Contributions to the Theory of Games II* (pp. 307–317). Princeton University Press.
- Sutton, R. S. y Barto, A. G. (2018). *Reinforcement Learning: An Introduction* (2.ª ed.). MIT Press.
- Herman, J. y Usher, W. (2017). SALib: An open-source Python library for sensitivity analysis. *Journal of Open Source Software*, 2(9), 97.
- Kazil, J., Masad, D. y Crooks, A. (2020). Utilizing Python for agent-based modeling: The Mesa framework. En *Social, Cultural, and Behavioral Modeling* (pp. 308–317). Springer.

*Nota.* Este manual organiza su contenido según los marcos citados en la Tabla 1, pero no constituye una declaración de conformidad certificada con esas normas.
