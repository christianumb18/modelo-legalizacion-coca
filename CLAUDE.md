# Contexto del proyecto para Claude Code

Lee este archivo completo antes de trabajar en el repositorio. Responde siempre en español.

## Qué es

Práctica Empresarial II (8.º semestre, Ingeniería de Software, Universidad Manuela Beltrán). Línea de la práctica: **analítica de datos**.

Se parte de un modelo híbrido de una tesis doctoral, "Modelo de inteligencia computacional para la legalización de cultivos ilícitos en Colombia, a partir de la teoría de juegos cooperativos". Es una simulación basada en agentes (campesinos, policías y grupos armados sobre un mapa de Colombia por departamentos) con Q-learning y un dilema cooperativo, y compara 5 escenarios durante 120 ticks (meses): base, parcial (legaliza Nariño y Cauca), total-mala (cumplimiento 0,60), total-buena (1,0) y total-realista (0,85 con pago atrasado en el tick 100).

El proyecto consiste en:

1. Reconstruir y entender el modelo NetLogo (solo se entregó el código en Word, sin `.nlogo`).
2. Migrarlo a Python (Mesa), validarlo contra el original, corregir sus errores e implementar la teoría de juegos cooperativos que la tesis describe pero el código no tiene.
3. Analizar los escenarios con técnicas de analítica de datos.
4. Publicar una aplicación web para configurar parámetros, ejecutar el modelo y comparar escenarios.

## Indicaciones del supervisor (obligatorias)

- El objetivo es **mejorar** el modelo, no solo replicar la tesis, aunque cambien sus conclusiones numéricas.
- Hacer transparente y ejecutable el modelo híbrido (ABM + juegos cooperativos + Q-learning).
- **Documentar siempre qué se cambió, por qué y qué impacto tiene en los escenarios** → `docs/REGISTRO_DE_CAMBIOS.md`. Toda modificación al comportamiento del modelo agrega una fila allí.
- Priorizar que el modelo corra de forma reproducible antes de perfeccionar la cartografía.
- Plataforma aprobada: **aplicación web**.

## Equipo y objetivos específicos

Restricción: **10 semanas (14 oct – 22 dic 2026), máximo 15 h/semana por persona** (300 h en total). El alcance debe caber en eso.

| Integrante | Objetivos específicos |
| --- | --- |
| I1: Christian Garzón (GitHub `chrisgzon` y `christianumb18`, dueña del repositorio) | (1) Reconstruir el modelo NetLogo ejecutable a partir del código. **Hecho.** (2) Módulo de juego cooperativo en Python: coaliciones de hasta 5 campesinos, función característica v(S) y reparto por valor de Shapley, verificado con ≥ 5 casos de prueba. (3) Aplicación web desplegada: ≥ 5 parámetros configurables, cualquiera de los 5 escenarios, ≥ 4 indicadores en tablero comparativo, URL pública. También lidera el entorno espacial y el repositorio. |
| I2: Juan Camilo López (GitHub `jcamilolopez`) | Documento ODD y datos de referencia; réplica en Python de agentes, reglas y escenarios, con validación estadística (Kolmogorov-Smirnov, α = 0,05, ≥ 3 de 5 indicadores); corrección de errores; análisis de ≥ 50 corridas y sensibilidad Morris con SALib (≥ 4 parámetros, media e IC 95 %). |

## Cronograma (5 sprints de 2 semanas)

| Sprint | Semanas | Contenido | Estado |
| --- | --- | --- | --- |
| 1 | S1–S2 (14–27 oct) | Revisión del modelo y ODD (ambos); reconstrucción NetLogo (I1); corridas de referencia y análisis exploratorio (I2); repositorio (I1); pre-informe | **Hecho** (ODD completo, auditoría de 150 corridas, contrato de interfaz y errata integrados). |
| 2 | S3–S4 (28 oct–10 nov) | Entorno espacial con rasterización de departamentos (I1, S3–S4); agentes, reglas y escenarios (I2); validación vs. NetLogo (I2, S4–S5) | **Hecho**: `environment.py` (PR #2), modelo Python legacy y v1 validado contra v0 (PR #5), NetLogo v1 y su lote de 250 corridas (PR #6). Paridad formal v1 en el PR #8. |
| 3 | S5–S6 (11–24 nov) | Corrección de errores (I2); módulo de coaliciones, v(S) y Shapley (I1); pruebas unitarias (ambos) | **Hecho**: coaliciones, v(S) y Shapley (`cooperative.py`, PR #7); modelo v2 con las correcciones estructurales C27–C31 (PR #11). |
| 4 | S7–S8 (25 nov–8 dic) | Diseño experimental y corridas en lote, sensibilidad Morris (I2); aplicación web (I1) | **Hecho**: app con legacy, v1 y v2 (PR #10, #12); lote de 50 corridas, Morris con 7 parámetros y barridos (PR #13, C32). |
| 5 | S9–S10 (9–22 dic) | Despliegue de la app (I1); informe técnico final, manual de usuario y video (ambos) | En curso. App publicada en https://modelo-legalizacion-coca-colombia.streamlit.app/ (PR #14). Faltan informe final, manual y video. |

Fuera de alcance: aprendizaje por refuerzo del agente Estado, calibración con las encuestas de la tesis (no disponibles) y app móvil.

## Estado del repositorio

```
netlogo/Legalizacion_Coca_Colombia_v0.nlogo   Modelo v0 reconstruido (formato NetLogo 6.4), congelado como referencia
netlogo/Legalizacion_Coca_Colombia_v1.nlogo   v0 con las correcciones de cableado ([V1-ERR-xx], C14–C23)
data/referencia/referencia_v0_5x30.csv        150 corridas v0: 5 escenarios x semillas 1–30, 121 filas por corrida (ticks 0–120)
data/referencia/resumen_referencia_v0.csv     Media ± IC 95 % al tick 120 por escenario
data/referencia/referencia_v1_5x50.csv        250 corridas NetLogo v1 (semillas 1000–1049), ya en el formato de 17 columnas
data/referencia/departamentos_netlogo_50x50.csv Rejilla exportada de NetLogo 6.4.0 (636 parches en Colombia)
data/gis/                                     Shapefile GADM 4.1 nivel 1 (no versionado: scripts/descargar_shapefile.py)
docs/REGISTRO_DE_CAMBIOS.md                   C01–C11 (v0), C12–C13 y C24–C25 (Python), C14–C23 (NetLogo v1), E01–E23, pruebas
docs/CONTRATO_INTERFAZ.md                     Esquema de 17 columnas, semillas 1000..1049, paridad y decisiones D-01..D-05
docs/ERRATA_tesis.md                          Discrepancias tesis vs código (ERR-01..ERR-14)
docs/auditoria_150_corridas.{md,csv}          Auditoría estadística de las 150 corridas de v0
docs/validacion_v0_python.{md,csv}            Validación de Python legacy contra NetLogo v0
docs/GUIA_EJECUCION_NETLOGO.md                Cómo correr NetLogo (v0 y v1) y BehaviorSpace
docs/ODD.md                                   Protocolo ODD completo (secciones 1–3: I1, 4–7: I2)
src/coca_abm/config.py                        Dataclass Parametros con los valores por defecto de v0 y la tupla ESCENARIOS
src/coca_abm/contrato.py                      Validador y adaptador del esquema oficial de 17 columnas
src/coca_abm/environment.py                   Entorno espacial NumPy (modos legacy, legacy_sin_e01 y corregido)
src/coca_abm/economy.py, learning.py,         Reglas económicas, aprendizaje, escenarios, agentes (campesino,
  scenarios.py, agents/, model.py               policía, armado) y orquestador ModeloCoca (modos legacy y v1)
src/coca_abm/cooperative.py                   Teoría de juegos (Shapley, núcleo) y gestores de coaliciones (réplica NetLogo y Shapley v2)
src/coca_abm/tablero.py                       Lógica de la app (lotes en paralelo, IC 95 %, mapas, resultados precalculados)
src/coca_abm/analisis.py                      Lote v2, Morris con SALib y barridos de política (C32)
app/app.py, app/requirements.txt             Aplicación Streamlit y sus dependencias para Community Cloud
app/precalculado/                             Lotes iniciales de v1, v2 y legacy (scripts/precalcular_app.py)
docs/comparacion_v1_v2.md                     Comparación cuantitativa v1 frente a v2
docs/analisis_sensibilidad_v2.md, figuras/   Análisis en lote, Morris y barridos con sus 4 gráficas
scripts/                                      Descarga del shapefile, exportación de la rejilla, lote NetLogo v1, auditoría y validación
tests/                                        249 pruebas automatizadas
pyproject.toml                                Python >= 3.12; mesa>=3.5,<4, networkx, numpy, pandas, scipy, geopandas, rasterio, SALib, statsmodels, matplotlib; extras [app] y [dev]
```

### Versiones del modelo

| Versión | Qué es | Dónde |
| --- | --- | --- |
| v0 | El código de la tesis reconstruido, con todos sus errores. Referencia congelada | `netlogo/...v0.nlogo`; Python `modo="legacy"` |
| v1 | v0 con las correcciones de cableado acordadas en el contrato (no cambian las ecuaciones económicas) | `netlogo/...v1.nlogo`; Python `modo="v1"` |
| v2 | Mejoras estructurales (legitimidad dinámica, stocks, Q-learning individual, escalas monetarias, coaliciones con Shapley) | Solo en Python |

## Modelo v0: lo que hay que saber

- v0 conserva la lógica original. Los cambios mínimos (C01–C11) solo sirven para que compile, corra los 5 escenarios y sea reproducible: selector de escenario funcional, semilla configurable, respaldo rectangular si falla el GIS, sin `user-message` ni `wait`, sin extensión `sound` (no carga sin MIDI), sin `clear-all-plots` antes de exportar.
- Mundo de 50 × 50 parches (-25..24). Con el shapefile real solo 636 parches caen dentro de Colombia; Nariño ocupa 20 y Cauca 16.
- Corre sin interfaz con `netlogo-headless.sh --model ... --experiment referencia_5x30 --table salida.csv --threads N`, a unos 28 s por corrida. En Windows el `.bat` falla con espacios en la ruta; `scripts/correr_referencia_v1.py` llama a Java directamente.
- Las corridas oficiales usan **NetLogo 6.4.0** (D-04). El usuario abre el modelo en NetLogo 7: no se debe guardar el `.nlogo` desde la 7, porque cambia el formato.

Errores del código original que v0 conserva a propósito (detalle en el registro). La versión en Python debe corregirlos, cada uno con su fila y una comparación antes y después:

| ID | Error | Efecto |
| --- | --- | --- |
| E01 | `setup-patches` hace `set departamento ""` después del GIS | Sin multiplicadores regionales; agentes fuera del mapa; el escenario parcial no legaliza nada (0 parches; sin el error, 36) |
| E02 | La confianza nunca se actualiza; `evaluar-politica` nunca se llama | Legitimidad fija en 0,30 |
| E03 | Los stocks crecen igual sin importar las decisiones y no se cosechan | El área satura en 2.500 parcelas |
| E04 | El pago atrasado del tick 100 nunca se ejecuta | total-realista = total-buena |
| E05 | En parches legalizados el estado se fuerza a coca_legal | Cooperación del 100 % mecánica |
| E06 | `formar-coaliciones` nunca se llama | No hay coaliciones, v(S) ni Shapley |
| E07 | Las decisiones se ejecutan 2 veces por tick | |
| E08 | Las transiciones se suman una vez por campesino | |
| E09 | El evento de violencia anula la riqueza | |
| E10 | Subsidios para todos y escalados dos veces | Pagos enormes; los pesos se saturan en ±100 |
| E11 | Q-learning con pesos globales, sin exploración ni estado siguiente | |
| E12 | Los policías no se mueven; `prob_eradication` no se usa al erradicar | |
| E13 | Los desmovilizados se convierten en policías | 540 policías al final |
| E14 | `setup` sobrescribe los deslizadores | |
| E15 | `analizar-sensibilidad` está roto | |
| E16 | Los parches fuera de Colombia quedan con `NaN` numérico, no `""` | 1.864 de 2.500 parches |
| E17 | `estado_anterior` nunca se actualiza | Transiciones siempre en 0 |
| E18 | El costo de procesamiento hace negativo el ingreso | Riqueza negativa en los escenarios totales |
| E19 | `total_coca_area` se sobrescribe con la suma de stocks | **En el CSV de referencia, `total_coca_area` es suma de stocks, no parcelas** |
| E20 | La probabilidad de desmovilización no se acota a [0, 1] | Negativa con más de 450 parches ilícitos: base y parcial nunca desmovilizan |
| E21 | `formar-coaliciones` no reinicia `coalicion_id` | Identificadores colgantes si se llamara más de una vez |
| E22 | `formar-coaliciones` no limita el tamaño | Coaliciones de ≈ 15 miembros |
| E23 | El pago en coalición usa variables locales del que calcula | Cada miembro cobra el beneficio total entre n²; ≈ 98 % de las coaliciones se disuelve en el mismo tick |

Resultados de referencia de v0 al tick 120 (30 semillas): base y parcial ≈ 2.500 parcelas ilícitas, 44 % de cooperación, 500 armados. Los tres escenarios totales dan los mismos indicadores (0 ilícitas, 100 % de cooperación, 36 ± 1,7 armados) y solo difieren en el agravio. Legitimidad de 0,30 en todos.

Resultados de NetLogo v1 al tick 120 (50 semillas): base 636 parcelas ilícitas y 17,7 % de cooperación; parcial 600 ilícitas + 36 legales y 22,7 %; totales 636 legales, 100 % y 37,5 armados; total-realista se separa de total-buena hasta el tick 99. La legitimidad sigue en 0,30 (E02).

Resultados de Python v2 al tick 120 (10 semillas, `docs/comparacion_v1_v2.md`): base 281.182 ha ilícitas y 14,9 % de cooperación; parcial 281.011 ha; total-mala 70.460 ha ilícitas, 76,8 % y legitimidad 0,16; total-realista 51.833 ha, 82,9 % y 0,62; total-buena 47.656 ha, 84,5 % y 0,68. Los escenarios totales ya se separan por el cumplimiento y las coaliciones con Shapley (≈ 4,8 miembros) solo aparecen en total-buena y total-realista. En Morris, el cumplimiento domina legitimidad y desmovilización; α y β de v(S) son los de menor influencia.

## Decisiones técnicas

- **Arquitectura:** el entorno va en matrices NumPy (una por variable de parche) y los agentes son objetos Mesa. Módulos en `src/coca_abm/`: `environment.py`, `agents/`, `economy.py`, `cooperative.py`, `learning.py`, `scenarios.py`, `model.py`.
- **Fidelidad:** el desarrollo debe ser lo más fiel posible al NetLogo; la tesis sirve como insumo de detalle. Las mejoras van en v2 y cada una con su fila en el registro.
- **Entorno espacial:** los departamentos salen de `data/referencia/departamentos_netlogo_50x50.csv`, exportado de NetLogo (`scripts/exportar_rejilla_netlogo.py`), para que NetLogo y Python compartan exactamente el mismo territorio. `gis:set-world-envelope` conserva la proporción de aspecto: sobre la extensión del shapefile (-81,84..-66,84 de longitud, -4,23..15,91 de latitud) la envolvente efectiva va de -84,41 a -64,27 de longitud. La rasterización propia (`rasterizar_departamentos`) no reproduce `gis:apply-coverage` celda por celda. Fuera de Colombia, valor nulo explícito (corrige E16).
- **Juego cooperativo (`cooperative.py`):** Shapley exacto por permutaciones (≤ 5 miembros = 120 órdenes) y núcleo con `scipy.optimize.linprog`. `GestorCoalicionesNetLogo` replica `formar-coaliciones` (C24); `GestorCoalicionesShapley` (v2, C25) usa la v(S) de la tesis Σ[PL·qᵢ − cᵢ + α₁₀X₁₀ᵢ + α₂X₂ᵢ] + B(S) − E(S) leída sobre las variables del modelo, con α₂ = α₁₀ = β = 0,1 como supuestos. Las coaliciones solo se forman si la legitimidad supera 0,5 (en v1 el deslizador tiene efecto). Caso de prueba conocido: v(A)=4, v(B)=3, v(C)=2, v(AB)=10, v(AC)=8, v(BC)=7, v(ABC)=15 → Shapley A=6,1667, B=5,1667, C=3,6667.
- **App web:** Streamlit + Plotly, publicada en Streamlit Community Cloud (https://modelo-legalizacion-coca-colombia.streamlit.app/) desde `main` de `christianumb18/modelo-legalizacion-coca`; se actualiza sola con cada cambio en `main`. Un gráfico por indicador (la riqueza aplasta la escala de los demás). Solo instala `app/requirements.txt` e importa `coca_abm` desde `src/`. Si cambia el modelo, correr `scripts/precalcular_app.py` (la prueba `test_precalculados_coinciden_con_el_modelo` avisa).
- **Reproducibilidad:** `numpy.random.Generator` con semilla por corrida.

## Forma de trabajo

- `main` estable; ramas `feature/...` y `fix/E01-...`; se entra a `main` por pull request revisado por el otro integrante.
- `pytest` debe pasar antes de cada commit o pull request; `ruff check` limpio.
- Cada cambio de comportamiento del modelo lleva su fila en `docs/REGISTRO_DE_CAMBIOS.md` (ID, qué, por qué, impacto, verificado con).
- No subir el shapefile (la licencia de GADM no permite redistribuirlo) ni salidas grandes, salvo los conjuntos de referencia acordados.
- No hacer force push ni reescribir el historial. Si algo no coincide con lo esperado, detenerse y explicar.
- Mensajes de commit en español, en imperativo o descriptivos.
- No incluir firmas de herramientas en commits, PR ni comentarios (ni `Co-Authored-By` ni "Generated with Claude Code").

## Fuera del repositorio

En OneDrive del usuario (`Trabajos\8 Semestre\Practica II\`): `ProyectoBase\` (los 2 Word de la tesis, que no se suben al repositorio), `ModeloNetLogo_v0\` (copia del modelo con el shapefile) y el pre-informe `ACTIVIDAD2_PracticaII_ChristianGarzon.docx` (Actividad 2, ya entregado).
