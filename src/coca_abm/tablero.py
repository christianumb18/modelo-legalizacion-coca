"""Lógica de la aplicación web: corridas, intervalos de confianza y mapas por tick.

No depende de Streamlit, para poder probarla con pytest. La interfaz está en `app/app.py`.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from coca_abm import contrato
from coca_abm.config import (
    DEPARTAMENTOS_COLOMBIA,
    DEPARTAMENTOS_PARCIAL_DEFECTO,
    ESCENARIOS,
    HA_POR_PARCELA,
    PARCELAS_REFERENCIA_V1_TICK24,
    Parametros,
    catalogo_departamentos,
    validar_departamentos_parcial,
)
from coca_abm.cooperative import (
    GestorCoalicionesNetLogo,
    GestorCoalicionesShapley,
    ParametrosShapley,
)
from coca_abm.model import MODOS_MODELO, ModeloCoca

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

TEMAS_VALIDOS: tuple[str, ...] = ("claro", "oscuro")

# Fuente única de verdad de tokens visuales para Modo Claro y Modo Oscuro (WCAG 2.2 AA).
TEMAS_UI: dict[str, dict[str, str]] = {
    "claro": {
        "fondo_app": "#FFFFFF",
        "fondo_gradiente_hero": "#F4F7FA",
        "fondo_sidebar": "#F4F7FA",
        "fondo_tarjeta": "#FFFFFF",
        "fondo_elevado": "#F8FAFC",
        "borde": "#DCE4EE",
        "borde_suave": "#E2E8F0",
        "borde_interactivo": "#64748B",
        "texto_primario": "#0F172A",
        "texto_secundario": "#334155",
        "texto_sutil": "#475569",
        "primario": "#1B4965",
        "primario_hover": "#133A52",
        "texto_sobre_primario": "#FFFFFF",
        "acento_texto": "#1B4965",
        "chip_bg": "#EEF3F8",
        "chip_borde": "#94A3B8",
        "chip_texto": "#1E293B",
        "chip_primario_bg": "#E0EDF5",
        "chip_primario_borde": "#6396B8",
        "chip_primario_texto": "#133A52",
        "chip_ok_bg": "#E6F4EA",
        "chip_ok_borde": "#5B9E71",
        "chip_ok_texto": "#14532D",
        "chip_warn_bg": "#FEF3C7",
        "chip_warn_borde": "#D97706",
        "chip_warn_texto": "#78350F",
        "info_bg": "#EFF6FF",
        "info_borde": "#3B82F6",
        "info_texto": "#1E3A8A",
        "aviso_bg": "#FFFBEB",
        "aviso_borde": "#D97706",
        "aviso_texto": "#78350F",
        "exito_bg": "#F0FDF4",
        "exito_borde": "#16A34A",
        "exito_texto": "#14532D",
        "error_bg": "#FEF2F2",
        "error_borde": "#DC2626",
        "error_texto": "#7F1D1D",
        "plot_bg": "#FFFFFF",
        "paper_bg": "rgba(0,0,0,0)",
        "grid_color": "#E2E8F0",
        "axis_color": "#64748B",
        "hover_bg": "#FFFFFF",
        "hover_border": "#64748B",
        "hover_text": "#0F172A",
        "hito_line": "#64748B",
        "hito_text": "#475569",
    },
    "oscuro": {
        "fondo_app": "#0F172A",
        "fondo_gradiente_hero": "#162238",
        "fondo_sidebar": "#111827",
        "fondo_tarjeta": "#1E293B",
        "fondo_elevado": "#263449",
        "borde": "#334155",
        "borde_suave": "#293548",
        "borde_interactivo": "#64748B",
        "texto_primario": "#F1F5F9",
        "texto_secundario": "#CBD5E1",
        "texto_sutil": "#94A3B8",
        "primario": "#2563EB",
        "primario_hover": "#3B82F6",
        "texto_sobre_primario": "#FFFFFF",
        "acento_texto": "#7DD3FC",
        "chip_bg": "#263449",
        "chip_borde": "#64748B",
        "chip_texto": "#F1F5F9",
        "chip_primario_bg": "#172E4D",
        "chip_primario_borde": "#60A5FA",
        "chip_primario_texto": "#E0F2FE",
        "chip_ok_bg": "#133223",
        "chip_ok_borde": "#4ADE80",
        "chip_ok_texto": "#DCFCE7",
        "chip_warn_bg": "#3A280F",
        "chip_warn_borde": "#FBBF24",
        "chip_warn_texto": "#FEF3C7",
        "info_bg": "#172554",
        "info_borde": "#60A5FA",
        "info_texto": "#DBEAFE",
        "aviso_bg": "#3A280F",
        "aviso_borde": "#FBBF24",
        "aviso_texto": "#FEF3C7",
        "exito_bg": "#133223",
        "exito_borde": "#4ADE80",
        "exito_texto": "#DCFCE7",
        "error_bg": "#3F171D",
        "error_borde": "#F87171",
        "error_texto": "#FEE2E2",
        "plot_bg": "#1E293B",
        "paper_bg": "rgba(0,0,0,0)",
        "grid_color": "#334155",
        "axis_color": "#64748B",
        "hover_bg": "#0F172A",
        "hover_border": "#64748B",
        "hover_text": "#F1F5F9",
        "hito_line": "#94A3B8",
        "hito_text": "#CBD5E1",
    },
}

COLORES_ESCENARIO_TEMA: dict[str, dict[str, str]] = {
    "claro": {
        "base": "#6b7280",
        "parcial": "#d97706",
        "total-mala": "#dc2626",
        "total-buena": "#16a34a",
        "total-realista": "#2563eb",
    },
    "oscuro": {
        "base": "#9ca3af",
        "parcial": "#fbbf24",
        "total-mala": "#f87171",
        "total-buena": "#4ade80",
        "total-realista": "#60a5fa",
    },
}


def obtener_tema_ui(tema: str = "claro") -> dict[str, str]:
    """Devuelve el diccionario de tokens del tema visual solicitado (`'claro'` u `'oscuro'`)."""
    if tema not in TEMAS_UI:
        raise ValueError(f"Tema desconocido: {tema!r}. Use uno de {TEMAS_VALIDOS}.")
    return TEMAS_UI[tema]


def colores_escenario_tema(tema: str = "claro") -> dict[str, str]:
    """Paleta cromática de los 5 escenarios con contraste >= 3:1 en el tema indicado."""
    if tema not in COLORES_ESCENARIO_TEMA:
        raise ValueError(f"Tema desconocido: {tema!r}. Use uno de {TEMAS_VALIDOS}.")
    return COLORES_ESCENARIO_TEMA[tema]


def luminancia_relativa(hex_color: str) -> float:
    """Luminancia relativa sRGB según W3C WCAG 2.2 (0.0 negro .. 1.0 blanco)."""
    limpio = hex_color.strip().lstrip("#")
    if len(limpio) != 6:
        raise ValueError(f"Color hexadecimal inválido (se esperaba #RRGGBB): {hex_color!r}.")
    canales = []
    for pos in (0, 2, 4):
        c = int(limpio[pos : pos + 2], 16) / 255.0
        canales.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * canales[0] + 0.7152 * canales[1] + 0.0722 * canales[2]


def ratio_contraste_wcag(color_a: str, color_b: str) -> float:
    """Ratio de contraste WCAG 2.2 `(L_claro + 0.05) / (L_oscuro + 0.05)` entre dos colores `#RRGGBB`."""
    l1, l2 = sorted((luminancia_relativa(color_a), luminancia_relativa(color_b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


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
# Paleta segura para daltonismo (Okabe-Ito, WCAG 2.2 criterio 1.4.1), adaptada por tema.
PALETA_ESTADO_MAPA: dict[int, str] = {
    FUERA: "#e5e7eb",
    SIN_COCA: "#f5f5dc",
    COCA_ILICITA: "#d55e00",
    COCA_LEGAL: "#0072b2",
}
PALETA_ESTADO_MAPA_TEMA: dict[str, dict[int, str]] = {
    "claro": PALETA_ESTADO_MAPA,
    "oscuro": {
        FUERA: "#1e293b",
        SIN_COCA: "#64748b",
        COCA_ILICITA: "#fb923c",
        COCA_LEGAL: "#38bdf8",
    },
}


def paleta_estado_mapa_tema(tema: str = "claro") -> dict[int, str]:
    """Colores discretos Okabe-Ito de la capa «Estado de la coca» para el tema activo."""
    if tema not in PALETA_ESTADO_MAPA_TEMA:
        raise ValueError(f"Tema desconocido: {tema!r}. Use uno de {TEMAS_VALIDOS}.")
    return PALETA_ESTADO_MAPA_TEMA[tema]


UMBRAL_COCA = 0.7  # `stock_coca > 0.7`, igual que los indicadores de área


def limites_banda_visual(indicador: str, modo: str) -> tuple[float | None, float | None]:
    """Límites físicos `(mínimo, máximo)` para recortar solo la banda gráfica IC 95 %."""
    if indicador in (
        "coca_ilicita",
        "coca_legal",
        "coca_total",
        "armados_activos",
        "transiciones_acum",
        "tamano_coalicion_prom",
    ):
        return (0.0, None)
    if indicador == "porc_coop":
        return (0.0, 100.0)
    if indicador in ("legitimidad_prom", "violencia_prom", "presencia_ilicita_prom"):
        return (0.0, 1.0)
    if indicador == "grievance_prom" and modo == "v2":
        return (-1.0, 1.0)
    if indicador == "riqueza_prom" and modo == "v2":
        return (0.0, None)
    return (None, None)


def mecanismo_coaliciones_efectivo(config: Configuracion) -> str:
    """Resuelve `'version'` al mecanismo real que ejecutará `ModeloCoca`."""
    if config.coaliciones == "version":
        return "shapley" if config.modo == "v2" else "ninguna"
    return config.coaliciones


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


def _correr_una(
    config: Configuracion, escenario: str, semilla: int, run_id: int = 1
) -> pd.DataFrame:
    return config.modelo(escenario, semilla).ejecutar(run_id=run_id, validar_salida=False)


def renumerar_run_ids(df: pd.DataFrame) -> pd.DataFrame:
    """Asigna `run_id` consecutivo (1..N) a cada par único `(escenario, semilla)`."""
    salida = df.copy()
    if not {"escenario", "semilla", "run_id"} <= set(salida.columns) or salida.empty:
        return salida
    pares = list(dict.fromkeys(zip(salida["escenario"], salida["semilla"])))
    mapa = {par: idx for idx, par in enumerate(pares, start=1)}
    salida["run_id"] = [
        mapa[(e, s)] for e, s in zip(salida["escenario"], salida["semilla"])
    ]
    return salida


def serializar_csv(df: pd.DataFrame) -> bytes:
    """Exporta un DataFrame del contrato en UTF-8 con BOM (compatible Excel y pandas)."""
    limpio = renumerar_run_ids(df)
    if set(contrato.COLUMNAS_OFICIALES) <= set(limpio.columns):
        limpio = limpio[list(contrato.COLUMNAS_OFICIALES)]
    return limpio.to_csv(index=False).encode("utf-8-sig")


def correr_lote(
    config: Configuracion,
    escenarios: Sequence[str] = ESCENARIOS,
    semillas: Sequence[int] = (1000,),
    progreso: Callable[[float, str], None] | None = None,
    procesos: int = 1,
) -> pd.DataFrame:
    """Corre cada escenario con cada semilla y devuelve las filas del contrato juntas.

    Asigna `run_id` consecutivo `1..N` (compatible con `contrato.validar`). Con `procesos` > 1
    reparte las corridas entre varios procesos; el resultado es el mismo porque cada corrida
    tiene su propia semilla.
    """
    tareas = [(e, int(s), idx) for idx, (e, s) in enumerate(
        ((e, s) for e in escenarios for s in semillas), start=1
    )]
    resultados: dict[tuple[str, int], pd.DataFrame] = {}
    if progreso:
        progreso(0.0, "Iniciando")
    if procesos > 1 and len(tareas) > 1:
        with ProcessPoolExecutor(max_workers=min(procesos, len(tareas))) as ejecutor:
            futuros = {
                ejecutor.submit(_correr_una, config, e, s, rid): (e, s)
                for e, s, rid in tareas
            }
            for k, futuro in enumerate(as_completed(futuros), start=1):
                e, s = futuros[futuro]
                resultados[(e, s)] = futuro.result()
                if progreso:
                    progreso(k / len(tareas), f"{e}, semilla {s}")
    else:
        for k, (e, s, rid) in enumerate(tareas, start=1):
            resultados[(e, s)] = _correr_una(config, e, s, rid)
            if progreso:
                progreso(k / len(tareas), f"{e}, semilla {s}")
    return pd.concat([resultados[(e, s)] for e, s, _ in tareas], ignore_index=True)


# --------------------------------------------------------------------------------------
# Resultados guardados y despliegue
# --------------------------------------------------------------------------------------
# Lotes que la app trae ya corridos: configuración por defecto de cada versión, los 5
# escenarios y las 5 semillas que la app muestra al abrir. En la nube cada corrida tarda
# varios segundos; así la primera vista carga al instante.
SEMILLAS_PRECALCULADAS = tuple(range(1000, 1005))
MODOS_PRECALCULADOS = ("v1", "v2", "legacy")


def departamentos_parcial_normalizados(departamentos: Sequence[str]) -> tuple[str, ...]:
    """Devuelve la clave canónica ordenada y sin duplicados de `departamentos_parcial`."""
    return tuple(sorted(set(departamentos)))


def departamentos_parcial_modificados(config: Configuracion) -> bool:
    """Indica si `departamentos_parcial` difiere del conjunto base (Nariño y Cauca)."""
    return set(config.params.departamentos_parcial) != set(DEPARTAMENTOS_PARCIAL_DEFECTO)


def resumen_seleccion_departamentos(departamentos: Sequence[str]) -> tuple[int, int, float]:
    """Devuelve `(n_departamentos, n_parcelas, porcentaje_territorio)` según el catálogo oficial."""
    cat = catalogo_departamentos()
    total_parcelas = sum(cat.values())
    unicos = [d for d in dict.fromkeys(departamentos) if d in cat]
    parcelas = sum(cat[d] for d in unicos)
    pct = (100.0 * parcelas / total_parcelas) if total_parcelas > 0 else 0.0
    return len(unicos), parcelas, pct


def texto_resumen_departamentos(departamentos: Sequence[str]) -> str:
    """Resumen compacto de cobertura territorial para mostrar bajo el selector de departamentos."""
    cat = catalogo_departamentos()
    total_deptos = len(cat)
    total_parcelas = sum(cat.values())
    n_d, n_p, pct = resumen_seleccion_departamentos(departamentos)
    return (
        f"{n_d} de {total_deptos} departamentos · "
        f"{n_p} de {total_parcelas} parcelas ({formatear(pct, 1)} % del territorio)"
    )


def llave_lote(config: Configuracion, escenarios: Sequence[str], semillas: Sequence[int]) -> str:
    """Identifica un lote normalizando parámetros que no afectan al modo/mecanismo activo."""
    base = Parametros()
    esc_tuple = tuple(escenarios)
    if config.modo == "legacy" or "parcial" not in esc_tuple:
        deptos_norm = departamentos_parcial_normalizados(DEPARTAMENTOS_PARCIAL_DEFECTO)
    else:
        deptos_norm = departamentos_parcial_normalizados(config.params.departamentos_parcial)
    p = replace(
        config.params,
        escenario=ESCENARIOS[0],
        semilla=0,
        departamentos_parcial=deptos_norm,
    )
    if config.modo != "v2":
        p = replace(
            p,
            ha_por_parcela=base.ha_por_parcela,
            epsilon_inicial=base.epsilon_inicial,
            sensibilidad_confianza=base.sensibilidad_confianza,
            tasa_abandono_coca=base.tasa_abandono_coca,
            efecto_erradicacion_stock=base.efecto_erradicacion_stock,
            tasa_reincorporacion_policia=base.tasa_reincorporacion_policia,
        )
    if config.modo == "legacy":
        # E14 fija estos siete campos en `setup`; variar sus controles no altera el resultado.
        p = replace(
            p,
            legitimidad=0.30,
            prob_erradicacion=0.08,
            cumplimiento=0.85,
            vision=3,
            inicio_legalizacion=24,
            objetivo_coca=253,
            horizonte_ticks=120,
        )
    mecanismo = mecanismo_coaliciones_efectivo(config)
    shapley_norm = config.shapley if mecanismo == "shapley" else ParametrosShapley()
    normal = Configuracion(params=p, modo=config.modo, coaliciones=mecanismo, shapley=shapley_norm)
    # Parametros no es inmutable (no sirve como llave de diccionario); su repr sí es estable.
    return repr((normal, esc_tuple, tuple(int(s) for s in semillas)))


def buscar_lote(
    guardados: dict[str, pd.DataFrame],
    config: Configuracion,
    escenarios: Sequence[str],
    semillas: Sequence[int],
) -> pd.DataFrame | None:
    """Lote ya corrido, o subconjunto de un lote completo con las mismas reglas activas."""
    semillas_int = tuple(int(s) for s in semillas)
    if (df := guardados.get(llave_lote(config, escenarios, semillas_int))) is not None:
        return renumerar_run_ids(df)
    if not set(escenarios) <= set(ESCENARIOS):
        return None
    # Si el subconjunto pedido no incluye `parcial` (o es `legacy`), puede reutilizar un lote
    # completo de línea base aunque `departamentos_parcial` esté modificado.
    config_busqueda = (
        replace(
            config,
            params=replace(config.params, departamentos_parcial=DEPARTAMENTOS_PARCIAL_DEFECTO),
        )
        if config.modo == "legacy" or "parcial" not in escenarios
        else config
    )
    completo = guardados.get(llave_lote(config_busqueda, ESCENARIOS, semillas_int))
    if completo is not None:
        partes = [completo[completo["escenario"] == e] for e in escenarios]
        return renumerar_run_ids(pd.concat(partes, ignore_index=True))
    if semillas_int and set(semillas_int) <= set(SEMILLAS_PRECALCULADAS):
        completo_pre = guardados.get(
            llave_lote(config_busqueda, ESCENARIOS, SEMILLAS_PRECALCULADAS)
        )
        if completo_pre is not None and "semilla" in completo_pre.columns:
            partes = [
                completo_pre[
                    (completo_pre["escenario"] == e) & (completo_pre["semilla"] == s)
                ]
                for e in escenarios
                for s in semillas_int
            ]
            if all(not p.empty for p in partes):
                return renumerar_run_ids(pd.concat(partes, ignore_index=True))
    return None


# Referencia UNODC 2023 usada para calibrar `HA_POR_PARCELA` (253.000 / 557,68 = 453,665184).
HECTAREAS_REFERENCIA_DEFECTO: int = 253_000


def hectareas_a_factor_parcela(hectareas_referencia: float) -> float:
    """Convierte hectáreas nacionales de referencia (v2) al factor `ha_por_parcela`."""
    valor = float(hectareas_referencia)
    if valor <= 0:
        raise ValueError(f"hectareas_referencia debe ser positivo (recibido {valor}).")
    if valor == float(HECTAREAS_REFERENCIA_DEFECTO):
        return HA_POR_PARCELA
    return round(valor / PARCELAS_REFERENCIA_V1_TICK24, 6)


def factor_parcela_a_hectareas(ha_por_parcela: float) -> int:
    """Recupera las hectáreas nacionales de referencia asociadas a `ha_por_parcela`."""
    return round(float(ha_por_parcela) * PARCELAS_REFERENCIA_V1_TICK24)


def _formatear_entero(valor: float) -> str:
    return f"{round(valor):,}".replace(",", ".").replace("-", "−")


def parametros_modificados(
    config: Configuracion,
    escenarios_activos: Sequence[str] | None = None,
) -> list[str]:
    """Lista legible de parámetros que difieren de la línea base (`Parametros()` y Shapley)."""
    base = Parametros()
    p = config.params
    cambios: list[str] = []

    incluir_deptos = escenarios_activos is None or (
        config.modo != "legacy" and "parcial" in escenarios_activos
    )
    if incluir_deptos and departamentos_parcial_modificados(config):
        n_d, n_p, _ = resumen_seleccion_departamentos(p.departamentos_parcial)
        if n_d <= 3:
            etq_d = ", ".join(p.departamentos_parcial)
            cambios.append(f"Parcial = {etq_d} ({n_p} parc.)")
        else:
            cambios.append(f"Parcial = {n_d} deptos ({n_p} parc.)")

    enteros: tuple[tuple[str, str], ...] = (
        ("num_campesinos", "Campesinos"),
        ("num_policias", "Policías"),
        ("num_armados", "Grupos armados"),
        ("vision", "Visión"),
        ("inicio_legalizacion", "Inicio legalización (mes)"),
        ("horizonte_ticks", "Horizonte (meses)"),
        ("precio_hoja_coca", "Precio hoja (COP/kg)"),
        ("precio_pasta_coca", "Precio pasta (COP/kg)"),
        ("precio_cacao", "Precio cacao (COP/kg)"),
        ("precio_clorhidrato", "Precio clorhidrato (COP/kg)"),
        ("costo_procesamiento", "Costo procesamiento (COP)"),
    )
    for campo, etiqueta in enteros:
        actual = getattr(p, campo)
        if actual != getattr(base, campo):
            cambios.append(f"{etiqueta} = {_formatear_entero(actual)}")

    decimales: tuple[tuple[str, str, int], ...] = (
        ("legitimidad", "Legitimidad inicial", 2),
        ("cumplimiento", "Cumplimiento", 2),
        ("prob_erradicacion", "Erradicación", 2),
        ("impuesto_legal", "Impuesto legal", 2),
        ("tasa_crecimiento", "Crecimiento cultivos", 2),
        ("violencia_sd", "Violencia DE", 2),
        ("umbral_movimiento", "Umbral movimiento", 2),
        ("tasa_abandono_coca", "Abandono coca (v2)", 2),
        ("sensibilidad_confianza", "Sensibilidad confianza (v2)", 3),
        ("efecto_erradicacion_stock", "Efecto erradicación stock (v2)", 2),
        ("tasa_reincorporacion_policia", "Reincorporación policía (v2)", 2),
        ("epsilon_inicial", "Exploración ε (v2)", 2),
    )
    for campo, etiqueta, dec in decimales:
        actual = float(getattr(p, campo))
        if not np.isclose(actual, float(getattr(base, campo)), rtol=0.0, atol=1e-9):
            cambios.append(f"{etiqueta} = {formatear(actual, dec)}")

    if not np.isclose(float(p.ha_por_parcela), float(base.ha_por_parcela), rtol=0.0, atol=1e-9):
        ha_ref = factor_parcela_a_hectareas(p.ha_por_parcela)
        cambios.append(f"Hectáreas ref. (v2) = {_formatear_entero(ha_ref)} ha")

    for clave in ("AAI", "ATI", "SA", "PPCC", "PPCL"):
        actual = p.subsidios.get(clave, base.subsidios[clave])
        if actual != base.subsidios[clave]:
            cambios.append(f"Subsidio {clave} = {_formatear_entero(actual)}")

    sh_base = ParametrosShapley()
    sh = config.shapley
    for campo, etiqueta in (("alfa2", "α₂"), ("alfa10", "α₁₀"), ("beta", "β")):
        actual = float(getattr(sh, campo))
        if not np.isclose(actual, float(getattr(sh_base, campo)), rtol=0.0, atol=1e-9):
            cambios.append(f"{etiqueta} = {formatear(actual, 2)}")

    return cambios


def parametros_solo_v2_modificados(config: Configuracion) -> list[str]:
    """Devuelve etiquetas de parámetros exclusivos de `v2` que difieren de la línea base."""
    base = Parametros()
    p = config.params
    modificados: list[str] = []
    if not np.isclose(float(p.ha_por_parcela), float(base.ha_por_parcela), rtol=0.0, atol=1e-9):
        modificados.append("Hectáreas de referencia nacional (v2)")
    exclusivos = (
        ("tasa_abandono_coca", "Tasa de abandono de coca (v2)"),
        ("sensibilidad_confianza", "Sensibilidad de la confianza (v2)"),
        ("efecto_erradicacion_stock", "Reducción de stock al erradicar (v2)"),
        ("tasa_reincorporacion_policia", "Reincorporación de armados a policía (v2)"),
        ("epsilon_inicial", "Exploración inicial Q-learning ε (v2)"),
    )
    for campo, etiqueta in exclusivos:
        if not np.isclose(float(getattr(p, campo)), float(getattr(base, campo)), rtol=0.0, atol=1e-9):
            modificados.append(etiqueta)
    return modificados


FORMATO_CONFIG_JSON = "coca-abm-config-v1"
SCHEMA_VERSION_JSON = "1.1"
MAX_BYTES_JSON = 100_000  # 100 KB: un archivo de configuración válido pesa < 2 KB

# Límites seguros compartidos entre la interfaz web y la importación JSON.
RANGOS_ENTEROS_APP: dict[str, tuple[int, int]] = {
    "corridas": (1, 20),
    "semilla": (0, 100_000),
    "horizonte_ticks": (12, 120),
    "inicio_legalizacion": (0, 120),
    "num_campesinos": (10, 2_000),
    "num_policias": (0, 500),
    "num_armados": (0, 1_500),
    "vision": (1, 10),
    "hectareas_referencia_v2": (1_000, 1_000_000),
    "precio_hoja_coca": (0, 50_000),
    "precio_pasta_coca": (0, 20_000_000),
    "precio_cacao": (0, 50_000),
    "precio_clorhidrato": (0, 300_000_000),
    "costo_procesamiento": (0, 10_000_000),
}

RANGOS_DECIMALES_APP: dict[str, tuple[float, float]] = {
    "legitimidad": (0.0, 1.0),
    "cumplimiento": (0.0, 1.0),
    "prob_erradicacion": (0.0, 1.0),
    "impuesto_legal": (0.0, 1.0),
    "tasa_crecimiento": (0.0, 0.50),
    "violencia_sd": (0.0, 1.0),
    "umbral_movimiento": (0.0, 1.0),
    "tasa_abandono_coca": (0.0, 0.50),
    "sensibilidad_confianza": (0.0, 0.20),
    "efecto_erradicacion_stock": (0.0, 1.0),
    "tasa_reincorporacion_policia": (0.0, 1.0),
    "epsilon_inicial": (0.0, 1.0),
    "alfa2": (0.0, 1.0),
    "alfa10": (0.0, 1.0),
    "beta": (0.0, 1.0),
}

_CLAVES_RAIZ_JSON = frozenset({
    "formato",
    "schema_version",
    "version_paquete",
    "exportado_utc",
    "descripcion",
    "sha256_parametros",
    "modo",
    "escenario",
    "corridas",
    "semilla",
    "coaliciones",
    "shapley",
    "parametros",
})
_CLAVES_SHAPLEY_JSON = frozenset({"alfa2", "alfa10", "beta"})
_CLAVES_SUBSIDIOS_JSON = frozenset({"AAI", "ATI", "SA", "PPCC", "PPCL"})
_CLAVES_PARAMETROS_JSON = frozenset({
    "horizonte_ticks",
    "inicio_legalizacion",
    "departamentos_parcial",
    "num_campesinos",
    "num_policias",
    "num_armados",
    "vision",
    "hectareas_referencia_v2",
    "legitimidad",
    "cumplimiento",
    "prob_erradicacion",
    "impuesto_legal",
    "precio_hoja_coca",
    "precio_pasta_coca",
    "precio_cacao",
    "precio_clorhidrato",
    "costo_procesamiento",
    "subsidios",
    "tasa_crecimiento",
    "violencia_sd",
    "umbral_movimiento",
    "tasa_abandono_coca",
    "sensibilidad_confianza",
    "efecto_erradicacion_stock",
    "tasa_reincorporacion_policia",
    "epsilon_inicial",
})


def _version_paquete() -> str:
    try:
        return importlib.metadata.version("coca-abm")
    except importlib.metadata.PackageNotFoundError:
        return "0.1.0"


def _bloque_canonico_json(config: Configuracion, n_corridas: int) -> dict[str, object]:
    p = config.params
    sh = config.shapley
    return {
        "modo": config.modo,
        "escenario": p.escenario,
        "corridas": int(n_corridas),
        "semilla": int(p.semilla),
        "coaliciones": config.coaliciones,
        "shapley": {
            "alfa2": float(sh.alfa2),
            "alfa10": float(sh.alfa10),
            "beta": float(sh.beta),
        },
        "parametros": {
            "horizonte_ticks": int(p.horizonte_ticks),
            "inicio_legalizacion": int(p.inicio_legalizacion),
            "departamentos_parcial": list(
                departamentos_parcial_normalizados(p.departamentos_parcial)
            ),
            "num_campesinos": int(p.num_campesinos),
            "num_policias": int(p.num_policias),
            "num_armados": int(p.num_armados),
            "vision": int(p.vision),
            "hectareas_referencia_v2": factor_parcela_a_hectareas(p.ha_por_parcela),
            "legitimidad": float(p.legitimidad),
            "cumplimiento": float(p.cumplimiento),
            "prob_erradicacion": float(p.prob_erradicacion),
            "impuesto_legal": float(p.impuesto_legal),
            "precio_hoja_coca": int(p.precio_hoja_coca),
            "precio_pasta_coca": int(p.precio_pasta_coca),
            "precio_cacao": int(p.precio_cacao),
            "precio_clorhidrato": int(p.precio_clorhidrato),
            "costo_procesamiento": int(p.costo_procesamiento),
            "subsidios": {k: int(p.subsidios[k]) for k in ("AAI", "ATI", "SA", "PPCC", "PPCL")},
            "tasa_crecimiento": float(p.tasa_crecimiento),
            "violencia_sd": float(p.violencia_sd),
            "umbral_movimiento": float(p.umbral_movimiento),
            "tasa_abandono_coca": float(p.tasa_abandono_coca),
            "sensibilidad_confianza": float(p.sensibilidad_confianza),
            "efecto_erradicacion_stock": float(p.efecto_erradicacion_stock),
            "tasa_reincorporacion_policia": float(p.tasa_reincorporacion_policia),
            "epsilon_inicial": float(p.epsilon_inicial),
        },
    }


def _sha256_bloque(bloque: dict[str, object]) -> str:
    canonico = json.dumps(bloque, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()


def configuracion_a_json(
    config: Configuracion,
    n_corridas: int = 5,
    descripcion: str = "",
) -> str:
    """Serializa la configuración completa de la aplicación a JSON reproducible con metadatos."""
    bloque = _bloque_canonico_json(config, n_corridas)
    datos = {
        "formato": FORMATO_CONFIG_JSON,
        "schema_version": SCHEMA_VERSION_JSON,
        "version_paquete": _version_paquete(),
        "exportado_utc": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "descripcion": str(descripcion),
        "sha256_parametros": _sha256_bloque(bloque),
        **bloque,
    }
    return json.dumps(datos, ensure_ascii=False, indent=2) + "\n"


def _validar_claves(bloque: str, recibido: dict[str, object], permitidas: frozenset[str]) -> None:
    desconocidas = sorted(set(recibido) - permitidas)
    if desconocidas:
        raise ValueError(
            f"Claves no reconocidas en {bloque}: {', '.join(repr(k) for k in desconocidas)}."
        )


def _validar_entero(nombre: str, valor: object, minimo: int, maximo: int) -> int:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise TypeError(f"El campo {nombre!r} debe ser numérico.")
    if not np.isfinite(float(valor)):
        raise ValueError(f"El campo {nombre!r} debe ser un entero entre {minimo} y {maximo}.")
    entero = int(valor)
    if float(valor) != float(entero) or not (minimo <= entero <= maximo):
        raise ValueError(f"El campo {nombre!r} debe ser un entero entre {minimo} y {maximo}.")
    return entero


def _validar_decimal(nombre: str, valor: object, minimo: float, maximo: float) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise TypeError(f"El campo {nombre!r} debe ser numérico.")
    dec = float(valor)
    if not np.isfinite(dec) or not (minimo <= dec <= maximo):
        raise ValueError(f"El campo {nombre!r} debe estar entre {minimo} y {maximo}.")
    return dec


@dataclass(frozen=True)
class ResultadoCargaJson:
    config: Configuracion
    corridas: int
    avisos: tuple[str, ...] = ()
    descripcion: str = ""


def cargar_configuracion_json(fuente: str | bytes) -> ResultadoCargaJson:
    """Valida y reconstruye `ResultadoCargaJson` desde texto o bytes JSON (soporta UTF-8 BOM)."""
    if isinstance(fuente, bytes):
        if len(fuente) > MAX_BYTES_JSON:
            raise ValueError(
                f"El archivo JSON supera el tamaño máximo permitido ({MAX_BYTES_JSON // 1000} KB)."
            )
        texto = fuente.decode("utf-8-sig")
    else:
        crudo = fuente.encode("utf-8")
        if len(crudo) > MAX_BYTES_JSON:
            raise ValueError(
                f"El archivo JSON supera el tamaño máximo permitido ({MAX_BYTES_JSON // 1000} KB)."
            )
        texto = fuente.lstrip("\ufeff")

    try:
        datos = json.loads(texto)
    except json.JSONDecodeError as exc:
        raise ValueError(f"El archivo no es un JSON válido: {exc.msg}.") from exc
    if not isinstance(datos, dict):
        raise TypeError("La configuración JSON debe ser un objeto clave-valor.")
    _validar_claves("raíz", datos, _CLAVES_RAIZ_JSON)

    formato = datos.get("formato")
    if formato is not None and formato != FORMATO_CONFIG_JSON:
        raise ValueError(f"Formato de configuración no soportado: {formato!r}.")
    schema_ver = datos.get("schema_version")
    if schema_ver is not None and schema_ver not in ("1.0", SCHEMA_VERSION_JSON):
        raise ValueError(f"Versión de esquema JSON no soportada: {schema_ver!r}.")
    descripcion = datos.get("descripcion", "")
    if not isinstance(descripcion, str):
        raise TypeError("El campo 'descripcion' debe ser texto.")

    base = Parametros()
    sh_base = ParametrosShapley()

    modo = datos.get("modo", "v2")
    if modo not in MODOS_MODELO:
        raise ValueError(f"Versión de modelo inválida: {modo!r}. Use una de {MODOS_MODELO}.")
    escenario = datos.get("escenario", "total-realista")
    if escenario not in ESCENARIOS:
        raise ValueError(f"Escenario inválido: {escenario!r}. Use uno de {ESCENARIOS}.")
    coaliciones = datos.get("coaliciones", COALICIONES[0])
    if coaliciones not in COALICIONES:
        raise ValueError(f"Mecanismo de coaliciones inválido: {coaliciones!r}.")

    corridas = _validar_entero("corridas", datos.get("corridas", 5), *RANGOS_ENTEROS_APP["corridas"])
    semilla = _validar_entero("semilla", datos.get("semilla", 1000), *RANGOS_ENTEROS_APP["semilla"])

    raw_params = datos.get("parametros", {})
    if not isinstance(raw_params, dict):
        raise TypeError("El bloque 'parametros' debe ser un objeto JSON.")
    _validar_claves("parametros", raw_params, _CLAVES_PARAMETROS_JSON)

    raw_sh = datos.get("shapley", {})
    if not isinstance(raw_sh, dict):
        raise TypeError("El bloque 'shapley' debe ser un objeto JSON.")
    _validar_claves("shapley", raw_sh, _CLAVES_SHAPLEY_JSON)

    def ent(campo: str, defecto: int) -> int:
        return _validar_entero(campo, raw_params.get(campo, defecto), *RANGOS_ENTEROS_APP[campo])

    def dec(campo: str, defecto: float) -> float:
        return _validar_decimal(campo, raw_params.get(campo, defecto), *RANGOS_DECIMALES_APP[campo])

    horizonte = ent("horizonte_ticks", base.horizonte_ticks)
    if horizonte % 12 != 0:
        raise ValueError("El campo 'horizonte_ticks' debe ser múltiplo de 12 (entre 12 y 120).")
    inicio_leg = ent("inicio_legalizacion", base.inicio_legalizacion)

    raw_sub = raw_params.get("subsidios", base.subsidios)
    if not isinstance(raw_sub, dict):
        raise TypeError("El bloque 'subsidios' debe ser un objeto JSON.")
    _validar_claves("subsidios", raw_sub, _CLAVES_SUBSIDIOS_JSON)
    subsidios = {
        k: _validar_entero(f"subsidios.{k}", raw_sub.get(k, base.subsidios[k]), 0, 20_000)
        for k in ("AAI", "ATI", "SA", "PPCC", "PPCL")
    }

    ha_ref = ent("hectareas_referencia_v2", HECTAREAS_REFERENCIA_DEFECTO)
    tiene_deptos_json = "departamentos_parcial" in raw_params
    if tiene_deptos_json:
        raw_deptos = raw_params["departamentos_parcial"]
        if not isinstance(raw_deptos, list):
            raise TypeError("El campo 'departamentos_parcial' debe ser una lista de textos.")
        if len(raw_deptos) > len(DEPARTAMENTOS_COLOMBIA):
            raise ValueError(
                f"El campo 'departamentos_parcial' no puede exceder {len(DEPARTAMENTOS_COLOMBIA)} "
                "elementos."
            )
        deptos_parcial = validar_departamentos_parcial(raw_deptos)
        if set(deptos_parcial) == set(DEPARTAMENTOS_PARCIAL_DEFECTO):
            deptos_parcial = DEPARTAMENTOS_PARCIAL_DEFECTO
    else:
        deptos_parcial = DEPARTAMENTOS_PARCIAL_DEFECTO

    params = replace(
        base,
        escenario=escenario,
        semilla=semilla,
        horizonte_ticks=horizonte,
        inicio_legalizacion=inicio_leg,
        departamentos_parcial=deptos_parcial,
        num_campesinos=ent("num_campesinos", base.num_campesinos),
        num_policias=ent("num_policias", base.num_policias),
        num_armados=ent("num_armados", base.num_armados),
        vision=ent("vision", base.vision),
        legitimidad=dec("legitimidad", base.legitimidad),
        cumplimiento=dec("cumplimiento", base.cumplimiento),
        prob_erradicacion=dec("prob_erradicacion", base.prob_erradicacion),
        impuesto_legal=dec("impuesto_legal", base.impuesto_legal),
        precio_hoja_coca=ent("precio_hoja_coca", int(base.precio_hoja_coca)),
        precio_pasta_coca=ent("precio_pasta_coca", int(base.precio_pasta_coca)),
        precio_cacao=ent("precio_cacao", int(base.precio_cacao)),
        precio_clorhidrato=ent("precio_clorhidrato", int(base.precio_clorhidrato)),
        costo_procesamiento=ent("costo_procesamiento", int(base.costo_procesamiento)),
        subsidios=subsidios,
        tasa_crecimiento=dec("tasa_crecimiento", base.tasa_crecimiento),
        violencia_sd=dec("violencia_sd", base.violencia_sd),
        umbral_movimiento=dec("umbral_movimiento", base.umbral_movimiento),
        ha_por_parcela=hectareas_a_factor_parcela(ha_ref),
        epsilon_inicial=dec("epsilon_inicial", base.epsilon_inicial),
        sensibilidad_confianza=dec("sensibilidad_confianza", base.sensibilidad_confianza),
        tasa_abandono_coca=dec("tasa_abandono_coca", base.tasa_abandono_coca),
        efecto_erradicacion_stock=dec("efecto_erradicacion_stock", base.efecto_erradicacion_stock),
        tasa_reincorporacion_policia=dec(
            "tasa_reincorporacion_policia", base.tasa_reincorporacion_policia
        ),
    )
    shapley = ParametrosShapley(
        alfa2=_validar_decimal("alfa2", raw_sh.get("alfa2", sh_base.alfa2), 0.0, 1.0),
        alfa10=_validar_decimal("alfa10", raw_sh.get("alfa10", sh_base.alfa10), 0.0, 1.0),
        beta=_validar_decimal("beta", raw_sh.get("beta", sh_base.beta), 0.0, 1.0),
    )
    config = Configuracion(params=params, modo=modo, coaliciones=coaliciones, shapley=shapley)

    avisos: list[str] = []
    hash_declarado = datos.get("sha256_parametros")
    if hash_declarado is not None:
        if not isinstance(hash_declarado, str):
            raise TypeError("El campo 'sha256_parametros' debe ser texto.")
        bloque_actual = _bloque_canonico_json(config, corridas)
        hashes_validos = {_sha256_bloque(bloque_actual)}
        if not tiene_deptos_json:
            # Retrocompatibilidad con JSON exportados antes de añadir `departamentos_parcial`.
            bloque_previo = dict(bloque_actual)
            params_prev = dict(bloque_actual["parametros"])  # type: ignore[arg-type]
            params_prev.pop("departamentos_parcial", None)
            bloque_previo["parametros"] = params_prev
            hashes_validos.add(_sha256_bloque(bloque_previo))
        if hash_declarado not in hashes_validos:
            avisos.append(
                "Los parámetros del archivo JSON fueron editados manualmente respecto a su "
                "huella SHA-256 original; se cargaron igualmente tras validar sus rangos."
            )
    if inicio_leg >= horizonte and modo != "legacy":
        avisos.append(
            f"El mes de inicio de legalización ({inicio_leg}) es mayor o igual al horizonte "
            f"({horizonte}): la política de legalización no llegará a activarse."
        )
    return ResultadoCargaJson(
        config=config, corridas=corridas, avisos=tuple(avisos), descripcion=descripcion
    )


def configuracion_desde_json(texto: str | bytes) -> tuple[Configuracion, int]:
    """Valida y reconstruye `(Configuracion, n_corridas)` desde un archivo JSON exportado."""
    res = cargar_configuracion_json(texto)
    return res.config, res.corridas


def avisos_parametros_inactivos(
    config: Configuracion,
    escenarios_activos: Sequence[str],
) -> list[str]:
    """Detecta parámetros modificados que no operan o son sobrescritos en la selección actual."""
    base = Parametros()
    p = config.params
    avisos: list[str] = []
    esc_set = set(escenarios_activos)

    if config.modo != "legacy" and p.inicio_legalizacion >= p.horizonte_ticks and esc_set != {"base"}:
        avisos.append(
            f"El mes de inicio de legalización ({p.inicio_legalizacion}) es mayor o igual al "
            f"horizonte ({p.horizonte_ticks} meses): la legalización nunca se activará."
        )

    solo_v2 = parametros_solo_v2_modificados(config)
    if config.modo != "v2" and solo_v2:
        avisos.append(
            "Los ajustes exclusivos de v2 (" + ", ".join(solo_v2) + ") no tienen efecto "
            f"en versión {config.modo}. Cambie a v2 para aplicarlos."
        )

    cumpl_cambiado = not np.isclose(p.cumplimiento, base.cumplimiento, rtol=0.0, atol=1e-9)
    if cumpl_cambiado and config.modo != "legacy":
        fijos = [e for e in ("total-mala", "total-buena") if e in esc_set]
        if fijos and esc_set <= {"total-mala", "total-buena"}:
            avisos.append(
                "En total-mala (0,60) y total-buena (1,00) el escenario sobrescribe el "
                "deslizador «Cumplimiento de los subsidios» al activarse la legalización."
            )
        elif fijos:
            avisos.append(
                "En la comparación, «Cumplimiento de los subsidios» aplica sobre parcial y "
                "total-realista (meses 24–99); total-mala fija 0,60 y total-buena fija 1,00."
            )

    sub_cambiados = any(p.subsidios.get(k) != base.subsidios[k] for k in _CLAVES_SUBSIDIOS_JSON)
    imp_cambiado = not np.isclose(p.impuesto_legal, base.impuesto_legal, rtol=0.0, atol=1e-9)
    ini_cambiado = p.inicio_legalizacion != base.inicio_legalizacion
    if esc_set == {"base"}:
        if config.modo == "v2" and (sub_cambiados or imp_cambiado or ini_cambiado or cumpl_cambiado):
            avisos.append(
                "En el escenario base (v2) no se legalizan parcelas ni se pagan subsidios PNIS: "
                "cambios en cumplimiento, subsidios, impuesto legal o mes de inicio no alteran "
                "esta simulación."
            )
        elif config.modo == "v1" and (sub_cambiados or cumpl_cambiado):
            avisos.append(
                "Nota histórica (E10 en v1): aunque base no legaliza parcelas, v1 conserva el "
                "error original de pagar subsidios en base; use v2 para evaluar base sin subsidios."
            )

    sh_base = ParametrosShapley()
    sh_cambiado = any(
        not np.isclose(getattr(config.shapley, c), getattr(sh_base, c), rtol=0.0, atol=1e-9)
        for c in ("alfa2", "alfa10", "beta")
    )
    if sh_cambiado and mecanismo_coaliciones_efectivo(config) != "shapley":
        avisos.append(
            "Los pesos α₂, α₁₀ y β solo intervienen cuando el mecanismo de coaliciones activo "
            "es Shapley (v2)."
        )

    deptos_cambiados = departamentos_parcial_modificados(config)
    if deptos_cambiados:
        if config.modo == "legacy":
            avisos.append(
                "En modo legacy el error histórico E01 borra los departamentos en setup: los "
                "departamentos elegidos para «parcial» no tendrán efecto."
            )
        elif "parcial" not in esc_set:
            if len(esc_set) == 1:
                avisos.append(
                    "Los departamentos seleccionados para legalización solo aplican al escenario "
                    "«parcial» y no afectan el escenario actual."
                )
            else:
                avisos.append(
                    "Los departamentos personalizados para «parcial» no intervienen porque "
                    "«parcial» no está incluido entre los escenarios comparados."
                )
    if (
        config.modo != "legacy"
        and "parcial" in esc_set
        and len(set(p.departamentos_parcial)) == len(DEPARTAMENTOS_COLOMBIA)
    ):
        avisos.append(
            "Ha seleccionado los 31 departamentos (636 parcelas, 100 % del territorio "
            "continental): la cobertura equivale a un escenario total, pero conserva las reglas "
            "de cumplimiento del escenario «parcial»."
        )
    return avisos


def conteo_modificados_por_grupo(config: Configuracion) -> dict[str, int]:
    """Cuenta cuántos controles difieren de la línea base dentro de cada bloque desplegable."""
    base = Parametros()
    p = config.params
    sh_base = ParametrosShapley()
    sh = config.shapley

    agentes = (
        sum(
            int(getattr(p, c) != getattr(base, c))
            for c in ("num_campesinos", "num_policias", "num_armados", "vision")
        )
        + int(not np.isclose(float(p.ha_por_parcela), float(base.ha_por_parcela), rtol=0.0, atol=1e-9))
        + int(departamentos_parcial_modificados(config))
    )

    precios_sub = (
        int(not np.isclose(float(p.impuesto_legal), float(base.impuesto_legal), rtol=0.0, atol=1e-9))
        + sum(
            int(getattr(p, c) != getattr(base, c))
            for c in (
                "precio_hoja_coca",
                "precio_pasta_coca",
                "precio_cacao",
                "precio_clorhidrato",
                "costo_procesamiento",
            )
        )
        + sum(int(p.subsidios.get(k) != base.subsidios[k]) for k in _CLAVES_SUBSIDIOS_JSON)
    )

    dinamica = sum(
        int(not np.isclose(float(getattr(p, c)), float(getattr(base, c)), rtol=0.0, atol=1e-9))
        for c in (
            "tasa_crecimiento",
            "violencia_sd",
            "umbral_movimiento",
            "tasa_abandono_coca",
            "sensibilidad_confianza",
            "efecto_erradicacion_stock",
            "tasa_reincorporacion_policia",
            "epsilon_inicial",
        )
    )

    shapley_n = sum(
        int(not np.isclose(float(getattr(sh, c)), float(getattr(sh_base, c)), rtol=0.0, atol=1e-9))
        for c in ("alfa2", "alfa10", "beta")
    )

    return {
        "shapley": shapley_n,
        "agentes": agentes,
        "precios": precios_sub,
        "dinamica": dinamica,
    }


@dataclass(frozen=True)
class PresetPais:
    nombre: str
    descripcion: str
    config: Configuracion
    corridas: int = 5


def presets_pais() -> tuple[PresetPais, ...]:
    """Presets demostrativos en 1 clic construidos solo con variables existentes del modelo."""
    base = replace(Parametros(), escenario="total-realista", semilla=1000)
    return (
        PresetPais(
            nombre="Colombia 2023 UNODC (línea base)",
            descripcion="Línea base oficial v2: 253.000 ha, 994 campesinos, 69 policías y 500 armados.",
            config=Configuracion(base, modo="v2"),
            corridas=5,
        ),
        PresetPais(
            nombre="Escenario reducido (150.000 ha)",
            descripcion="Demo de recalibración territorial: 150.000 ha de referencia, 800 campesinos y 350 armados.",
            config=Configuracion(
                replace(
                    base,
                    ha_por_parcela=hectareas_a_factor_parcela(150_000),
                    num_campesinos=800,
                    num_armados=350,
                ),
                modo="v2",
            ),
            corridas=3,
        ),
        PresetPais(
            nombre="Alta presión armada",
            descripcion="Demo de estrés de conflicto: 900 armados, mayor variabilidad de violencia (0,35), erradicación 0,14 y cumplimiento 0,70.",
            config=Configuracion(
                replace(
                    base,
                    num_armados=900,
                    violencia_sd=0.35,
                    prob_erradicacion=0.14,
                    cumplimiento=0.70,
                ),
                modo="v2",
            ),
            corridas=3,
        ),
    )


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


def _limite_memoria_cgroup_bytes() -> int | None:
    """Lee el límite de RAM del contenedor en Linux (cgroup v2 o v1); `None` si no aplica."""
    for ruta in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            texto = Path(ruta).read_text(encoding="ascii").strip()
            if texto != "max":
                valor = int(texto)
                if 0 < valor < 1 << 50:  # ignora centinelas sin límite real
                    return valor
        except (OSError, ValueError):
            continue
    return None


def procesos_disponibles(maximo: int = 8) -> int:
    """Procesos para correr en paralelo sin pedir más CPU ni RAM de la que el contenedor tiene.

    En la nube `os.cpu_count()` devuelve los núcleos de la máquina, no los asignados. Se usa,
    en orden: la variable `COCA_PROCESOS`, el límite de CPU del cgroup, la memoria del cgroup
    (para evitar OOM kills en contenedores pequeños de ~1 GB) y los núcleos visibles.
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
    limite_ram = _limite_memoria_cgroup_bytes()
    if limite_ram is not None:
        if limite_ram <= int(1.3 * 1024**3):
            nucleos = min(nucleos, 1)
        elif limite_ram <= int(2.5 * 1024**3):
            nucleos = min(nucleos, 2)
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
    departamentos: np.ndarray  # (alto, ancho) nombre de departamento o "Fuera de Colombia"
    pxcor: np.ndarray  # (alto, ancho) coordenada NetLogo x de cada parche
    pycor: np.ndarray  # (alto, ancho) coordenada NetLogo y de cada parche


def _matriz_departamentos_y_coords(modelo: ModeloCoca) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Construye etiquetas departamentales y coordenadas `(pxcor, pycor)` sobre la rejilla."""
    ent = modelo.entorno
    alto, ancho = ent.rejilla.forma
    filas, cols = np.indices((alto, ancho))
    pxcor, pycor = ent.rejilla.a_patch(filas, cols)

    nombres = ent.departamentos.nombres
    etiquetas = np.full((alto, ancho), "Fuera de Colombia", dtype=object)
    if modelo.modo == "legacy":
        etiquetas[:, :] = "Sin departamento (legacy E01)"
    else:
        codigos = ent.departamento
        for f in range(alto):
            for c in range(ancho):
                cod = int(codigos[f, c])
                if cod >= 0:
                    etiquetas[f, c] = nombres[cod]
    return etiquetas, pxcor.astype(np.int16), pycor.astype(np.int16)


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
    departamentos, pxcor, pycor = _matriz_departamentos_y_coords(modelo)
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
    return CorridaConMapas(
        pd.DataFrame(filas),
        np.stack(estado),
        np.stack(violencia),
        np.stack(presencia),
        np.stack(ilicitos),
        departamentos,
        pxcor,
        pycor,
    )


# --------------------------------------------------------------------------------------
# Apoyos deterministas de lectura ejecutiva, síntesis comparativa y panel territorial
# --------------------------------------------------------------------------------------
def conteo_modificados_simulacion(config: Configuracion, modo_defecto: str = "v2") -> int:
    """Cuenta cambios en el bloque avanzado de opciones de simulación y versión."""
    base = Parametros()
    return (
        int(config.modo != modo_defecto)
        + int(config.params.inicio_legalizacion != base.inicio_legalizacion)
        + int(config.params.horizonte_ticks != base.horizonte_ticks)
    )


def _variacion_porcentual(inicial: float, final: float) -> str:
    if abs(inicial) < 1e-9:
        return "sin variación frente a 0 inicial" if abs(final) < 1e-9 else "desde 0 inicial"
    pct = 100.0 * (final - inicial) / inicial
    verbo = "bajó" if pct < -0.05 else ("subió" if pct > 0.05 else "se mantuvo estable en")
    if verbo.startswith("se mantuvo"):
        return verbo
    return f"{verbo} {formatear(abs(pct), 1)} %"


def lectura_ejecutiva(
    df: pd.DataFrame,
    escenario: str,
    modo: str,
    inicio_legalizacion: int,
    departamentos_parcial: Sequence[str] = DEPARTAMENTOS_PARCIAL_DEFECTO,
) -> str:
    """Genera una interpretación determinista (2–3 frases) a partir de las medias reales."""
    if df.empty:
        return "Sin datos disponibles para resumir la simulación."
    t_ini = int(df["tick"].min())
    t_fin = int(df["tick"].max())
    ini = df[df["tick"] == t_ini]
    fin = df[df["tick"] == t_fin]

    unidad_area = "hectáreas" if modo == "v2" else "parcelas"
    coca_ini = float(ini["coca_ilicita"].mean())
    coca_fin = float(fin["coca_ilicita"].mean())
    legal_fin = float(fin["coca_legal"].mean())
    leg_fin = float(fin["legitimidad_prom"].mean())
    coop_fin = float(fin["porc_coop"].mean())
    coal_fin = float(fin["tamano_coalicion_prom"].mean())
    arm_ini = float(ini["armados_activos"].mean())
    arm_fin = float(fin["armados_activos"].mean())

    var_coca = _variacion_porcentual(coca_ini, coca_fin)
    alcance_parcial = ""
    if escenario == "parcial" and modo != "legacy":
        n_d, n_p, pct = resumen_seleccion_departamentos(departamentos_parcial)
        if n_d <= 3:
            nombres_d = ", ".join(departamentos_parcial)
            alcance_parcial = (
                f" (legalización en **{nombres_d}**: {n_p} parcelas, {formatear(pct, 1)} % del "
                "territorio)"
            )
        else:
            alcance_parcial = (
                f" (legalización en **{n_d} departamentos**: {n_p} parcelas, "
                f"{formatear(pct, 1)} % del territorio)"
            )
    frase_coca = (
        f"Al cierre del mes {t_fin} en **{escenario}** (`{modo}`){alcance_parcial}, la coca "
        f"ilícita {var_coca} (de **{formatear(coca_ini)}** a **{formatear(coca_fin)} "
        f"{unidad_area}**)"
    )
    if legal_fin > 0.05:
        frase_coca += f", mientras la coca legal alcanzó **{formatear(legal_fin)} {unidad_area}**."
    else:
        frase_coca += ", sin consolidación de superficie legalizada."

    estado_coal = (
        f"se activaron coaliciones con tamaño medio de **{formatear(coal_fin, 2)} campesinos**"
        if coal_fin > 0.05
        else (
            "las coaliciones permanecieron inactivas"
            if leg_fin <= 0.50
            else "no se consolidaron coaliciones activas"
        )
    )
    umbral_leg = "superó" if leg_fin > 0.50 else "permaneció por debajo de"
    frase_inst = (
        f"La legitimidad estatal cerró en **{formatear(leg_fin, 2)}** ({umbral_leg} el umbral "
        f"de 0,50), la cooperación campesina en **{formatear(coop_fin, 1)} %** y {estado_coal}."
    )

    var_arm = _variacion_porcentual(arm_ini, arm_fin)
    frase_arm = (
        f"Los grupos armados activos pasaron de **{formatear(arm_ini, 0)}** a "
        f"**{formatear(arm_fin, 1)} agentes** ({var_arm})."
    )
    if escenario == "total-realista" and modo == "v2" and t_fin >= 100:
        frase_arm += (
            " Incluye la liquidación de subsidios atrasados en el mes 100 tras el inicio de la "
            f"política en el mes {inicio_legalizacion}."
        )
    elif modo == "legacy":
        frase_arm += " Resultado reproducido bajo las reglas originales de v0 (con E14)."
    return f"{frase_coca} {frase_inst} {frase_arm}"


def sintesis_comparativa(
    df: pd.DataFrame, modo: str
) -> list[tuple[str, str, str, str]]:
    """Calcula 3 hallazgos deterministas al cierre entre los escenarios comparados.

    Devuelve tuplas `(titulo, escenario_lider, valor_formateado, detalle)`.
    """
    if df.empty:
        return []
    t_ini = int(df["tick"].min())
    t_fin = int(df["tick"].max())
    ini = df[df["tick"] == t_ini].groupby("escenario", sort=False).mean(numeric_only=True)
    fin = df[df["tick"] == t_fin].groupby("escenario", sort=False).mean(numeric_only=True)
    unidad_area = "ha" if modo == "v2" else "parcelas"

    # 1. Menor coca ilícita al cierre
    esc_coca = str(fin["coca_ilicita"].idxmin())
    val_coca = float(fin.loc[esc_coca, "coca_ilicita"])
    if "base" in fin.index and esc_coca != "base" and float(fin.loc["base", "coca_ilicita"]) > 0:
        ref = float(fin.loc["base", "coca_ilicita"])
        red = 100.0 * (ref - val_coca) / ref
        det_coca = f"−{formatear(red, 1)} % frente a base en el mes {t_fin}"
    elif len(fin) > 1:
        peor = float(fin["coca_ilicita"].max())
        esc_peor = str(fin["coca_ilicita"].idxmax())
        det_coca = f"Frente a {formatear(peor)} {unidad_area} en {esc_peor}"
    else:
        det_coca = f"Mes {t_fin} (escenario único seleccionado)"

    # 2. Mayor legitimidad alcanzada
    esc_leg = str(fin["legitimidad_prom"].idxmax())
    val_leg = float(fin.loc[esc_leg, "legitimidad_prom"])
    det_leg = (
        "Supera el umbral 0,50 de coaliciones"
        if val_leg > 0.50
        else "Por debajo del umbral 0,50 de coaliciones"
    )

    # 3. Menor presencia armada activa
    esc_arm = str(fin["armados_activos"].idxmin())
    val_arm = float(fin.loc[esc_arm, "armados_activos"])
    arm_ini = float(ini.loc[esc_arm, "armados_activos"]) if esc_arm in ini.index else val_arm
    det_arm = f"{_variacion_porcentual(arm_ini, val_arm).capitalize()} frente al mes {t_ini}"

    return [
        ("Menor coca ilícita al cierre", esc_coca, f"{formatear(val_coca)} {unidad_area}", det_coca),
        ("Mayor legitimidad estatal", esc_leg, f"{formatear(val_leg, 2)} / 1,00", det_leg),
        ("Menor presencia armada", esc_arm, f"{formatear(val_arm, 1)} agentes", det_arm),
    ]


def resumen_hitos(
    df: pd.DataFrame, nombres: dict[str, tuple[str, str]]
) -> pd.DataFrame:
    """Tabla compacta de medias en meses hito (0, 24, 60, 100 y cierre) para vista previa."""
    if df.empty:
        return pd.DataFrame()
    disponibles = {int(t) for t in df["tick"].unique()}
    ultimo = max(disponibles)
    hitos = sorted({t for t in (0, 24, 60, 100, ultimo) if t in disponibles})
    claves = (
        "coca_ilicita",
        "coca_legal",
        "porc_coop",
        "legitimidad_prom",
        "armados_activos",
        "riqueza_prom",
        "violencia_prom",
    )
    filas = []
    for mes in hitos:
        sub = df[df["tick"] == mes]
        fila: dict[str, object] = {"Mes": mes}
        for clave in claves:
            if clave not in sub.columns or clave not in nombres:
                continue
            titulo, unidad = nombres[clave]
            dec = 2 if clave in ("legitimidad_prom", "violencia_prom") else 1
            fila[f"{titulo} ({unidad})"] = formatear(float(sub[clave].mean()), dec)
        filas.append(fila)
    return pd.DataFrame(filas)


def resumen_territorial_mapa(corrida: CorridaConMapas, modo: str) -> dict[str, object]:
    """Calcula conteos de parcelas por estado y departamentos más afectados al cierre."""
    est_ini = corrida.estado[0]
    est_fin = corrida.estado[-1]
    viol_fin = corrida.violencia[-1]
    ultimo_mes = int(corrida.datos["tick"].max())

    total_colombia = int(np.sum(est_ini != FUERA))
    ilicita_ini = int(np.sum(est_ini == COCA_ILICITA))
    ilicita_fin = int(np.sum(est_fin == COCA_ILICITA))
    legal_ini = int(np.sum(est_ini == COCA_LEGAL))
    legal_fin = int(np.sum(est_fin == COCA_LEGAL))
    sin_coca_fin = int(np.sum(est_fin == SIN_COCA))

    filas_dep = []
    if modo != "legacy":
        deps = corrida.departamentos
        dentro = est_fin != FUERA
        for depto in sorted(set(deps[dentro].tolist())):
            if depto == "Fuera de Colombia":
                continue
            mascara = dentro & (deps == depto)
            n_ilic = int(np.sum(mascara & (est_fin == COCA_ILICITA)))
            n_leg = int(np.sum(mascara & (est_fin == COCA_LEGAL)))
            if n_ilic == 0 and n_leg == 0:
                continue
            viol_vals = viol_fin[mascara]
            viol_media = float(np.nanmean(viol_vals)) if np.any(np.isfinite(viol_vals)) else 0.0
            filas_dep.append({
                "Departamento": depto,
                "Coca ilícita (parcelas)": n_ilic,
                "Coca legal (parcelas)": n_leg,
                "Violencia media": round(viol_media, 2),
            })
        filas_dep.sort(
            key=lambda r: (
                -int(r["Coca ilícita (parcelas)"]),
                -int(r["Coca legal (parcelas)"]),
                -float(r["Violencia media"]),
                str(r["Departamento"]),
            )
        )
    top_df = pd.DataFrame(filas_dep[:8])
    return {
        "ultimo_mes": ultimo_mes,
        "total_colombia": total_colombia,
        "ilicita_ini": ilicita_ini,
        "ilicita_fin": ilicita_fin,
        "legal_ini": legal_ini,
        "legal_fin": legal_fin,
        "sin_coca_fin": sin_coca_fin,
        "top_departamentos": top_df,
    }
