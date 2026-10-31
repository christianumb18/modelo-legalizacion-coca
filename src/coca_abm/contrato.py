"""Contrato de datos entre NetLogo y Python (ver docs/CONTRATO_INTERFAZ.md).

Define, en un solo lugar, el esquema de salida de 17 columnas, las semillas comunes,
los escenarios válidos y los umbrales de paridad. También ofrece un adaptador desde la
tabla de BehaviorSpace y un validador, para que NetLogo v1, Python v1 y Python v2
produzcan archivos con exactamente el mismo formato.

Los nombres de las columnas se toman de las 13 columnas que ya escribe `append-csv` en
`netlogo/Legalizacion_Coca_Colombia_v0.nlogo`. Las 4 columnas nuevas reutilizan lo que el
repositorio ya tenía (`semilla`, `[run number]`) y agregan `version_modelo` y
`tamano_coalicion_prom` (nombre de la variable global `tamano_coalicion_promedio`).
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from coca_abm.config import ESCENARIOS

# --------------------------------------------------------------------------------------
# Constantes experimentales
# --------------------------------------------------------------------------------------
ESCENARIOS_VALIDOS: tuple[str, ...] = ESCENARIOS
COMMON_SEEDS: list[int] = list(range(1000, 1050))
"""50 semillas comunes (Common Random Numbers) para cada escenario y cada versión."""

TICKS_POR_CORRIDA = 121  # ticks 0..120 (120 pasos más el estado inicial)
TICKS_DE_CONTROL: tuple[int, ...] = (24, 60, 100, 120)
VERSIONES_VALIDAS: tuple[str, ...] = ("v0", "v1", "v2")
CORRIDAS_POR_VERSION = len(ESCENARIOS_VALIDOS) * len(COMMON_SEEDS)  # 250

# Umbrales de paridad NetLogo v1 vs Python v1 (sección 3 del contrato)
NMAE_MAXIMO = 0.10
TOST_MARGEN_RELATIVO = 0.05  # margen de equivalencia = ±5 % de la escala del indicador
TOST_ALFA = 0.05
KS_ALFA = 0.05  # no se debe rechazar "misma distribución" (p >= KS_ALFA)


@dataclass(frozen=True)
class Columna:
    nombre: str
    tipo: str  # "int" | "str" | "float"
    minimo: float | None = None
    maximo: float | None = None
    escala: float | None = None  # escala teórica para normalizar el error (None = empírica)
    origen_netlogo: str = ""  # variable/metric de NetLogo de la que se obtiene


COLUMNAS: tuple[Columna, ...] = (
    Columna("version_modelo", "str", origen_netlogo="(constante de la corrida: v0, v1, v2)"),
    Columna("escenario", "str", origen_netlogo="escenario"),
    Columna("run_id", "int", minimo=1, origen_netlogo="[run number] (BehaviorSpace)"),
    Columna("semilla", "int", minimo=0, origen_netlogo="semilla (slider, C03)"),
    Columna("tick", "int", minimo=0, maximo=TICKS_POR_CORRIDA - 1, origen_netlogo="[step]"),
    Columna("coca_ilicita", "float", 0, None, 2500.0, "total_coca_ilicita_area"),
    Columna("coca_legal", "float", 0, None, 2500.0, "total_coca_legal_area"),
    Columna("coca_total", "float", 0, None, 2500.0, "total_coca_area"),
    Columna("porc_coop", "float", 0, 100, 100.0, "porcentaje_coop"),
    Columna("legitimidad_prom", "float", 0, 1, 1.0, "legitimidad_promedio"),
    Columna("grievance_prom", "float", None, None, None, "grievance_promedio"),
    Columna("armados_activos", "int", 0, None, 500.0, "num-armados-activos"),
    Columna("riqueza_prom", "float", None, None, None, "riqueza_promedio"),
    Columna("transiciones_acum", "int", 0, None, None, "transiciones_acumuladas"),
    Columna("violencia_prom", "float", 0, 1, 1.0, "mean [violencia_level] of patches"),
    Columna("presencia_ilicita_prom", "float", 0, 1, 1.0, "mean [presencia_ilicita] of patches"),
    Columna("tamano_coalicion_prom", "float", 0, None, 12.0, "tamano_coalicion_promedio"),
)

COLUMNAS_OFICIALES: tuple[str, ...] = tuple(c.nombre for c in COLUMNAS)
COLUMNAS_BASE_NETLOGO: tuple[str, ...] = (
    "tick", "escenario", "coca_ilicita", "porc_coop", "legitimidad_prom", "grievance_prom",
    "armados_activos", "coca_total", "coca_legal", "riqueza_prom", "transiciones_acum",
    "violencia_prom", "presencia_ilicita_prom",
)  # encabezado de append-csv en v0 (13 columnas)
COLUMNAS_NUEVAS: tuple[str, ...] = tuple(
    c for c in COLUMNAS_OFICIALES if c not in COLUMNAS_BASE_NETLOGO
)  # run_id, semilla, version_modelo, tamano_coalicion_prom

# Nombres de la tabla de BehaviorSpace de v0 -> nombres del contrato
MAPA_BEHAVIORSPACE: dict[str, str] = {
    "[run number]": "run_id",
    "escenario": "escenario",
    "semilla": "semilla",
    "[step]": "tick",
    "total_coca_ilicita_area": "coca_ilicita",
    "total_coca_legal_area": "coca_legal",
    "total_coca_area": "coca_total",
    "porcentaje_coop": "porc_coop",
    "legitimidad_promedio": "legitimidad_prom",
    "grievance_promedio": "grievance_prom",
    "num-armados-activos": "armados_activos",
    "riqueza_promedio": "riqueza_prom",
    "transiciones_acumuladas": "transiciones_acum",
    "mean [violencia_level] of patches": "violencia_prom",
    "mean [presencia_ilicita] of patches": "presencia_ilicita_prom",
}
COLUMNAS_BEHAVIORSPACE_SIN_CONTRATO: tuple[str, ...] = ("exportar_imagenes?", "erradicaciones_tick")

# En NetLogo v1 los promedios se calculan solo sobre los parches de Colombia (D-02) y se
# registran con estos nombres, que reemplazan a las métricas `mean [...] of patches` de v0.
ALIAS_BEHAVIORSPACE_V1: dict[str, str] = {
    "violencia_promedio": "mean [violencia_level] of patches",
    "presencia_ilicita_promedio": "mean [presencia_ilicita] of patches",
}


class ContratoError(ValueError):
    """El archivo o DataFrame no cumple el contrato de interfaz."""


# --------------------------------------------------------------------------------------
# Adaptador y validador
# --------------------------------------------------------------------------------------
def desde_behaviorspace(df: pd.DataFrame, version_modelo: str = "v0") -> pd.DataFrame:
    """Convierte una tabla de BehaviorSpace de v0 o v1 al esquema oficial de 17 columnas.

    Acepta los nombres de métrica de v1 (`ALIAS_BEHAVIORSPACE_V1`). Si la tabla no trae
    `tamano_coalicion_promedio`, `tamano_coalicion_prom` vale 0.0: en v0 y v1
    `formar-coaliciones` nunca se invoca (E06).
    """
    df = df.rename(columns={a: o for a, o in ALIAS_BEHAVIORSPACE_V1.items() if a in df.columns})
    faltantes = [c for c in MAPA_BEHAVIORSPACE if c not in df.columns]
    if faltantes:
        raise ContratoError(f"Faltan columnas de BehaviorSpace: {faltantes}")
    salida = df[list(MAPA_BEHAVIORSPACE)].rename(columns=MAPA_BEHAVIORSPACE).copy()
    salida.insert(0, "version_modelo", version_modelo)
    salida["tamano_coalicion_prom"] = (
        df["tamano_coalicion_promedio"].astype(float)
        if "tamano_coalicion_promedio" in df.columns
        else 0.0
    )
    return salida[list(COLUMNAS_OFICIALES)]


def errores_de_esquema(df: pd.DataFrame) -> list[str]:
    """Devuelve la lista de incumplimientos del contrato (vacía si todo está bien)."""
    errores: list[str] = []
    columnas = tuple(df.columns)
    if columnas != COLUMNAS_OFICIALES:
        errores.append(f"Columnas (u orden) distintas del contrato: {columnas}")
        return errores
    if df.isna().any().any():
        errores.append("Hay valores faltantes (NaN).")
    for col in COLUMNAS:
        serie = df[col.nombre]
        if col.tipo == "int":
            if not (pd.api.types.is_integer_dtype(serie) or (serie.dropna() % 1 == 0).all()):
                errores.append(f"{col.nombre}: debe ser entero.")
        elif col.tipo == "float":
            if not pd.api.types.is_numeric_dtype(serie):
                errores.append(f"{col.nombre}: debe ser numérico.")
        elif col.tipo == "str" and not serie.map(lambda v: isinstance(v, str)).all():
            errores.append(f"{col.nombre}: debe ser texto.")
        if col.tipo != "str" and pd.api.types.is_numeric_dtype(serie):
            if col.minimo is not None and (serie < col.minimo).any():
                errores.append(f"{col.nombre}: valores por debajo de {col.minimo}.")
            if col.maximo is not None and (serie > col.maximo).any():
                errores.append(f"{col.nombre}: valores por encima de {col.maximo}.")
    if not df["escenario"].isin(ESCENARIOS_VALIDOS).all():
        errores.append(f"escenario fuera de {ESCENARIOS_VALIDOS}.")
    if not df["version_modelo"].isin(VERSIONES_VALIDAS).all():
        errores.append(f"version_modelo fuera de {VERSIONES_VALIDAS}.")
    return errores


def errores_de_estructura(df: pd.DataFrame) -> list[str]:
    """Verifica 121 ticks consecutivos por corrida y una sola semilla/escenario por run_id."""
    errores: list[str] = []
    for run_id, g in df.groupby("run_id"):
        if list(g["tick"]) != list(range(TICKS_POR_CORRIDA)):
            errores.append(f"run_id={run_id}: los ticks no son 0..{TICKS_POR_CORRIDA - 1}.")
        if g["escenario"].nunique() != 1 or g["semilla"].nunique() != 1:
            errores.append(f"run_id={run_id}: escenario o semilla no constantes.")
    return errores


def errores_de_invariantes(df: pd.DataFrame) -> list[str]:
    """Invariantes que deben cumplir v1 y v2 (v0 los viola a propósito: E19, E17).

    - `coca_total == coca_ilicita + coca_legal` (ambos son conteos de parcelas con
      stock_coca > 0.7; en v0 `coca_total` es la suma de stocks, ver E19).
    """
    errores: list[str] = []
    nuevas = df[df["version_modelo"] != "v0"]
    if not nuevas.empty:
        desvio = (nuevas["coca_total"] - nuevas["coca_ilicita"] - nuevas["coca_legal"]).abs()
        if (desvio > 1e-9).any():
            errores.append("coca_total != coca_ilicita + coca_legal (solo exigible en v1/v2).")
    return errores


def validar(df: pd.DataFrame, estructura: bool = True) -> None:
    """Lanza ContratoError si `df` incumple el esquema (y, opcionalmente, la estructura)."""
    errores = errores_de_esquema(df)
    if not errores:
        errores += errores_de_invariantes(df)
    if estructura and not errores:
        errores += errores_de_estructura(df)
    if errores:
        raise ContratoError("; ".join(errores))


def validar_cobertura_oficial(df: pd.DataFrame, version_modelo: str) -> None:
    """Exige las 250 corridas oficiales: 5 escenarios x semillas 1000..1049."""
    sub = df[df["version_modelo"] == version_modelo]
    corridas = sub.drop_duplicates(["escenario", "semilla"])
    esperadas = {(e, s) for e in ESCENARIOS_VALIDOS for s in COMMON_SEEDS}
    obtenidas = set(zip(corridas["escenario"], corridas["semilla"]))
    if obtenidas != esperadas:
        raise ContratoError(
            f"Cobertura oficial incompleta para {version_modelo}: "
            f"faltan {len(esperadas - obtenidas)}, sobran {len(obtenidas - esperadas)}."
        )
