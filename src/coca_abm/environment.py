"""Entorno espacial: rejilla de parches con una matriz NumPy por variable.

Las matrices tienen forma (alto, ancho) y se indexan [fila, columna], con la fila 0 arriba.
`Rejilla` convierte entre (fila, columna) y las coordenadas (pxcor, pycor) de NetLogo.

Los departamentos salen de data/referencia/departamentos_netlogo_50x50.csv, exportado desde
NetLogo (scripts/exportar_rejilla_netlogo.py), para que Python y NetLogo compartan el mismo
territorio. `rasterizar_departamentos` reproduce la rasterización desde el shapefile, pero no
coincide celda por celda con `gis:apply-coverage` (ver docs/REGISTRO_DE_CAMBIOS.md, C12).

Modos de inicialización:
- "legacy": reproduce v0 con E01 (ningún parche conserva departamento) y E16 (los parches
  fuera de Colombia cuentan como territorio).
- "legacy_sin_e01": departamentos asignados, pero con E16: los 2.500 parches son territorio.
- "corregido": solo los parches de Colombia son territorio; fuera, NaN y SIN_DEPARTAMENTO.
"""

import warnings
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from coca_abm.config import (
    DEPARTAMENTOS_PARCIAL_DEFECTO,
    Parametros,
)

RAIZ = Path(__file__).resolve().parents[2]
REJILLA_NETLOGO = RAIZ / "data" / "referencia" / "departamentos_netlogo_50x50.csv"
SHAPEFILE = RAIZ / "data" / "gis" / "gadm41_COL_1.shp"

MODOS = ("legacy", "legacy_sin_e01", "corregido")
SIN_DEPARTAMENTO = -1
DEPARTAMENTOS_PARCIAL = DEPARTAMENTOS_PARCIAL_DEFECTO

# Valores de setup y setup-patches en NetLogo v0
MULT_VIOLENCIA = {
    "Nariño": 1.8, "Cauca": 1.6, "Putumayo": 1.5, "Norte de Santander": 1.4,
    "Antioquia": 1.2, "Colombia": 1.0,
}
COCA_EXTRA = {
    "Nariño": 0.9, "Cauca": 0.8, "Putumayo": 0.7, "Norte de Santander": 0.6, "Antioquia": 0.5,
}


@dataclass(frozen=True)
class Rejilla:
    """Geometría del mundo de NetLogo: 50 x 50 da pxcor y pycor de -25 a 24."""

    ancho: int = 50
    alto: int = 50

    @property
    def min_pxcor(self) -> int:
        return -(self.ancho // 2)

    @property
    def max_pycor(self) -> int:
        return -(self.alto // 2) + self.alto - 1

    @property
    def forma(self) -> tuple[int, int]:
        return (self.alto, self.ancho)

    def a_celda(self, pxcor, pycor):
        """(pxcor, pycor) -> (fila, columna). Acepta escalares o arreglos."""
        return self.max_pycor - np.asarray(pycor), np.asarray(pxcor) - self.min_pxcor

    def a_patch(self, fila, columna):
        """(fila, columna) -> (pxcor, pycor). Acepta escalares o arreglos."""
        return np.asarray(columna) + self.min_pxcor, self.max_pycor - np.asarray(fila)

    def envolvente(self, limites) -> tuple[float, float, float, float]:
        """Envolvente geográfica (x0, x1, y0, y1) que ocupa el mundo.

        Replica `gis:set-world-envelope`: la extensión del shapefile se amplía en un eje,
        centrada, para conservar la proporción de aspecto del mundo.
        """
        minx, miny, maxx, maxy = limites
        paso = max((maxx - minx) / self.ancho, (maxy - miny) / self.alto)
        cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
        medio_x, medio_y = paso * self.ancho / 2, paso * self.alto / 2
        return cx - medio_x, cx + medio_x, cy - medio_y, cy + medio_y


@dataclass(frozen=True)
class Departamentos:
    """Matriz de códigos (índice en `nombres`, o SIN_DEPARTAMENTO) sobre una rejilla."""

    rejilla: Rejilla
    codigos: np.ndarray
    nombres: tuple[str, ...]

    def mascara(self, *nombres: str) -> np.ndarray:
        indices = [self.nombres.index(n) for n in nombres if n in self.nombres]
        return np.isin(self.codigos, indices)

    def conteo(self) -> dict[str, int]:
        valores, cuentas = np.unique(self.codigos[self.codigos >= 0], return_counts=True)
        return {self.nombres[v]: int(c) for v, c in zip(valores, cuentas)}


def cargar_departamentos_netlogo(ruta: Path = REJILLA_NETLOGO) -> Departamentos:
    """Rejilla de departamentos exportada desde NetLogo (vacío = fuera de Colombia)."""
    df = pd.read_csv(ruta, encoding="utf-8", keep_default_na=False)
    rejilla = Rejilla(ancho=df["pxcor"].nunique(), alto=df["pycor"].nunique())
    nombres = tuple(sorted(n for n in df["departamento"].unique() if n))
    codigos = np.full(rejilla.forma, SIN_DEPARTAMENTO, dtype=np.int16)
    filas, columnas = rejilla.a_celda(df["pxcor"].to_numpy(), df["pycor"].to_numpy())
    codigos[filas, columnas] = [nombres.index(n) if n else SIN_DEPARTAMENTO
                                for n in df["departamento"]]
    return Departamentos(rejilla, codigos, nombres)


REJILLA_V0 = Rejilla()
REJILLA_RESPALDO = Rejilla(41, 41)


def rasterizar_departamentos(shapefile: Path = SHAPEFILE, rejilla: Rejilla = REJILLA_V0,
                             umbral: float = 0.0, campo: str = "NAME_1") -> Departamentos:
    """Rasteriza el shapefile con la envolvente de NetLogo.

    Cada parche toma el departamento que cubre la mayor fracción de su área, si esa fracción
    supera `umbral`. Con umbral 0 incluye los 636 parches de NetLogo y 37 más de borde, y
    coincide en el departamento de 631 de los 636 (ver C12).
    """
    import geopandas as gpd
    from shapely.geometry import box

    deptos = gpd.read_file(shapefile)[[campo, "geometry"]]
    x0, x1, _, y1 = rejilla.envolvente(deptos.total_bounds)
    paso = (x1 - x0) / rejilla.ancho
    filas, columnas = np.indices(rejilla.forma).reshape(2, -1)
    celdas = gpd.GeoDataFrame(
        {"fila": filas, "columna": columnas},
        geometry=[box(x0 + c * paso, y1 - (f + 1) * paso, x0 + (c + 1) * paso, y1 - f * paso)
                  for f, c in zip(filas, columnas)],
        crs=deptos.crs,
    )
    cruce = gpd.overlay(celdas, deptos, how="intersection", keep_geom_type=True)
    with warnings.catch_warnings():
        # Áreas en grados a propósito: NetLogo también trabaja sin proyectar
        warnings.simplefilter("ignore", UserWarning)
        cruce["fraccion"] = cruce.geometry.area / paso**2
    mayor = cruce.sort_values("fraccion", ascending=False).drop_duplicates(["fila", "columna"])
    mayor = mayor[mayor["fraccion"] > umbral]

    nombres = tuple(sorted(deptos[campo].unique()))
    codigos = np.full(rejilla.forma, SIN_DEPARTAMENTO, dtype=np.int16)
    codigos[mayor["fila"], mayor["columna"]] = [nombres.index(n) for n in mayor[campo]]
    return Departamentos(rejilla, codigos, nombres)


def departamentos_respaldo(rejilla: Rejilla = REJILLA_RESPALDO) -> Departamentos:
    """Respaldo rectangular de v0 (C04): todo el mundo es "Colombia"."""
    return Departamentos(rejilla, np.zeros(rejilla.forma, dtype=np.int16), ("Colombia",))


@dataclass
class Entorno:
    """Variables de parche (patches-own de NetLogo) como matrices NumPy."""

    departamentos: Departamentos
    modo: str
    dentro: np.ndarray
    stock_coca: np.ndarray
    stock_cacao: np.ndarray
    capacidad: np.ndarray
    presencia_ilicita: np.ndarray
    economia_alternativa: np.ndarray
    violencia: np.ndarray
    legalizado: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        self.legalizado = np.zeros(self.rejilla.forma, dtype=bool)

    @property
    def rejilla(self) -> Rejilla:
        return self.departamentos.rejilla

    @property
    def departamento(self) -> np.ndarray:
        """Códigos de departamento; en modo legacy (E01) ningún parche lo conserva."""
        if self.modo == "legacy":
            return np.full(self.rejilla.forma, SIN_DEPARTAMENTO, dtype=np.int16)
        return self.departamentos.codigos

    @classmethod
    def crear(cls, params: Parametros, rng: np.random.Generator, modo: str = "corregido",
              departamentos: Departamentos | None = None) -> "Entorno":
        """Inicializa los parches como `setup-patches` de NetLogo v0."""
        if modo not in MODOS:
            raise ValueError(f"Modo desconocido: {modo!r}. Use uno de {MODOS}.")
        if departamentos is None:
            departamentos = cargar_departamentos_netlogo()
        forma = departamentos.rejilla.forma
        codigos = departamentos.codigos

        stock_coca = rng.uniform(0, 0.5, forma)
        stock_cacao = rng.uniform(0, 0.5, forma)
        capacidad = 100.0 + rng.integers(0, 50, forma)
        presencia_ilicita = rng.uniform(0, 0.5, forma)
        economia_alternativa = rng.uniform(0, 1, forma)
        violencia = rng.normal(0.3, params.violencia_sd, forma)

        if modo == "legacy":
            # E01: `if departamento != ""` es falso en todos los parches y E16 deja todo el
            # mundo como territorio.
            dentro = np.ones(forma, dtype=bool)
        else:
            dentro = np.ones(forma, dtype=bool) if modo == "legacy_sin_e01" else codigos >= 0
            nombres = np.array(departamentos.nombres + ("",), dtype=object)[codigos]
            mult = np.vectorize(lambda n: MULT_VIOLENCIA.get(n, 1.0), otypes=[float])(nombres)
            extra = np.vectorize(lambda n: COCA_EXTRA.get(n, 0.0), otypes=[float])(nombres)
            # Bloque `if departamento != ""` de setup-patches, sobre el territorio
            violencia = np.where(dentro, np.clip(violencia * mult, 0, 1), violencia)
            stock_coca = np.where(dentro & (violencia > 0.5), stock_coca + 0.1, stock_coca)
            presencia_ilicita = np.where(dentro, rng.uniform(0, 0.5, forma), presencia_ilicita)
            stock_coca = np.where(dentro, stock_coca + rng.uniform(0, 1, forma) * extra,
                                  stock_coca)
            capacidad = np.where(dentro, 100 + stock_coca * 100, capacidad)

        if modo == "corregido":
            # Corrige E16: fuera de Colombia no hay territorio.
            for matriz in (stock_coca, stock_cacao, capacidad, presencia_ilicita,
                           economia_alternativa, violencia):
                matriz[~dentro] = np.nan

        return cls(departamentos, modo, dentro, stock_coca, stock_cacao, capacidad,
                   presencia_ilicita, economia_alternativa, violencia)

    def celdas_validas(self) -> np.ndarray:
        """Celdas (fila, columna) donde se pueden ubicar agentes."""
        return np.argwhere(self.dentro)

    def promedio(self, variable: str) -> float:
        """Media de una variable sobre el territorio (decisión D-02 en el modo corregido)."""
        return float(np.mean(getattr(self, variable)[self.dentro]))

    def mascara_departamentos(self, *nombres: str) -> np.ndarray:
        """Parches de los departamentos dados; vacía en modo legacy (E01)."""
        if self.modo == "legacy":
            return np.zeros(self.rejilla.forma, dtype=bool)
        return self.departamentos.mascara(*nombres)

    def legalizar(self, *nombres: str) -> int:
        """Marca como legalizados los parches de los departamentos; devuelve cuántos."""
        mascara = self.mascara_departamentos(*nombres)
        self.legalizado |= mascara
        return int(mascara.sum())
