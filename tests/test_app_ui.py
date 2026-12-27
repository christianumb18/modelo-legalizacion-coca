"""Pruebas automatizadas de la interfaz Streamlit (`app/app.py`) mediante `AppTest`."""

from __future__ import annotations

import importlib.util
import json
import sys
import threading
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

from coca_abm import Parametros
from coca_abm.tablero import (
    Configuracion,
    configuracion_a_json,
    correr_con_mapas,
    hectareas_a_factor_parcela,
    indicadores,
)

RAIZ = Path(__file__).resolve().parents[1]
RUTA_APP = RAIZ / "app" / "app.py"


def _cargar_modulo_app():
    spec = importlib.util.spec_from_file_location("coca_app_under_test", RUTA_APP)
    assert spec is not None and spec.loader is not None
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["coca_app_under_test"] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def _cambiar_vista(at: AppTest, vista: str) -> AppTest:
    at.session_state["nav_vista"] = vista
    return at.run()


def _boton_sidebar(at: AppTest, etiqueta: str):
    return next(b for b in at.sidebar.button if etiqueta in b.label)


def test_arranque_inicial_hero_guia_kpis_lectura_y_pestanas():
    at = AppTest.from_file(str(RUTA_APP), default_timeout=60).run()
    assert not at.exception
    assert at.session_state["p_modo"] == "v2"
    assert at.session_state["nav_vista"] == "Simular escenario"
    assert not any("Parámetros ajustados" in i.value for i in at.info)

    md_todo = "\n".join(m.value for m in at.markdown)
    # Hero institucional con chips de estado y origen precalculado
    assert "Modelo v2" in md_todo
    assert "Precalculado instantáneo" in md_todo
    assert "Línea base oficial" in md_todo
    # Guía rápida de 3 pasos (colapsable) e interpretación ejecutiva determinista
    assert "Paso 1" in md_todo and "Paso 3" in md_todo
    assert "Interpretación rápida del resultado" in md_todo
    assert any("¿Primera vez aquí?" in e.label for e in at.expander)
    assert any("Vista previa de los datos" in e.label for e in at.expander)

    # Las 4 tarjetas KPI muestran mes 120 y unidades visibles de v2
    assert len(at.metric) == 4
    assert all("mes 120" in m.label for m in at.metric)
    assert any("hectáreas" in (m.delta or "") for m in at.metric)
    assert any("miles de COP" in (m.delta or "") for m in at.metric)

    # 4 pestañas temáticas cubriendo todos los indicadores
    etiquetas_tabs = [t.label for t in at.tabs]
    assert etiquetas_tabs == [
        "Resumen clave (4)",
        "Cultivos y economía (4)",
        "Institucional y territorio (6)",
        "Ver todos (11)",
    ]


def test_vistas_comparar_acerca_del_modelo_y_caso_n_igual_1():
    at = AppTest.from_file(str(RUTA_APP), default_timeout=60).run()
    # Vista 2 con 5 corridas precalculadas (instantáneo) y 3 tarjetas de síntesis
    _cambiar_vista(at, "Comparar escenarios")
    assert not at.exception
    assert any("media ± IC 95 %" in s.value for s in at.subheader)
    md_v2 = "\n".join(m.value for m in at.markdown)
    assert "Hallazgos comparativos al cierre" in md_v2
    assert "Menor coca ilícita al cierre" in md_v2
    assert "Mayor legitimidad estatal" in md_v2
    assert "Menor presencia armada" in md_v2

    # Caso borde N=1 corrida en Vista 1 y Vista 2
    _cambiar_vista(at, "Simular escenario")
    at.sidebar.number_input(key="p_corridas").set_value(1)
    at.sidebar.slider(key="p_horizonte").set_value(24)
    at.sidebar.number_input(key="p_num_campesinos").set_value(40)
    _boton_sidebar(at, "Simular").click().run()
    assert not at.exception
    assert all("1 corrida, sin IC 95 %" in (m.delta or "") for m in at.metric)

    _cambiar_vista(at, "Comparar escenarios")
    assert not at.exception
    assert any("1 corrida, sin IC 95 %" in s.value for s in at.subheader)

    # Vista 4: Acerca del modelo con 3 pestañas escaneables
    _cambiar_vista(at, "Acerca del modelo")
    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Escenarios y política",
        "Versiones y metodología",
        "Reproducibilidad y docs",
    ]
    md = "\n".join(m.value for m in at.markdown)
    assert "No aplica (sin legalización)" in md
    assert "coca_total" in md
    assert "Okabe-Ito" in md
    assert "sha256_parametros" in md


def test_vista_mapa_territorial_leyenda_y_panel_resumen():
    at = AppTest.from_file(str(RUTA_APP), default_timeout=60).run()
    # Corrida corta para probar la Vista 3 completa en segundos
    at.sidebar.slider(key="p_horizonte").set_value(12)
    at.sidebar.number_input(key="p_num_campesinos").set_value(50)
    at.session_state["nav_vista"] = "Mapa territorial"
    _boton_sidebar(at, "Simular").click().run()
    assert not at.exception
    md = "\n".join(m.value for m in at.markdown)
    assert "Resumen territorial" in md
    assert "Departamentos con mayor cultivo al cierre" in md
    assert "#d55e00" in md and "#0072b2" in md  # Leyenda Okabe-Ito visible
    assert len(at.metric) == 4  # 4 métricas territoriales en el panel lateral


def test_presets_en_un_clic_y_restablecer():
    at = AppTest.from_file(str(RUTA_APP), default_timeout=60).run()
    _cambiar_vista(at, "Acerca del modelo")
    ver_inicial = at.session_state["p_uploader_ver"]

    # Preset 2: Escenario reducido (150.000 ha)
    at.sidebar.button(key="btn_preset_1").click().run()
    assert not at.exception
    assert at.session_state["p_hectareas_ref"] == 150_000
    assert at.session_state["p_num_campesinos"] == 800
    assert at.session_state["p_num_armados"] == 350
    assert any("Preset aplicado" in s.value for s in at.success)

    # Restablecer (dentro del formulario junto a Simular) limpia estado y confirma
    _boton_sidebar(at, "Restablecer").click().run()
    assert not at.exception
    assert at.session_state["p_hectareas_ref"] == 253_000
    assert at.session_state["p_num_campesinos"] == 994
    assert at.session_state["p_num_armados"] == 500
    assert at.session_state["p_uploader_ver"] > ver_inicial
    assert any("restablecidos" in s.value.lower() for s in at.success)


def test_avisos_contextuales_legacy_v2_en_v1_inicio_y_base():
    at = AppTest.from_file(str(RUTA_APP), default_timeout=60).run()
    at.sidebar.radio(key="p_modo").set_value("v1")
    at.sidebar.selectbox(key="p_escenario").set_value("base")
    at.sidebar.number_input(key="p_corridas").set_value(1)
    at.sidebar.slider(key="p_horizonte").set_value(24)
    at.sidebar.slider(key="p_inicio").set_value(24)
    at.sidebar.number_input(key="p_hectareas_ref").set_value(120_000)
    at.sidebar.number_input(key="p_sub_AAI").set_value(2000)
    _boton_sidebar(at, "Simular").click().run()
    assert not at.exception
    avisos = [w.value for w in at.warning]
    assert any("exclusivos de v2" in w for w in avisos)
    assert any("E10" in w for w in avisos)

    # Cambiar a legacy con horizonte=24: las tarjetas muestran mes 120 real (E14)
    at.sidebar.radio(key="p_modo").set_value("legacy")
    _boton_sidebar(at, "Simular").click().run()
    assert not at.exception
    assert all("mes 120" in m.label for m in at.metric)
    assert any("E14" in w.value and "visión" in w.value for w in at.warning)


def test_ciclo_json_pendiente_restablecer_y_recarga_en_estado():
    """Verifica el flujo completo H-02: carga JSON -> Restablecer -> volver a cargar el mismo."""
    modulo = _cargar_modulo_app()
    params_custom = replace(
        Parametros(),
        escenario="total-realista",
        semilla=1000,
        horizonte_ticks=24,
        num_campesinos=60,
        num_armados=30,
        ha_por_parcela=hectareas_a_factor_parcela(150_000),
    )
    cfg_custom = Configuracion(params_custom, modo="v2")
    texto_json = configuracion_a_json(cfg_custom, n_corridas=1, descripcion="Prueba H-02")
    crudo = json.loads(texto_json)
    crudo["parametros"]["num_armados"] = 25
    res = modulo.cargar_configuracion_json(json.dumps(crudo).encode("utf-8-sig"))
    assert res.config.params.num_armados == 25
    assert any("SHA-256" in a for a in res.avisos)

    at = AppTest.from_file(str(RUTA_APP), default_timeout=60).run()
    at.session_state["_pendiente_json"] = (res.config, res.corridas, res.descripcion)
    at.session_state["_ultimo_json_cargado"] = ("demo.json", 100, "hash1")
    at.session_state["_flash_exito"] = "Configuración cargada desde «demo.json»."
    at.session_state["_flash_avisos"] = list(res.avisos)
    at.run()
    assert not at.exception
    assert at.session_state["p_num_armados"] == 25
    assert at.session_state["p_hectareas_ref"] == 150_000
    assert any("demo.json" in s.value for s in at.success)
    assert any("SHA-256" in w.value for w in at.warning)

    # Al pulsar Restablecer, vuelve a línea base y reutiliza precalculado al instante
    _boton_sidebar(at, "Restablecer").click().run()
    assert not at.exception
    assert at.session_state["p_num_armados"] == 500
    assert "_ultimo_json_cargado" not in at.session_state

    # Volver a cargar el mismo JSON funciona nuevamente sin bloqueo
    at.session_state["_pendiente_json"] = (res.config, res.corridas, res.descripcion)
    at.run()
    assert not at.exception
    assert at.session_state["p_num_armados"] == 25


def test_mapa_plotly_incluye_departamentos_en_todos_los_fotogramas():
    modulo = _cargar_modulo_app()
    cfg = Configuracion(replace(Parametros(), horizonte_ticks=12, num_campesinos=60), modo="v2")
    corrida = correr_con_mapas(cfg)
    for capa in ("Estado de la coca", "Violencia", "Presencia ilícita", "Campesinos con coca ilícita"):
        fig = modulo._construir_mapa_plotly(corrida, capa)
        assert fig.data[0].customdata is not None
        deptos_f0 = np.asarray(fig.data[0].customdata)[..., 0]
        assert "Nariño" in deptos_f0
        assert "Cauca" in deptos_f0
        assert "Parcela" in fig.data[0].hovertemplate
        assert len(fig.frames) == 13
        deptos_ultimo = np.asarray(fig.frames[-1].data[0].customdata)[..., 0]
        assert "Nariño" in deptos_ultimo


def test_banda_visual_ic95_recortada_e_hitos_verticales():
    modulo = _cargar_modulo_app()
    df = pd.DataFrame({
        "escenario": ["total-realista"] * 6,
        "tick": [0, 0, 24, 24, 120, 120],
        "porc_coop": [85.0, 99.0, 40.0, 60.0, 2.0, 20.0],
        "coca_ilicita": [10.0, 500.0, 20.0, 300.0, 5.0, 400.0],
    })
    fig_coop = modulo.grafico_indicador(df, "porc_coop", indicadores("v2"), "v2", 24)
    y_banda = np.asarray(fig_coop.data[0].y, dtype=float)
    assert y_banda.min() >= 0.0
    assert y_banda.max() <= 100.0
    anotaciones = [a.text for a in fig_coop.layout.annotations]
    assert any("m24" in t for t in anotaciones)
    assert any("m100" in t for t in anotaciones)

    fig_coca = modulo.grafico_indicador(df, "coca_ilicita", indicadores("v2"), "v2", 24)
    assert np.asarray(fig_coca.data[0].y, dtype=float).min() >= 0.0


def test_cache_lru_con_lock_es_segura_bajo_concurrencia():
    modulo = _cargar_modulo_app()
    guardados, bloqueo = modulo._resultados()
    errores: list[Exception] = []

    def trabajador(i: int) -> None:
        try:
            with bloqueo:
                guardados[f"k_{i}"] = pd.DataFrame({"x": [i]})
                guardados.move_to_end(f"k_{i}")
                while len(guardados) > modulo.MAX_LOTES:
                    guardados.popitem(last=False)
        except RuntimeError as exc:  # pragma: no cover
            errores.append(exc)

    hilos = [threading.Thread(target=trabajador, args=(i,)) for i in range(40)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert not errores
    assert len(guardados) <= modulo.MAX_LOTES
    with bloqueo:
        guardados.clear()


def test_selector_departamentos_parcial_atajos_vacio_y_ciclo_json():
    """Cubre atajo 5 enclaves, avisos por escenario/legacy, selección vacía y ciclo JSON."""
    modulo = _cargar_modulo_app()
    at = AppTest.from_file(str(RUTA_APP), default_timeout=60).run()

    # Seleccionar escenario parcial con corrida corta y aplicar atajo «5 enclaves»
    at.sidebar.selectbox(key="p_escenario").set_value("parcial")
    at.sidebar.number_input(key="p_corridas").set_value(1)
    at.sidebar.slider(key="p_horizonte").set_value(24)
    at.sidebar.number_input(key="p_num_campesinos").set_value(40)
    _boton_sidebar(at, "5 enclaves").click().run()
    assert not at.exception
    assert len(at.session_state["p_departamentos_parcial"]) == 5
    assert any("5 de 31 departamentos · 100 de 636 parcelas" in c.value for c in at.sidebar.caption)
    md = "\n".join(m.value for m in at.markdown)
    assert "Parcial: 5 deptos · 100 parc." in md
    assert "5 departamentos" in md

    # Cambiar a otro escenario muestra aviso contextual de que solo aplica a parcial
    at.sidebar.selectbox(key="p_escenario").set_value("total-realista")
    _boton_sidebar(at, "Simular").click().run()
    assert not at.exception
    assert any("solo aplican al escenario «parcial»" in w.value for w in at.sidebar.warning)

    # Cambiar a legacy muestra aviso de E01 sobre departamentos_parcial
    at.sidebar.selectbox(key="p_escenario").set_value("parcial")
    at.sidebar.radio(key="p_modo").set_value("legacy")
    _boton_sidebar(at, "Simular").click().run()
    assert not at.exception
    assert any("E01" in w.value and "borra los departamentos" in w.value for w in at.sidebar.warning)

    # Prueba destructiva: dejar multiselect vacío NO lanza excepción y bloquea con alerta clara
    at.sidebar.radio(key="p_modo").set_value("v2")
    at.sidebar.multiselect(key="p_departamentos_parcial").set_value([])
    _boton_sidebar(at, "Simular").click().run()
    assert not at.exception
    assert any("Selecciona al menos un departamento" in e.value for e in at.sidebar.error)
    assert any("Selecciona al menos un departamento" in w.value for w in at.warning)

    # Ciclo completo JSON: personalizar -> exportar -> Restablecer -> recargar JSON
    cfg_put = Configuracion(
        replace(
            Parametros(),
            escenario="parcial",
            semilla=1000,
            horizonte_ticks=24,
            num_campesinos=40,
            departamentos_parcial=("Putumayo", "Antioquia"),
        ),
        modo="v2",
    )
    res_json = modulo.cargar_configuracion_json(configuracion_a_json(cfg_put, n_corridas=1))
    at.session_state["_pendiente_json"] = (res_json.config, res_json.corridas, res_json.descripcion)
    at.run()
    assert not at.exception
    assert set(at.session_state["p_departamentos_parcial"]) == {"Antioquia", "Putumayo"}

    _boton_sidebar(at, "Restablecer").click().run()
    assert not at.exception
    assert at.session_state["p_departamentos_parcial"] == ["Nariño", "Cauca"]

    at.session_state["_pendiente_json"] = (res_json.config, res_json.corridas, res_json.descripcion)
    at.run()
    assert not at.exception
    assert set(at.session_state["p_departamentos_parcial"]) == {"Antioquia", "Putumayo"}


def test_graficos_y_mapa_plotly_adaptan_tema_sin_alterar_datos():
    modulo = _cargar_modulo_app()
    df = pd.DataFrame({
        "escenario": ["base", "base", "total-realista", "total-realista"] * 3,
        "tick": [0, 0, 0, 0, 24, 24, 24, 24, 120, 120, 120, 120],
        "coca_ilicita": [
            100.0, 120.0, 100.0, 120.0,
            200.0, 240.0, 180.0, 220.0,
            260.0, 300.0, 50.0, 70.0,
        ],
    })
    nombres = indicadores("v2")
    fig_claro = modulo.grafico_indicador(df, "coca_ilicita", nombres, "v2", 24, tema="claro")
    fig_osc = modulo.grafico_indicador(df, "coca_ilicita", nombres, "v2", 24, tema="oscuro")

    assert fig_claro.layout.plot_bgcolor.upper() == "#FFFFFF"
    assert fig_osc.layout.plot_bgcolor.upper() == "#1E293B"
    assert fig_claro.layout.hoverlabel.bgcolor.upper() == "#FFFFFF"
    assert fig_osc.layout.hoverlabel.bgcolor.upper() == "#0F172A"
    assert len(fig_claro.data) == len(fig_osc.data)
    for tr_c, tr_o in zip(fig_claro.data, fig_osc.data):
        np.testing.assert_allclose(np.asarray(tr_c.y, dtype=float), np.asarray(tr_o.y, dtype=float))
        if tr_c.line and tr_c.line.dash:
            assert tr_c.line.dash == tr_o.line.dash

    # Simetría exacta del generador CSS al alternar claro -> oscuro -> claro
    css_c1 = modulo._construir_css_tema("claro")
    css_osc = modulo._construir_css_tema("oscuro")
    css_c2 = modulo._construir_css_tema("claro")
    assert css_c1 == css_c2
    assert "color-scheme: dark" in css_osc
    assert "color-scheme: dark" not in css_c1

    # Mapa Plotly en modo claro y modo oscuro (capa discreta y capa continua)
    cfg = Configuracion(replace(Parametros(), horizonte_ticks=12, num_campesinos=40), modo="v2")
    corrida = correr_con_mapas(cfg)
    for capa in ("Estado de la coca", "Violencia"):
        m_claro = modulo._construir_mapa_plotly(corrida, capa, tema="claro")
        m_osc = modulo._construir_mapa_plotly(corrida, capa, tema="oscuro")
        assert m_claro.layout.plot_bgcolor.upper() == "#FFFFFF"
        assert m_osc.layout.plot_bgcolor.upper() == "#1E293B"
        assert m_osc.layout.updatemenus[0].bgcolor.upper() == "#263449"
        assert m_osc.layout.sliders[0].bgcolor.upper() == "#263449"
        if capa == "Violencia":
            assert m_osc.layout.coloraxis.colorbar.tickfont.color.upper() == "#CBD5E1"


def test_modo_oscuro_claro_conmutacion_consecutiva_4_vistas_y_persistencia():
    """Prueba claro -> oscuro -> claro -> oscuro en 1 clic, las 4 vistas y Restablecer."""
    at = AppTest.from_file(str(RUTA_APP), default_timeout=60).run()
    assert not at.exception
    assert at.session_state["tema_ui"] == "claro"
    assert "Modo oscuro" in at.button(key="btn_alternar_tema").label

    # 1) Primer clic: claro -> oscuro (instantáneo desde precalculado, sin recomputar)
    at.button(key="btn_alternar_tema").click().run()
    assert not at.exception
    assert at.session_state["tema_ui"] == "oscuro"
    assert "Modo claro" in at.button(key="btn_alternar_tema").label
    md_osc1 = "\n".join(m.value for m in at.markdown)
    assert "color-scheme: dark" in md_osc1
    assert "Precalculado instantáneo" in md_osc1

    # 2) Segundo clic: oscuro -> claro (simetría sin residuos oscuros)
    at.button(key="btn_alternar_tema").click().run()
    assert not at.exception
    assert at.session_state["tema_ui"] == "claro"
    assert "Modo oscuro" in at.button(key="btn_alternar_tema").label
    assert "color-scheme: dark" not in "\n".join(m.value for m in at.markdown)

    # 3) Tercer clic: claro -> oscuro
    at.button(key="btn_alternar_tema").click().run()
    assert not at.exception
    assert at.session_state["tema_ui"] == "oscuro"
    assert "Modo claro" in at.button(key="btn_alternar_tema").label

    # Recorrer Vista 2 (Comparar escenarios) en modo oscuro
    _cambiar_vista(at, "Comparar escenarios")
    assert not at.exception
    assert at.session_state["tema_ui"] == "oscuro"
    md_v2 = "\n".join(m.value for m in at.markdown)
    assert "tabla-editorial" in md_v2
    assert "Precalculado instantáneo" in md_v2

    # Recorrer Vista 3 (Mapa territorial) en modo oscuro con parámetro editado
    at.sidebar.slider(key="p_horizonte").set_value(12)
    at.sidebar.number_input(key="p_num_campesinos").set_value(40)
    at.session_state["nav_vista"] = "Mapa territorial"
    _boton_sidebar(at, "Simular").click().run()
    assert not at.exception
    assert at.session_state["tema_ui"] == "oscuro"
    md_v3 = "\n".join(m.value for m in at.markdown)
    assert "#fb923c" in md_v3 and "#38bdf8" in md_v3  # Okabe-Ito modo oscuro

    # Cambiar a modo claro en Vista 3 preserva vista y parámetros editados sin excepción
    at.button(key="btn_alternar_tema").click().run()
    assert not at.exception
    assert at.session_state["tema_ui"] == "claro"
    assert at.session_state["nav_vista"] == "Mapa territorial"
    assert at.session_state["p_num_campesinos"] == 40
    md_v3_claro = "\n".join(m.value for m in at.markdown)
    assert "#d55e00" in md_v3_claro and "#0072b2" in md_v3_claro

    # Volver a modo oscuro, pasar a Vista 4 (Acerca del modelo) y verificar Restablecer
    at.button(key="btn_alternar_tema").click().run()
    assert at.session_state["tema_ui"] == "oscuro"
    _cambiar_vista(at, "Acerca del modelo")
    assert not at.exception
    md_v4 = "\n".join(m.value for m in at.markdown)
    assert "#fb923c" in md_v4 and "Modo Oscuro" in md_v4

    # Pulsar Restablecer valores en modo oscuro MANTIENE el modo oscuro activo
    _boton_sidebar(at, "Restablecer").click().run()
    assert not at.exception
    assert at.session_state["tema_ui"] == "oscuro"
    assert at.session_state["p_num_campesinos"] == 994
    assert "Modo claro" in at.button(key="btn_alternar_tema").label
