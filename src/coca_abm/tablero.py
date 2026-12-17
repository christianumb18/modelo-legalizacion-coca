"""Lógica de la aplicación web: corridas, intervalos de confianza y mapas por tick.

No depende de Streamlit, para poder probarla con pytest. La interfaz está en `app/app.py`.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from coca_abm.config import ESCENARIOS, Parametros
from coca_abm.cooperative import (
    GestorCoalicionesNetLogo,
    GestorCoalicionesShapley,
    ParametrosShapley,
)
from coca_abm.model import ModeloCoca

# Indicador del contrato -> (título, unidad)
INDICADORES: dict[str, tuple[str, str]] = {
    "coca_ilicita": ("Coca ilícita", "parcelas"),
    "coca_legal": ("Coca legal", "parcelas"),
    "porc_coop": ("Cooperación", "% de campesinos"),
    "armados_activos": ("Grupos armados activos", "agentes"),
    "riqueza_prom": ("Riqueza promedio", "unidades del modelo"),
    "grievance_prom": ("Agravio promedio", "índice"),
    "legitimidad_prom": ("Legitimidad promedio", "índice 0–1"),
    "transiciones_acum": ("Transiciones a lo legal (acumuladas)", "campesinos"),
    "violencia_prom": ("Violencia promedio", "índice 0–1"),
    "presencia_ilicita_prom": ("Presencia ilícita promedio", "índice 0–1"),
    "tamano_coalicion_prom": ("Tamaño medio de coalición", "campesinos"),
}

# En v2 las áreas salen en hectáreas (D-03), la riqueza en miles de COP y el agravio en [-1, 1] (C27).
UNIDADES_V2: dict[str, str] = {
    "coca_ilicita": "hectáreas",
    "coca_legal": "hectáreas",
    "riqueza_prom": "miles de COP por hogar",
    "grievance_prom": "índice −1 a 1",
}

# Patrones de trazo Plotly diferenciados por escenario (WCAG 2.2 criterio 1.4.1 / impresión B&N).
PATRONES_ESCENARIO: dict[str, str] = {
    "base": "solid",
    "parcial": "dot",
    "total-mala": "dash",
    "total-buena": "dashdot",
    "total-realista": "longdash",
}


def indicadores(modo: str) -> dict[str, tuple[str, str]]:
    """Título y unidad de cada indicador según la versión del modelo."""
    if modo != "v2":
        return INDICADORES
    return {k: (titulo, UNIDADES_V2.get(k, unidad)) for k, (titulo, unidad) in INDICADORES.items()}


# "version": lo que usa cada versión por defecto (v2: Shapley; legacy y v1: sin coaliciones).
COALICIONES = ("version", "ninguna", "netlogo", "shapley")
NOMBRES_COALICIONES = {
    "version": "Según la versión (v2: Shapley)",
    "ninguna": "Sin coaliciones",
    "netlogo": "Réplica de NetLogo",
    "shapley": "Shapley (v2)",
}

# Estado de la coca en cada parche, para el mapa
FUERA, SIN_COCA, COCA_ILICITA, COCA_LEGAL = range(4)
NOMBRES_ESTADO = {
    FUERA: "Fuera de Colombia",
    SIN_COCA: "Sin coca (stock ≤ 0,7)",
    COCA_ILICITA: "Coca ilícita",
    COCA_LEGAL: "Coca legal",
}
UMBRAL_COCA = 0.7  # `stock_coca > 0.7`, igual que los indicadores de área


@dataclass(frozen=True)
class Configuracion:
    """Todo lo que el usuario elige en la aplicación."""

    params: Parametros
    modo: str = "v1"
    coaliciones: str = "version"
    shapley: ParametrosShapley = field(default_factory=ParametrosShapley)

    def __post_init__(self) -> None:
        if self.coaliciones not in COALICIONES:
            raise ValueError(f"Coaliciones desconocidas: {self.coaliciones!r}.")

    def modelo(self, escenario: str | None = None, semilla: int | None = None) -> ModeloCoca:
        params = self.params
        if escenario is not None:
            params = replace(params, escenario=escenario)
        if semilla is not None:
            params = replace(params, semilla=semilla)
        coaliciones = self.coaliciones
        if coaliciones == "version":
            coaliciones = "shapley" if self.modo == "v2" else "ninguna"
        gestor = {
            "ninguna": None,
            "netlogo": GestorCoalicionesNetLogo(),
            "shapley": GestorCoalicionesShapley(self.shapley),
        }[coaliciones]
        return ModeloCoca(params=params, modo=self.modo, gestor_coaliciones=gestor)


def _correr_una(config: Configuracion, escenario: str, semilla: int) -> pd.DataFrame:
    return config.modelo(escenario, semilla).ejecutar(validar_salida=False)


def correr_lote(
    config: Configuracion,
    escenarios: Sequence[str] = ESCENARIOS,
    semillas: Sequence[int] = (1000,),
    progreso: Callable[[float, str], None] | None = None,
    procesos: int = 1,
) -> pd.DataFrame:
    """Corre cada escenario con cada semilla y devuelve las filas del contrato juntas.

    Con `procesos` > 1 reparte las corridas entre varios procesos; el resultado es el mismo
    porque cada corrida tiene su propia semilla.
    """
    tareas = [(e, s) for e in escenarios for s in semillas]
    resultados: dict[tuple[str, int], pd.DataFrame] = {}
    if progreso:
        progreso(0.0, "Iniciando")
    if procesos > 1 and len(tareas) > 1:
        with ProcessPoolExecutor(max_workers=min(procesos, len(tareas))) as ejecutor:
            futuros = {ejecutor.submit(_correr_una, config, e, s): (e, s) for e, s in tareas}
            for k, futuro in enumerate(as_completed(futuros), start=1):
                e, s = futuros[futuro]
                resultados[(e, s)] = futuro.result()
                if progreso:
                    progreso(k / len(tareas), f"{e}, semilla {s}")
    else:
        for k, (e, s) in enumerate(tareas, start=1):
            resultados[(e, s)] = _correr_una(config, e, s)
            if progreso:
                progreso(k / len(tareas), f"{e}, semilla {s}")
    return pd.concat([resultados[t] for t in tareas], ignore_index=True)


# --------------------------------------------------------------------------------------
# Resultados guardados y despliegue
# --------------------------------------------------------------------------------------
# Lotes que la app trae ya corridos: configuración por defecto de cada versión, los 5
# escenarios y las 5 semillas que la app muestra al abrir. En la nube cada corrida tarda
# varios segundos; así la primera vista carga al instante.
SEMILLAS_PRECALCULADAS = tuple(range(1000, 1005))
MODOS_PRECALCULADOS = ("v1", "v2", "legacy")


def llave_lote(config: Configuracion, escenarios: Sequence[str], semillas: Sequence[int]) -> str:
    """Identifica un lote. Escenario y semilla de `params` no cuentan: cada corrida los fija."""
    normal = replace(config, params=replace(config.params, escenario=ESCENARIOS[0], semilla=0))
    # Parametros no es inmutable (no sirve como llave de diccionario); su repr sí es estable.
    return repr((normal, tuple(escenarios), tuple(int(s) for s in semillas)))


def buscar_lote(
    guardados: dict[str, pd.DataFrame],
    config: Configuracion,
    escenarios: Sequence[str],
    semillas: Sequence[int],
) -> pd.DataFrame | None:
    """Lote ya corrido, o el subconjunto de uno con todos los escenarios y las mismas semillas."""
    if (df := guardados.get(llave_lote(config, escenarios, semillas))) is not None:
        return df.copy()
    completo = guardados.get(llave_lote(config, ESCENARIOS, semillas))
    if completo is None or not set(escenarios) <= set(ESCENARIOS):
        return None
    partes = [completo[completo["escenario"] == e] for e in escenarios]
    return pd.concat(partes, ignore_index=True)


def configuracion_por_defecto(modo: str) -> Configuracion:
    """La configuración con la que abre la app (los valores iniciales de la barra lateral)."""
    return Configuracion(Parametros(), modo=modo)


def ruta_precalculado(carpeta: str | Path, modo: str) -> Path:
    return Path(carpeta) / f"lote_{modo}.csv.gz"


def cargar_precalculados(carpeta: str | Path) -> dict[str, pd.DataFrame]:
    """Lee los lotes guardados por `scripts/precalcular_app.py`; omite los que no existan."""
    guardados = {}
    for modo in MODOS_PRECALCULADOS:
        ruta = ruta_precalculado(carpeta, modo)
        if ruta.exists():
            llave = llave_lote(configuracion_por_defecto(modo), ESCENARIOS, SEMILLAS_PRECALCULADAS)
            guardados[llave] = pd.read_csv(ruta)
    return guardados


def procesos_disponibles(maximo: int = 8) -> int:
    """Procesos para correr en paralelo sin pedir más CPU de la que el contenedor tiene.

    En la nube `os.cpu_count()` devuelve los núcleos de la máquina, no los asignados. Se usa,
    en orden: la variable `COCA_PROCESOS`, el límite de CPU del cgroup y los núcleos visibles.
    """
    if valor := os.environ.get("COCA_PROCESOS"):
        return max(1, int(valor))
    nucleos = os.cpu_count() or 1
    if hasattr(os, "sched_getaffinity"):
        nucleos = len(os.sched_getaffinity(0))
    try:
        with open("/sys/fs/cgroup/cpu.max", encoding="ascii") as f:
            cuota, periodo = f.read().split()
        if cuota != "max":
            nucleos = min(nucleos, max(1, int(int(cuota) / int(periodo))))
    except (OSError, ValueError):
        pass
    return max(1, min(nucleos, maximo))


_SUPERINDICES = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def formatear(valor: float, decimales: int = 1) -> str:
    """Número en formato español: 12.345,6; cifras de un millón o más como −9,87 × 10⁹."""
    if not np.isfinite(valor):
        return "—"
    if abs(valor) >= 1e6:
        exponente = int(np.floor(np.log10(abs(valor))))
        mantisa = f"{valor / 10 ** exponente:.2f}".replace(".", ",")
        return f"{mantisa} × 10{str(exponente).translate(_SUPERINDICES)}".replace("-", "−")
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def resumen(df: pd.DataFrame, indicador: str, confianza: float = 0.95) -> pd.DataFrame:
    """Media e intervalo de confianza (t de Student) por escenario y tick."""
    g = df.groupby(["escenario", "tick"])[indicador]
    tabla = g.agg(media="mean", desviacion="std", n="count").reset_index()
    t = stats.t.ppf((1 + confianza) / 2, np.maximum(tabla["n"] - 1, 1))
    margen = np.where(tabla["n"] > 1, t * tabla["desviacion"] / np.sqrt(tabla["n"]), 0.0)
    tabla["inferior"] = tabla["media"] - margen
    tabla["superior"] = tabla["media"] + margen
    return tabla.drop(columns="desviacion")


@dataclass
class CorridaConMapas:
    datos: pd.DataFrame
    estado: np.ndarray  # (ticks, alto, ancho) con FUERA, SIN_COCA, COCA_ILICITA o COCA_LEGAL
    violencia: np.ndarray  # (ticks, alto, ancho), NaN fuera del territorio
    presencia_ilicita: np.ndarray
    campesinos_ilicitos: np.ndarray  # (ticks, alto, ancho) conteo de campesinos con coca ilícita


def _estado_parches(modelo: ModeloCoca) -> np.ndarray:
    ent = modelo.entorno
    estado = np.full(ent.rejilla.forma, FUERA, dtype=np.int8)
    dentro = ent.dentro
    con_coca = dentro & (np.nan_to_num(ent.stock_coca) > UMBRAL_COCA)
    estado[dentro] = SIN_COCA
    if modelo.modo == "v2":
        # En v2 la zona legalizada solo habilita: cada parche mezcla coca legal e ilícita según
        # lo que decidan sus campesinos (C28). Se pinta con lo que predomina, como en los indicadores.
        legal = ent.legalizado & (modelo.fraccion_coca_legal_parche >= 0.5)
    else:
        legal = ent.legalizado
    estado[con_coca & ~legal] = COCA_ILICITA
    estado[con_coca & legal] = COCA_LEGAL
    return estado


def _ilicitos_por_parche(modelo: ModeloCoca) -> np.ndarray:
    conteo = np.zeros(modelo.entorno.rejilla.forma, dtype=np.int16)
    for c in modelo.campesinos:
        if c.estado == "coca_ilicita":
            conteo[c.fila, c.columna] += 1
    return conteo


def correr_con_mapas(config: Configuracion) -> CorridaConMapas:
    """Una corrida guardando el estado espacial en cada tick, para el mapa animado."""
    modelo = config.modelo()
    filas, estado, violencia, presencia, ilicitos = [], [], [], [], []

    def registrar() -> None:
        filas.append(modelo.fila_contrato())
        estado.append(_estado_parches(modelo))
        dentro = modelo.entorno.dentro
        violencia.append(np.where(dentro, modelo.entorno.violencia, np.nan).astype(np.float32))
        presencia.append(
            np.where(dentro, modelo.entorno.presencia_ilicita, np.nan).astype(np.float32))
        ilicitos.append(_ilicitos_por_parche(modelo))

    registrar()
    while modelo.ticks < modelo.params_efectivos.horizonte_ticks:
        modelo.step()
        registrar()
    return CorridaConMapas(pd.DataFrame(filas), np.stack(estado), np.stack(violencia),
                           np.stack(presencia), np.stack(ilicitos))
