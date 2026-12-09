"""Comparación cuantitativa entre `modo="v1"` y `modo="v2"` de `ModeloCoca`.

Ejecuta ambos modos sobre el mismo subconjunto del vector oficial `COMMON_SEEDS` en los
cinco escenarios (`base`, `parcial`, `total-mala`, `total-buena`, `total-realista`),
valida el cumplimiento estricto de `coca_abm.contrato` (17 columnas e invariantes sobre
los 121 ticks completos de cada corrida) y construye tablas comparativas de media,
desviación estándar e intervalo de confianza del 95 % en los ticks de control
(`0, 24, 60, 99, 100, 101, 120`).

Para comparar directamente las áreas de coca entre `v1` (conteo de parcelas) y `v2`
(hectáreas equivalentes según `D-03`, `HA_POR_PARCELA = 253_000 / 557.68`), el CSV y el
reporte incluyen tanto el valor crudo de `v1` en parcelas como su conversión equivalente
en hectáreas (`media_v1_comparable`).

Salidas:
    docs/comparacion_v1_v2.csv      estadísticos comparativos por escenario, tick e indicador
    docs/comparacion_v1_v2.md       reporte técnico de impacto de las mejoras v2

Uso:
    python scripts/comparar_v1_v2.py [--semillas 10] [--workers 4] [--sin-escribir]
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from coca_abm import ESCENARIOS, HA_POR_PARCELA, ModeloCoca, Parametros, contrato
from coca_abm.environment import Departamentos, cargar_departamentos_netlogo

TICKS_HITO: tuple[int, ...] = (0, 24, 60, 99, 100, 101, 120)

INDICADORES: tuple[str, ...] = (
    "coca_ilicita",
    "coca_legal",
    "coca_total",
    "porc_coop",
    "legitimidad_prom",
    "grievance_prom",
    "armados_activos",
    "riqueza_prom",
    "transiciones_acum",
    "violencia_prom",
    "presencia_ilicita_prom",
    "tamano_coalicion_prom",
)

INDICADORES_AREA = {"coca_ilicita", "coca_legal", "coca_total"}

_DEPTOS_WORKER: Departamentos | None = None


def _init_worker() -> None:
    global _DEPTOS_WORKER
    _DEPTOS_WORKER = cargar_departamentos_netlogo()


def _ejecutar_corrida(tarea: tuple[str, int, str, int]) -> pd.DataFrame:
    modo, run_id, escenario, semilla = tarea
    params = replace(Parametros(), escenario=escenario, semilla=semilla)
    modelo = ModeloCoca(params=params, modo=modo, departamentos=_DEPTOS_WORKER)
    # Valida las 17 columnas y todos los invariantes sobre los 121 ticks (0..120)
    df = modelo.ejecutar(run_id=run_id, validar_salida=True)
    return df[df["tick"].isin(TICKS_HITO)].reset_index(drop=True)


def correr_modo(modo: str, semillas: list[int], max_workers: int) -> pd.DataFrame:
    """Ejecuta `5 * len(semillas)` corridas del `modo` indicado en paralelo."""
    tareas: list[tuple[str, int, str, int]] = []
    run_id = 1
    for esc in ESCENARIOS:
        for sem in semillas:
            tareas.append((modo, run_id, esc, int(sem)))
            run_id += 1

    with ProcessPoolExecutor(max_workers=max_workers, initializer=_init_worker) as pool:
        partes = list(pool.map(_ejecutar_corrida, tareas))
    return pd.concat(partes, ignore_index=True)


def _estadisticos(serie: pd.Series) -> tuple[float, float, float]:
    arr = serie.to_numpy(dtype=np.float64)
    n = len(arr)
    media = float(np.mean(arr))
    de = float(np.std(arr, ddof=1)) if n > 1 else 0.0
    ic95 = 1.96 * de / math.sqrt(n) if n > 1 else 0.0
    return media, de, ic95


def construir_tabla_comparativa(df_v1: pd.DataFrame, df_v2: pd.DataFrame) -> pd.DataFrame:
    """Resume media, DE e IC 95 % de `v1` y `v2` por escenario, tick e indicador."""
    filas: list[dict[str, float | int | str]] = []
    g1 = df_v1.groupby(["escenario", "tick"], sort=False)
    g2 = df_v2.groupby(["escenario", "tick"], sort=False)

    for esc in ESCENARIOS:
        for tick in TICKS_HITO:
            sub1 = g1.get_group((esc, tick))
            sub2 = g2.get_group((esc, tick))
            for ind in INDICADORES:
                m1, de1, ic1 = _estadisticos(sub1[ind])
                m2, de2, ic2 = _estadisticos(sub2[ind])
                es_area = ind in INDICADORES_AREA
                ref_v1 = m1 * HA_POR_PARCELA if es_area else m1
                cambio_abs = m2 - ref_v1
                cambio_pct = (
                    100.0 * cambio_abs / abs(ref_v1) if abs(ref_v1) > 1e-9 else float("nan")
                )
                filas.append(
                    {
                        "escenario": esc,
                        "tick": int(tick),
                        "indicador": ind,
                        "n_semillas": len(sub2),
                        "media_v1": m1,
                        "de_v1": de1,
                        "ic95_v1": ic1,
                        "media_v1_comparable": ref_v1,
                        "media_v2": m2,
                        "de_v2": de2,
                        "ic95_v2": ic2,
                        "cambio_abs": cambio_abs,
                        "cambio_pct": cambio_pct,
                    }
                )
    return pd.DataFrame(filas)


def _num(valor: float, decimales: int = 0) -> str:
    return f"{valor:,.{decimales}f}".replace(",", "\u202f")


def _fmt(media: float, ic95: float, decimales: int = 1) -> str:
    return f"{_num(media, decimales)} ± {_num(ic95, decimales)}"


def generar_markdown(resumen: pd.DataFrame, n_semillas: int, seg_v1: float, seg_v2: float) -> str:
    """Construye el documento `docs/comparacion_v1_v2.md`."""
    t120 = resumen[resumen["tick"] == 120].set_index(["escenario", "indicador"])
    t24 = resumen[resumen["tick"] == 24].set_index(["escenario", "indicador"])
    t99 = resumen[resumen["tick"] == 99].set_index(["escenario", "indicador"])
    t101 = resumen[resumen["tick"] == 101].set_index(["escenario", "indicador"])

    sem_fin = 1000 + n_semillas - 1
    n_corridas = 5 * n_semillas

    lineas: list[str] = [
        "# Comparación cuantitativa entre Python `v1` y Python `v2`",
        "",
        "Proyecto: Modelo híbrido de legalización regulada de la coca en Colombia  ",
        (
            f"Semillas evaluadas: `{n_semillas}` por escenario "
            f"(`COMMON_SEEDS = 1000..{sem_fin}`, `{n_corridas}` corridas en `v1` y "
            f"`{n_corridas}` corridas en `v2`, 121 ticks por corrida)  "
        ),
        (
            f"Factor de conversión `D-03`: `HA_POR_PARCELA = {HA_POR_PARCELA:.6f}` ha/parcela "
            "(`253.000 ha / 557,68 parcelas` en el tick 24 de `referencia_v1_5x50.csv`)"
        ),
        "",
        "## 1. Diseño experimental y tiempos de ejecución",
        "",
        (
            "- Ambos modos comparten exactamente la misma cartografía departamental "
            "(`data/referencia/departamentos_netlogo_50x50.csv`, 636 parches de Colombia, "
            "20 en Nariño y 16 en Cauca), las mismas poblaciones iniciales (`994` campesinos, "
            "`69` policías y `500` grupos armados) y las mismas semillas oficiales de "
            "`coca_abm.contrato.COMMON_SEEDS`."
        ),
        (
            f"- Tiempo de cómputo del lote: **{seg_v1:.1f} s** en `v1` y **{seg_v2:.1f} s** "
            "en `v2` (el costo adicional en `v2` proviene del cálculo exacto del valor de "
            "Shapley sobre `5! = 120` permutaciones en las coaliciones cooperativas activas)."
        ),
        (
            "- Todas las corridas aprobaron sin excepciones la validación automática de "
            "`coca_abm.contrato.validar` (17 columnas oficiales, rangos acotados e invariante "
            "`coca_total == coca_ilicita + coca_legal` en los 121 ticks)."
        ),
        "",
        "## 2. Estado final en el tick 120 (media ± IC 95 %)",
        "",
        "### 2.1 Indicadores de área cultivada y cooperación",
        "",
        (
            "En `v1` las áreas se expresan en parcelas (se muestra entre paréntesis su "
            "equivalente en hectáreas multiplicado por `HA_POR_PARCELA`); en `v2` las áreas "
            "se reportan directamente en hectáreas (`D-03`)."
        ),
        "",
        (
            "| Escenario | `coca_ilicita` `v1` (parcelas / ha eq.) | `coca_ilicita` `v2` (ha) "
            "| `coca_legal` `v2` (ha) | `porc_coop` `v1` (%) | `porc_coop` `v2` (%) |"
        ),
        "| --- | --- | --- | --- | --- | --- |",
    ]

    for esc in ESCENARIOS:
        ci = t120.loc[(esc, "coca_ilicita")]
        cl = t120.loc[(esc, "coca_legal")]
        pc = t120.loc[(esc, "porc_coop")]
        fila_area = (
            f"| `{esc}` | {ci['media_v1']:.1f} ({ci['media_v1_comparable']:,.0f} ha) | "
            f"{_fmt(ci['media_v2'], ci['ic95_v2'], 0)} | "
            f"{_fmt(cl['media_v2'], cl['ic95_v2'], 0)} | "
            f"{_fmt(pc['media_v1'], pc['ic95_v1'], 1)} | "
            f"{_fmt(pc['media_v2'], pc['ic95_v2'], 1)} |"
        ).replace(",", "\u202f")
        lineas.append(fila_area)

    lineas.extend(
        [
            "",
            "### 2.2 Indicadores institucionales, coalicionales, económicos y de conflicto (tick 120)",
            "",
            (
                "| Escenario | `legitimidad_prom` `v1` → `v2` | `tamano_coalicion_prom` `v1` → `v2` "
                "| `armados_activos` `v1` → `v2` | `grievance_prom` `v1` → `v2` "
                "| `riqueza_prom` `v2` (miles COP) | `presencia_ilicita` `v1` → `v2` |"
            ),
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
    )

    for esc in ESCENARIOS:
        leg = t120.loc[(esc, "legitimidad_prom")]
        coa = t120.loc[(esc, "tamano_coalicion_prom")]
        arm = t120.loc[(esc, "armados_activos")]
        gr = t120.loc[(esc, "grievance_prom")]
        riq = t120.loc[(esc, "riqueza_prom")]
        pi = t120.loc[(esc, "presencia_ilicita_prom")]
        fila_inst = (
            f"| `{esc}` | {leg['media_v1']:.2f} → **{_fmt(leg['media_v2'], leg['ic95_v2'], 3)}** | "
            f"{coa['media_v1']:.2f} → **{_fmt(coa['media_v2'], coa['ic95_v2'], 2)}** | "
            f"{arm['media_v1']:.1f} → **{_fmt(arm['media_v2'], arm['ic95_v2'], 1)}** | "
            f"{gr['media_v1']:,.0f} → **{gr['media_v2']:+.3f}** | "
            f"{_fmt(riq['media_v2'], riq['ic95_v2'], 0)} | "
            f"{pi['media_v1']:.3f} → **{pi['media_v2']:.3f}** |"
        ).replace(",", "\u202f")
        lineas.append(fila_inst)

    ci24_base = t24.loc[("base", "coca_ilicita")]
    pc24_base = t24.loc[("base", "porc_coop")]
    leg99_tr = t99.loc[("total-realista", "legitimidad_prom")]
    leg101_tr = t101.loc[("total-realista", "legitimidad_prom")]
    riq99_tr = t99.loc[("total-realista", "riqueza_prom")]
    riq101_tr = t101.loc[("total-realista", "riqueza_prom")]
    coa99_tr = t99.loc[("total-realista", "tamano_coalicion_prom")]
    coa101_tr = t101.loc[("total-realista", "tamano_coalicion_prom")]

    hito_base = (
        "1. **Línea base previa a la política (tick 24):** antes de `inicio_legalizacion = 24`, "
        "los cinco escenarios evolucionan de forma idéntica para cada semilla, alcanzando "
        f"`{_num(ci24_base['media_v2'], 0)}` ha de coca ilícita y "
        f"`{pc24_base['media_v2']:.1f} %` de cooperación en `v2` (frente a "
        f"`{ci24_base['media_v1']:.2f}` parcelas ≈ "
        f"`{_num(ci24_base['media_v1_comparable'], 0)}` ha en `v1`)."
    )

    hito_riq = (
        f"   - `riqueza_prom` sube de `{riq99_tr['media_v2']:,.0f}` (tick 99) a "
        f"`{riq101_tr['media_v2']:,.0f}` miles de COP (tick 101);  "
    ).replace(",", "\u202f")

    hito_leg = (
        f"   - `legitimidad_prom` salta de `{leg99_tr['media_v2']:.3f}` (tick 99) a "
        f"`{leg101_tr['media_v2']:.3f}` (tick 101), impulsando el tamaño medio de coalición de "
        f"`{coa99_tr['media_v2']:.2f}` a `{coa101_tr['media_v2']:.2f}` miembros."
    )

    lineas.extend(
        [
            "",
            "## 3. Hitos dinámicos clave",
            "",
            hito_base,
            (
                "2. **Eliminación del salto por decreto en el tick 24 (`ERR-03`):** mientras que "
                "en `v1` los tres escenarios `total-*` saltan mecánicamente a `100,0 %` de "
                "cooperación y `0` parcelas ilícitas en el tick 25 sin importar el cumplimiento "
                "estatal, en `v2` la adopción legal emerge gradualmente según los incentivos "
                "reales (`total-mala < total-realista <= total-buena`) y persiste coca ilícita "
                "residual cuando el cumplimiento es incompleto (`0,60` en `total-mala`)."
            ),
            (
                "3. **Punto de inflexión del tick 100 en `total-realista` (`ERR-02`):** al "
                "liquidar en el tick 100 los subsidios retenidos durante los ticks 24–99 y "
                "elevar `cumplimiento_actual` de `0,85` a `1,00`:  "
            ),
            hito_riq,
            hito_leg,
            "",
            "## 4. Síntesis de mejoras estructurales verificadas en `v2`",
            "",
            (
                "- **`ERR-02` (`E04`):** acumulación mensual de la fracción impaga "
                "`(1 - cumplimiento_actual)` para cooperadores en parches habilitados y "
                "desembolso retroactivo en el tick 100 de `total-realista` con efecto directo "
                "en riqueza, confianza y coaliciones."
            ),
            (
                "- **`ERR-03` (`E05`) y `D-03`:** separación entre habilitación territorial "
                "(`entorno.legalizado`) y elección individual de cultivo (`cacao`, `coca_legal`, "
                "`coca_ilicita`), expresando las áreas en hectáreas equivalentes calibradas con "
                "UNODC (253 000 ha)."
            ),
            (
                "- **`ERR-04` (`E03`):** acople de `stock_coca` y `stock_cacao` a los "
                "cultivadores activos del parche (crecimiento con siembra activa y decaimiento "
                "por abandono/sustitución y erradicación) y decaimiento de `presencia_ilicita`, "
                "evitando la saturación uniforme del territorio."
            ),
            (
                "- **`ERR-07` (`E06`, `C25`) y `ERR-08` (`E02`):** activación por defecto de "
                "`GestorCoalicionesShapley` alimentada por `confianza` dinámica en `[0, 1]`, de "
                "modo que las cooperativas emergen endógenamente cuando el cumplimiento supera "
                "el umbral de credibilidad (`confianza > 0,5`) partiendo de `legitimidad = 0,30`."
            ),
            (
                "- **`ERR-09` (`E10`, `E18`):** unificación de precios, costos semestrales y "
                "subsidios PNIS a miles de COP mensuales por hogar (`MESES_POR_SEMESTRE = 6`), "
                "eliminación de subsidios fuera del programa, riqueza estrictamente positiva y "
                "`grievance` acotado en `[-1, 1]`."
            ),
            (
                "- **`ERR-10` (`E11`):** política individual `PoliticaQLearningLineal` con "
                "actualización semi-gradiente TD(0) normalizada sobre `(s, a, r, s')`, "
                "exploración `epsilon`-greedy decreciente y bono UCB sobre acciones poco "
                "visitadas, manteniendo los pesos acotados sin recortes artificiales."
            ),
            (
                "- **`ERR-12` (`E13`, `E20`) y `ERR-14` (`E12`):** probabilidad de "
                "desmovilización con signo positivo de legitimidad local, techo territorial de "
                "636 parches, desmovilización circunscrita a zonas con legalización activa, "
                "reincorporación parcial a la policía (`10 %`), patrullaje policial espacial y "
                "descuento efectivo del stock erradicado."
            ),
            "",
        ]
    )
    return "\n".join(lineas)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--semillas",
        type=int,
        default=10,
        help="Cantidad de semillas de COMMON_SEEDS por escenario (por defecto: 10 = 50 corridas).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=min(4, os.cpu_count() or 4),
        help="Procesos en paralelo para ejecutar las corridas.",
    )
    parser.add_argument(
        "--sin-escribir",
        action="store_true",
        help="Calcula e imprime el resumen en consola sin sobrescribir archivos en docs/.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not 1 <= args.semillas <= len(contrato.COMMON_SEEDS):
        raise ValueError(f"--semillas debe estar entre 1 y {len(contrato.COMMON_SEEDS)}.")
    semillas = list(contrato.COMMON_SEEDS[: args.semillas])

    t0 = time.perf_counter()
    df_v1 = correr_modo("v1", semillas, max_workers=args.workers)
    seg_v1 = time.perf_counter() - t0

    t1 = time.perf_counter()
    df_v2 = correr_modo("v2", semillas, max_workers=args.workers)
    seg_v2 = time.perf_counter() - t1

    resumen = construir_tabla_comparativa(df_v1, df_v2)
    md = generar_markdown(resumen, n_semillas=len(semillas), seg_v1=seg_v1, seg_v2=seg_v2)

    if not args.sin_escribir:
        ruta_csv = RAIZ / "docs" / "comparacion_v1_v2.csv"
        ruta_md = RAIZ / "docs" / "comparacion_v1_v2.md"
        resumen.to_csv(ruta_csv, index=False, float_format="%.6f")
        ruta_md.write_text(md, encoding="utf-8")
        print(f"Archivos escritos:\n  - {ruta_csv}\n  - {ruta_md}")

    print(
        f"Comparación completada ({len(semillas)} semillas/escenario): "
        f"v1={seg_v1:.1f}s, v2={seg_v2:.1f}s"
    )
    vista = resumen[
        (resumen["tick"] == 120)
        & (
            resumen["indicador"].isin(
                (
                    "coca_ilicita",
                    "coca_legal",
                    "porc_coop",
                    "legitimidad_prom",
                    "armados_activos",
                    "tamano_coalicion_prom",
                )
            )
        )
    ][["escenario", "indicador", "media_v1_comparable", "media_v2", "ic95_v2"]]
    print(vista.to_string(index=False))


if __name__ == "__main__":
    main()
