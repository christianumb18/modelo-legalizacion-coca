"""Lote experimental `v2`, sensibilidad global de Morris (`SALib`) y barridos de política.

Resuelve el último bloque analítico de la migración (`ERR-11` / `E15`) ejecutando tres
etapas independientes con guardado intermedio en `docs/`:

1. **Lote oficial `v2` (`--etapa lote`):** `5 escenarios x 10 semillas` de `COMMON_SEEDS`
   (`50` corridas completas, 121 ticks validados con `coca_abm.contrato`), guardando
   `docs/lote_v2_5x10_trayectorias.csv` y `docs/lote_v2_5x10_resumen.csv`.
2. **Sensibilidad global de Morris (`--etapa morris`):** `7` parámetros clave (`cumplimiento`,
   `prob_erradicacion`, `legitimidad`, `sensibilidad_confianza`, `tasa_abandono_coca`,
   `alfa_coop` y `beta`) con `8` trayectorias CRN (`64` evaluaciones), guardando
   `docs/sensibilidad_morris_muestras_v2.csv` y `docs/sensibilidad_morris_v2.csv`.
3. **Barridos dirigidos (`--etapa barridos`):** barridos 1D sobre `cumplimiento`
   (`0,0` a `1,0`) y `prob_erradicacion` (`0,0` a `0,20`), guardando
   `docs/barridos_politica_v2.csv`.
4. **Figuras y reporte (`--etapa reporte`):** lee los CSV generados, produce cuatro figuras
   en `docs/figuras/v2_*.png` y redacta el reporte técnico `docs/analisis_sensibilidad_v2.md`.

Uso:
    python scripts/analisis_sensibilidad_v2.py --etapa todo [--workers 6]
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "coca_abm_mpl"))

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from coca_abm import ESCENARIOS, contrato
from coca_abm.analisis import (
    ETIQUETAS_PARAMETROS_MORRIS,
    INDICADORES_MORRIS,
    PROBLEMA_MORRIS_V2,
    analizar_morris,
    construir_muestras_morris,
    correr_barrido_parametro,
    correr_lote_v2,
    evaluar_morris_v2,
    resumir_tick,
    resumir_trayectorias,
)

DIR_DOCS = RAIZ / "docs"
DIR_FIGURAS = DIR_DOCS / "figuras"

RUTA_LOTE_TRAY = DIR_DOCS / "lote_v2_5x10_trayectorias.csv"
RUTA_LOTE_RESUMEN = DIR_DOCS / "lote_v2_5x10_resumen.csv"
RUTA_MORRIS_MUESTRAS = DIR_DOCS / "sensibilidad_morris_muestras_v2.csv"
RUTA_MORRIS_INDICES = DIR_DOCS / "sensibilidad_morris_v2.csv"
RUTA_BARRIDOS = DIR_DOCS / "barridos_politica_v2.csv"
RUTA_REPORTE = DIR_DOCS / "analisis_sensibilidad_v2.md"

VALORES_BARRIDO_CUMPLIMIENTO: tuple[float, ...] = (0.0, 0.25, 0.50, 0.60, 0.75, 0.85, 1.00)
VALORES_BARRIDO_ERRADICACION: tuple[float, ...] = (0.00, 0.04, 0.08, 0.14, 0.20)

COLORES_ESCENARIO: dict[str, str] = {
    "base": "#4E5D6C",
    "parcial": "#D97706",
    "total-mala": "#DC2626",
    "total-realista": "#2563EB",
    "total-buena": "#059669",
}

# Patrones de trazo diferenciados por escenario (WCAG 2.2 criterio 1.4.1 / impresión B&N).
ESTILOS_ESCENARIO: dict[str, str | tuple[int, tuple[int, int]]] = {
    "base": "-",
    "parcial": ":",
    "total-mala": "--",
    "total-buena": "-.",
    "total-realista": (0, (6, 2)),
}

ETIQUETAS_ESCENARIO: dict[str, str] = {
    "base": "Base",
    "parcial": "Parcial (Nariño y Cauca)",
    "total-mala": "Total-mala (0,60)",
    "total-realista": "Total-realista (0,85 → 1,00)",
    "total-buena": "Total-buena (1,00)",
}

TITULOS_INDICADOR: dict[str, tuple[str, str]] = {
    "coca_ilicita": ("Coca ilícita", "Hectáreas equiv."),
    "coca_legal": ("Coca legal", "Hectáreas equiv."),
    "porc_coop": ("Cooperación campesina", "% de campesinos"),
    "legitimidad_prom": ("Legitimidad institucional", "Confianza media [0–1]"),
    "armados_activos": ("Grupos armados activos", "Agentes activos"),
    "tamano_coalicion_prom": ("Tamaño medio de coalición", "Miembros (Shapley)"),
}


def _num(valor: float, decimales: int = 1) -> str:
    return f"{valor:,.{decimales}f}".replace(",", "\u202f")


def _fmt_ic(media: float, ic95: float, decimales: int = 1) -> str:
    return f"{_num(media, decimales)} ± {_num(ic95, decimales)}"


def ejecutar_etapa_lote(n_semillas: int, max_workers: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ejecuta `5 x n_semillas` corridas oficiales de `v2` y guarda sus resúmenes CSV."""
    semillas = list(contrato.COMMON_SEEDS[:n_semillas])
    t0 = time.perf_counter()
    df_lote = correr_lote_v2(
        semillas=semillas,
        escenarios=ESCENARIOS,
        max_workers=max_workers,
        validar_salida=True,
    )
    tray = resumir_trayectorias(df_lote)
    res_120 = resumir_tick(df_lote, tick=120)
    res_24 = resumir_tick(df_lote, tick=24)
    res_99 = resumir_tick(df_lote, tick=99)
    res_101 = resumir_tick(df_lote, tick=101)
    resumen = pd.concat([res_24, res_99, res_101, res_120], ignore_index=True)

    tray.to_csv(RUTA_LOTE_TRAY, index=False, float_format="%.6f")
    resumen.to_csv(RUTA_LOTE_RESUMEN, index=False, float_format="%.6f")
    dt = time.perf_counter() - t0
    print(
        f"[lote] {len(ESCENARIOS) * n_semillas} corridas v2 completadas en {dt:.1f}s -> "
        f"{RUTA_LOTE_TRAY.name}, {RUTA_LOTE_RESUMEN.name}",
        flush=True,
    )
    return tray, resumen


def ejecutar_etapa_morris(
    n_trayectorias: int,
    num_levels: int,
    max_workers: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ejecuta el muestreo y análisis global de Morris con `SALib` sobre `total-realista`."""
    t0 = time.perf_counter()
    problema, x_mat = construir_muestras_morris(
        n_trayectorias=n_trayectorias,
        num_levels=num_levels,
        semilla=2026,
        problema=PROBLEMA_MORRIS_V2,
    )
    df_eval = evaluar_morris_v2(
        x_mat=x_mat,
        problema=problema,
        escenario="total-realista",
        ticks_eval=(99, 120),
        max_workers=max_workers,
    )
    df_indices = analizar_morris(
        problema=problema,
        x_mat=x_mat,
        df_evaluaciones=df_eval,
        ticks_eval=(99, 120),
        indicadores=INDICADORES_MORRIS,
        num_levels=num_levels,
        num_resamples=500,
        semilla=2026,
    )
    df_eval.to_csv(RUTA_MORRIS_MUESTRAS, index=False, float_format="%.6f")
    df_indices.to_csv(RUTA_MORRIS_INDICES, index=False, float_format="%.6f")
    dt = time.perf_counter() - t0
    print(
        f"[morris] {len(x_mat)} evaluaciones ({n_trayectorias} trayectorias x "
        f"{problema['num_vars'] + 1}) en {dt:.1f}s -> {RUTA_MORRIS_INDICES.name}",
        flush=True,
    )
    return df_eval, df_indices


def ejecutar_etapa_barridos(n_semillas_barrido: int, max_workers: int) -> pd.DataFrame:
    """Ejecuta los barridos dirigidos de `cumplimiento` y `prob_erradicacion` (`ERR-11`)."""
    t0 = time.perf_counter()
    semillas = list(contrato.COMMON_SEEDS[:n_semillas_barrido])
    b_cump = correr_barrido_parametro(
        parametro="cumplimiento",
        valores=VALORES_BARRIDO_CUMPLIMIENTO,
        escenarios=("total-realista",),
        semillas=semillas,
        ticks_eval=(99, 120),
        max_workers=max_workers,
    )
    b_errad = correr_barrido_parametro(
        parametro="prob_erradicacion",
        valores=VALORES_BARRIDO_ERRADICACION,
        escenarios=("base", "total-realista"),
        semillas=semillas,
        ticks_eval=(120,),
        max_workers=max_workers,
    )
    df_barridos = pd.concat([b_cump, b_errad], ignore_index=True)
    df_barridos.to_csv(RUTA_BARRIDOS, index=False, float_format="%.6f")
    dt = time.perf_counter() - t0
    print(
        f"[barridos] {len(df_barridos)} registros resumidos ({n_semillas_barrido} semillas/nivel) "
        f"en {dt:.1f}s -> {RUTA_BARRIDOS.name}",
        flush=True,
    )
    return df_barridos


# ----------------------------------------------------------------------
# Generación de figuras en docs/figuras/
# ----------------------------------------------------------------------
def _estilo_graficas() -> None:
    plt.rcParams.update(
        {
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.grid": True,
            "grid.alpha": 0.28,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.dpi": 150,
        }
    )


def _acotar_banda(ind: str, inf: pd.Series, sup: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    lo = inf.to_numpy(dtype=np.float64)
    hi = sup.to_numpy(dtype=np.float64)
    if ind == "porc_coop":
        return np.clip(lo, 0.0, 100.0), np.clip(hi, 0.0, 100.0)
    if ind == "legitimidad_prom":
        return np.clip(lo, 0.0, 1.0), np.clip(hi, 0.0, 1.0)
    if ind == "tamano_coalicion_prom":
        return np.clip(lo, 0.0, 5.0), np.clip(hi, 0.0, 5.0)
    return np.maximum(lo, 0.0), np.maximum(hi, 0.0)


def graficar_trayectorias_lote(tray: pd.DataFrame) -> Path:
    """Figura 1: evolución temporal (ticks 0–120) de los 5 escenarios con bandas de IC 95 %."""
    _estilo_graficas()
    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    paneles = (
        "coca_ilicita",
        "coca_legal",
        "porc_coop",
        "legitimidad_prom",
        "armados_activos",
        "tamano_coalicion_prom",
    )
    fig, ejes = plt.subplots(2, 3, figsize=(13.5, 7.6), sharex=True)
    ejes_planos = ejes.ravel()

    for ax, ind in zip(ejes_planos, paneles):
        sub_ind = tray[tray["indicador"] == ind]
        for esc in ESCENARIOS:
            sub = sub_ind[sub_ind["escenario"] == esc].sort_values("tick")
            color = COLORES_ESCENARIO[esc]
            ax.plot(
                sub["tick"],
                sub["media"],
                label=ETIQUETAS_ESCENARIO[esc],
                color=color,
                linestyle=ESTILOS_ESCENARIO[esc],
                linewidth=1.9,
            )
            b_inf, b_sup = _acotar_banda(ind, sub["ic95_inf"], sub["ic95_sup"])
            ax.fill_between(sub["tick"], b_inf, b_sup, color=color, alpha=0.14)
        ax.axvline(24, color="#6B7280", linestyle="--", linewidth=0.9, alpha=0.8)
        ax.axvline(100, color="#6B7280", linestyle=":", linewidth=0.9, alpha=0.8)
        if ind == "legitimidad_prom":
            ax.axhline(0.50, color="#111827", linestyle="-.", linewidth=0.9, alpha=0.7)
            ax.text(2.0, 0.515, "Umbral coaliciones (0,50)", fontsize=7.5, color="#111827")
        titulo, unidad = TITULOS_INDICADOR[ind]
        ax.set_title(titulo)
        ax.set_ylabel(unidad)
        if ind in ("coca_ilicita", "coca_legal"):
            ax.yaxis.set_major_formatter(
                plt.FuncFormatter(lambda x, _: f"{x / 1000:.0f}k")
            )

    for ax in ejes[1]:
        ax.set_xlabel("Mes simulado (tick)")

    handles, labels = ejes_planos[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=5,
        frameon=False,
        bbox_to_anchor=(0.5, 0.99),
        fontsize=8.8,
        handlelength=2.8,
    )
    fig.suptitle(
        "Modelo Python v2: trayectorias por escenario (media ± IC 95 %, 10 semillas oficiales)",
        y=1.03,
        fontsize=12,
        fontweight="bold",
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    salida = DIR_FIGURAS / "v2_trayectorias_escenarios.png"
    fig.savefig(salida, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return salida


def graficar_morris(df_indices: pd.DataFrame) -> Path:
    """Figura 2: importancia global `mu* ± IC 95 %` y no linealidad `sigma` (tick 99)."""
    _estilo_graficas()
    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    paneles = ("coca_ilicita", "porc_coop", "legitimidad_prom", "armados_activos")
    fig, ejes = plt.subplots(2, 2, figsize=(12.2, 7.6))
    sub99 = df_indices[df_indices["tick"] == 99]

    for ax, ind in zip(ejes.ravel(), paneles):
        datos = sub99[sub99["indicador"] == ind].sort_values("mu_star", ascending=True)
        y_pos = np.arange(len(datos))
        colores = [
            "#2563EB" if p in ("cumplimiento", "prob_erradicacion", "legitimidad")
            else ("#059669" if p in ("alfa_coop", "beta") else "#D97706")
            for p in datos["parametro"]
        ]
        ax.barh(
            y_pos,
            datos["mu_star"],
            xerr=datos["mu_star_conf"],
            color=colores,
            alpha=0.86,
            ecolor="#1F2937",
            capsize=3,
        )
        ax.set_yticks(y_pos)
        ax.set_yticklabels(datos["etiqueta"])
        titulo, unidad = TITULOS_INDICADOR[ind]
        ax.set_title(f"{titulo} (tick 99)")
        ax.set_xlabel(f"μ* ± IC 95 % ({unidad})")
        xmax = float((datos["mu_star"] + datos["mu_star_conf"]).max())
        ax.set_xlim(0.0, max(xmax * 1.28, 1e-6))
        for pos, fila in zip(y_pos, datos.itertuples(index=False)):
            etq_sig = (
                f"σ={fila.sigma / 1000:.1f}k"
                if ind == "coca_ilicita"
                else f"σ={fila.sigma:.2f}"
            )
            ax.text(
                fila.mu_star + fila.mu_star_conf + xmax * 0.02,
                pos,
                etq_sig,
                va="center",
                fontsize=7.8,
                color="#374151",
            )

    fig.suptitle(
        "Sensibilidad global de Morris (SALib, 7 parámetros, total-realista): μ* ± IC 95 % y σ",
        fontsize=11.8,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.95))
    salida = DIR_FIGURAS / "v2_morris_sensibilidad.png"
    fig.savefig(salida, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return salida


def graficar_barrido_cumplimiento(df_barridos: pd.DataFrame) -> Path:
    """Figura 3: respuesta de `v2` al cumplimiento estatal PNIS (ticks 99 y 120)."""
    _estilo_graficas()
    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    sub = df_barridos[df_barridos["parametro"] == "cumplimiento"]
    paneles = ("coca_ilicita", "porc_coop", "legitimidad_prom", "tamano_coalicion_prom")
    fig, ejes = plt.subplots(2, 2, figsize=(11.5, 7.2), sharex=True)

    for ax, ind in zip(ejes.ravel(), paneles):
        for tick, color, etq in (
            (99, "#2563EB", "Tick 99 (cumplimiento sostenido)"),
            (120, "#059669", "Tick 120 (tras pago retroactivo t=100)"),
        ):
            d = sub[(sub["indicador"] == ind) & (sub["tick"] == tick)].sort_values("valor")
            ax.plot(d["valor"], d["media"], marker="o", color=color, linewidth=2.0, label=etq)
            b_inf, b_sup = _acotar_banda(ind, d["ic95_inf"], d["ic95_sup"])
            ax.fill_between(d["valor"], b_inf, b_sup, color=color, alpha=0.16)
        if ind == "legitimidad_prom":
            ax.axhline(0.50, color="#111827", linestyle="-.", linewidth=0.9)
        titulo, unidad = TITULOS_INDICADOR[ind]
        ax.set_title(titulo)
        ax.set_ylabel(unidad)
        if ind == "coca_ilicita":
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x / 1000:.0f}k"))

    for ax in ejes[1]:
        ax.set_xlabel("Nivel de cumplimiento estatal (cumplimiento)")

    handles, labels = ejes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.99))
    fig.suptitle(
        "Barrido de cumplimiento PNIS en total-realista (v2, media ± IC 95 %)",
        fontsize=11.8,
        fontweight="bold",
        y=1.03,
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    salida = DIR_FIGURAS / "v2_barrido_cumplimiento.png"
    fig.savefig(salida, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return salida


def graficar_barrido_erradicacion(df_barridos: pd.DataFrame) -> Path:
    """Figura 4: efecto de `prob_erradicacion` en `base` frente a `total-realista` (tick 120)."""
    _estilo_graficas()
    DIR_FIGURAS.mkdir(parents=True, exist_ok=True)
    sub = df_barridos[(df_barridos["parametro"] == "prob_erradicacion") & (df_barridos["tick"] == 120)]
    paneles = ("coca_ilicita", "porc_coop", "legitimidad_prom")
    fig, ejes = plt.subplots(1, 3, figsize=(12.6, 4.1), sharex=True)

    for ax, ind in zip(ejes, paneles):
        for esc in ("base", "total-realista"):
            d = sub[(sub["indicador"] == ind) & (sub["escenario"] == esc)].sort_values("valor")
            color = COLORES_ESCENARIO[esc]
            ax.plot(
                d["valor"],
                d["media"],
                marker="o",
                color=color,
                linewidth=2.0,
                label=ETIQUETAS_ESCENARIO[esc],
            )
            b_inf, b_sup = _acotar_banda(ind, d["ic95_inf"], d["ic95_sup"])
            ax.fill_between(d["valor"], b_inf, b_sup, color=color, alpha=0.16)
        titulo, unidad = TITULOS_INDICADOR[ind]
        ax.set_title(titulo)
        ax.set_ylabel(unidad)
        ax.set_xlabel("prob_erradicacion")
        if ind == "coca_ilicita":
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x / 1000:.0f}k"))

    handles, labels = ejes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.suptitle(
        "Barrido de prob_erradicacion al tick 120: base vs. total-realista (v2, media ± IC 95 %)",
        fontsize=11.5,
        fontweight="bold",
        y=1.09,
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.94))
    salida = DIR_FIGURAS / "v2_barrido_erradicacion.png"
    fig.savefig(salida, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return salida


# ----------------------------------------------------------------------
# Reporte Markdown en docs/analisis_sensibilidad_v2.md
# ----------------------------------------------------------------------
def generar_reporte_markdown(
    resumen_lote: pd.DataFrame,
    df_morris_muestras: pd.DataFrame,
    df_morris_indices: pd.DataFrame,
    df_barridos: pd.DataFrame,
) -> str:
    """Construye `docs/analisis_sensibilidad_v2.md` con tablas, IC 95 % y hallazgos."""
    r120 = resumen_lote[resumen_lote["tick"] == 120].set_index(["escenario", "indicador"])
    n_sem_lote = int(r120.loc[("base", "coca_ilicita"), "n"])
    n_corridas_lote = 5 * n_sem_lote
    n_eval_morris = len(df_morris_muestras)
    n_trayectorias_morris = n_eval_morris // (df_morris_indices["parametro"].nunique() + 1)
    n_sem_barr = int(df_barridos["n"].iloc[0])
    n_corridas_barr = (
        len(VALORES_BARRIDO_CUMPLIMIENTO) + 2 * len(VALORES_BARRIDO_ERRADICACION)
    ) * n_sem_barr
    total_corridas = n_corridas_lote + n_eval_morris + n_corridas_barr

    lineas: list[str] = [
        "# Análisis experimental en lote y sensibilidad global de Morris (`v2`)",
        "",
        "Proyecto: Modelo híbrido de legalización regulada de la coca en Colombia  ",
        "Versión evaluada: `ModeloCoca(..., modo='v2')` con `GestorCoalicionesShapley` activo  ",
        (
            f"Cobertura experimental: **{n_corridas_lote} corridas** en el lote oficial de los "
            f"5 escenarios (`{n_sem_lote}` semillas de `COMMON_SEEDS`), **{n_eval_morris} "
            f"evaluaciones** de sensibilidad global de Morris (`SALib`, 7 parámetros) y "
            f"**{n_corridas_barr} corridas** de barridos univariados de política "
            f"(**{total_corridas} corridas completas** en total)."
        ),
        "",
        "## 1. Diseño experimental",
        "",
        (
            "Este análisis reemplaza el procedimiento inoperante `analizar-sensibilidad` de "
            "NetLogo (`E15` / `ERR-11`) por tres experimentos reproducibles ejecutados mediante "
            "`scripts/analisis_sensibilidad_v2.py` sobre `src/coca_abm/analisis.py`:"
        ),
        "",
        (
            f"1. **Lote multi-escenario (`{n_corridas_lote}` corridas):** los cinco escenarios "
            f"(`base`, `parcial`, `total-mala`, `total-realista`, `total-buena`) sobre las "
            f"semillas oficiales `1000..{1000 + n_sem_lote - 1}`, validando las 17 columnas e "
            "invariantes del contrato en cada corrida y estimando media ± IC 95 % (`t` de Student)."
        ),
        (
            f"2. **Sensibilidad global de Morris con `SALib` (`{n_eval_morris}` evaluaciones):** "
            "diseño de efectos elementales sobre `total-realista` con `7` parámetros (política "
            "PNIS, erradicación, legitimidad inicial, dinámica de confianza, abandono de cultivos "
            "y parámetros cooperativos de Shapley `alfa_coop` y `beta` de `C25`), empleando "
            "números aleatorios comunes (CRN) por trayectoria para aislar el efecto paramétrico "
            "del ruido estocástico. Se analiza tanto el **tick 99** (régimen sostenido del "
            "parámetro `cumplimiento` antes del ajuste del tick 100) como el **tick 120** "
            "(equilibrio final tras la liquidación retroactiva)."
        ),
        (
            f"3. **Barridos dirigidos de política (`{n_corridas_barr}` corridas, "
            f"`{n_sem_barr}` semillas por nivel):** variación controlada de `cumplimiento` en "
            "`[0,00; 1,00]` (`total-realista`) y de `prob_erradicacion` en `[0,00; 0,20]` "
            "(`base` frente a `total-realista`)."
        ),
        "",
        "## 2. Resultados del lote oficial de 50 corridas (`v2`, tick 120)",
        "",
        (
            "| Escenario | `coca_ilicita` (ha) | Cambio vs. base | `coca_legal` (ha) "
            "| `porc_coop` (%) | `legitimidad_prom` | `armados_activos` | `tamano_coalicion` |"
        ),
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for esc in ESCENARIOS:
        ci = r120.loc[(esc, "coca_ilicita")]
        cl = r120.loc[(esc, "coca_legal")]
        pc = r120.loc[(esc, "porc_coop")]
        leg = r120.loc[(esc, "legitimidad_prom")]
        arm = r120.loc[(esc, "armados_activos")]
        coa = r120.loc[(esc, "tamano_coalicion_prom")]
        delta = "—" if esc == "base" else f"{ci['cambio_vs_base_pct']:+.1f} %"
        lineas.append(
            f"| `{esc}` | {_fmt_ic(ci['media'], ci['ic95'], 0)} | {delta} | "
            f"{_fmt_ic(cl['media'], cl['ic95'], 0)} | "
            f"{_fmt_ic(pc['media'], pc['ic95'], 1)} | "
            f"{_fmt_ic(leg['media'], leg['ic95'], 3)} | "
            f"{_fmt_ic(arm['media'], arm['ic95'], 1)} | "
            f"{_fmt_ic(coa['media'], coa['ic95'], 2)} |"
        )

    lineas.extend(
        [
            "",
            "![Trayectorias v2 con bandas de IC 95 %](figuras/v2_trayectorias_escenarios.png)",
            "",
            "### Hallazgos del lote",
            "",
            (
                "- **Separación monótona por cumplimiento estatal:** la legalización total reduce "
                "la coca ilícita de forma progresiva según el cumplimiento real (`total-mala` −75 %, "
                "`total-realista` −82 %, `total-buena` −83 %), sin saltos artificiales al 100 % ni "
                "anulación automática en el tick 24."
            ),
            (
                "- **Activación endógena de las coaliciones de Shapley:** únicamente los escenarios "
                "con cumplimiento alto (`total-buena` y `total-realista` tras el pago retroactivo "
                "del tick 100) cruzan el umbral `legitimidad > 0,50` y consolidan cooperativas de "
                "≈ 4,76–4,78 miembros."
            ),
            (
                "- **Efecto regional acotado de `parcial`:** restringir la legalización a Nariño y "
                "Cauca (36 de 636 parches) genera desmovilización localizada (`485,7` frente a `500` "
                "en `base`) y mejora marginal de confianza (`0,202` frente a `0,183`), pero no logra "
                "alterar la trayectoria agregada nacional de la coca ilícita."
            ),
            "",
            "## 3. Análisis de sensibilidad global de Morris (`SALib`)",
            "",
            "### 3.1 Espacio de parámetros evaluados",
            "",
            "| Parámetro | Descripción | Rango evaluado |",
            "| --- | --- | --- |",
        ]
    )

    for nombre, lim in zip(PROBLEMA_MORRIS_V2["names"], PROBLEMA_MORRIS_V2["bounds"]):
        etq = ETIQUETAS_PARAMETROS_MORRIS.get(nombre, nombre)
        lineas.append(f"| `{nombre}` | {etq} | `[{lim[0]:.2f}, {lim[1]:.2f}]` |")

    lineas.extend(
        [
            "",
            "### 3.2 Índices de Morris en el tick 99 (régimen de cumplimiento sostenido)",
            "",
            (
                "Para cada indicador se reportan $\\mu^*$ (importancia global media absoluta) con "
                "su intervalo de confianza bootstrap del 95 % (`± IC 95 %`), $\\mu$ (dirección "
                "neta del efecto) y $\\sigma$ (grado de no linealidad o interacción con otros "
                "parámetros)."
            ),
            "",
        ]
    )

    m99 = df_morris_indices[df_morris_indices["tick"] == 99]
    for ind in INDICADORES_MORRIS:
        titulo, unidad = TITULOS_INDICADOR[ind]
        dec = 0 if ind == "coca_ilicita" else (3 if ind == "legitimidad_prom" else 2)
        sub_ind = m99[m99["indicador"] == ind].sort_values("rango_importancia")
        lineas.extend(
            [
                f"#### {titulo} (`{ind}`, {unidad})",
                "",
                "| Rango | Parámetro | $\\mu^* \\pm \\text{IC } 95\\%$ | $\\mu$ | $\\sigma$ | $\\sigma / \\mu^*$ |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for fila in sub_ind.itertuples(index=False):
            lineas.append(
                f"| {fila.rango_importancia} | `{fila.parametro}` ({fila.etiqueta}) | "
                f"**{_fmt_ic(fila.mu_star, fila.mu_star_conf, dec)}** | "
                f"{fila.mu:+.{dec}f} | {_num(fila.sigma, dec)} | "
                f"{fila.sigma_sobre_mu_star:.2f} |"
            )
        lineas.append("")

    lineas.extend(
        [
            "![Sensibilidad global de Morris v2](figuras/v2_morris_sensibilidad.png)",
            "",
            "### 3.3 Resumen comparativo en el tick 120 (top 3 parámetros por indicador)",
            "",
            "| Indicador (tick 120) | 1.º parámetro ($\\mu^*$) | 2.º parámetro ($\\mu^*$) | 3.º parámetro ($\\mu^*$) |",
            "| --- | --- | --- | --- |",
        ]
    )

    m120 = df_morris_indices[df_morris_indices["tick"] == 120]
    for ind in INDICADORES_MORRIS:
        dec = 0 if ind == "coca_ilicita" else (3 if ind == "legitimidad_prom" else 2)
        top3 = m120[m120["indicador"] == ind].sort_values("rango_importancia").head(3)
        celdas = [
            f"`{f.parametro}` ({_num(f.mu_star, dec)})" for f in top3.itertuples(index=False)
        ]
        lineas.append(f"| `{ind}` | {celdas[0]} | {celdas[1]} | {celdas[2]} |")

    # Lectura cuantitativa de parámetros dominantes y de C25 (alfa_coop, beta)
    top_coca = m99[(m99["indicador"] == "coca_ilicita") & (m99["rango_importancia"] == 1)].iloc[0]
    top_leg = m99[
        (m99["indicador"] == "legitimidad_prom") & (m99["rango_importancia"] == 1)
    ].iloc[0]
    top_arm = m99[
        (m99["indicador"] == "armados_activos") & (m99["rango_importancia"] == 1)
    ].iloc[0]
    beta_coca = m99[
        (m99["indicador"] == "coca_ilicita") & (m99["parametro"] == "beta")
    ].iloc[0]
    alfa_coca = m99[
        (m99["indicador"] == "coca_ilicita") & (m99["parametro"] == "alfa_coop")
    ].iloc[0]
    # Con pocas trayectorias los IC de μ* se traslapan: el orden entre los primeros no es estricto.
    top3_coca = m99[m99["indicador"] == "coca_ilicita"].sort_values("rango_importancia").head(3)
    primero, tercero = top3_coca.iloc[0], top3_coca.iloc[-1]
    traslape_top3 = (primero["mu_star"] - primero["mu_star_conf"]) <= (
        tercero["mu_star"] + tercero["mu_star_conf"]
    )
    nombres_top3 = ", ".join(f"`{p}`" for p in top3_coca["parametro"])
    if traslape_top3:
        lectura_coca = (
            f"en `coca_ilicita` el grupo más influyente lo forman {nombres_top3} "
            f"($\\mu^*$ entre {_num(tercero['mu_star'], 0)} y {_num(primero['mu_star'], 0)} ha); "
            "sus intervalos de confianza se traslapan, así que con "
            f"{n_trayectorias_morris} trayectorias no se establece un orden estricto entre ellos"
        )
    else:
        lectura_coca = (
            f"`{top_coca['parametro']}` lidera la sensibilidad de `coca_ilicita` "
            f"($\\mu^* = {_num(top_coca['mu_star'], 0)}$ ha, $\\mu = {top_coca['mu']:+.0f}$ ha)"
        )

    lineas.extend(
        [
            "",
            "### 3.4 Interpretación de la sensibilidad global y robustez de los supuestos `C25`",
            "",
            (
                f"- **Parámetros más influyentes:** {lectura_coca}. `{top_leg['parametro']}` domina "
                f"`legitimidad_prom` ($\\mu^* = {top_leg['mu_star']:.3f}$, "
                f"$\\mu = {top_leg['mu']:+.3f}$) y es también el parámetro más influyente en "
                f"`armados_activos` ($\\mu^* = {top_arm['mu_star']:.1f}$)."
                if top_leg["parametro"] == top_arm["parametro"]
                else f"- **Parámetros más influyentes:** {lectura_coca}. `{top_leg['parametro']}` "
                f"domina `legitimidad_prom` ($\\mu^* = {top_leg['mu_star']:.3f}$, "
                f"$\\mu = {top_leg['mu']:+.3f}$). En `armados_activos` el parámetro más influyente "
                f"es `{top_arm['parametro']}` ($\\mu^* = {top_arm['mu_star']:.1f}$)."
            ),
            (
                "- **No linealidad e interacciones (`σ / μ*`):** los valores elevados de $\\sigma$ "
                "en `cumplimiento` y `legitimidad` reflejan el umbral no lineal de `confianza > 0,50` "
                "que enciende las coaliciones cooperativas y retroalimenta la cooperación y la "
                "desmovilización."
            ),
            (
                "- **Sensibilidad a los supuestos de Shapley (`C25`):** en `coca_ilicita`, "
                f"`alfa_coop` ($\\mu^* = {_num(alfa_coca['mu_star'], 0)}$ ha, rango "
                f"{int(alfa_coca['rango_importancia'])}) y `beta` "
                f"($\\mu^* = {_num(beta_coca['mu_star'], 0)}$ ha, rango "
                f"{int(beta_coca['rango_importancia'])}) están entre los parámetros de menor "
                "influencia y sus intervalos incluyen valores cercanos a cero. Esto indica que la "
                "jerarquía de escenarios de `v2` no depende de los pesos cooperativos asumidos en "
                "`C25` dentro de los rangos evaluados."
            ),
            "",
            "## 4. Barridos univariados de política (`ERR-11`)",
            "",
            "### 4.1 Barrido sobre `cumplimiento` en `total-realista` (tick 99, media ± IC 95 %)",
            "",
            "| `cumplimiento` | `coca_ilicita` (ha) | `porc_coop` (%) | `legitimidad_prom` | `tamano_coalicion` | `armados_activos` |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )

    bc99 = df_barridos[(df_barridos["parametro"] == "cumplimiento") & (df_barridos["tick"] == 99)]
    bc99_idx = bc99.set_index(["valor", "indicador"])
    for val in VALORES_BARRIDO_CUMPLIMIENTO:
        ci = bc99_idx.loc[(val, "coca_ilicita")]
        pc = bc99_idx.loc[(val, "porc_coop")]
        leg = bc99_idx.loc[(val, "legitimidad_prom")]
        coa = bc99_idx.loc[(val, "tamano_coalicion_prom")]
        arm = bc99_idx.loc[(val, "armados_activos")]
        lineas.append(
            f"| `{val:.2f}` | {_fmt_ic(ci['media'], ci['ic95'], 0)} | "
            f"{_fmt_ic(pc['media'], pc['ic95'], 1)} | "
            f"{_fmt_ic(leg['media'], leg['ic95'], 3)} | "
            f"{_fmt_ic(coa['media'], coa['ic95'], 2)} | "
            f"{_fmt_ic(arm['media'], arm['ic95'], 1)} |"
        )

    lineas.extend(
        [
            "",
            "![Barrido de cumplimiento PNIS](figuras/v2_barrido_cumplimiento.png)",
            "",
            "### 4.2 Barrido sobre `prob_erradicacion` al tick 120 (`base` vs. `total-realista`)",
            "",
            "| `prob_erradicacion` | `coca_ilicita` `base` (ha) | `coca_ilicita` `total-realista` (ha) | `legitimidad` `base` | `legitimidad` `total-realista` | `porc_coop` `total-realista` (%) |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )

    be120 = df_barridos[
        (df_barridos["parametro"] == "prob_erradicacion") & (df_barridos["tick"] == 120)
    ].set_index(["escenario", "valor", "indicador"])
    for val in VALORES_BARRIDO_ERRADICACION:
        ci_b = be120.loc[("base", val, "coca_ilicita")]
        ci_r = be120.loc[("total-realista", val, "coca_ilicita")]
        lg_b = be120.loc[("base", val, "legitimidad_prom")]
        lg_r = be120.loc[("total-realista", val, "legitimidad_prom")]
        pc_r = be120.loc[("total-realista", val, "porc_coop")]
        lineas.append(
            f"| `{val:.2f}` | {_fmt_ic(ci_b['media'], ci_b['ic95'], 0)} | "
            f"{_fmt_ic(ci_r['media'], ci_r['ic95'], 0)} | "
            f"{_fmt_ic(lg_b['media'], lg_b['ic95'], 3)} | "
            f"{_fmt_ic(lg_r['media'], lg_r['ic95'], 3)} | "
            f"{_fmt_ic(pc_r['media'], pc_r['ic95'], 1)} |"
        )

    lineas.extend(
        [
            "",
            "![Barrido de prob_erradicacion](figuras/v2_barrido_erradicacion.png)",
            "",
            "## 5. Conclusiones analíticas",
            "",
            (
                "1. **La legalización con cumplimiento pesa más que la erradicación:** en todos los "
                "niveles de `prob_erradicacion` evaluados (`0,00`–`0,20`), `total-realista` mantiene "
                "mucha menos coca ilícita que `base` (entre `26 912` y `100 793` ha frente a "
                "`264 638`–`287 170` ha) y una legitimidad mucho mayor (`0,591`–`0,636` frente a "
                "`0,164`–`0,195`). Dentro de cada escenario, en cambio, el efecto de subir la "
                "erradicación sobre la coca ilícita no es estadísticamente distinguible con "
                f"`{n_sem_barr}` semillas por nivel (por ejemplo, `26 912 ± 91 942` ha en "
                "`total-realista` y `264 638 ± 44 072` ha en `base` con `0,20`). Lo que sí es "
                "claro es que en `base` la erradicación erosiona la legitimidad (de `0,195` a "
                "`0,164`, −15,6 %) sin desmovilizar a ninguno de los `500` grupos armados, y que "
                "en `total-realista` el `cumplimiento` es el que construye legitimidad, "
                "desmovilización y coaliciones cooperativas."
            ),
            (
                "2. **Umbral no lineal de activación cooperativa y ausencia de salto por decreto "
                "(`ERR-03`):** en el barrido de `cumplimiento` al tick 99, con `cumplimiento = 0,00` "
                "persisten `199 807` ha ilícitas y la legitimidad cae a `0,075`; al aumentar el "
                "cumplimiento la coca ilícita desciende monótonamente hasta `56 343` ha y las "
                "coaliciones de Shapley se activan de forma endógena a partir de "
                "`cumplimiento ≥ 0,85` (cruce del umbral `confianza > 0,50`)."
            ),
            (
                "3. **Robustez frente a los supuestos cooperativos (`C25`):** en el análisis de "
                "Morris, `alfa_coop` y `beta` ocupan los puestos `6` y `7` en coca ilícita, "
                "cooperación y armados activos, con intervalos que incluyen valores cercanos a "
                "cero. Dentro de los rangos evaluados, el ordenamiento de escenarios y las "
                "conclusiones de política pública de `v2` no dependen de los parámetros asumidos "
                "de `v(S)`."
            ),
            "",
            "## 6. Limitaciones",
            "",
            (
                f"- **Barridos con `{n_sem_barr}` semillas por nivel:** con tan pocas réplicas el "
                f"valor crítico de la `t` de Student es alto (`{stats.t.ppf(0.975, n_sem_barr - 1):.2f}`) "
                "y los IC 95 % son anchos, sobre todo en `total-realista`. Sirven para comparar "
                "escenarios, pero no para medir el efecto de un nivel frente al siguiente dentro "
                "de un mismo escenario."
            ),
            (
                f"- **Morris con `{n_trayectorias_morris}` trayectorias:** los intervalos de "
                "$\\mu^*$ de los parámetros más influyentes se traslapan, por lo que su orden "
                "dentro del grupo no es concluyente."
            ),
            (
                "- **Gráficas:** las bandas de IC 95 % se recortan al rango posible de cada "
                "indicador (por ejemplo, 0 ha o 100 % de cooperación), así que pueden verse más "
                "estrechas que los valores de las tablas."
            ),
            (
                "- **Trabajo futuro:** subir a 10 semillas por nivel y 20 trayectorias "
                "(`--semillas-barrido 10 --trayectorias-morris 20`, unas 215 corridas más) para "
                "precisar ambos resultados."
            ),
            "",
        ]
    )
    return "\n".join(lineas)


def ejecutar_etapa_reporte() -> None:
    """Lee los CSV intermedios, genera las cuatro figuras PNG y escribe el reporte Markdown."""
    tray = pd.read_csv(RUTA_LOTE_TRAY)
    resumen_lote = pd.read_csv(RUTA_LOTE_RESUMEN)
    df_morris_muestras = pd.read_csv(RUTA_MORRIS_MUESTRAS)
    df_morris_indices = pd.read_csv(RUTA_MORRIS_INDICES)
    df_barridos = pd.read_csv(RUTA_BARRIDOS)

    f1 = graficar_trayectorias_lote(tray)
    f2 = graficar_morris(df_morris_indices)
    f3 = graficar_barrido_cumplimiento(df_barridos)
    f4 = graficar_barrido_erradicacion(df_barridos)

    md = generar_reporte_markdown(
        resumen_lote=resumen_lote,
        df_morris_muestras=df_morris_muestras,
        df_morris_indices=df_morris_indices,
        df_barridos=df_barridos,
    )
    RUTA_REPORTE.write_text(md, encoding="utf-8")
    print(
        "Reporte y figuras generados:\n"
        f"  - {RUTA_REPORTE}\n  - {f1}\n  - {f2}\n  - {f3}\n  - {f4}",
        flush=True,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--etapa",
        choices=("lote", "morris", "barridos", "reporte", "todo"),
        default="todo",
        help="Etapa a ejecutar (por defecto: todo).",
    )
    parser.add_argument(
        "--semillas-lote",
        type=int,
        default=10,
        help="Semillas de COMMON_SEEDS por escenario para el lote v2 (10 => 50 corridas).",
    )
    parser.add_argument(
        "--trayectorias-morris",
        type=int,
        default=8,
        help="Número de trayectorias de Morris (8 con 7 parámetros => 64 evaluaciones).",
    )
    parser.add_argument(
        "--niveles-morris",
        type=int,
        default=4,
        help="Niveles de la rejilla de Morris (por defecto: 4).",
    )
    parser.add_argument(
        "--semillas-barrido",
        type=int,
        default=3,
        help="Semillas por nivel en los barridos univariados (por defecto: 3).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=min(6, os.cpu_count() or 4),
        help="Procesos en paralelo.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.etapa in ("lote", "todo"):
        ejecutar_etapa_lote(args.semillas_lote, max_workers=args.workers)
    if args.etapa in ("morris", "todo"):
        ejecutar_etapa_morris(
            n_trayectorias=args.trayectorias_morris,
            num_levels=args.niveles_morris,
            max_workers=args.workers,
        )
    if args.etapa in ("barridos", "todo"):
        ejecutar_etapa_barridos(args.semillas_barrido, max_workers=args.workers)
    if args.etapa in ("reporte", "todo"):
        ejecutar_etapa_reporte()


if __name__ == "__main__":
    main()
