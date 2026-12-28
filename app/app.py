"""Aplicación web del modelo de legalización regulada de la coca en Colombia.

Uso local:  streamlit run app/app.py
"""

import hashlib
import html
import inspect
import re
import sys
import threading
import time
from collections import OrderedDict
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# En Streamlit Community Cloud el paquete no se instala con pip (sus dependencias de SIG no
# hacen falta aquí): se importa desde src/, que también ubica los datos del repositorio.
RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from coca_abm import ESCENARIOS, Parametros
from coca_abm.config import (
    DEPARTAMENTOS_COLOMBIA,
    DEPARTAMENTOS_PARCIAL_DEFECTO,
    ENCLAVES_HISTORICOS,
)
from coca_abm.cooperative import ParametrosShapley
from coca_abm.tablero import (
    COALICIONES,
    COCA_ILICITA,
    COCA_LEGAL,
    FUERA,
    HECTAREAS_REFERENCIA_DEFECTO,
    NOMBRES_COALICIONES,
    NOMBRES_ESTADO,
    PATRONES_ESCENARIO,
    TEMAS_VALIDOS,
    Configuracion,
    PresetPais,
    avisos_parametros_inactivos,
    buscar_lote,
    cargar_configuracion_json,
    cargar_precalculados,
    colores_escenario_tema,
    configuracion_a_json,
    conteo_modificados_por_grupo,
    conteo_modificados_simulacion,
    correr_con_mapas,
    correr_lote,
    departamentos_parcial_modificados,
    factor_parcela_a_hectareas,
    formatear,
    hectareas_a_factor_parcela,
    indicadores,
    lectura_ejecutiva,
    limites_banda_visual,
    llave_lote,
    obtener_tema_ui,
    paleta_estado_mapa_tema,
    parametros_modificados,
    presets_pais,
    procesos_disponibles,
    resumen,
    resumen_hitos,
    resumen_seleccion_departamentos,
    resumen_territorial_mapa,
    serializar_csv,
    sintesis_comparativa,
    texto_resumen_departamentos,
)

CARPETA_PRECALCULADA = RAIZ / "app" / "precalculado"
MODO_POR_DEFECTO = "v2"  # Cambiar a "v1" en 1 línea si el equipo decide abrir en v1.
REPO_URL = "https://github.com/christianumb18/modelo-legalizacion-coca"

COLORES_ESCENARIO = colores_escenario_tema("claro")
PRINCIPALES = ("coca_ilicita", "porc_coop", "armados_activos", "riqueza_prom")
RESUMEN_CLAVE = ("coca_ilicita", "porc_coop", "legitimidad_prom", "armados_activos")
CULTIVOS_ECONOMIA = ("coca_ilicita", "coca_legal", "riqueza_prom", "transiciones_acum")
INSTITUCIONAL_TERRITORIO = (
    "porc_coop",
    "legitimidad_prom",
    "grievance_prom",
    "violencia_prom",
    "presencia_ilicita_prom",
    "tamano_coalicion_prom",
)
VISTAS = (
    "Simular escenario",
    "Comparar escenarios",
    "Mapa territorial",
    "Acerca del modelo",
)
ETIQUETAS_VISTA = {
    "Simular escenario": ":material/monitoring: Simular",
    "Comparar escenarios": ":material/compare_arrows: Comparar",
    "Mapa territorial": ":material/map: Mapa",
    "Acerca del modelo": ":material/menu_book: Acerca",
}
CAPAS_MAPA = (
    "Estado de la coca",
    "Violencia",
    "Presencia ilícita",
    "Campesinos con coca ilícita",
)
ETIQUETAS_CAPA_MAPA = {
    "Estado de la coca": "Estado de la coca",
    "Violencia": "Violencia",
    "Presencia ilícita": "Presencia ilícita",
    "Campesinos con coca ilícita": "Campesinos ilícitos",
}
ETIQUETAS_KPI = {
    "coca_ilicita": "Coca ilícita",
    "porc_coop": "Cooperación",
    "armados_activos": "Armados activos",
    "riqueza_prom": "Riqueza prom.",
}
PLOTLY_CONFIG = {
    "displaylogo": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
    "toImageButtonOptions": {"format": "png", "scale": 2},
}
_METRIC_PARAMS = inspect.signature(st.metric).parameters
_SOPORTA_DELTA_ARROW = "delta_arrow" in _METRIC_PARAMS
_SOPORTA_METRIC_BORDER = "border" in _METRIC_PARAMS

# --------------------------------------------------------------------------------------
# Sistema de diseño dual (Modo Claro / Modo Oscuro) alimentado por TEMAS_UI (WCAG 2.2 AA)
# --------------------------------------------------------------------------------------
def _construir_css_tema(tema: str = "claro") -> str:
    """Genera el bloque CSS simétrico a partir de los tokens de `obtener_tema_ui(tema)`."""
    t = obtener_tema_ui(tema)
    variables = f"""
    :root {{
        --c-bg-app: {t["fondo_app"]};
        --c-bg-hero-end: {t["fondo_gradiente_hero"]};
        --c-bg-sidebar: {t["fondo_sidebar"]};
        --c-bg-card: {t["fondo_tarjeta"]};
        --c-bg-elevated: {t["fondo_elevado"]};
        --c-border: {t["borde"]};
        --c-border-soft: {t["borde_suave"]};
        --c-border-interactive: {t["borde_interactivo"]};
        --c-text-primary: {t["texto_primario"]};
        --c-text-secondary: {t["texto_secundario"]};
        --c-text-subtle: {t["texto_sutil"]};
        --c-primary: {t["primario"]};
        --c-primary-hover: {t["primario_hover"]};
        --c-on-primary: {t["texto_sobre_primario"]};
        --c-accent-text: {t["acento_texto"]};
        --c-chip-bg: {t["chip_bg"]};
        --c-chip-border: {t["chip_borde"]};
        --c-chip-text: {t["chip_texto"]};
        --c-chip-primary-bg: {t["chip_primario_bg"]};
        --c-chip-primary-border: {t["chip_primario_borde"]};
        --c-chip-primary-text: {t["chip_primario_texto"]};
        --c-chip-ok-bg: {t["chip_ok_bg"]};
        --c-chip-ok-border: {t["chip_ok_borde"]};
        --c-chip-ok-text: {t["chip_ok_texto"]};
        --c-chip-warn-bg: {t["chip_warn_bg"]};
        --c-chip-warn-border: {t["chip_warn_borde"]};
        --c-chip-warn-text: {t["chip_warn_texto"]};
        --c-info-bg: {t["info_bg"]};
        --c-info-border: {t["info_borde"]};
        --c-info-text: {t["info_texto"]};
        --c-warn-bg: {t["aviso_bg"]};
        --c-warn-border: {t["aviso_borde"]};
        --c-warn-text: {t["aviso_texto"]};
        --c-ok-bg: {t["exito_bg"]};
        --c-ok-border: {t["exito_borde"]};
        --c-ok-text: {t["exito_texto"]};
        --c-err-bg: {t["error_bg"]};
        --c-err-border: {t["error_borde"]};
        --c-err-text: {t["error_texto"]};
    }}
    """
    base_editorial = """
    .block-container {
        padding-top: 3.1rem;
        padding-bottom: 2.2rem;
        max-width: 1420px;
    }
    [data-testid="stSidebar"] .block-container {
        padding-top: 0.9rem;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.42rem !important;
        line-height: 1.2 !important;
    }
    [data-testid="stMetricLabel"] p {
        font-size: 0.80rem !important;
        font-weight: 600 !important;
    }
    [data-testid="stMetricDelta"] {
        font-size: 0.75rem !important;
    }
    .hero-card {
        background: linear-gradient(135deg, var(--c-bg-card) 0%, var(--c-bg-hero-end) 100%);
        border: 1px solid var(--c-border);
        border-left: 5px solid var(--c-primary);
        border-radius: 12px;
        padding: 0.85rem 1.15rem;
        margin-bottom: 0.6rem;
    }
    .hero-eyebrow {
        font-size: 0.71rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--c-accent-text);
        margin: 0 0 0.15rem 0;
    }
    .hero-title {
        font-size: 1.38rem;
        font-weight: 750;
        color: var(--c-text-primary);
        line-height: 1.22;
        margin: 0 0 0.25rem 0;
    }
    .hero-sub {
        font-size: 0.89rem;
        color: var(--c-text-subtle);
        line-height: 1.42;
        margin: 0 0 0.58rem 0;
    }
    .chip-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.42rem;
        align-items: center;
    }
    .chip {
        display: inline-flex;
        align-items: center;
        gap: 0.35rem;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 0.2rem 0.62rem;
        border-radius: 999px;
        border: 1px solid var(--c-chip-border);
        background: var(--c-chip-bg);
        color: var(--c-chip-text);
    }
    .chip-primary {
        background: var(--c-chip-primary-bg);
        border-color: var(--c-chip-primary-border);
        color: var(--c-chip-primary-text);
    }
    .chip-ok {
        background: var(--c-chip-ok-bg);
        border-color: var(--c-chip-ok-border);
        color: var(--c-chip-ok-text);
    }
    .chip-warn {
        background: var(--c-chip-warn-bg);
        border-color: var(--c-chip-warn-border);
        color: var(--c-chip-warn-text);
    }
    .swatch-dot {
        width: 0.58rem;
        height: 0.58rem;
        border-radius: 999px;
        display: inline-block;
        flex-shrink: 0;
    }
    .exec-box {
        background: var(--c-bg-elevated);
        border: 1px solid var(--c-border);
        border-left: 4px solid var(--c-primary);
        border-radius: 10px;
        padding: 0.9rem 1.15rem;
        margin: 0.65rem 0 1.05rem 0;
        color: var(--c-text-primary);
        font-size: 0.94rem;
        line-height: 1.55;
    }
    .exec-label {
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: var(--c-accent-text);
        margin-bottom: 0.3rem;
    }
    .step-card {
        background: var(--c-bg-card);
        border: 1px solid var(--c-border);
        border-radius: 10px;
        padding: 0.85rem 1rem;
        height: 100%;
    }
    .step-num {
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: var(--c-chip-primary-text);
        background: var(--c-chip-primary-bg);
        border: 1px solid var(--c-chip-primary-border);
        padding: 0.14rem 0.5rem;
        border-radius: 999px;
        margin-bottom: 0.45rem;
    }
    .step-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: var(--c-text-primary);
        margin: 0 0 0.25rem 0;
    }
    .step-desc {
        font-size: 0.86rem;
        color: var(--c-text-subtle);
        line-height: 1.45;
        margin: 0;
    }
    .synth-card {
        background: var(--c-bg-card);
        border: 1px solid var(--c-border);
        border-radius: 10px;
        padding: 0.85rem 1rem;
        margin-bottom: 0.5rem;
    }
    .synth-kicker {
        font-size: 0.74rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: var(--c-text-subtle);
        margin-bottom: 0.25rem;
    }
    .synth-value {
        font-size: 1.38rem;
        font-weight: 750;
        color: var(--c-text-primary);
        line-height: 1.2;
        margin: 0.15rem 0 0.3rem 0;
    }
    .synth-detail {
        font-size: 0.84rem;
        color: var(--c-text-subtle);
        margin: 0;
    }
    .legend-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 0.55rem;
        margin: 0.35rem 0 0.7rem 0;
    }
    .legend-item {
        display: inline-flex;
        align-items: center;
        gap: 0.42rem;
        font-size: 0.83rem;
        font-weight: 600;
        color: var(--c-text-primary);
        background: var(--c-bg-elevated);
        border: 1px solid var(--c-border);
        border-radius: 8px;
        padding: 0.25rem 0.65rem;
    }
    .swatch {
        width: 0.88rem;
        height: 0.88rem;
        border-radius: 3px;
        border: 1px solid var(--c-border-interactive);
        display: inline-block;
        flex-shrink: 0;
    }
    .section-kicker {
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: var(--c-text-subtle);
        margin: 0.6rem 0 0.35rem 0;
    }
    .tabla-editorial-wrap {
        width: 100%;
        overflow-x: auto;
        border: 1px solid var(--c-border);
        border-radius: 10px;
        background: var(--c-bg-card);
        margin: 0.35rem 0 0.85rem 0;
    }
    .tabla-editorial {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.84rem;
        line-height: 1.4;
        color: var(--c-text-primary);
        background: var(--c-bg-card);
    }
    .tabla-editorial thead th {
        background: var(--c-bg-elevated);
        color: var(--c-text-primary);
        font-weight: 700;
        text-align: left;
        padding: 0.48rem 0.62rem;
        border-bottom: 1px solid var(--c-border);
        white-space: nowrap;
    }
    .tabla-editorial thead th.num,
    .tabla-editorial tbody td.num {
        text-align: right;
        font-variant-numeric: tabular-nums;
    }
    .tabla-editorial tbody th.row-hdr {
        font-weight: 600;
        color: var(--c-text-primary);
        text-align: left;
        padding: 0.45rem 0.62rem;
        border-bottom: 1px solid var(--c-border-soft);
        background: var(--c-bg-card);
    }
    .tabla-editorial tbody td {
        color: var(--c-text-secondary);
        padding: 0.45rem 0.62rem;
        border-bottom: 1px solid var(--c-border-soft);
        white-space: nowrap;
    }
    .tabla-editorial tbody tr:last-child td,
    .tabla-editorial tbody tr:last-child th.row-hdr {
        border-bottom: none;
    }
    .tabla-editorial tbody tr:hover td,
    .tabla-editorial tbody tr:hover th.row-hdr {
        background: var(--c-bg-elevated);
    }
    [data-testid="stButtonGroup"] button {
        padding-left: 0.65rem !important;
        padding-right: 0.65rem !important;
    }
    [data-testid="stButtonGroup"] [role="radiogroup"],
    [data-testid="stButtonGroup"] [role="toolbar"],
    [data-testid="stButtonGroup"] > div > div {
        flex-wrap: wrap !important;
        row-gap: 0.32rem !important;
    }
    @media (max-width: 768px) {
        .hero-title { font-size: 1.24rem; }
        .hero-card { padding: 0.8rem 0.95rem; }
        .tabla-editorial { font-size: 0.79rem; }
    }
    @media (max-width: 640px) {
        [data-testid="stButtonGroup"] {
            overflow: visible !important;
        }
        [data-testid="stButtonGroup"] > div {
            overflow: visible !important;
            flex-wrap: wrap !important;
            gap: 0.32rem !important;
        }
        [data-testid="stButtonGroup"] button {
            flex: 1 1 calc(50% - 0.35rem) !important;
            border-radius: 8px !important;
            margin-right: 0 !important;
        }
    }
    """
    modo_oscuro = ""
    if tema == "oscuro":
        modo_oscuro = """
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {
            background-color: var(--c-bg-app) !important;
            color: var(--c-text-primary) !important;
            color-scheme: dark;
        }
        [data-testid="stHeader"] {
            background-color: var(--c-bg-app) !important;
            border-bottom: 1px solid var(--c-border-soft);
        }
        [data-testid="stHeader"] button,
        [data-testid="stSidebarCollapseButton"] button,
        [data-testid="stExpandSidebarButton"] button {
            color: var(--c-text-primary) !important;
        }
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div:first-child {
            background-color: var(--c-bg-sidebar) !important;
            border-right: 1px solid var(--c-border) !important;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
        [data-testid="stHeadingWithActionElements"] * {
            color: var(--c-text-primary) !important;
        }
        [data-testid="stMarkdownContainer"],
        [data-testid="stMarkdownContainer"] p,
        [data-testid="stMarkdownContainer"] li {
            color: var(--c-text-primary);
        }
        [data-testid="stMarkdownContainer"] a {
            color: var(--c-accent-text) !important;
        }
        [data-testid="stMarkdownContainer"] code,
        .exec-box code {
            background-color: var(--c-bg-card) !important;
            color: var(--c-accent-text) !important;
            border: 1px solid var(--c-border) !important;
            border-radius: 4px;
            padding: 0.08rem 0.32rem;
            white-space: nowrap;
        }
        [data-testid="stMarkdownContainer"] table:not(.tabla-editorial) {
            width: 100%;
            border-collapse: collapse;
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-primary) !important;
        }
        [data-testid="stMarkdownContainer"] table:not(.tabla-editorial) th {
            background-color: var(--c-bg-elevated) !important;
            color: var(--c-text-primary) !important;
            border: 1px solid var(--c-border) !important;
        }
        [data-testid="stMarkdownContainer"] table:not(.tabla-editorial) td {
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-secondary) !important;
            border: 1px solid var(--c-border) !important;
        }
        [data-testid="stWidgetLabel"] p,
        [data-testid="stWidgetLabel"] label,
        [data-testid="stRadio"] label p,
        [data-testid="stRadioOption"] p {
            color: var(--c-text-primary) !important;
        }
        [data-testid="stRadioOption"]:not([data-selected]) > div > div:first-child {
            background-color: var(--c-bg-elevated) !important;
            border: 1.5px solid var(--c-border-interactive) !important;
        }
        [data-testid="stRadioOption"][data-selected] > div > div:first-child {
            background-color: var(--c-primary) !important;
            border-color: var(--c-primary) !important;
        }
        [data-testid="stCaptionContainer"],
        [data-testid="stCaptionContainer"] p,
        small {
            color: var(--c-text-subtle) !important;
        }
        [data-testid="stTooltipIcon"] svg {
            color: var(--c-text-subtle) !important;
            fill: currentColor;
        }
        [role="tooltip"],
        [data-testid="stTooltipContent"],
        [data-testid="stTooltipErrorContent"],
        div[data-baseweb="tooltip"] > div {
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-primary) !important;
            border: 1px solid var(--c-border-interactive) !important;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.48) !important;
        }
        [data-testid="stTooltipContent"] *,
        [data-testid="stTooltipErrorContent"] * {
            color: var(--c-text-primary) !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stForm"] {
            background-color: var(--c-bg-card) !important;
            border-color: var(--c-border) !important;
        }
        [data-testid="stExpander"],
        [data-testid="stExpander"] details,
        [data-testid="stExpanderDetails"] {
            background-color: var(--c-bg-card) !important;
            border-color: var(--c-border) !important;
            color: var(--c-text-primary) !important;
            border-radius: 8px;
        }
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary:focus,
        [data-testid="stExpander"] summary:focus-visible,
        [data-testid="stExpander"] summary:active,
        [data-testid="stExpander"] details[open] > summary {
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-primary) !important;
        }
        [data-testid="stExpander"] summary p,
        [data-testid="stExpander"] summary span,
        [data-testid="stExpander"] summary svg {
            color: var(--c-text-primary) !important;
        }
        [data-testid="stExpander"] summary:hover {
            background-color: var(--c-bg-elevated) !important;
            color: var(--c-text-primary) !important;
        }
        [data-testid="stMetric"] {
            background-color: var(--c-bg-card) !important;
            border-color: var(--c-border) !important;
        }
        [data-testid="stMetricLabel"] p {
            color: var(--c-text-secondary) !important;
        }
        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] div {
            color: var(--c-text-primary) !important;
        }
        [data-testid="stMetricDelta"] {
            background-color: var(--c-bg-elevated) !important;
            color: var(--c-text-secondary) !important;
            border: 1px solid var(--c-border) !important;
        }
        [data-testid="stMetricDelta"] * {
            color: var(--c-text-secondary) !important;
        }
        [data-testid="stSelectbox"] div:has(> input),
        [data-testid="stMultiSelect"] div:has(> [data-testid="stMultiSelectTagsContainer"]),
        [data-testid="stMultiSelectTagsContainer"],
        div[data-baseweb="select"] > div,
        div[data-baseweb="base-input"],
        [data-testid="stNumberInputContainer"],
        [data-testid="stTextInputRootElement"] > div {
            background-color: var(--c-bg-elevated) !important;
            border-color: var(--c-border-interactive) !important;
            color: var(--c-text-primary) !important;
        }
        [data-testid="stSelectbox"] input,
        [data-testid="stSelectbox"] svg,
        [data-testid="stSelectbox"] button,
        [data-testid="stMultiSelect"] input,
        [data-testid="stMultiSelect"] svg,
        [data-testid="stMultiSelect"] button[aria-label="Open"],
        [data-testid="stMultiSelect"] button[aria-label="Clear all"],
        div[data-baseweb="select"] span,
        div[data-baseweb="select"] input,
        div[data-baseweb="select"] svg,
        [data-testid="stNumberInputContainer"] input,
        [data-testid="stTextInputRootElement"] input {
            color: var(--c-text-primary) !important;
            -webkit-text-fill-color: var(--c-text-primary) !important;
            background-color: transparent !important;
        }
        [data-testid="stSelectbox"] input::placeholder,
        [data-testid="stMultiSelect"] input::placeholder,
        [data-testid="stTextInputRootElement"] input::placeholder,
        div[data-baseweb="select"] input::placeholder {
            color: var(--c-text-subtle) !important;
            -webkit-text-fill-color: var(--c-text-subtle) !important;
        }
        [data-testid="stNumberInputContainer"] button {
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-primary) !important;
            border-color: var(--c-border) !important;
        }
        [data-testid="stNumberInputContainer"] button:hover {
            background-color: var(--c-primary) !important;
            color: var(--c-on-primary) !important;
        }
        [data-testid="stMultiSelect"] [data-tag],
        span[data-baseweb="tag"] {
            background-color: var(--c-chip-primary-bg) !important;
            color: var(--c-chip-primary-text) !important;
            border: 1px solid var(--c-chip-primary-border) !important;
        }
        [data-testid="stMultiSelect"] [data-tag] *,
        span[data-baseweb="tag"] span,
        span[data-baseweb="tag"] svg {
            color: var(--c-chip-primary-text) !important;
            fill: currentColor !important;
        }
        [data-testid="stSelectboxVirtualDropdown"],
        [data-testid="stMultiSelectDropdown"],
        div[data-baseweb="popover"],
        div[data-baseweb="popover"] > div,
        ul[data-baseweb="menu"],
        [role="listbox"] {
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-primary) !important;
            border: 1px solid var(--c-border) !important;
        }
        [role="option"],
        ul[data-baseweb="menu"] li {
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-primary) !important;
        }
        [role="option"]:hover,
        [role="option"][aria-selected="true"],
        [role="option"][data-focused="true"],
        [role="option"][data-selected="true"],
        ul[data-baseweb="menu"] li:hover {
            background-color: var(--c-bg-elevated) !important;
            color: var(--c-accent-text) !important;
        }
        [data-testid="stSliderTickBarMin"],
        [data-testid="stSliderTickBarMax"],
        [data-testid="stThumbValue"] {
            color: var(--c-text-secondary) !important;
        }
        [data-testid="stFileUploaderDropzone"] {
            background-color: var(--c-bg-elevated) !important;
            border: 1px dashed var(--c-border-interactive) !important;
            color: var(--c-text-primary) !important;
        }
        [data-testid="stFileUploaderDropzone"] span,
        [data-testid="stFileUploaderDropzone"] small,
        [data-testid="stFileUploaderDropzone"] svg {
            color: var(--c-text-secondary) !important;
        }
        [data-testid="stFileUploaderFile"] {
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-primary) !important;
        }
        button[kind="secondary"],
        button[kind="secondaryFormSubmit"],
        [data-testid="stDownloadButton"] button,
        [data-testid="stFileUploaderDropzone"] button {
            background-color: var(--c-bg-elevated) !important;
            color: var(--c-text-primary) !important;
            border: 1px solid var(--c-border-interactive) !important;
        }
        button[kind="secondary"]:hover:not(:disabled),
        button[kind="secondaryFormSubmit"]:hover:not(:disabled),
        [data-testid="stDownloadButton"] button:hover:not(:disabled),
        [data-testid="stFileUploaderDropzone"] button:hover:not(:disabled) {
            background-color: var(--c-chip-primary-bg) !important;
            color: var(--c-chip-primary-text) !important;
            border-color: var(--c-chip-primary-border) !important;
        }
        button[kind="primary"],
        button[kind="primaryFormSubmit"] {
            background-color: var(--c-primary) !important;
            color: var(--c-on-primary) !important;
            border: 1px solid var(--c-primary) !important;
        }
        button[kind="primary"]:hover:not(:disabled),
        button[kind="primaryFormSubmit"]:hover:not(:disabled) {
            background-color: var(--c-primary-hover) !important;
            border-color: var(--c-primary-hover) !important;
        }
        [data-testid="stButtonGroup"] button {
            background-color: var(--c-bg-card) !important;
            color: var(--c-text-secondary) !important;
            border: 1px solid var(--c-border-interactive) !important;
        }
        [data-testid="stButtonGroup"] button p,
        [data-testid="stButtonGroup"] button span {
            color: inherit !important;
        }
        [data-testid="stButtonGroup"] button:hover:not([data-selected]) {
            background-color: var(--c-bg-elevated) !important;
            color: var(--c-text-primary) !important;
        }
        [data-testid="stButtonGroup"] button[data-selected] {
            background-color: var(--c-primary) !important;
            color: var(--c-on-primary) !important;
            border: 1px solid var(--c-primary) !important;
        }
        [data-testid="stButtonGroup"] button[data-selected] p,
        [data-testid="stButtonGroup"] button[data-selected] span {
            color: var(--c-on-primary) !important;
        }
        [data-testid="stTabs"] [role="tablist"],
        div[data-baseweb="tab-list"] {
            border-bottom-color: var(--c-border) !important;
        }
        [data-testid="stTabs"] [role="tab"],
        [data-testid="stTabs"] [role="tab"] p,
        button[data-baseweb="tab"],
        button[data-baseweb="tab"] p {
            color: var(--c-text-subtle) !important;
            background-color: transparent !important;
        }
        [data-testid="stTabs"] [role="tab"][aria-selected="true"],
        [data-testid="stTabs"] [role="tab"][aria-selected="true"] p,
        button[data-baseweb="tab"][aria-selected="true"],
        button[data-baseweb="tab"][aria-selected="true"] p {
            color: var(--c-accent-text) !important;
        }
        [data-testid="stTabsScrollLeft"],
        [data-testid="stTabsScrollRight"],
        [data-testid="stTabsScrollLeft"] button,
        [data-testid="stTabsScrollRight"] button {
            background: var(--c-bg-app) !important;
            color: var(--c-text-primary) !important;
        }
        div[data-baseweb="tab-highlight"] {
            background-color: var(--c-accent-text) !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) {
            background-color: var(--c-info-bg) !important;
            border: 1px solid var(--c-info-border) !important;
            color: var(--c-info-text) !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) p,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) svg {
            color: var(--c-info-text) !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {
            background-color: var(--c-warn-bg) !important;
            border: 1px solid var(--c-warn-border) !important;
            color: var(--c-warn-text) !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) p,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) svg {
            color: var(--c-warn-text) !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {
            background-color: var(--c-ok-bg) !important;
            border: 1px solid var(--c-ok-border) !important;
            color: var(--c-ok-text) !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) p,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) svg {
            color: var(--c-ok-text) !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {
            background-color: var(--c-err-bg) !important;
            border: 1px solid var(--c-err-border) !important;
            color: var(--c-err-text) !important;
        }
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) p,
        [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) svg {
            color: var(--c-err-text) !important;
        }
        """
    return f"<style>{variables}{base_editorial}{modo_oscuro}</style>"


def _inyectar_estilos(tema: str = "claro") -> None:
    st.markdown(_construir_css_tema(tema), unsafe_allow_html=True)


def _tabla_tematica_html(
    df: pd.DataFrame,
    *,
    mostrar_indice: bool = False,
    titulo_indice: str = "",
    formatos: dict[str, object] | None = None,
    etiqueta_aria: str = "Tabla de resultados",
) -> str:
    """Construye una tabla HTML semántica y accesible adaptada a los tokens CSS del tema."""
    formatos = formatos or {}
    cols = list(df.columns)
    es_num = {col: bool(pd.api.types.is_numeric_dtype(df[col])) for col in cols}

    encabezados: list[str] = []
    if mostrar_indice:
        encabezados.append(f'<th scope="col">{html.escape(titulo_indice)}</th>')
    for col in cols:
        cls = ' class="num"' if es_num[col] else ""
        encabezados.append(f'<th scope="col"{cls}>{html.escape(str(col))}</th>')

    filas_html: list[str] = []
    for idx, fila in df.iterrows():
        celdas: list[str] = []
        if mostrar_indice:
            celdas.append(f'<th scope="row" class="row-hdr">{html.escape(str(idx))}</th>')
        for col in cols:
            val = fila[col]
            if pd.isna(val):
                texto = "—"
            elif col in formatos and callable(formatos[col]):
                texto = str(formatos[col](val))
            elif isinstance(val, float | np.floating):
                texto = formatear(float(val), 2)
            else:
                texto = str(val)
            cls = ' class="num"' if es_num[col] else ""
            celdas.append(f"<td{cls}>{html.escape(texto)}</td>")
        filas_html.append(f"<tr>{''.join(celdas)}</tr>")

    return (
        f'<div class="tabla-editorial-wrap" role="region" '
        f'aria-label="{html.escape(etiqueta_aria)}" tabindex="0">'
        f'<table class="tabla-editorial">'
        f"<thead><tr>{''.join(encabezados)}</tr></thead>"
        f"<tbody>{''.join(filas_html)}</tbody>"
        f"</table></div>"
    )


def _render_tabla_tematica(
    df: pd.DataFrame,
    *,
    mostrar_indice: bool = False,
    titulo_indice: str = "",
    formatos: dict[str, object] | None = None,
    etiqueta_aria: str = "Tabla de resultados",
) -> None:
    st.markdown(
        _tabla_tematica_html(
            df,
            mostrar_indice=mostrar_indice,
            titulo_indice=titulo_indice,
            formatos=formatos,
            etiqueta_aria=etiqueta_aria,
        ),
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------------------
# Caché concurrente (LRU + Lock): solo vuelve a correr el modelo si cambian parámetros
# --------------------------------------------------------------------------------------
PROCESOS = procesos_disponibles()
MAX_LOTES = 20


@st.cache_resource
def _precalculados() -> dict[str, pd.DataFrame]:
    """Lotes que vienen corridos en el repositorio (configuración inicial de cada versión)."""
    return cargar_precalculados(CARPETA_PRECALCULADA)


@st.cache_resource
def _resultados() -> tuple[OrderedDict[str, pd.DataFrame], threading.Lock]:
    """Caché LRU compartida entre sesiones con bloqueo de hilos para acceso concurrente.

    No se usa st.cache_data sobre la función que corre el modelo porque esa función
    actualiza la barra de progreso, y Streamlit no puede repetir ese efecto cuando
    otra sesión (o la misma, tras recargar) toma el resultado de la caché.
    """
    return OrderedDict(), threading.Lock()


@st.cache_data(show_spinner="Simulando y guardando el mapa de cada mes...", max_entries=5)
def mapas(config: Configuracion):
    return correr_con_mapas(config)


def correr(config, escenarios, semillas) -> tuple[pd.DataFrame, str]:
    """Ejecuta o recupera de caché el lote solicitado junto con la etiqueta de origen."""
    if (df := buscar_lote(_precalculados(), config, escenarios, semillas)) is not None:
        return df, "Resultado cargado desde datos precalculados (instantáneo)."

    guardados, bloqueo = _resultados()
    llave = llave_lote(config, escenarios, semillas)
    with bloqueo:
        if llave in guardados:
            guardados.move_to_end(llave)
        if (df := buscar_lote(guardados, config, escenarios, semillas)) is not None:
            return df, "Resultado cargado desde caché en memoria (instantáneo)."

    inicio_t = time.perf_counter()
    barra = st.progress(0.0, text="Preparando la simulación...")
    df = correr_lote(
        config,
        tuple(escenarios),
        tuple(semillas),
        progreso=lambda f, texto: barra.progress(f, text=f"Simulando: {texto}"),
        procesos=PROCESOS,
    )
    barra.empty()
    duracion = time.perf_counter() - inicio_t

    with bloqueo:
        guardados[llave] = df
        guardados.move_to_end(llave)
        while len(guardados) > MAX_LOTES:
            guardados.popitem(last=False)
    return df.copy(), f"Simulado en vivo en {formatear(duracion, 1)} s."


# --------------------------------------------------------------------------------------
# Componentes visuales: Hero, guía rápida, KPIs, gráficos Plotly, tablas y descargas
# --------------------------------------------------------------------------------------
def _chip_origen(origen: str | None) -> tuple[str, str] | None:
    if not origen:
        return None
    if "precalculados" in origen:
        return ("Precalculado instantáneo", "chip-ok")
    if "caché en memoria" in origen:
        return ("Caché instantánea", "chip-ok")
    return (origen.rstrip("."), "chip-primary")


def _etiqueta_parcial_hero(config: Configuracion, escenarios_activos: list[str]) -> str | None:
    if config.modo == "legacy" or "parcial" not in escenarios_activos:
        return None
    if len(escenarios_activos) > 1 and not departamentos_parcial_modificados(config):
        return None
    n_d, n_p, _ = resumen_seleccion_departamentos(config.params.departamentos_parcial)
    suf = "depto" if n_d == 1 else "deptos"
    return f"Parcial: {n_d} {suf} · {n_p} parc."


def _render_hero(
    placeholder,
    *,
    modo: str,
    vista: str,
    escenario: str,
    n_corridas: int,
    horizonte: int,
    n_cambios: int,
    origen: str | None = None,
    etiqueta_parcial: str | None = None,
) -> None:
    etiqueta_horiz = "120 meses (E14)" if modo == "legacy" else f"{horizonte} meses"
    etiqueta_esc = (
        "Comparativa multiescenario"
        if vista == "Comparar escenarios"
        else f"Escenario: {escenario}"
    )
    chips = [
        (f"Modelo {modo}", "chip-primary"),
        (etiqueta_esc, "chip"),
        (f"{n_corridas} corrida(s) · {etiqueta_horiz}", "chip"),
    ]
    if etiqueta_parcial:
        chips.append((etiqueta_parcial, "chip-primary"))
    if n_cambios > 0:
        suf = "ajuste activo" if n_cambios == 1 else "ajustes activos"
        chips.append((f"{n_cambios} {suf}", "chip-warn"))
    else:
        chips.append(("Línea base oficial", "chip-ok"))
    if chip_ori := _chip_origen(origen):
        chips.append(chip_ori)

    chips_html = "".join(
        f'<span class="chip {cls}">{html.escape(texto)}</span>' for texto, cls in chips
    )
    placeholder.markdown(
        f"""
        <div class="hero-card">
            <div class="hero-eyebrow">
                Universidad Manuela Beltrán · Simulación Basada en Agentes (ABM)
            </div>
            <div class="hero-title">
                Simulador de legalización regulada de la coca en Colombia
            </div>
            <p class="hero-sub">
                Explora cómo distintas políticas de regulación, cumplimiento estatal y
                erradicación transforman los cultivos, la economía campesina y la dinámica
                territorial en Colombia.
            </p>
            <div class="chip-row">{chips_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_guia_rapida() -> None:
    with st.expander("¿Primera vez aquí? Cómo usar el simulador en 3 pasos", expanded=False):
        c1, c2, c3 = st.columns(3)
        pasos = (
            (
                "Paso 1",
                "Elige un escenario o preset",
                (
                    "Selecciona un escenario de política en la barra lateral o carga un preset "
                    "demostrativo de país en 1 clic."
                ),
            ),
            (
                "Paso 2",
                "Ajusta políticas o usa la línea base",
                (
                    "Modifica legitimidad, cumplimiento o erradicación —o abre los ajustes "
                    "avanzados— y pulsa Simular."
                ),
            ),
            (
                "Paso 3",
                "Analiza, compara y recorre el mapa",
                (
                    "Revisa la interpretación ejecutiva, contrasta los 5 escenarios con IC 95 % "
                    "o anima el mapa departamental mes a mes."
                ),
            ),
        )
        for col, (num, titulo, desc) in zip((c1, c2, c3), pasos):
            col.markdown(
                f"""
                <div class="step-card">
                    <span class="step-num">{num}</span>
                    <div class="step-title">{titulo}</div>
                    <p class="step-desc">{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _formato_hover(indicador: str, unidad: str, tiene_ic: bool) -> str:
    fmt = ",.2f" if indicador in (
        "legitimidad_prom",
        "grievance_prom",
        "violencia_prom",
        "presencia_ilicita_prom",
        "tamano_coalicion_prom",
    ) else ",.1f"
    if tiene_ic:
        return (
            f"<b>%{{fullData.name}}</b>: %{{y:{fmt}}} ± %{{customdata:{fmt}}} "
            f"{html.escape(unidad)}<extra></extra>"
        )
    return f"<b>%{{fullData.name}}</b>: %{{y:{fmt}}} {html.escape(unidad)}<extra></extra>"


def grafico_indicador(
    df: pd.DataFrame,
    indicador: str,
    nombres: dict,
    modo: str,
    inicio_legalizacion: int = 24,
    tema: str = "claro",
) -> go.Figure:
    """Media por escenario con banda IC 95 % recortada visualmente e hitos de política."""
    t = obtener_tema_ui(tema)
    paleta_esc = colores_escenario_tema(tema)
    opacidad_banda = 0.18 if tema == "oscuro" else 0.15
    titulo, unidad = nombres[indicador]
    ymin, ymax = limites_banda_visual(indicador, modo)
    fig = go.Figure()
    escenarios_presentes: list[str] = []
    ultimo_tick = int(df["tick"].max()) if not df.empty else 0

    for escenario, r in resumen(df, indicador).groupby("escenario", sort=False):
        escenarios_presentes.append(str(escenario))
        color = paleta_esc[escenario]
        tiene_ic = bool(r["n"].max() > 1)
        margen = (r["superior"] - r["media"]).to_numpy(dtype=float)
        if tiene_ic:
            sup = r["superior"].clip(lower=ymin, upper=ymax)
            inf = r["inferior"].clip(lower=ymin, upper=ymax)
            fig.add_trace(
                go.Scatter(
                    x=pd.concat([r["tick"], r["tick"][::-1]]),
                    y=pd.concat([sup, inf[::-1]]),
                    fill="toself",
                    fillcolor=color,
                    opacity=opacidad_banda,
                    line={"width": 0},
                    hoverinfo="skip",
                    showlegend=False,
                    legendgroup=escenario,
                )
            )
        fig.add_trace(
            go.Scatter(
                x=r["tick"],
                y=r["media"],
                name=escenario,
                customdata=margen if tiene_ic else None,
                hovertemplate=_formato_hover(indicador, unidad, tiene_ic),
                line={
                    "color": color,
                    "width": 2.4,
                    "dash": PATRONES_ESCENARIO[escenario],
                },
                legendgroup=escenario,
            )
        )

    # Hitos verticales discretos según escenario y horizonte real (etiquetas cortas sin solape)
    mes_leg = 24 if modo == "legacy" else int(inicio_legalizacion)
    hay_legalizacion = any(e != "base" for e in escenarios_presentes)
    if hay_legalizacion and 0 < mes_leg <= ultimo_tick:
        fig.add_vline(
            x=mes_leg,
            line_width=1.2,
            line_dash="dot",
            line_color=t["hito_line"],
            annotation_text=f"m{mes_leg}",
            annotation_position="top right",
            annotation_font={"size": 10, "color": t["hito_text"]},
            annotation_yshift=4,
        )
    if "total-realista" in escenarios_presentes and modo == "v2" and ultimo_tick >= 100:
        color_m100 = paleta_esc["total-realista"]
        fig.add_vline(
            x=100,
            line_width=1.2,
            line_dash="dot",
            line_color=color_m100,
            annotation_text="m100",
            annotation_position="top left",
            annotation_font={"size": 10, "color": color_m100},
            annotation_yshift=4,
        )

    mostrar_leyenda = len(escenarios_presentes) > 1
    fig.update_layout(
        title={
            "text": f"<b>{titulo}</b>",
            "font": {"size": 14, "color": t["texto_primario"]},
            "x": 0.0,
            "xanchor": "left",
        },
        font={
            "family": "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
            "size": 12,
            "color": t["texto_secundario"],
        },
        paper_bgcolor=t["paper_bg"],
        plot_bgcolor=t["plot_bg"],
        height=350 if mostrar_leyenda else 315,
        margin={"l": 52, "r": 14, "t": 48, "b": 84 if mostrar_leyenda else 36},
        xaxis={
            "title": {
                "text": "Mes (tick)",
                "font": {"size": 11, "color": t["texto_sutil"]},
                "standoff": 6,
            },
            "tickfont": {"color": t["texto_secundario"]},
            "gridcolor": t["grid_color"],
            "zeroline": False,
            "showline": True,
            "linecolor": t["axis_color"],
            "automargin": True,
        },
        yaxis={
            "title": {
                "text": unidad,
                "font": {"size": 11, "color": t["texto_sutil"]},
                "standoff": 8,
            },
            "tickfont": {"color": t["texto_secundario"]},
            "gridcolor": t["grid_color"],
            "zeroline": True,
            "zerolinecolor": t["axis_color"],
            "separatethousands": True,
            "automargin": True,
        },
        hovermode="x unified",
        hoverlabel={
            "bgcolor": t["hover_bg"],
            "bordercolor": t["hover_border"],
            "font": {"color": t["hover_text"], "size": 12},
        },
        showlegend=mostrar_leyenda,
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.28,
            "xanchor": "center",
            "x": 0.5,
            "font": {"size": 10.5, "color": t["texto_primario"]},
        },
    )
    return fig


def cuadricula(
    df: pd.DataFrame,
    elegidos,
    nombres: dict,
    modo: str,
    inicio_legalizacion: int = 24,
    prefijo_key: str = "grid",
    tema: str = "claro",
) -> None:
    columnas = st.columns(2)
    for i, indicador in enumerate(elegidos):
        with columnas[i % 2]:
            st.plotly_chart(
                grafico_indicador(
                    df, indicador, nombres, modo, inicio_legalizacion, tema=tema
                ),
                key=f"plt_{prefijo_key}_{indicador}",
                theme=None,
                config=PLOTLY_CONFIG,
            )


def tabla_final(df: pd.DataFrame, nombres: dict) -> pd.DataFrame:
    ultimo = df["tick"].max()
    filas = {}
    for indicador, (titulo, unidad) in nombres.items():
        r = resumen(df[df["tick"] == ultimo], indicador).set_index("escenario")
        for escenario, fila in r.iterrows():
            texto = formatear(fila["media"], 2)
            if fila["n"] > 1:
                texto += f" ± {formatear(fila['superior'] - fila['media'], 2)}"
            filas.setdefault(f"{titulo} ({unidad})", {})[escenario] = texto
    return pd.DataFrame(filas).T


def _nombre_archivo_exportacion(
    prefijo: str, modo: str, personalizado: bool, extension: str
) -> str:
    sufijo = "_personalizado" if personalizado else ""
    return f"{prefijo}_{modo}{sufijo}.{extension}"


def descargar(
    df: pd.DataFrame,
    prefijo: str,
    config: Configuracion,
    n_corridas: int,
    personalizado: bool,
    descripcion: str = "",
    mostrar_vista_previa: bool = False,
    nombres: dict | None = None,
) -> None:
    with st.container(border=True):
        st.markdown(
            '<div class="section-kicker">Exportación reproducible y datos</div>',
            unsafe_allow_html=True,
        )
        c1, c2 = st.columns(2)
        nombre_csv = _nombre_archivo_exportacion(prefijo, config.modo, personalizado, "csv")
        nombre_json = _nombre_archivo_exportacion(
            f"configuracion_{prefijo}", config.modo, personalizado, "json"
        )
        c1.download_button(
            "Descargar CSV (17 columnas)",
            serializar_csv(df),
            file_name=nombre_csv,
            mime="text/csv",
            width="stretch",
            help="Formato oficial UTF-8 con BOM listo para Excel y validable con contrato.validar().",
        )
        c2.download_button(
            "Descargar configuración (JSON)",
            configuracion_a_json(config, n_corridas, descripcion=descripcion).encode("utf-8"),
            file_name=nombre_json,
            mime="application/json",
            width="stretch",
            help="Guarda parámetros, versión, fecha UTC y huella SHA-256 para replicar la corrida.",
        )
        if mostrar_vista_previa and nombres is not None:
            with st.expander(
                "Vista previa de los datos (hitos clave y últimos registros)", expanded=False
            ):
                hitos = resumen_hitos(df, nombres)
                if not hitos.empty:
                    st.caption("Resumen promedio en meses hito de la simulación")
                    _render_tabla_tematica(
                        hitos, etiqueta_aria="Resumen promedio en meses hito"
                    )
                st.caption("Últimos 10 registros del archivo CSV oficial (17 columnas)")
                _render_tabla_tematica(
                    df.tail(10), etiqueta_aria="Últimos 10 registros CSV oficial"
                )


def _metric_sin_flecha(col, etiqueta: str, valor: str, detalle: str, ayuda: str) -> None:
    kwargs: dict[str, object] = {"delta": detalle, "delta_color": "off", "help": ayuda}
    if _SOPORTA_DELTA_ARROW:
        kwargs["delta_arrow"] = "off"
    if _SOPORTA_METRIC_BORDER:
        kwargs["border"] = True
    col.metric(etiqueta, valor, **kwargs)


def _construir_mapa_plotly(corrida, capa: str, tema: str = "claro") -> go.Figure:
    """Construye el mapa animado con paleta Okabe-Ito y controles adaptados al tema activo."""
    t_ui = obtener_tema_ui(tema)
    paleta_mapa = paleta_estado_mapa_tema(tema)
    deps = corrida.departamentos
    pxc = corrida.pxcor
    pyc = corrida.pycor

    if capa == "Estado de la coca":
        colores = [paleta_mapa[k] for k in range(4)]
        escala = []
        for k, color in enumerate(colores):
            escala += [[k / len(colores), color], [(k + 1) / len(colores), color]]
        fig = px.imshow(
            corrida.estado,
            animation_frame=0,
            zmin=-0.5,
            zmax=3.5,
            color_continuous_scale=escala,
            aspect="equal",
        )
        fig.update_coloraxes(showscale=False)
        lookup_estado = np.array([NOMBRES_ESTADO[k] for k in range(4)], dtype=object)
        plantilla = (
            "<b>%{customdata[0]}</b><br>"
            "Parcela (%{customdata[1]}, %{customdata[2]})<br>"
            "Estado: %{customdata[3]}<extra></extra>"
        )
        cd0 = np.stack([deps, pxc, pyc, lookup_estado[corrida.estado[0]]], axis=-1)
        fig.data[0].customdata = cd0
        fig.data[0].hovertemplate = plantilla
        for idx_frame, frame in enumerate(fig.frames):
            frame.data[0].customdata = np.stack(
                [deps, pxc, pyc, lookup_estado[corrida.estado[idx_frame]]], axis=-1
            )
            frame.data[0].hovertemplate = plantilla
    else:
        datos, plantilla, titulo_barra = {
            "Violencia": (
                corrida.violencia,
                (
                    "<b>%{customdata[0]}</b><br>Parcela (%{customdata[1]}, %{customdata[2]})<br>"
                    "Violencia: %{z:.2f} (índice 0–1)<extra></extra>"
                ),
                "Índice",
            ),
            "Presencia ilícita": (
                corrida.presencia_ilicita,
                (
                    "<b>%{customdata[0]}</b><br>Parcela (%{customdata[1]}, %{customdata[2]})<br>"
                    "Presencia ilícita: %{z:.2f} (índice 0–1)<extra></extra>"
                ),
                "Índice",
            ),
            "Campesinos con coca ilícita": (
                corrida.campesinos_ilicitos.astype(float),
                (
                    "<b>%{customdata[0]}</b><br>Parcela (%{customdata[1]}, %{customdata[2]})<br>"
                    "Campesinos ilícitos: %{z:.0f}<extra></extra>"
                ),
                "Hogares",
            ),
        }[capa]
        datos = np.where(corrida.estado == FUERA, np.nan, datos)
        fig = px.imshow(
            datos,
            animation_frame=0,
            color_continuous_scale="YlOrRd",
            zmin=0,
            zmax=float(np.nanmax(datos)) or 1.0,
            aspect="equal",
        )
        fig.update_coloraxes(
            colorbar={
                "title": {
                    "text": titulo_barra,
                    "font": {"color": t_ui["texto_primario"], "size": 12},
                },
                "tickfont": {"color": t_ui["texto_secundario"], "size": 11},
                "outlinecolor": t_ui["borde"],
                "outlinewidth": 1,
                "thickness": 14,
                "len": 0.78,
            }
        )
        cd = np.stack([deps, pxc, pyc], axis=-1)
        fig.data[0].customdata = cd
        fig.data[0].hovertemplate = plantilla
        for frame in fig.frames:
            frame.data[0].customdata = cd
            frame.data[0].hovertemplate = plantilla

    fig.update_layout(
        height=490,
        margin={"l": 4, "r": 4, "t": 6, "b": 4},
        paper_bgcolor=t_ui["paper_bg"],
        plot_bgcolor=t_ui["plot_bg"],
        font={"color": t_ui["texto_primario"]},
        hoverlabel={
            "bgcolor": t_ui["hover_bg"],
            "bordercolor": t_ui["hover_border"],
            "font": {"color": t_ui["hover_text"], "size": 12},
        },
    )
    fig.update_xaxes(showticklabels=False, title="", constrain="domain")
    fig.update_yaxes(showticklabels=False, title="", scaleanchor="x", scaleratio=1)
    if fig.layout.updatemenus:
        menu = fig.layout.updatemenus[0]
        menu.bgcolor = t_ui["fondo_elevado"]
        menu.bordercolor = t_ui["borde_interactivo"]
        menu.borderwidth = 1
        menu.font = {"color": t_ui["texto_primario"], "size": 12}
    if fig.layout.sliders:
        slider = fig.layout.sliders[0]
        slider.bgcolor = t_ui["fondo_elevado"]
        slider.activebgcolor = t_ui["primario"]
        slider.bordercolor = t_ui["borde_interactivo"]
        slider.borderwidth = 1
        slider.currentvalue = {
            "prefix": "Mes: ",
            "visible": True,
            "font": {"size": 13, "color": t_ui["texto_primario"]},
        }
        slider.ticklen = 0
        slider.font = {"size": 1, "color": "rgba(0,0,0,0)"}
    return fig


def _render_leyenda_mapa_okabe_ito(tema: str = "claro") -> None:
    paleta_mapa = paleta_estado_mapa_tema(tema)
    items = "".join(
        f'<span class="legend-item">'
        f'<span class="swatch" style="background:{paleta_mapa[k]};"></span>'
        f"{html.escape(NOMBRES_ESTADO[k])}</span>"
        for k in range(4)
    )
    st.markdown(f'<div class="legend-bar">{items}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------------------
# Estado de sesión: inicialización, restablecimiento, presets y carga JSON
# --------------------------------------------------------------------------------------
def _valores_parametros_defecto() -> dict[str, object]:
    """Valores oficiales de la línea base para inicializar y restablecer los controles."""
    p = Parametros()
    sh = ParametrosShapley()
    return {
        "p_legitimidad": float(p.legitimidad),
        "p_cumplimiento": float(p.cumplimiento),
        "p_prob_erradicacion": float(p.prob_erradicacion),
        "p_inicio": int(p.inicio_legalizacion),
        "p_horizonte": int(p.horizonte_ticks),
        "p_departamentos_parcial": list(DEPARTAMENTOS_PARCIAL_DEFECTO),
        "p_coaliciones": COALICIONES[0],
        "p_alfa2": float(sh.alfa2),
        "p_alfa10": float(sh.alfa10),
        "p_beta": float(sh.beta),
        "p_num_campesinos": int(p.num_campesinos),
        "p_num_policias": int(p.num_policias),
        "p_num_armados": int(p.num_armados),
        "p_vision": int(p.vision),
        "p_hectareas_ref": int(HECTAREAS_REFERENCIA_DEFECTO),
        "p_impuesto_legal": float(p.impuesto_legal),
        "p_precio_hoja_coca": int(p.precio_hoja_coca),
        "p_precio_pasta_coca": int(p.precio_pasta_coca),
        "p_precio_cacao": int(p.precio_cacao),
        "p_precio_clorhidrato": int(p.precio_clorhidrato),
        "p_costo_procesamiento": int(p.costo_procesamiento),
        "p_sub_AAI": int(p.subsidios["AAI"]),
        "p_sub_ATI": int(p.subsidios["ATI"]),
        "p_sub_SA": int(p.subsidios["SA"]),
        "p_sub_PPCC": int(p.subsidios["PPCC"]),
        "p_sub_PPCL": int(p.subsidios["PPCL"]),
        "p_tasa_crecimiento": float(p.tasa_crecimiento),
        "p_violencia_sd": float(p.violencia_sd),
        "p_umbral_movimiento": float(p.umbral_movimiento),
        "p_tasa_abandono_coca": float(p.tasa_abandono_coca),
        "p_sensibilidad_confianza": float(p.sensibilidad_confianza),
        "p_efecto_erradicacion_stock": float(p.efecto_erradicacion_stock),
        "p_tasa_reincorporacion_policia": float(p.tasa_reincorporacion_policia),
        "p_epsilon_inicial": float(p.epsilon_inicial),
        "p_descripcion_json": "",
    }


def _inicializar_estado() -> None:
    st.session_state.setdefault("tema_ui", "claro")
    if st.session_state["tema_ui"] not in TEMAS_VALIDOS:
        st.session_state["tema_ui"] = "claro"
    st.session_state.setdefault("nav_vista", VISTAS[0])
    st.session_state.setdefault("_ultima_vista", VISTAS[0])
    st.session_state.setdefault("mapa_capa", CAPAS_MAPA[0])
    st.session_state.setdefault("_ultima_capa_mapa", CAPAS_MAPA[0])
    st.session_state.setdefault("v2_escenarios", list(ESCENARIOS))
    st.session_state.setdefault("p_modo", MODO_POR_DEFECTO)
    st.session_state.setdefault("p_escenario", ESCENARIOS[4])
    st.session_state.setdefault("p_corridas", 5)
    st.session_state.setdefault("p_semilla", 1000)
    st.session_state.setdefault("p_uploader_ver", 0)
    for clave, valor in _valores_parametros_defecto().items():
        st.session_state.setdefault(clave, valor)
    if pendiente := st.session_state.pop("_pendiente_json", None):
        cfg_cargada, corridas_cargadas, desc_cargada = pendiente
        _aplicar_configuracion_estado(cfg_cargada, corridas_cargadas, descripcion=desc_cargada)


def _alternar_tema() -> None:
    """Conmuta entre `'claro'` y `'oscuro'` en 1 clic sin tocar parámetros ni caché de corridas."""
    actual = str(st.session_state.get("tema_ui", "claro"))
    st.session_state["tema_ui"] = "oscuro" if actual == "claro" else "claro"


def _restablecer_parametros() -> None:
    for clave, valor in _valores_parametros_defecto().items():
        st.session_state[clave] = valor
    st.session_state["p_uploader_ver"] = int(st.session_state.get("p_uploader_ver", 0)) + 1
    st.session_state.pop("_ultimo_json_cargado", None)
    st.session_state["_flash_exito"] = "Parámetros restablecidos a la línea base oficial."
    st.session_state.pop("_flash_avisos", None)


def _aplicar_configuracion_estado(
    config: Configuracion, n_corridas: int, descripcion: str = ""
) -> None:
    p = config.params
    sh = config.shapley
    st.session_state.update({
        "p_modo": config.modo,
        "p_escenario": p.escenario,
        "p_corridas": int(n_corridas),
        "p_semilla": int(p.semilla),
        "p_legitimidad": float(p.legitimidad),
        "p_cumplimiento": float(p.cumplimiento),
        "p_prob_erradicacion": float(p.prob_erradicacion),
        "p_inicio": int(p.inicio_legalizacion),
        "p_horizonte": int(p.horizonte_ticks),
        "p_departamentos_parcial": list(p.departamentos_parcial),
        "p_coaliciones": config.coaliciones,
        "p_alfa2": float(sh.alfa2),
        "p_alfa10": float(sh.alfa10),
        "p_beta": float(sh.beta),
        "p_num_campesinos": int(p.num_campesinos),
        "p_num_policias": int(p.num_policias),
        "p_num_armados": int(p.num_armados),
        "p_vision": int(p.vision),
        "p_hectareas_ref": factor_parcela_a_hectareas(p.ha_por_parcela),
        "p_impuesto_legal": float(p.impuesto_legal),
        "p_precio_hoja_coca": int(p.precio_hoja_coca),
        "p_precio_pasta_coca": int(p.precio_pasta_coca),
        "p_precio_cacao": int(p.precio_cacao),
        "p_precio_clorhidrato": int(p.precio_clorhidrato),
        "p_costo_procesamiento": int(p.costo_procesamiento),
        "p_sub_AAI": int(p.subsidios["AAI"]),
        "p_sub_ATI": int(p.subsidios["ATI"]),
        "p_sub_SA": int(p.subsidios["SA"]),
        "p_sub_PPCC": int(p.subsidios["PPCC"]),
        "p_sub_PPCL": int(p.subsidios["PPCL"]),
        "p_tasa_crecimiento": float(p.tasa_crecimiento),
        "p_violencia_sd": float(p.violencia_sd),
        "p_umbral_movimiento": float(p.umbral_movimiento),
        "p_tasa_abandono_coca": float(p.tasa_abandono_coca),
        "p_sensibilidad_confianza": float(p.sensibilidad_confianza),
        "p_efecto_erradicacion_stock": float(p.efecto_erradicacion_stock),
        "p_tasa_reincorporacion_policia": float(p.tasa_reincorporacion_policia),
        "p_epsilon_inicial": float(p.epsilon_inicial),
        "p_descripcion_json": str(descripcion),
    })


def _aplicar_preset(preset: PresetPais) -> None:
    _aplicar_configuracion_estado(preset.config, preset.corridas, descripcion=preset.descripcion)
    st.session_state["p_uploader_ver"] = int(st.session_state.get("p_uploader_ver", 0)) + 1
    st.session_state.pop("_ultimo_json_cargado", None)
    st.session_state["_flash_exito"] = f"Preset aplicado: {preset.nombre}."
    st.session_state.pop("_flash_avisos", None)


def _aplicar_deptos_parcial(deptos: tuple[str, ...], mensaje: str) -> None:
    st.session_state["p_departamentos_parcial"] = list(deptos)
    st.session_state["p_uploader_ver"] = int(st.session_state.get("p_uploader_ver", 0)) + 1
    st.session_state.pop("_ultimo_json_cargado", None)
    st.session_state["_flash_exito"] = mensaje
    st.session_state.pop("_flash_avisos", None)


def _titulo_expander(base: str, modificados: int) -> str:
    if modificados <= 0:
        return base
    sufijo = "cambio" if modificados == 1 else "cambios"
    return f"{base} · {modificados} {sufijo}"


def _config_desde_estado() -> Configuracion:
    ss = st.session_state
    deptos_ss = tuple(ss.get("p_departamentos_parcial") or ())
    deptos_seguros = deptos_ss if deptos_ss else DEPARTAMENTOS_PARCIAL_DEFECTO
    params = replace(
        Parametros(),
        escenario=str(ss["p_escenario"]),
        semilla=int(ss["p_semilla"]),
        horizonte_ticks=int(ss["p_horizonte"]),
        inicio_legalizacion=int(ss["p_inicio"]),
        departamentos_parcial=deptos_seguros,
        num_campesinos=int(ss["p_num_campesinos"]),
        num_policias=int(ss["p_num_policias"]),
        num_armados=int(ss["p_num_armados"]),
        vision=int(ss["p_vision"]),
        legitimidad=float(ss["p_legitimidad"]),
        cumplimiento=float(ss["p_cumplimiento"]),
        prob_erradicacion=float(ss["p_prob_erradicacion"]),
        impuesto_legal=float(ss["p_impuesto_legal"]),
        precio_hoja_coca=int(ss["p_precio_hoja_coca"]),
        precio_pasta_coca=int(ss["p_precio_pasta_coca"]),
        precio_cacao=int(ss["p_precio_cacao"]),
        precio_clorhidrato=int(ss["p_precio_clorhidrato"]),
        costo_procesamiento=int(ss["p_costo_procesamiento"]),
        subsidios={
            "AAI": int(ss["p_sub_AAI"]),
            "ATI": int(ss["p_sub_ATI"]),
            "SA": int(ss["p_sub_SA"]),
            "PPCC": int(ss["p_sub_PPCC"]),
            "PPCL": int(ss["p_sub_PPCL"]),
        },
        tasa_crecimiento=float(ss["p_tasa_crecimiento"]),
        violencia_sd=float(ss["p_violencia_sd"]),
        umbral_movimiento=float(ss["p_umbral_movimiento"]),
        ha_por_parcela=hectareas_a_factor_parcela(int(ss["p_hectareas_ref"])),
        epsilon_inicial=float(ss["p_epsilon_inicial"]),
        sensibilidad_confianza=float(ss["p_sensibilidad_confianza"]),
        tasa_abandono_coca=float(ss["p_tasa_abandono_coca"]),
        efecto_erradicacion_stock=float(ss["p_efecto_erradicacion_stock"]),
        tasa_reincorporacion_policia=float(ss["p_tasa_reincorporacion_policia"]),
    )
    return Configuracion(
        params=params,
        modo=str(ss["p_modo"]),
        coaliciones=str(ss["p_coaliciones"]),
        shapley=ParametrosShapley(
            alfa2=float(ss["p_alfa2"]),
            alfa10=float(ss["p_alfa10"]),
            beta=float(ss["p_beta"]),
        ),
    )


# --------------------------------------------------------------------------------------
# Renderizado modular de las 4 vistas principales
# --------------------------------------------------------------------------------------
def _md_basico_a_html(texto: str) -> str:
    """Convierte **negritas** y `código` sobre texto ya escapado para insertar en contenedores HTML."""
    seguro = html.escape(texto)
    seguro = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", seguro)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", seguro)


def _render_vista_simular(
    *,
    placeholder_hero,
    config: Configuracion,
    escenario: str,
    semillas: range,
    n_semillas: int,
    nombres: dict,
    cambios: list[str],
    personalizado: bool,
    descripcion_json: str,
    tema: str = "claro",
) -> None:
    df, origen = correr(config, [escenario], semillas)
    ultimo = int(df["tick"].max())
    _render_hero(
        placeholder_hero,
        modo=config.modo,
        vista="Simular escenario",
        escenario=escenario,
        n_corridas=len(semillas),
        horizonte=ultimo,
        n_cambios=len(cambios),
        origen=origen,
        etiqueta_parcial=_etiqueta_parcial_hero(config, [escenario]),
    )

    final = df[df["tick"] == ultimo]
    for col, indicador in zip(st.columns(len(PRINCIPALES)), PRINCIPALES):
        titulo, unidad = nombres[indicador]
        etq_kpi = ETIQUETAS_KPI.get(indicador, titulo)
        r_ind = resumen(final, indicador).iloc[0]
        margen = float(r_ind["superior"] - r_ind["media"])
        detalle = (
            f"± {formatear(margen)} · {unidad}"
            if int(r_ind["n"]) > 1
            else f"{unidad} (1 corrida, sin IC 95 %)"
        )
        _metric_sin_flecha(
            col,
            f"{etq_kpi} (mes {ultimo})",
            formatear(float(r_ind["media"])),
            detalle,
            f"{titulo} ({unidad}). Media muestral al cierre del mes {ultimo}.",
        )

    texto_exec = lectura_ejecutiva(
        df,
        escenario,
        config.modo,
        config.params.inicio_legalizacion,
        departamentos_parcial=config.params.departamentos_parcial,
    )
    st.markdown(
        '<div class="exec-box">'
        '<div class="exec-label">Interpretación rápida del resultado</div>'
        f"<div>{_md_basico_a_html(texto_exec)}</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    inicio_leg = config.params.inicio_legalizacion
    mes_hito = 24 if config.modo == "legacy" else inicio_leg
    if escenario != "base" and 0 < mes_hito <= ultimo:
        nota_hitos = f"Líneas verticales: m{mes_hito} = inicio de legalización"
        if escenario == "total-realista" and config.modo == "v2" and ultimo >= 100:
            nota_hitos += " · m100 = liquidación de subsidios atrasados (v2)"
        st.caption(nota_hitos + ".")
    tab_res, tab_eco, tab_inst, tab_todos = st.tabs([
        "Resumen clave (4)",
        "Cultivos y economía (4)",
        "Institucional y territorio (6)",
        "Ver todos (11)",
    ])
    with tab_res:
        cuadricula(
            df, RESUMEN_CLAVE, nombres, config.modo, inicio_leg, prefijo_key="v1_res", tema=tema
        )
    with tab_eco:
        cuadricula(
            df, CULTIVOS_ECONOMIA, nombres, config.modo, inicio_leg, prefijo_key="v1_eco", tema=tema
        )
    with tab_inst:
        cuadricula(
            df,
            INSTITUCIONAL_TERRITORIO,
            nombres,
            config.modo,
            inicio_leg,
            prefijo_key="v1_inst",
            tema=tema,
        )
    with tab_todos:
        cuadricula(
            df, list(nombres), nombres, config.modo, inicio_leg, prefijo_key="v1_all", tema=tema
        )

    descargar(
        df,
        f"simulacion_{escenario}",
        config,
        n_semillas,
        personalizado,
        descripcion=descripcion_json,
        mostrar_vista_previa=True,
        nombres=nombres,
    )


def _render_vista_comparar(
    *,
    placeholder_hero,
    config: Configuracion,
    semillas: range,
    n_semillas: int,
    nombres: dict,
    descripcion_json: str,
    deptos_vacios: bool = False,
    tema: str = "claro",
) -> None:
    with st.container(border=True):
        c_esc, c_ind = st.columns([1, 1])
        elegidos = c_esc.multiselect(
            "Escenarios a comparar",
            ESCENARIOS,
            key="v2_escenarios",
            help="Cada escenario mantiene color fijo y patrón de trazo único (WCAG 2.2).",
        )
        elegidos_ind = c_ind.multiselect(
            "Indicadores a graficar",
            list(nombres),
            default=[*PRINCIPALES, "legitimidad_prom", "grievance_prom"],
            format_func=lambda k: nombres[k][0],
        )

    if not elegidos:
        st.info("Seleccione al menos un escenario en el selector superior para iniciar la comparativa.")
        st.stop()

    if deptos_vacios and "parcial" in elegidos:
        st.warning(
            "Selecciona al menos un departamento en la barra lateral para simular el escenario "
            "«parcial» (o usa los atajos «Base (2)» / «5 enclaves»)."
        )
        return

    cambios_v2 = parametros_modificados(config, escenarios_activos=elegidos)
    personalizado_v2 = bool(cambios_v2)

    total_corridas = len(elegidos) * len(semillas)
    en_cache = buscar_lote(_precalculados(), config, elegidos, semillas) is not None
    if not en_cache:
        guardados, bloqueo = _resultados()
        with bloqueo:
            en_cache = buscar_lote(guardados, config, elegidos, semillas) is not None
    if not en_cache and (
        (config.modo == "v2" and total_corridas > 20)
        or int(config.params.num_campesinos) > 1_200
    ):
        st.warning(
            f"Configuración exigente ({total_corridas} corridas en {config.modo}, "
            f"{int(config.params.num_campesinos)} campesinos): en Streamlit Community Cloud "
            "puede tardar varios minutos si no está en caché."
        )

    df, origen = correr(config, elegidos, semillas)
    ultimo = int(df["tick"].max())
    _render_hero(
        placeholder_hero,
        modo=config.modo,
        vista="Comparar escenarios",
        escenario=", ".join(elegidos),
        n_corridas=len(semillas),
        horizonte=ultimo,
        n_cambios=len(cambios_v2),
        origen=origen,
        etiqueta_parcial=_etiqueta_parcial_hero(config, elegidos),
    )

    # Tarjetas de síntesis comparativa con contraste WCAG 2.2 AA en ambos temas
    paleta_esc = colores_escenario_tema(tema)
    t_ui = obtener_tema_ui(tema)
    hallazgos = sintesis_comparativa(df, config.modo)
    if hallazgos:
        st.markdown(
            '<div class="section-kicker">Hallazgos comparativos al cierre</div>',
            unsafe_allow_html=True,
        )
        for col, (titulo, ganador, valor, detalle) in zip(st.columns(len(hallazgos)), hallazgos):
            color_g = paleta_esc.get(ganador, t_ui["primario"])
            col.markdown(
                f"""
                <div class="synth-card" style="border-top: 3px solid {color_g};">
                    <div class="synth-kicker">{html.escape(titulo)}</div>
                    <span class="chip" style="border-color:{color_g};">
                        <span class="swatch-dot" style="background:{color_g};"></span>
                        {html.escape(ganador)}
                    </span>
                    <div class="synth-value">{html.escape(valor)}</div>
                    <p class="synth-detail">{html.escape(detalle)}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    inicio_leg = config.params.inicio_legalizacion
    mes_hito = 24 if config.modo == "legacy" else inicio_leg
    if any(e != "base" for e in elegidos) and 0 < mes_hito <= ultimo:
        nota_hitos = f"Líneas verticales: m{mes_hito} = inicio de legalización"
        if "total-realista" in elegidos and config.modo == "v2" and ultimo >= 100:
            nota_hitos += " · m100 = liquidación de atrasos en total-realista (v2)"
        st.caption(nota_hitos + ".")
    clave_sel = [k for k in RESUMEN_CLAVE if k in elegidos_ind] or elegidos_ind[:4]
    if elegidos_ind:
        tab_c1, tab_c2 = st.tabs([
            f"Resumen clave ({len(clave_sel)})",
            f"Todos los seleccionados ({len(elegidos_ind)})",
        ])
        with tab_c1:
            cuadricula(
                df, clave_sel, nombres, config.modo, inicio_leg, prefijo_key="v2_res", tema=tema
            )
        with tab_c2:
            cuadricula(
                df, elegidos_ind, nombres, config.modo, inicio_leg, prefijo_key="v2_all", tema=tema
            )
    else:
        st.info("Seleccione al menos un indicador arriba para visualizar las curvas comparativas.")

    sufijo_ic = "media ± IC 95 %" if len(semillas) > 1 else "1 corrida, sin IC 95 %"
    st.subheader(f"Valores en el mes {ultimo} ({sufijo_ic})")
    tabla = tabla_final(df, nombres)
    _render_tabla_tematica(
        tabla,
        mostrar_indice=True,
        titulo_indice="Indicador (unidad)",
        etiqueta_aria=f"Valores comparativos en el mes {ultimo}",
    )
    descargar(
        df,
        "comparacion_escenarios",
        config,
        n_semillas,
        personalizado_v2,
        descripcion=descripcion_json,
    )


def _render_vista_mapa(
    *,
    placeholder_hero,
    config: Configuracion,
    escenario: str,
    semilla: int,
    cambios: list[str],
    tema: str = "claro",
) -> None:
    corrida = mapas(replace(config, params=replace(config.params, semilla=int(semilla))))
    ultimo_mapa = int(corrida.datos["tick"].max())
    _render_hero(
        placeholder_hero,
        modo=config.modo,
        vista="Mapa territorial",
        escenario=escenario,
        n_corridas=1,
        horizonte=ultimo_mapa,
        n_cambios=len(cambios),
        origen=f"Semilla {semilla} · 50 × 50 parcelas",
        etiqueta_parcial=_etiqueta_parcial_hero(config, [escenario]),
    )

    capa_sel = st.segmented_control(
        "Capa territorial",
        CAPAS_MAPA,
        selection_mode="single",
        format_func=ETIQUETAS_CAPA_MAPA.get,
        key="mapa_capa",
        label_visibility="collapsed",
        width="stretch",
    )
    if capa_sel is None:
        capa = str(st.session_state["_ultima_capa_mapa"])
    else:
        capa = str(capa_sel)
        st.session_state["_ultima_capa_mapa"] = capa

    if capa == "Estado de la coca":
        _render_leyenda_mapa_okabe_ito(tema)

    res_terr = resumen_territorial_mapa(corrida, config.modo)
    st.markdown(
        f'<div class="section-kicker">Resumen territorial · mes {res_terr["ultimo_mes"]}</div>',
        unsafe_allow_html=True,
    )
    m1, m2, m3, m4 = st.columns(4)
    delta_ilic = int(res_terr["ilicita_fin"]) - int(res_terr["ilicita_ini"])
    signo_ilic = "+" if delta_ilic > 0 else ""
    _metric_sin_flecha(
        m1,
        "Coca ilícita",
        f"{res_terr['ilicita_fin']} parc.",
        f"{signo_ilic}{delta_ilic} vs. mes 0 ({res_terr['ilicita_ini']})",
        "Parcelas colombianas con predominio de coca ilícita al cierre.",
    )
    _metric_sin_flecha(
        m2,
        "Coca legal",
        f"{res_terr['legal_fin']} parc.",
        f"Inicio: {res_terr['legal_ini']} parc.",
        "Parcelas colombianas con predominio de coca legal al cierre.",
    )
    _metric_sin_flecha(
        m3,
        "Sin coca",
        f"{res_terr['sin_coca_fin']} parc.",
        "Stock ≤ 0,7",
        "Parcelas dentro de Colombia sin stock activo de coca al cierre.",
    )
    _metric_sin_flecha(
        m4,
        "Cobertura país",
        f"{res_terr['total_colombia']} parc.",
        "31 departamentos" if config.modo != "legacy" else "legacy (E01)",
        "Parcelas internas del mapa de Colombia (rejilla 50 × 50).",
    )

    st.caption(
        f"Escenario **{escenario}**, semilla **{semilla}**. Use **▶** para animar los "
        f"{ultimo_mapa} meses o mueva el deslizador inferior. Pase el cursor sobre cualquier "
        "parcela para consultar su departamento, coordenadas y valor."
    )

    col_mapa, col_panel = st.columns([1.15, 1.0], gap="medium")
    with col_mapa:
        st.plotly_chart(
            _construir_mapa_plotly(corrida, capa, tema=tema),
            key=f"plt_mapa_{capa}",
            theme=None,
            config=PLOTLY_CONFIG,
        )

    with col_panel, st.container(border=True):
        st.markdown(
            '<div class="section-kicker">Departamentos con mayor cultivo al cierre</div>',
            unsafe_allow_html=True,
        )
        top_df = res_terr["top_departamentos"]
        if config.modo == "legacy":
            st.info(
                "En modo `legacy` los códigos departamentales quedan inactivos por el error "
                "histórico E01; cambie a `v2` o `v1` para ver el desglose por departamento."
            )
        elif isinstance(top_df, pd.DataFrame) and not top_df.empty:
            vista_dep = top_df.rename(columns={
                "Coca ilícita (parcelas)": "Ilícita",
                "Coca legal (parcelas)": "Legal",
                "Violencia media": "Viol.",
            })
            _render_tabla_tematica(
                vista_dep,
                formatos={"Viol.": lambda v: formatear(float(v), 2)},
                etiqueta_aria="Departamentos con mayor cultivo al cierre",
            )
            st.caption("Parcelas con cultivo predominante y violencia media (0–1) al mes final.")
        else:
            st.success("Sin parcelas activas de coca al cierre en los departamentos de Colombia.")


def _render_vista_acerca(tema: str = "claro") -> None:
    paleta_mapa = paleta_estado_mapa_tema(tema)
    hex_ilicita = paleta_mapa[COCA_ILICITA]
    hex_legal = paleta_mapa[COCA_LEGAL]
    tab_esc, tab_ver, tab_rep = st.tabs([
        "Escenarios y política",
        "Versiones y metodología",
        "Reproducibilidad y docs",
    ])

    with tab_esc:
        st.markdown(
            "El simulador modela **campesinos**, **policías** y **grupos armados** sobre una "
            "rejilla espacial de **50 × 50 parcelas** (636 dentro de Colombia, 31 departamentos). "
            "Cada mes los campesinos deciden entre **cacao**, **coca ilícita** o **coca legal**, "
            "interactúan con sus vecinos y aprenden de sus pagos. La política de legalización se "
            "activa en el mes configurado (por defecto, mes 24)."
        )
        st.markdown(
            """
| Escenario | Cobertura legal | Cumplimiento estatal | Regla distintiva |
| --- | --- | --- | --- |
| `base` | Ninguna (statu quo) | No aplica (sin legalización) | Solo erradicación policial y control territorial. |
| `parcial` | Departamentos seleccionados (por defecto: Nariño y Cauca, 36 parcelas) | Deslizador (defecto 0,85) | Regulación focalizada configurable entre los 31 departamentos continentales. |
| `total-mala` | Todo el territorio | 0,60 (fijo del escenario) | Incumplimiento parcial persistente que erosiona confianza. |
| `total-buena` | Todo el territorio | 1,00 (fijo del escenario) | Cumplimiento pleno desde el inicio de la legalización. |
| `total-realista` | Todo el territorio | Deslizador (0,85) en m24–m99; 1,00 en m100 | Liquidación de subsidios atrasados en el mes 100 (v2). |
"""
        )

    with tab_ver:
        c_v2, c_v1, c_leg = st.columns(3)
        with c_v2, st.container(border=True):
            st.markdown("#### `v2` · Recomendada")
            st.markdown(
                "Mejoras estructurales sobre v1 (`C27–C31`): decisión libre de cultivo legal, "
                "confianza dinámica según cumplimiento estatal, aprendizaje individual `TD(0)` "
                "con exploración, coaliciones cooperativas con **Shapley**, áreas calibradas en "
                "**hectáreas** (UNODC 2023), riqueza en **miles de COP por hogar** y agravio "
                "en **[−1, 1]**."
            )
        with c_v1, st.container(border=True):
            st.markdown("#### `v1` · Paridad NetLogo")
            st.markdown(
                "Corrige el cableado del modelo original de la tesis y conserva su diseño "
                "conceptual para validación estadística contra NetLogo (pruebas KS, TOST y NMAE). "
                "Reporta áreas en **parcelas** y riqueza en unidades internas del modelo."
            )
        with c_leg, st.container(border=True):
            st.markdown("#### `legacy` · Auditoría v0")
            st.markdown(
                "Reconstrucción fiel del código original de la tesis preservando los 23 errores "
                "catalogados (`E01–E23`), incluido `E14` (parámetros fijos en `setup`) y `E19` "
                "(cálculo de `coca_total`), exclusivamente con fines de trazabilidad científica."
            )

        st.markdown("#### Coaliciones cooperativas (Shapley) y accesibilidad")
        st.markdown(
            "- **Valor de Shapley:** reparte el valor `v(S)` de cada coalición (hasta 5 "
            "campesinos vecinos con confianza > 0,50) según la contribución marginal de cada "
            "miembro, combinando alternativas productivas (`α₂`), factores socioeconómicos "
            "(`α₁₀`) y prima por cero desvíos ilícitos (`β`). Activo por defecto en `v2`.\n"
            "- **Indicadores y contrato CSV (`coca_total`):** la app grafica **11** indicadores "
            "dinámicos; los archivos CSV exportados incluyen las **17 columnas oficiales**, entre "
            "ellas `coca_total` (`coca_ilicita + coca_legal` en `v1`/`v2`; suma de stocks en "
            "`legacy` por `E19`).\n"
            "- **Accesibilidad y tema dual (WCAG 2.2 AA):** el selector superior conmuta en 1 clic "
            "entre **Modo Claro** y **Modo Oscuro** con contraste verificado (≥ 4,5:1 en textos y "
            "≥ 3,0:1 en las 5 series), sin recomputar simulaciones. Las curvas comparativas combinan "
            "color y patrón de trazo único por escenario, y la capa *Estado de la coca* del mapa "
            f"emplea una paleta segura para daltonismo (**Okabe-Ito** activa: `{hex_ilicita}` para "
            f"coca ilícita y `{hex_legal}` para coca legal) acompañada de tooltip departamental."
        )

    with tab_rep:
        st.markdown(
            "- **Configuración portátil (JSON `v1.1`):** cada archivo descargado desde la barra "
            "lateral o el pie de vista incluye `schema_version`, `version_paquete`, marca temporal "
            "UTC (`exportado_utc`), nota opcional, `departamentos_parcial` (selección territorial "
            "entre los 31 departamentos de la rejilla 50 × 50; San Andrés y Bogotá D.C. quedan "
            "excluidos por resolución espacial) y huella determinista **`sha256_parametros`**. "
            "Al importar un archivo `.json`, el aplicativo valida claves permitidas, rangos, tipos "
            "y tamaño máximo (100 KB), avisando sin bloquear si se editó manualmente el archivo.\n"
            "- **Contrato de datos CSV:** todos los CSV exportados usan codificación `UTF-8` con "
            "BOM (`utf-8-sig`) compatible con Excel en español y asignan `run_id` consecutivo "
            "`1..N`, aprobando `coca_abm.contrato.validar()` sin errores.\n"
            f"- **Documentación abierta en GitHub:** consulte el protocolo científico "
            f"[`docs/ODD.md`]({REPO_URL}/blob/main/docs/ODD.md), el registro completo de cambios "
            f"[`docs/REGISTRO_DE_CAMBIOS.md`]({REPO_URL}/blob/main/docs/REGISTRO_DE_CAMBIOS.md) "
            f"y el repositorio oficial [`modelo-legalizacion-coca`]({REPO_URL})."
        )


# --------------------------------------------------------------------------------------
# Punto de entrada principal
# --------------------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="Simulador coca Colombia",
        page_icon="🌱",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _inicializar_estado()
    tema = str(st.session_state["tema_ui"])
    _inyectar_estilos(tema)

    cfg_estado = _config_desde_estado()
    conteos = conteo_modificados_por_grupo(cfg_estado)
    n_sim_mod = conteo_modificados_simulacion(cfg_estado, modo_defecto=MODO_POR_DEFECTO)
    n_coal_mod = conteos["shapley"] + int(cfg_estado.coaliciones != COALICIONES[0])

    # ----------------------------------------------------------------------------------
    # Barra lateral: divulgación progresiva (esenciales arriba, avanzados agrupados)
    # ----------------------------------------------------------------------------------
    st.sidebar.markdown("### Configuración")
    st.sidebar.caption("Ajusta las palancas principales y pulsa **Simular**.")

    with st.sidebar.expander("Presets demostrativos de país (1 clic)", expanded=False):
        st.caption("Atajos rápidos sobre las variables existentes del modelo.")
        for idx, preset in enumerate(presets_pais()):
            st.button(
                preset.nombre,
                key=f"btn_preset_{idx}",
                on_click=_aplicar_preset,
                args=(preset,),
                width="stretch",
                help=preset.descripcion,
            )
            st.caption(preset.descripcion)

    with st.sidebar.form("parametros"):
        escenario = st.selectbox(
            "Escenario de política",
            ESCENARIOS,
            key="p_escenario",
            help="Aplica a «Simular escenario» y «Mapa territorial».",
        )
        deptos_mod = departamentos_parcial_modificados(cfg_estado)
        deptos_en_estado = st.session_state.get("p_departamentos_parcial", [])
        with st.expander(
            _titulo_expander("Departamentos de parcial", int(deptos_mod)),
            expanded=(
                str(st.session_state["p_escenario"]) == "parcial"
                or deptos_mod
                or len(deptos_en_estado) == 0
            ),
        ):
            deptos_parcial = st.multiselect(
                "Departamentos con legalización (parcial)",
                DEPARTAMENTOS_COLOMBIA,
                key="p_departamentos_parcial",
                placeholder="Selecciona uno o más departamentos...",
                help="Aplica al escenario «parcial» en v1 y v2 (línea base: Nariño y Cauca, "
                "36 parcelas). Lista los 31 departamentos de la rejilla 50 × 50 (San Andrés y "
                "Bogotá D.C. quedan fuera por resolución espacial).",
            )
            st.caption(texto_resumen_departamentos(deptos_parcial))
            a1, a2 = st.columns(2)
            a1.form_submit_button(
                "Base (2)",
                on_click=_aplicar_deptos_parcial,
                args=(
                    DEPARTAMENTOS_PARCIAL_DEFECTO,
                    "Atajo territorial: Nariño y Cauca (36 parcelas).",
                ),
                width="stretch",
                help="Restaura la línea base de parcial: Nariño y Cauca (36 parcelas).",
            )
            a2.form_submit_button(
                "5 enclaves",
                on_click=_aplicar_deptos_parcial,
                args=(
                    ENCLAVES_HISTORICOS,
                    "Atajo territorial: 5 enclaves históricos (100 parcelas).",
                ),
                width="stretch",
                help="Selecciona Nariño, Cauca, Putumayo, Norte de Santander y Antioquia "
                "(100 parcelas).",
            )
        legitimidad = st.slider(
            "Legitimidad inicial del Estado",
            0.0,
            1.0,
            step=0.05,
            key="p_legitimidad",
            help="Confianza inicial de los campesinos en el Estado (línea base: 0,30).",
        )
        cumplimiento = st.slider(
            "Cumplimiento de los subsidios",
            0.0,
            1.0,
            step=0.05,
            key="p_cumplimiento",
            help="Aplica a parcial y total-realista (meses 24–99); total-mala fija 0,60 y "
            "total-buena fija 1,00 al iniciar la legalización.",
        )
        prob_erradicacion = st.slider(
            "Probabilidad de erradicación",
            0.0,
            1.0,
            step=0.01,
            key="p_prob_erradicacion",
            help="Probabilidad mensual de erradicación por policía (línea base: 0,08).",
        )

        st.form_submit_button("Simular", type="primary", width="stretch")
        st.form_submit_button(
            "Restablecer valores",
            on_click=_restablecer_parametros,
            width="stretch",
            help="Devuelve todos los parámetros del modelo a la línea base oficial.",
        )

        st.markdown(
            '<div class="section-kicker">Ajustes avanzados</div>',
            unsafe_allow_html=True,
        )

        with st.expander(_titulo_expander("Opciones de simulación y versión", n_sim_mod)):
            modo = st.radio(
                "Versión del modelo",
                ("v2", "v1", "legacy"),
                horizontal=True,
                key="p_modo",
                help="v2: mejoras estructurales (decisión libre, confianza dinámica, coaliciones "
                "con Shapley, pesos y hectáreas). v1: corrige el cableado de la tesis. "
                "legacy: reproduce v0 con todos sus errores.",
            )
            c1, c2 = st.columns(2)
            n_semillas = c1.number_input(
                "Corridas",
                1,
                20,
                key="p_corridas",
                help="Réplicas con semillas distintas para el intervalo de confianza del 95 %.",
            )
            semilla = c2.number_input("Semilla inicial", 0, 100_000, key="p_semilla")
            inicio = st.slider(
                "Mes de inicio de la legalización",
                0,
                120,
                key="p_inicio",
                help="Mes (tick) en que entra en vigor la política (línea base: 24).",
            )
            horizonte = st.slider(
                "Meses a simular",
                12,
                120,
                step=12,
                key="p_horizonte",
                help="Duración total de la simulación en meses (línea base: 120 = 10 años).",
            )

        with st.expander(_titulo_expander("Territorio y población", conteos["agentes"])):
            num_campesinos = st.number_input(
                "Campesinos",
                min_value=10,
                max_value=2_000,
                step=10,
                key="p_num_campesinos",
                help="Hogares campesinos iniciales (línea base: 994). Valores altos aumentan el "
                "tiempo de simulación.",
            )
            num_policias = st.number_input(
                "Policías",
                min_value=0,
                max_value=500,
                step=1,
                key="p_num_policias",
                help="Agentes de policía iniciales encargados de erradicación (línea base: 69).",
            )
            num_armados = st.number_input(
                "Grupos armados",
                min_value=0,
                max_value=1_500,
                step=10,
                key="p_num_armados",
                help="Agentes armados ilegales iniciales (línea base: 500).",
            )
            vision = st.slider(
                "Radio de visión vecinal (parcelas)",
                1,
                10,
                step=1,
                key="p_vision",
                help="Radio para vecinos y coaliciones (línea base: 3; fijo en legacy por E14).",
            )
            hectareas_ref = st.number_input(
                "Hectáreas de referencia nacional (v2)",
                min_value=1_000,
                max_value=1_000_000,
                step=1_000,
                key="p_hectareas_ref",
                help="Calibración UNODC 2023 (253.000 ha ≈ 453,67 ha/parcela). Recalibra la "
                "escala de hectáreas en v2; en legacy y v1 se ignora.",
            )

        with st.expander(
            _titulo_expander("Precios, impuesto y subsidios PNIS", conteos["precios"])
        ):
            impuesto_legal = st.slider(
                "Impuesto a la coca legal",
                0.0,
                1.0,
                step=0.05,
                key="p_impuesto_legal",
                help="Fracción descontada sobre el ingreso de coca legal (línea base: 0,15).",
            )
            st.caption("Precios y costos de referencia (COP)")
            precio_hoja_coca = st.number_input(
                "Hoja de coca (COP/kg)",
                min_value=0,
                max_value=50_000,
                step=100,
                key="p_precio_hoja_coca",
                help="Precio base por kg de hoja de coca fresca (línea base: 2.164 COP/kg).",
            )
            precio_pasta_coca = st.number_input(
                "Pasta base de coca (COP/kg)",
                min_value=0,
                max_value=20_000_000,
                step=50_000,
                key="p_precio_pasta_coca",
                help="Precio base por kg de pasta base de coca (línea base: 2.164.216 COP/kg).",
            )
            precio_cacao = st.number_input(
                "Cacao (COP/kg)",
                min_value=0,
                max_value=50_000,
                step=100,
                key="p_precio_cacao",
                help="Precio de referencia por kg de cultivo legal cacao (línea base: 2.450 COP/kg).",
            )
            precio_clorhidrato = st.number_input(
                "Clorhidrato de cocaína (COP/kg)",
                min_value=0,
                max_value=300_000_000,
                step=1_000_000,
                key="p_precio_clorhidrato",
                help="Precio por kg de clorhidrato en rama ilícita (línea base: 80.000.000 COP/kg).",
            )
            costo_procesamiento = st.number_input(
                "Costo de procesamiento (COP)",
                min_value=0,
                max_value=10_000_000,
                step=25_000,
                key="p_costo_procesamiento",
                help="Costo de insumos para transformar hoja en pasta/clorhidrato "
                "(línea base: 500.000 COP).",
            )
            st.caption("Subsidios PNIS (miles de COP por semestre)")
            sub_aai = st.number_input(
                "AAI · Asistencia alimentaria",
                min_value=0,
                max_value=20_000,
                step=100,
                key="p_sub_AAI",
                help="Asistencia Alimentaria Inmediata semestral en miles COP (línea base: 1.000).",
            )
            sub_ati = st.number_input(
                "ATI · Asistencia técnica",
                min_value=0,
                max_value=20_000,
                step=100,
                key="p_sub_ATI",
                help="Asistencia Técnica Integral semestral en miles COP (línea base: 800).",
            )
            sub_sa = st.number_input(
                "SA · Seguridad alimentaria",
                min_value=0,
                max_value=20_000,
                step=100,
                key="p_sub_SA",
                help="Autosostenimiento y Seguridad Alimentaria en miles COP (línea base: 500).",
            )
            sub_ppcc = st.number_input(
                "PPCC · Proyectos ciclo corto",
                min_value=0,
                max_value=20_000,
                step=100,
                key="p_sub_PPCC",
                help="Proyectos Productivos de Ciclo Corto en miles COP (línea base: 2.000).",
            )
            sub_ppcl = st.number_input(
                "PPCL · Proyectos ciclo largo",
                min_value=0,
                max_value=20_000,
                step=100,
                key="p_sub_PPCL",
                help="Proyectos Productivos de Ciclo Largo en miles COP (línea base: 3.000).",
            )

        with st.expander(_titulo_expander("Dinámica y aprendizaje", conteos["dinamica"])):
            tasa_crecimiento = st.slider(
                "Tasa de crecimiento de cultivos",
                0.0,
                0.50,
                step=0.01,
                key="p_tasa_crecimiento",
                help="Tasa logística mensual de crecimiento de biomasa de coca y cacao "
                "(línea base: 0,09).",
            )
            violencia_sd = st.slider(
                "Variabilidad de la violencia (DE)",
                0.0,
                1.0,
                step=0.05,
                key="p_violencia_sd",
                help="Desviación estándar del ruido espacial de violencia (línea base: 0,25).",
            )
            umbral_movimiento = st.slider(
                "Umbral de movimiento campesino",
                0.0,
                1.0,
                step=0.05,
                key="p_umbral_movimiento",
                help="Probabilidad mensual de que un campesino evalúe desplazarse a otra parcela "
                "(línea base: 0,40).",
            )
            st.caption("Ajustes exclusivos de v2")
            tasa_abandono_coca = st.slider(
                "Tasa de abandono de coca (v2)",
                0.0,
                0.50,
                step=0.01,
                key="p_tasa_abandono_coca",
                help="Decaimiento mensual del stock de coca sin cultivadores activos en la parcela "
                "(línea base: 0,12; solo v2).",
            )
            sensibilidad_confianza = st.slider(
                "Sensibilidad de la confianza (v2)",
                0.0,
                0.20,
                step=0.005,
                format="%.3f",
                key="p_sensibilidad_confianza",
                help="Velocidad mensual con que la confianza campesina responde al cumplimiento "
                "estatal (línea base: 0,035; solo v2).",
            )
            efecto_erradicacion_stock = st.slider(
                "Reducción de stock al erradicar (v2)",
                0.0,
                1.0,
                step=0.05,
                key="p_efecto_erradicacion_stock",
                help="Fracción del stock de coca destruida en cada operativo policial "
                "(línea base: 0,65; solo v2).",
            )
            tasa_reincorporacion_policia = st.slider(
                "Reincorporación de armados a policía (v2)",
                0.0,
                1.0,
                step=0.05,
                key="p_tasa_reincorporacion_policia",
                help="Fracción de combatientes desmovilizados que se reincorporan a fuerza pública "
                "(línea base: 0,10; solo v2).",
            )
            epsilon_inicial = st.slider(
                "Exploración inicial Q-learning ε (v2)",
                0.0,
                1.0,
                step=0.01,
                key="p_epsilon_inicial",
                help="Tasa inicial ε-greedy de exploración en decisiones de cultivo "
                "(línea base: 0,15; solo v2).",
            )

        with st.expander(_titulo_expander("Juegos cooperativos (Shapley)", n_coal_mod)):
            coaliciones = st.selectbox(
                "Mecanismo",
                COALICIONES,
                format_func=NOMBRES_COALICIONES.get,
                key="p_coaliciones",
                help="Por defecto, v2 forma coaliciones con Shapley y legacy y v1 no forman "
                "coaliciones, como el código original.",
            )
            alfa2 = st.slider(
                "α₂ · alternativas productivas",
                0.0,
                1.0,
                step=0.05,
                key="p_alfa2",
                help="Peso de la economía alternativa local en v(S) (línea base: 0,10).",
            )
            alfa10 = st.slider(
                "α₁₀ · factores socioeconómicos",
                0.0,
                1.0,
                step=0.05,
                key="p_alfa10",
                help="Peso del rango de riqueza del miembro en v(S) (línea base: 0,10).",
            )
            beta = st.slider(
                "β · prima por cero desvíos",
                0.0,
                1.0,
                step=0.05,
                key="p_beta",
                help="Prima cooperativa cuando nadie en la coalición cultiva coca ilícita "
                "(línea base: 0,10).",
            )

    deptos_vacios = len(deptos_parcial) == 0
    deptos_validos = tuple(deptos_parcial) if not deptos_vacios else DEPARTAMENTOS_PARCIAL_DEFECTO
    params = replace(
        Parametros(),
        escenario=escenario,
        semilla=int(semilla),
        horizonte_ticks=int(horizonte),
        inicio_legalizacion=int(inicio),
        departamentos_parcial=deptos_validos,
        num_campesinos=int(num_campesinos),
        num_policias=int(num_policias),
        num_armados=int(num_armados),
        vision=int(vision),
        legitimidad=float(legitimidad),
        cumplimiento=float(cumplimiento),
        prob_erradicacion=float(prob_erradicacion),
        impuesto_legal=float(impuesto_legal),
        precio_hoja_coca=int(precio_hoja_coca),
        precio_pasta_coca=int(precio_pasta_coca),
        precio_cacao=int(precio_cacao),
        precio_clorhidrato=int(precio_clorhidrato),
        costo_procesamiento=int(costo_procesamiento),
        subsidios={
            "AAI": int(sub_aai),
            "ATI": int(sub_ati),
            "SA": int(sub_sa),
            "PPCC": int(sub_ppcc),
            "PPCL": int(sub_ppcl),
        },
        tasa_crecimiento=float(tasa_crecimiento),
        violencia_sd=float(violencia_sd),
        umbral_movimiento=float(umbral_movimiento),
        ha_por_parcela=hectareas_a_factor_parcela(hectareas_ref),
        epsilon_inicial=float(epsilon_inicial),
        sensibilidad_confianza=float(sensibilidad_confianza),
        tasa_abandono_coca=float(tasa_abandono_coca),
        efecto_erradicacion_stock=float(efecto_erradicacion_stock),
        tasa_reincorporacion_policia=float(tasa_reincorporacion_policia),
    )
    config = Configuracion(
        params,
        modo=modo,
        coaliciones=coaliciones,
        shapley=ParametrosShapley(alfa2=alfa2, alfa10=alfa10, beta=beta),
    )
    semillas = range(int(semilla), int(semilla) + int(n_semillas))
    cambios_globales = parametros_modificados(config)

    if deptos_vacios:
        st.sidebar.error(
            "Selecciona al menos un departamento para simular el escenario parcial."
        )

    with st.sidebar.expander("Guardar / cargar escenario (JSON)", expanded=False):
        descripcion_json = st.text_input(
            "Nota / descripción (opcional)",
            key="p_descripcion_json",
            placeholder="Ej.: Escenario Colombia 2028 (150.000 ha)",
            help="Metadato opcional que se guarda dentro del archivo JSON exportado.",
        )
        st.download_button(
            "Descargar configuración actual",
            configuracion_a_json(config, int(n_semillas), descripcion=descripcion_json).encode(
                "utf-8"
            ),
            file_name=_nombre_archivo_exportacion(
                f"configuracion_{escenario}", modo, bool(cambios_globales), "json"
            ),
            mime="application/json",
            width="stretch",
            disabled=deptos_vacios,
        )
        clave_uploader = f"subir_config_json_{int(st.session_state['p_uploader_ver'])}"
        archivo_json = st.file_uploader(
            "Cargar archivo .json",
            type=["json"],
            key=clave_uploader,
            help="Restaura versión, escenario y parámetros desde un JSON exportado (máx. 100 KB).",
        )
        if archivo_json is None:
            st.session_state.pop("_ultimo_json_cargado", None)
        else:
            crudo = archivo_json.getvalue()
            huella = (archivo_json.name, len(crudo), hashlib.sha256(crudo).hexdigest())
            if st.session_state.get("_ultimo_json_cargado") != huella:
                try:
                    res_json = cargar_configuracion_json(crudo)
                except (UnicodeDecodeError, ValueError, TypeError) as exc:
                    st.error(f"No se pudo cargar la configuración: {exc}")
                else:
                    st.session_state["_ultimo_json_cargado"] = huella
                    st.session_state["_pendiente_json"] = (
                        res_json.config,
                        res_json.corridas,
                        res_json.descripcion,
                    )
                    st.session_state["_flash_exito"] = (
                        f"Configuración cargada desde «{archivo_json.name}»."
                    )
                    st.session_state["_flash_avisos"] = list(res_json.avisos)
                    st.rerun()

    # Confirmaciones flash y avisos contextuales en barra lateral
    if mensaje_ok := st.session_state.pop("_flash_exito", None):
        st.sidebar.success(mensaje_ok)
    for aviso_flash in st.session_state.pop("_flash_avisos", ()):
        st.sidebar.warning(aviso_flash)

    # ----------------------------------------------------------------------------------
    # Cabecera Hero, guía de inicio rápido, navegación horizontal y selector de tema
    # ----------------------------------------------------------------------------------
    placeholder_hero = st.empty()
    _render_guia_rapida()

    col_nav, col_tema = st.columns([4.0, 1.18], vertical_alignment="center")
    with col_nav:
        vista_sel = st.segmented_control(
            "Navegación principal",
            VISTAS,
            selection_mode="single",
            format_func=ETIQUETAS_VISTA.get,
            key="nav_vista",
            label_visibility="collapsed",
            width="stretch",
        )
    with col_tema:
        es_oscuro = tema == "oscuro"
        st.button(
            ":material/light_mode: Modo claro" if es_oscuro else ":material/dark_mode: Modo oscuro",
            key="btn_alternar_tema",
            on_click=_alternar_tema,
            help=(
                "Cambiar la interfaz y las gráficas a tema claro"
                if es_oscuro
                else "Cambiar la interfaz y las gráficas a tema oscuro"
            ),
            width="stretch",
        )
    if vista_sel is None:
        vista = str(st.session_state["_ultima_vista"])
    else:
        vista = str(vista_sel)
        st.session_state["_ultima_vista"] = vista

    escenarios_contexto = (
        list(st.session_state.get("v2_escenarios") or ESCENARIOS)
        if vista == "Comparar escenarios"
        else [escenario]
    )
    cambios = parametros_modificados(config, escenarios_activos=escenarios_contexto)
    personalizado = bool(cambios)

    _render_hero(
        placeholder_hero,
        modo=modo,
        vista=vista,
        escenario=escenario,
        n_corridas=int(n_semillas),
        horizonte=int(horizonte),
        n_cambios=len(cambios),
        etiqueta_parcial=_etiqueta_parcial_hero(config, escenarios_contexto),
    )

    if modo == "legacy":
        st.sidebar.warning(
            "En legacy, `setup` fija legitimidad, cumplimiento, erradicación, visión, inicio y "
            "horizonte en sus valores de v0 (error E14): esos 6 controles no tienen efecto. "
            "Los cambios en agentes, precios y subsidios sí se aplican sobre las reglas "
            "originales de v0."
        )
    for aviso in avisos_parametros_inactivos(config, escenarios_contexto):
        st.sidebar.warning(aviso)

    if modo == "v2":
        st.sidebar.info(
            "En v2 la confianza cambia con el cumplimiento del Estado y las coaliciones aparecen "
            "cuando supera 0,5. Cada corrida tarda unas 2,5 veces más que en v1."
        )
    elif coaliciones in ("netlogo", "shapley") and legitimidad <= 0.5:
        st.sidebar.info(
            "Las coaliciones solo se forman entre campesinos con confianza mayor que 0,5. "
            "Suba la legitimidad para activarlas."
        )
    if int(num_campesinos) > 1_200 or (modo == "v2" and int(n_semillas) >= 10):
        st.sidebar.caption(
            "Nota de rendimiento: esta combinación de corridas o agentes puede tardar varios "
            "minutos en la nube la primera vez."
        )

    if cambios and vista != "Acerca del modelo":
        st.info("**Parámetros ajustados frente a la línea base:** " + " · ".join(cambios))

    nombres = indicadores(modo)

    if vista == "Simular escenario":
        if deptos_vacios and escenario == "parcial":
            st.warning(
                "Selecciona al menos un departamento en la barra lateral para simular el "
                "escenario «parcial» (o usa los atajos «Base (2)» / «5 enclaves»)."
            )
            return
        _render_vista_simular(
            placeholder_hero=placeholder_hero,
            config=config,
            escenario=escenario,
            semillas=semillas,
            n_semillas=int(n_semillas),
            nombres=nombres,
            cambios=cambios,
            personalizado=personalizado,
            descripcion_json=descripcion_json,
            tema=tema,
        )
    elif vista == "Comparar escenarios":
        _render_vista_comparar(
            placeholder_hero=placeholder_hero,
            config=config,
            semillas=semillas,
            n_semillas=int(n_semillas),
            nombres=nombres,
            descripcion_json=descripcion_json,
            deptos_vacios=deptos_vacios,
            tema=tema,
        )
    elif vista == "Mapa territorial":
        if deptos_vacios and escenario == "parcial":
            st.warning(
                "Selecciona al menos un departamento en la barra lateral para visualizar el "
                "mapa del escenario «parcial» (o usa los atajos «Base (2)» / «5 enclaves»)."
            )
            return
        _render_vista_mapa(
            placeholder_hero=placeholder_hero,
            config=config,
            escenario=escenario,
            semilla=int(semilla),
            cambios=cambios,
            tema=tema,
        )
    else:
        _render_vista_acerca(tema=tema)


# Streamlit ejecuta este archivo como __main__. Los procesos que crea correr_lote lo
# importan con otro nombre y no deben volver a ejecutar la aplicación.
if __name__ == "__main__":
    main()
