"""Aplicación web del modelo de legalización regulada de la coca en Colombia.

Uso local:  streamlit run app/app.py
"""

import sys
import textwrap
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
from coca_abm.cooperative import ParametrosShapley
from coca_abm.tablero import (
    COALICIONES,
    FUERA,
    NOMBRES_COALICIONES,
    NOMBRES_ESTADO,
    PATRONES_ESCENARIO,
    Configuracion,
    buscar_lote,
    cargar_precalculados,
    correr_con_mapas,
    correr_lote,
    formatear,
    indicadores,
    llave_lote,
    procesos_disponibles,
    resumen,
)

CARPETA_PRECALCULADA = RAIZ / "app" / "precalculado"

COLORES_ESCENARIO = {
    "base": "#6b7280",
    "parcial": "#d97706",
    "total-mala": "#dc2626",
    "total-buena": "#16a34a",
    "total-realista": "#2563eb",
}
PRINCIPALES = ("coca_ilicita", "porc_coop", "armados_activos", "riqueza_prom")
VISTAS = ("Simular un escenario", "Comparar escenarios", "Mapa", "Acerca del modelo")


# --------------------------------------------------------------------------------------
# Caché: solo se vuelve a correr el modelo si cambian los parámetros
# --------------------------------------------------------------------------------------
PROCESOS = procesos_disponibles()
MAX_LOTES = 20


@st.cache_resource
def _precalculados() -> dict[str, pd.DataFrame]:
    """Lotes que vienen corridos en el repositorio (configuración inicial de cada versión)."""
    return cargar_precalculados(CARPETA_PRECALCULADA)


@st.cache_resource
def _resultados() -> dict[str, pd.DataFrame]:
    """Resultados ya corridos, compartidos entre sesiones del navegador.

    No se usa st.cache_data sobre la función que corre el modelo porque esa función
    actualiza la barra de progreso, y Streamlit no puede repetir ese efecto cuando
    otra sesión (o la misma, tras recargar) toma el resultado de la caché.
    """
    return {}


@st.cache_data(show_spinner="Simulando y guardando el mapa de cada mes...", max_entries=5)
def mapas(config: Configuracion):
    return correr_con_mapas(config)


def correr(config, escenarios, semillas) -> pd.DataFrame:
    for fuente in (_precalculados(), _resultados()):
        if (df := buscar_lote(fuente, config, escenarios, semillas)) is not None:
            return df
    guardados = _resultados()
    barra = st.progress(0.0, text="Preparando la simulación...")
    df = correr_lote(
        config, tuple(escenarios), tuple(semillas),
        progreso=lambda f, texto: barra.progress(f, text=f"Simulando: {texto}"),
        procesos=PROCESOS)
    barra.empty()
    guardados[llave_lote(config, escenarios, semillas)] = df
    while len(guardados) > MAX_LOTES:
        guardados.pop(next(iter(guardados)))
    return df.copy()


# --------------------------------------------------------------------------------------
# Gráficos
# --------------------------------------------------------------------------------------
def grafico_indicador(df: pd.DataFrame, indicador: str, nombres: dict) -> go.Figure:
    """Media por escenario con su banda de confianza del 95 %."""
    titulo, unidad = nombres[indicador]
    fig = go.Figure()
    for escenario, r in resumen(df, indicador).groupby("escenario", sort=False):
        color = COLORES_ESCENARIO[escenario]
        if r["n"].max() > 1:
            fig.add_trace(go.Scatter(
                x=pd.concat([r["tick"], r["tick"][::-1]]),
                y=pd.concat([r["superior"], r["inferior"][::-1]]),
                fill="toself", fillcolor=color, opacity=0.15, line={"width": 0},
                hoverinfo="skip", showlegend=False, legendgroup=escenario))
        fig.add_trace(go.Scatter(
            x=r["tick"], y=r["media"], name=escenario,
            line={"color": color, "width": 2, "dash": PATRONES_ESCENARIO[escenario]},
            legendgroup=escenario))
    fig.update_layout(title=titulo, height=320, margin={"l": 10, "r": 10, "t": 40, "b": 10},
                      xaxis_title="Mes (tick)", yaxis_title=unidad, hovermode="x unified",
                      legend={"orientation": "h", "y": -0.25})
    return fig


def cuadricula(df: pd.DataFrame, elegidos, nombres: dict) -> None:
    columnas = st.columns(2)
    for i, indicador in enumerate(elegidos):
        with columnas[i % 2]:
            st.plotly_chart(grafico_indicador(df, indicador, nombres))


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


def descargar(df: pd.DataFrame, nombre: str) -> None:
    st.download_button("Descargar datos (CSV)", df.to_csv(index=False).encode("utf-8"),
                       file_name=nombre, mime="text/csv")


def main() -> None:
    st.set_page_config(page_title="Simulador coca Colombia", page_icon="🌱", layout="wide")

    # --------------------------------------------------------------------------------------
    # Barra lateral: parámetros
    # --------------------------------------------------------------------------------------
    st.sidebar.title("Parámetros")
    vista = st.sidebar.radio("Vista", VISTAS)

    with st.sidebar.form("parametros"):
        modo = st.radio("Versión del modelo", ("v2", "v1", "legacy"), index=1, horizontal=True,
                        help="v2: mejoras estructurales (decisión libre, confianza dinámica, "
                             "coaliciones con Shapley, pesos y hectáreas). v1: corrige el cableado "
                             "del código de la tesis. legacy: reproduce v0 con todos sus errores.")
        escenario = st.selectbox("Escenario", ESCENARIOS, index=4,
                                 help="Para las vistas «Simular un escenario» y «Mapa».")
        c1, c2 = st.columns(2)
        n_semillas = c1.number_input("Corridas", 1, 20, 5,
                                     help="Réplicas con semillas distintas para el intervalo de confianza.")
        semilla = c2.number_input("Semilla inicial", 0, 100_000, 1000)

        st.markdown("**Política**")
        legitimidad = st.slider("Legitimidad inicial del Estado", 0.0, 1.0, 0.30, 0.05)
        cumplimiento = st.slider("Cumplimiento de los subsidios", 0.0, 1.0, 0.85, 0.05,
                                 help="En total-mala y total-buena el escenario lo fija en 0,60 y 1,0.")
        prob_erradicacion = st.slider("Probabilidad de erradicación", 0.0, 1.0, 0.08, 0.01)
        inicio = st.slider("Mes de inicio de la legalización", 0, 120, 24)
        horizonte = st.slider("Meses a simular", 12, 120, 120, 12)

        st.markdown("**Coaliciones de campesinos**")
        coaliciones = st.selectbox("Mecanismo", COALICIONES, index=0,
                                   format_func=NOMBRES_COALICIONES.get,
                                   help="Por defecto, v2 forma coaliciones con Shapley y legacy y v1 "
                                        "no forman coaliciones, como el código original.")
        with st.expander("Supuestos de v(S) (Shapley)"):
            alfa2 = st.slider("α₂ · alternativas productivas", 0.0, 1.0, 0.10, 0.05)
            alfa10 = st.slider("α₁₀ · factores socioeconómicos", 0.0, 1.0, 0.10, 0.05)
            beta = st.slider("β · prima por cero desvíos", 0.0, 1.0, 0.10, 0.05)
        st.form_submit_button("Simular", type="primary", width="stretch")

    params = replace(Parametros(), escenario=escenario, semilla=int(semilla),
                     legitimidad=legitimidad, cumplimiento=cumplimiento,
                     prob_erradicacion=prob_erradicacion, inicio_legalizacion=inicio,
                     horizonte_ticks=horizonte)
    config = Configuracion(params, modo=modo, coaliciones=coaliciones,
                           shapley=ParametrosShapley(alfa2=alfa2, alfa10=alfa10, beta=beta))
    semillas = range(int(semilla), int(semilla) + int(n_semillas))

    if modo == "legacy":
        st.sidebar.warning("En legacy, `setup` fija legitimidad, cumplimiento, erradicación, inicio y "
                           "horizonte en sus valores de v0 (error E14): esos controles no tienen efecto.")
    if modo == "v2":
        st.sidebar.info("En v2 la confianza cambia con el cumplimiento del Estado y las coaliciones "
                        "aparecen cuando supera 0,5. Cada corrida tarda unas 2,5 veces más que en v1.")
    elif coaliciones in ("netlogo", "shapley") and legitimidad <= 0.5:
        st.sidebar.info("Las coaliciones solo se forman entre campesinos con confianza mayor que 0,5. "
                        "Suba la legitimidad para activarlas.")
    nombres = indicadores(modo)

    # --------------------------------------------------------------------------------------
    # Vistas
    # --------------------------------------------------------------------------------------
    st.title("Simulador de legalización regulada de la coca en Colombia")
    st.caption("Modelo basado en agentes con teoría de juegos cooperativos y Q-learning. "
               "Práctica Empresarial II, Universidad Manuela Beltrán, 2026.")

    if vista == "Simular un escenario":
        df = correr(config, [escenario], semillas)
        st.subheader(f"Escenario {escenario}: {len(semillas)} corrida(s), versión {modo}")
        final = df[df["tick"] == df["tick"].max()]
        for col, indicador in zip(st.columns(len(PRINCIPALES)), PRINCIPALES):
            titulo, unidad = nombres[indicador]
            col.metric(f"{titulo} (mes {horizonte})", formatear(final[indicador].mean()),
                       help=unidad)
        cuadricula(df, nombres, nombres)
        descargar(df, f"simulacion_{escenario}.csv")

    elif vista == "Comparar escenarios":
        elegidos = st.multiselect("Escenarios", ESCENARIOS, default=list(ESCENARIOS))
        if not elegidos:
            st.stop()
        st.caption(f"{len(elegidos)} escenarios × {len(semillas)} corrida(s): la primera vez puede "
                   "tardar; después los resultados quedan guardados.")
        df = correr(config, elegidos, semillas)
        elegidos_ind = st.multiselect("Indicadores", list(nombres),
                                      default=[*PRINCIPALES, "transiciones_acum", "grievance_prom"],
                                      format_func=lambda k: nombres[k][0])
        cuadricula(df, elegidos_ind, nombres)
        st.subheader(f"Valores en el mes {df['tick'].max()} (media ± IC 95 %)")
        tabla = tabla_final(df, nombres)
        st.dataframe(tabla, width="stretch", height=35 * (len(tabla) + 1) + 3)
        descargar(df, "comparacion_escenarios.csv")

    elif vista == "Mapa":
        corrida = mapas(replace(config, params=replace(params, semilla=int(semilla))))
        capa = st.radio("Capa", ("Estado de la coca", "Violencia", "Presencia ilícita",
                                 "Campesinos con coca ilícita"), horizontal=True)
        st.caption(f"Escenario {escenario}, semilla {semilla}. Use ▶ para animar los "
                   f"{horizonte} meses o mueva el control.")
        if capa == "Estado de la coca":
            # Escala discreta: cada categoría ocupa una franja de color plano
            colores = ["#e5e7eb", "#d9f99d", "#b91c1c", "#15803d"]
            escala = []
            for k, color in enumerate(colores):
                escala += [[k / len(colores), color], [(k + 1) / len(colores), color]]
            fig = px.imshow(corrida.estado, animation_frame=0, zmin=-0.5, zmax=3.5,
                            color_continuous_scale=escala)
            fig.update_coloraxes(colorbar={"tickvals": list(NOMBRES_ESTADO),
                                           "ticktext": list(NOMBRES_ESTADO.values()), "title": ""})
        else:
            datos = {"Violencia": corrida.violencia, "Presencia ilícita": corrida.presencia_ilicita,
                     "Campesinos con coca ilícita": corrida.campesinos_ilicitos.astype(float)}[capa]
            datos = np.where(corrida.estado == FUERA, np.nan, datos)
            fig = px.imshow(datos, animation_frame=0, color_continuous_scale="Reds",
                            zmin=0, zmax=float(np.nanmax(datos)) or 1.0)
        fig.update_layout(height=650, margin={"l": 0, "r": 0, "t": 10, "b": 0})
        fig.update_xaxes(showticklabels=False, title="")
        fig.update_yaxes(showticklabels=False, title="", scaleanchor="x")
        fig.layout.sliders[0].currentvalue.prefix = "Mes: "
        st.plotly_chart(fig)

    else:
        st.markdown(textwrap.dedent("""
    ### Qué simula

    Campesinos, policías y grupos armados sobre un mapa de Colombia de 50 × 50 parcelas (636 dentro
    del país). Cada mes los campesinos deciden entre cacao, coca ilícita o coca legal, juegan un dilema
    cooperativo con sus vecinos y aprenden de sus pagos. La política de legalización se activa en el
    mes elegido.

    | Escenario | Qué se legaliza | Cumplimiento del Estado |
    | --- | --- | --- |
    | base | Nada | 0,85 |
    | parcial | Nariño y Cauca | 0,85 |
    | total-mala | Todo el territorio | 0,60 |
    | total-buena | Todo el territorio | 1,0 |
    | total-realista | Todo el territorio | 0,85 hasta el mes 99 y 1,0 desde el mes 100 |

    ### Versiones

    - **legacy (v0):** el código entregado en la tesis, reconstruido con todos sus errores.
    - **v1:** el mismo modelo con las correcciones de cableado, validado contra NetLogo.
    - **v2:** mejoras estructurales sobre v1 (C27–C31). El campesino decide si cultivar coca legal
      en vez de recibirla por decreto, la confianza sube o baja con el cumplimiento del Estado, los
      cultivos dependen de quién los siembra, el aprendizaje es individual con exploración y el
      pago atrasado se liquida en el mes 100. Áreas en hectáreas, riqueza en miles de COP por hogar
      y agravio entre −1 y 1.
    - **Coaliciones con Shapley:** reparto del valor de cada coalición (hasta 5 campesinos) según la
      contribución de cada miembro, con la función de valor de la tesis. Activas por defecto en v2.

    El detalle de cada cambio y error está en `docs/REGISTRO_DE_CAMBIOS.md` y la descripción completa
    del modelo en `docs/ODD.md`.
    """))


# Streamlit ejecuta este archivo como __main__. Los procesos que crea correr_lote lo
# importan con otro nombre y no deben volver a ejecutar la aplicación.
if __name__ == "__main__":
    main()
