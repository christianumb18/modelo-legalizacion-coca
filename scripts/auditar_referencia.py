"""Auditoría cuantitativa de las corridas de referencia del modelo NetLogo v0.

Lee las tablas de BehaviorSpace de `data/referencia/` y responde con evidencia numérica:

1. Cuántas corridas hay y cómo se reparten por escenario y semilla.
2. Qué columnas hay frente al esquema de 17 columnas del contrato.
3. Si las réplicas de un escenario son clones deterministas o tienen variabilidad real
   (std, mínimo, máximo y rango intercuartílico en los ticks 0, 24, 60, 100 y 120).
4. Si los escenarios colapsan entre sí (base vs parcial; total-buena vs total-mala vs
   total-realista).

Salidas:
    docs/auditoria_150_corridas.csv   tabla larga (varianza, colapso y evidencias)
    docs/auditoria_150_corridas.md    reporte técnico legible

Uso:
    python scripts/auditar_referencia.py [--directorio data/referencia] [--sin-escribir]
"""

from __future__ import annotations

import argparse
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from coca_abm import contrato  # noqa: E402

TICKS_AUDITORIA: tuple[int, ...] = (0, 24, 60, 100, 120)
METRICAS: tuple[str, ...] = (
    "coca_ilicita", "coca_legal", "coca_total", "porc_coop", "legitimidad_prom",
    "grievance_prom", "armados_activos", "riqueza_prom", "transiciones_acum",
    "violencia_prom", "presencia_ilicita_prom", "erradicaciones_tick",
)
GRUPOS_COLAPSO: tuple[tuple[str, str], ...] = (
    ("base", "parcial"),
    ("total-buena", "total-mala"),
    ("total-buena", "total-realista"),
    ("total-mala", "total-realista"),
)
COLUMNAS_CSV = (
    "seccion", "escenario", "contraparte", "tick", "metrica", "n", "media", "std",
    "minimo", "maximo", "iqr", "max_abs_dif_medias", "max_abs_dif_pareada",
    "trayectorias_identicas",
)


# --------------------------------------------------------------------------------------
# Carga
# --------------------------------------------------------------------------------------
def _es_behaviorspace(ruta: Path) -> bool:
    with open(ruta, encoding="utf-8") as f:
        return f.readline().startswith('"BehaviorSpace results')


def cargar_referencia(directorio: Path) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Devuelve (tabla con nombres del contrato, archivos leídos, archivos omitidos)."""
    leidos: list[str] = []
    omitidos: list[str] = []
    tablas: list[pd.DataFrame] = []
    for ruta in sorted(Path(directorio).glob("*.csv")):
        if not _es_behaviorspace(ruta):
            omitidos.append(ruta.name)
            continue
        crudo = pd.read_csv(ruta, skiprows=6)
        crudo["_archivo"] = ruta.name
        tablas.append(crudo)
        leidos.append(ruta.name)
    if not tablas:
        raise FileNotFoundError(f"No hay tablas de BehaviorSpace en {directorio}")
    crudo = pd.concat(tablas, ignore_index=True)
    adaptado = contrato.desde_behaviorspace(crudo)
    adaptado["erradicaciones_tick"] = crudo["erradicaciones_tick"].to_numpy()
    adaptado["archivo"] = crudo["_archivo"].to_numpy()
    adaptado.attrs["columnas_crudas"] = list(crudo.columns.drop("_archivo"))
    return adaptado, leidos, omitidos


# --------------------------------------------------------------------------------------
# Cálculos
# --------------------------------------------------------------------------------------
def _matriz(df: pd.DataFrame, escenario: str, metrica: str) -> pd.DataFrame:
    """Filas = semilla, columnas = tick."""
    sub = df[df["escenario"] == escenario]
    return sub.pivot_table(index="semilla", columns="tick", values=metrica, aggfunc="first")


def tabla_varianza(df: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for esc in contrato.ESCENARIOS_VALIDOS:
        for metrica in METRICAS:
            m = _matriz(df, esc, metrica)
            for tick in TICKS_AUDITORIA:
                x = m[tick].to_numpy(dtype=float)
                q75, q25 = np.percentile(x, [75, 25])
                filas.append({
                    "seccion": "varianza", "escenario": esc, "tick": tick, "metrica": metrica,
                    "n": len(x), "media": x.mean(), "std": x.std(ddof=1),
                    "minimo": x.min(), "maximo": x.max(), "iqr": q75 - q25,
                })
    return pd.DataFrame(filas)


def tabla_colapso(df: pd.DataFrame) -> pd.DataFrame:
    filas = []
    for a, b in GRUPOS_COLAPSO:
        for metrica in METRICAS:
            ma, mb = _matriz(df, a, metrica), _matriz(df, b, metrica)
            dif_medias = (ma.mean(axis=0) - mb.mean(axis=0)).abs().max()
            comunes = ma.index.intersection(mb.index)
            dif_par = (ma.loc[comunes] - mb.loc[comunes]).abs().to_numpy().max()
            filas.append({
                "seccion": "colapso", "escenario": a, "contraparte": b, "metrica": metrica,
                "n": len(comunes), "max_abs_dif_medias": dif_medias,
                "max_abs_dif_pareada": dif_par, "trayectorias_identicas": bool(dif_par == 0.0),
            })
    return pd.DataFrame(filas)


def diagnostico_clones(df: pd.DataFrame) -> pd.DataFrame:
    """Por escenario: ¿cuántas (tick, métrica) tienen std > 0 y cuántas trayectorias distintas?"""
    filas = []
    for esc in contrato.ESCENARIOS_VALIDOS:
        sub = df[df["escenario"] == esc]
        con_variacion = 0
        total = 0
        for metrica in METRICAS:
            std = _matriz(df, esc, metrica).std(axis=0, ddof=1).to_numpy()
            con_variacion += int((std > 0).sum())
            total += len(std)
        firmas = sub.groupby("semilla")[list(METRICAS)].apply(
            lambda g: hash(g.round(10).to_numpy().tobytes())
        )
        filas.append({
            "escenario": esc,
            "corridas": sub["semilla"].nunique(),
            "trayectorias_distintas": int(firmas.nunique()),
            "pares_tick_metrica_con_std_positiva": con_variacion,
            "pares_tick_metrica_totales": total,
            "clon_determinista": con_variacion == 0,
        })
    return pd.DataFrame(filas)


def evidencias_puntuales(df: pd.DataFrame) -> pd.DataFrame:
    """Valores concretos que sustentan las erratas (medias entre réplicas)."""
    filas = []
    for esc in contrato.ESCENARIOS_VALIDOS:
        sub = df[df["escenario"] == esc]

        def media(metrica: str, tick: int) -> float:
            return float(sub[sub["tick"] == tick][metrica].mean())

        filas.append({
            "escenario": esc,
            "coca_ilicita_t23": media("coca_ilicita", 23),
            "coca_ilicita_t24": media("coca_ilicita", 24),
            "coca_ilicita_t25": media("coca_ilicita", 25),
            "coca_ilicita_t120": media("coca_ilicita", 120),
            "coca_total_t120": media("coca_total", 120),
            "porc_coop_t23": media("porc_coop", 23),
            "porc_coop_t25": media("porc_coop", 25),
            "porc_coop_t120": media("porc_coop", 120),
            "legitimidad_min": float(sub["legitimidad_prom"].min()),
            "legitimidad_max": float(sub["legitimidad_prom"].max()),
            "armados_t120": media("armados_activos", 120),
            "riqueza_t120": media("riqueza_prom", 120),
            "grievance_t120": media("grievance_prom", 120),
            "transiciones_max": float(sub["transiciones_acum"].max()),
            "erradicaciones_total_media": float(
                sub.groupby("semilla")["erradicaciones_tick"].sum().mean()
            ),
        })
    return pd.DataFrame(filas)


def auditar(directorio: Path) -> dict:
    df, leidos, omitidos = cargar_referencia(directorio)
    corridas = df.drop_duplicates(["archivo", "run_id"])
    columnas_crudas = df.attrs["columnas_crudas"]
    sin_contrato = [
        c for c in columnas_crudas
        if c not in contrato.MAPA_BEHAVIORSPACE and c not in ("escenario", "semilla")
    ]
    return {
        "df": df,
        "archivos_leidos": leidos,
        "archivos_omitidos": omitidos,
        "corridas_total": int(len(corridas)),
        "corridas_por_escenario": corridas.groupby("escenario").size().to_dict(),
        "semillas_por_escenario": {
            e: sorted(g["semilla"].unique().tolist()) for e, g in corridas.groupby("escenario")
        },
        "ticks_por_corrida": sorted(df.groupby(["archivo", "run_id"]).size().unique().tolist()),
        "columnas_crudas": columnas_crudas,
        "columnas_extra_sin_contrato": sin_contrato,
        "columnas_contrato_ausentes": [
            c for c in contrato.COLUMNAS_NUEVAS if c not in ("run_id", "semilla")
        ],
        "varianza": tabla_varianza(df),
        "colapso": tabla_colapso(df),
        "clones": diagnostico_clones(df),
        "evidencias": evidencias_puntuales(df),
    }


# --------------------------------------------------------------------------------------
# Salidas
# --------------------------------------------------------------------------------------
def _csv_largo(res: dict) -> pd.DataFrame:
    partes = [res["varianza"], res["colapso"]]
    ev = res["evidencias"].melt(id_vars="escenario", var_name="metrica", value_name="media")
    ev.insert(0, "seccion", "evidencia")
    partes.append(ev)
    clones = res["clones"].rename(columns={"corridas": "n"}).assign(seccion="clones")
    clones["metrica"] = "trayectorias_distintas=" + clones["trayectorias_distintas"].astype(str)
    clones["std"] = np.where(clones["clon_determinista"], 0.0, np.nan)
    partes.append(clones[["seccion", "escenario", "metrica", "n", "std"]])
    largo = pd.concat(partes, ignore_index=True)
    return largo.reindex(columns=list(COLUMNAS_CSV))


def _fmt(x: float) -> str:
    if isinstance(x, (bool, np.bool_)):
        return str(bool(x))
    if pd.isna(x):
        return "-"
    return f"{x:,.4g}" if abs(x) >= 1e5 or (x != 0 and abs(x) < 1e-3) else f"{x:,.4f}".rstrip("0").rstrip(".")


def _tabla_md(df: pd.DataFrame) -> str:
    cab = "| " + " | ".join(df.columns) + " |"
    sep = "| " + " | ".join("---" for _ in df.columns) + " |"
    cuerpo = ["| " + " | ".join(
        _fmt(v) if not isinstance(v, str) else v for v in fila
    ) + " |" for fila in df.itertuples(index=False)]
    return "\n".join([cab, sep, *cuerpo])


def reporte_markdown(res: dict) -> str:
    var = res["varianza"]
    clones = res["clones"]
    col = res["colapso"]
    ev = res["evidencias"]
    lineas = [
        "# Revisión cuantitativa de `data/referencia/`",
        "",
        "Reporte generado con `python scripts/auditar_referencia.py` a partir de las corridas de BehaviorSpace de `v0`.",
        "",
        "## 1. Inventario",
        "",
        f"- Archivos de BehaviorSpace leídos: {', '.join(res['archivos_leidos'])}",
        f"- Archivos omitidos (no son tablas de BehaviorSpace): {', '.join(res['archivos_omitidos']) or 'ninguno'}",
        f"- Corridas totales: **{res['corridas_total']}**",
        f"- Ticks por corrida: {res['ticks_por_corrida']} (tick 0 a 120)",
        "",
        "| Escenario | Corridas | Semillas |",
        "| --- | --- | --- |",
        *[
            f"| {e} | {res['corridas_por_escenario'][e]} | "
            f"{min(s)}..{max(s)} ({len(s)} distintas) |"
            for e, s in res["semillas_por_escenario"].items()
        ],
        "",
        "## 2. Columnas frente al contrato de 17 columnas",
        "",
        f"- Columnas crudas en el archivo ({len(res['columnas_crudas'])}): "
        f"`{'`, `'.join(res['columnas_crudas'])}`",
        f"- Columnas del archivo que NO pasan al contrato: `{'`, `'.join(res['columnas_extra_sin_contrato'])}`",
        f"- Columnas del contrato que NO existen en el archivo: `{'`, `'.join(res['columnas_contrato_ausentes'])}` "
        "(`run_id` y `semilla` salen de `[run number]` y `semilla`).",
        f"- Esquema objetivo ({len(contrato.COLUMNAS_OFICIALES)}): `{'`, `'.join(contrato.COLUMNAS_OFICIALES)}`",
        "",
        "## 3. Variabilidad entre réplicas",
        "",
        _tabla_md(clones),
        "",
        "Desviación estándar entre réplicas (n = réplicas por escenario) en los ticks de auditoría:",
        "",
    ]
    for metrica in ("coca_ilicita", "porc_coop", "legitimidad_prom", "armados_activos",
                    "riqueza_prom", "transiciones_acum"):
        sub = var[var["metrica"] == metrica].pivot(index="escenario", columns="tick", values="std")
        sub = sub.reindex(contrato.ESCENARIOS_VALIDOS)
        sub.columns = [f"std t{t}" for t in sub.columns]
        lineas += [f"**{metrica}**", "", _tabla_md(sub.reset_index()), ""]
    lineas += [
        "La tabla completa (std, mínimo, máximo, IQR y media) está en "
        "`docs/auditoria_150_corridas.csv`, sección `varianza`.",
        "",
        "## 4. Colapso entre escenarios",
        "",
        "`max_abs_dif_medias`: máximo en el tiempo de |media A - media B|. "
        "`max_abs_dif_pareada`: máximo en el tiempo y entre semillas de |A - B| con la misma semilla.",
        "",
        _tabla_md(col[["escenario", "contraparte", "metrica", "n", "max_abs_dif_medias",
                       "max_abs_dif_pareada", "trayectorias_identicas"]]),
        "",
        "## 5. Evidencias puntuales (medias entre réplicas)",
        "",
        _tabla_md(ev),
        "",
    ]
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--directorio", type=Path, default=RAIZ / "data" / "referencia")
    ap.add_argument("--salida-csv", type=Path, default=RAIZ / "docs" / "auditoria_150_corridas.csv")
    ap.add_argument("--salida-md", type=Path, default=RAIZ / "docs" / "auditoria_150_corridas.md")
    ap.add_argument("--sin-escribir", action="store_true", help="solo imprime el resumen")
    args = ap.parse_args(argv)

    res = auditar(args.directorio)
    print(f"Corridas: {res['corridas_total']}  por escenario: {res['corridas_por_escenario']}")
    print(res["clones"].to_string(index=False))
    if not args.sin_escribir:
        args.salida_csv.parent.mkdir(parents=True, exist_ok=True)
        _csv_largo(res).to_csv(args.salida_csv, index=False, float_format="%.10g")
        args.salida_md.write_text(reporte_markdown(res), encoding="utf-8")
        print(f"Escrito: {args.salida_csv} y {args.salida_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
