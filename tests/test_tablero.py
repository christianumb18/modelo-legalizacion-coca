"""Pruebas de la lógica de la aplicación web (`coca_abm.tablero`)."""

import io
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from coca_abm import ESCENARIOS, HA_POR_PARCELA, Parametros, contrato
from coca_abm.config import (
    DEPARTAMENTOS_COLOMBIA,
    DEPARTAMENTOS_PARCIAL_DEFECTO,
    ENCLAVES_HISTORICOS,
    catalogo_departamentos,
)
from coca_abm.cooperative import GestorCoalicionesShapley, ParametrosShapley
from coca_abm.tablero import (
    COCA_ILICITA,
    COCA_LEGAL,
    COLORES_ESCENARIO_TEMA,
    FUERA,
    HECTAREAS_REFERENCIA_DEFECTO,
    INDICADORES,
    MAX_BYTES_JSON,
    MODOS_PRECALCULADOS,
    PALETA_ESTADO_MAPA,
    PATRONES_ESCENARIO,
    SCHEMA_VERSION_JSON,
    SEMILLAS_PRECALCULADAS,
    SIN_COCA,
    TEMAS_UI,
    TEMAS_VALIDOS,
    Configuracion,
    avisos_parametros_inactivos,
    buscar_lote,
    cargar_configuracion_json,
    cargar_precalculados,
    colores_escenario_tema,
    configuracion_a_json,
    configuracion_desde_json,
    configuracion_por_defecto,
    conteo_modificados_por_grupo,
    conteo_modificados_simulacion,
    correr_con_mapas,
    correr_lote,
    factor_parcela_a_hectareas,
    formatear,
    hectareas_a_factor_parcela,
    indicadores,
    lectura_ejecutiva,
    limites_banda_visual,
    llave_lote,
    luminancia_relativa,
    obtener_tema_ui,
    paleta_estado_mapa_tema,
    parametros_modificados,
    parametros_solo_v2_modificados,
    presets_pais,
    procesos_disponibles,
    ratio_contraste_wcag,
    renumerar_run_ids,
    resumen,
    resumen_hitos,
    resumen_seleccion_departamentos,
    resumen_territorial_mapa,
    ruta_precalculado,
    serializar_csv,
    sintesis_comparativa,
    texto_resumen_departamentos,
)

CORTO = replace(Parametros(), horizonte_ticks=30)
PRECALCULADO = Path(__file__).resolve().parents[1] / "app" / "precalculado"


def test_llave_no_depende_del_escenario_ni_la_semilla_de_params():
    a = Configuracion(replace(CORTO, escenario="base", semilla=7))
    b = Configuracion(replace(CORTO, escenario="total-buena", semilla=1000))
    assert llave_lote(a, ("base",), (1000,)) == llave_lote(b, ("base",), [1000])
    assert llave_lote(a, ("base",), (1000,)) != llave_lote(a, ("base",), (1001,))
    assert llave_lote(a, ("base",), (1000,)) != llave_lote(Configuracion(CORTO, modo="v2"),
                                                           ("base",), (1000,))


def test_buscar_lote_toma_escenarios_de_un_lote_completo():
    config = Configuracion(CORTO)
    completo = pd.DataFrame({"escenario": list(ESCENARIOS) * 2, "tick": [0] * 5 + [1] * 5})
    guardados = {llave_lote(config, ESCENARIOS, (1000,)): completo}
    parcial = buscar_lote(guardados, config, ("total-buena", "base"), (1000,))
    assert list(parcial["escenario"]) == ["total-buena", "total-buena", "base", "base"]
    assert buscar_lote(guardados, config, ("base",), (1001,)) is None
    assert buscar_lote({}, config, ("base",), (1000,)) is None


def test_procesos_disponibles(monkeypatch):
    monkeypatch.setenv("COCA_PROCESOS", "3")
    assert procesos_disponibles() == 3
    monkeypatch.delenv("COCA_PROCESOS")
    assert 1 <= procesos_disponibles(maximo=4) <= 4


@pytest.mark.parametrize("modo", MODOS_PRECALCULADOS)
def test_precalculados_coinciden_con_el_modelo(modo):
    # Si falla, el modelo cambió: volver a correr scripts/precalcular_app.py.
    if not ruta_precalculado(PRECALCULADO, modo).exists():
        pytest.skip(f"Sin lote precalculado para {modo}")
    config = configuracion_por_defecto(modo)
    lote = buscar_lote(cargar_precalculados(PRECALCULADO), config, ("total-realista",),
                       SEMILLAS_PRECALCULADAS)
    semilla = SEMILLAS_PRECALCULADAS[0]
    guardado = lote[lote["semilla"] == semilla].reset_index(drop=True)
    nuevo = correr_lote(config, ("total-realista",), (semilla,))
    pd.testing.assert_frame_equal(guardado, nuevo, check_dtype=False, rtol=1e-9)


def test_indicadores_son_columnas_del_contrato():
    assert set(INDICADORES) <= set(contrato.COLUMNAS_OFICIALES)
    assert len(INDICADORES) >= 4


def test_patrones_escenario_cubren_todos_los_escenarios():
    assert set(PATRONES_ESCENARIO) == set(ESCENARIOS)
    assert len(set(PATRONES_ESCENARIO.values())) == len(ESCENARIOS)


def test_coaliciones_invalidas():
    with pytest.raises(ValueError):
        Configuracion(CORTO, coaliciones="otra")


@pytest.mark.parametrize(("modo", "con_shapley"), [("legacy", False), ("v1", False), ("v2", True)])
def test_coaliciones_segun_la_version(modo, con_shapley):
    # Por defecto la app usa lo mismo que ModeloCoca: Shapley solo en v2 (C30).
    gestor = Configuracion(CORTO, modo=modo).modelo().gestor_coaliciones
    assert isinstance(gestor, GestorCoalicionesShapley) == con_shapley
    assert con_shapley or gestor is None
    assert Configuracion(CORTO, modo=modo, coaliciones="ninguna").modelo().gestor_coaliciones is None


def test_unidades_de_v2():
    assert indicadores("v1") is INDICADORES
    v2 = indicadores("v2")
    assert v2.keys() == INDICADORES.keys()
    assert v2["coca_ilicita"][1] == "hectáreas"
    assert v2["riqueza_prom"][1] == "miles de COP por hogar"
    assert v2["porc_coop"] == INDICADORES["porc_coop"]


def test_mapa_v2_pinta_coca_ilicita_dentro_de_la_zona_legalizada():
    # En v2 legalizar solo habilita: con cumplimiento de 0,60 sigue habiendo coca ilícita (C28),
    # y el mapa no debe pintar todo de verde como en v1.
    config = Configuracion(replace(CORTO, escenario="total-mala", horizonte_ticks=40), modo="v2")
    corrida = correr_con_mapas(config)
    final = corrida.datos.iloc[-1]
    ilicitas_mapa = int((corrida.estado[-1] == COCA_ILICITA).sum())
    ilicitas_indicador = final["coca_ilicita"] / final["coca_total"] * \
        int(np.isin(corrida.estado[-1], (COCA_ILICITA, COCA_LEGAL)).sum())
    assert ilicitas_mapa > 0
    assert abs(ilicitas_mapa - ilicitas_indicador) < 0.15 * 636


def test_lote_v2_corre_y_cumple_el_contrato():
    df = correr_lote(Configuracion(CORTO, modo="v2"), escenarios=("total-buena",), semillas=(1000,))
    assert len(df) == CORTO.horizonte_ticks + 1
    assert (df["riqueza_prom"] > 0).all()
    assert df["grievance_prom"].between(-1, 1).all()


def test_lote_corre_cada_escenario_con_cada_semilla_y_reporta_progreso():
    avances = []
    df = correr_lote(Configuracion(CORTO), escenarios=("base", "parcial"),
                     semillas=(1000, 1001), progreso=lambda f, _: avances.append(f))
    assert df.groupby(["escenario", "semilla"]).size().eq(31).all()
    assert len(df.drop_duplicates(["escenario", "semilla"])) == 4
    assert avances[0] == 0 and avances[-1] == 1.0


def test_lote_es_reproducible():
    a = correr_lote(Configuracion(CORTO), escenarios=("base",), semillas=(1000,))
    b = correr_lote(Configuracion(CORTO), escenarios=("base",), semillas=(1000,))
    pd.testing.assert_frame_equal(a, b)


def test_los_parametros_de_la_app_cambian_el_resultado():
    base = correr_lote(Configuracion(CORTO), escenarios=("total-buena",))
    alta = correr_lote(Configuracion(replace(CORTO, legitimidad=0.6), coaliciones="shapley"),
                       escenarios=("total-buena",))
    assert base["tamano_coalicion_prom"].max() == 0
    assert alta["tamano_coalicion_prom"].iloc[-1] > 0


def test_lote_en_paralelo_da_lo_mismo_que_en_serie():
    config = Configuracion(CORTO)
    serie = correr_lote(config, escenarios=("base", "total-buena"), semillas=(1000, 1001))
    paralelo = correr_lote(config, escenarios=("base", "total-buena"), semillas=(1000, 1001),
                           procesos=2)
    pd.testing.assert_frame_equal(serie, paralelo)


@pytest.mark.parametrize(("valor", "texto"), [
    (12345.678, "12.345,7"),
    (-0.25, "−0,2"),
    (3.0, "3,0"),
    (-9_865_116_234.0, "−9,87 × 10⁹"),
    (1_500_000.0, "1,50 × 10⁶"),
    (float("nan"), "—"),
])
def test_formatear_en_espanol(valor, texto):
    assert formatear(valor) == texto


def test_resumen_con_intervalo_de_confianza():
    df = pd.DataFrame({"escenario": ["base"] * 4, "tick": [0, 0, 1, 1],
                       "porc_coop": [10.0, 20.0, 30.0, 30.0]})
    r = resumen(df, "porc_coop").set_index("tick")
    assert r.loc[0, "media"] == 15 and r.loc[0, "n"] == 2
    assert r.loc[0, "inferior"] < 15 < r.loc[0, "superior"]
    assert r.loc[1, "inferior"] == r.loc[1, "superior"] == 30  # sin variación


def test_resumen_con_una_sola_semilla_no_tiene_margen():
    df = pd.DataFrame({"escenario": ["base"], "tick": [0], "porc_coop": [12.0]})
    r = resumen(df, "porc_coop").iloc[0]
    assert r["inferior"] == r["superior"] == 12


def test_mapas_por_tick_coinciden_con_los_indicadores():
    config = Configuracion(replace(CORTO, escenario="parcial"))
    corrida = correr_con_mapas(config)
    assert corrida.estado.shape == (31, 50, 50)
    assert (corrida.estado == FUERA).sum(axis=(1, 2)).tolist() == [1864] * 31
    ilicitas = (corrida.estado == COCA_ILICITA).sum(axis=(1, 2))
    legales = (corrida.estado == COCA_LEGAL).sum(axis=(1, 2))
    np.testing.assert_array_equal(ilicitas, corrida.datos["coca_ilicita"])
    np.testing.assert_array_equal(legales, corrida.datos["coca_legal"])
    assert np.isnan(corrida.violencia[:, corrida.estado[0] == FUERA]).all()
    assert corrida.campesinos_ilicitos[-1].sum() == round(
        994 * (1 - corrida.datos["porc_coop"].iloc[-1] / 100))


def test_hectareas_a_factor_parcela_y_reconversion():
    assert hectareas_a_factor_parcela(HECTAREAS_REFERENCIA_DEFECTO) == HA_POR_PARCELA
    assert factor_parcela_a_hectareas(HA_POR_PARCELA) == HECTAREAS_REFERENCIA_DEFECTO
    assert factor_parcela_a_hectareas(hectareas_a_factor_parcela(3_000)) == 3_000
    with pytest.raises(ValueError):
        hectareas_a_factor_parcela(0)
    with pytest.raises(ValueError):
        hectareas_a_factor_parcela(-100)


@pytest.mark.parametrize("modo", MODOS_PRECALCULADOS)
def test_valores_por_defecto_ui_aciertan_precalculados(modo):
    base = Parametros()
    reconstruido = replace(
        Parametros(),
        escenario="total-realista",
        semilla=1000,
        horizonte_ticks=int(base.horizonte_ticks),
        inicio_legalizacion=int(base.inicio_legalizacion),
        num_campesinos=int(base.num_campesinos),
        num_policias=int(base.num_policias),
        num_armados=int(base.num_armados),
        vision=int(base.vision),
        legitimidad=float(base.legitimidad),
        cumplimiento=float(base.cumplimiento),
        prob_erradicacion=float(base.prob_erradicacion),
        impuesto_legal=float(base.impuesto_legal),
        precio_hoja_coca=int(base.precio_hoja_coca),
        precio_pasta_coca=int(base.precio_pasta_coca),
        precio_cacao=int(base.precio_cacao),
        precio_clorhidrato=int(base.precio_clorhidrato),
        costo_procesamiento=int(base.costo_procesamiento),
        subsidios={k: int(v) for k, v in base.subsidios.items()},
        tasa_crecimiento=float(base.tasa_crecimiento),
        violencia_sd=float(base.violencia_sd),
        umbral_movimiento=float(base.umbral_movimiento),
        ha_por_parcela=hectareas_a_factor_parcela(HECTAREAS_REFERENCIA_DEFECTO),
        epsilon_inicial=float(base.epsilon_inicial),
        sensibilidad_confianza=float(base.sensibilidad_confianza),
        tasa_abandono_coca=float(base.tasa_abandono_coca),
        efecto_erradicacion_stock=float(base.efecto_erradicacion_stock),
        tasa_reincorporacion_policia=float(base.tasa_reincorporacion_policia),
    )
    config = Configuracion(reconstruido, modo=modo)
    assert llave_lote(config, ESCENARIOS, SEMILLAS_PRECALCULADAS) == llave_lote(
        configuracion_por_defecto(modo), ESCENARIOS, SEMILLAS_PRECALCULADAS
    )
    if ruta_precalculado(PRECALCULADO, modo).exists():
        lote = buscar_lote(
            cargar_precalculados(PRECALCULADO), config, ("total-realista",), SEMILLAS_PRECALCULADAS
        )
        assert lote is not None and not lote.empty


def test_parametros_modificados_reporta_solo_cambios():
    assert parametros_modificados(Configuracion(Parametros(), modo="v2")) == []
    sub = dict(Parametros().subsidios)
    sub["AAI"] = 1500
    custom = replace(
        Parametros(),
        num_campesinos=500,
        num_armados=200,
        ha_por_parcela=hectareas_a_factor_parcela(150_000),
        subsidios=sub,
    )
    cambios = parametros_modificados(
        Configuracion(custom, modo="v2", shapley=ParametrosShapley(alfa2=0.25))
    )
    assert any("Campesinos = 500" in c for c in cambios)
    assert any("Grupos armados = 200" in c for c in cambios)
    assert any("150.000 ha" in c for c in cambios)
    assert any("Subsidio AAI = 1.500" in c for c in cambios)
    assert any("α₂ = 0,25" in c for c in cambios)
    assert len(cambios) == 5


@pytest.mark.parametrize("modo", ("legacy", "v1", "v2"))
def test_parametros_extremos_de_agentes_y_precios_corren_sin_error(modo):
    extremo = replace(
        CORTO,
        escenario="total-realista",
        horizonte_ticks=20,
        inicio_legalizacion=8,
        num_campesinos=20,
        num_policias=0,
        num_armados=0,
        vision=1,
        precio_hoja_coca=0,
        precio_pasta_coca=0,
        precio_cacao=0,
        precio_clorhidrato=0,
        costo_procesamiento=0,
        subsidios={"AAI": 0, "ATI": 0, "SA": 0, "PPCC": 0, "PPCL": 0},
        tasa_crecimiento=0.0,
        violencia_sd=0.0,
        ha_por_parcela=hectareas_a_factor_parcela(3_000),
    )
    config = Configuracion(extremo, modo=modo)
    df = correr_lote(config, escenarios=("total-realista",), semillas=(1000,))
    assert len(df) == (121 if modo == "legacy" else 21)
    assert (df["armados_activos"] == 0).all()
    assert np.isfinite(df.select_dtypes(include="number").to_numpy()).all()
    corrida = correr_con_mapas(config)
    assert corrida.estado.shape[1:] == (50, 50)


def test_recalibracion_de_hectareas_escala_areas_proporcionalmente_en_v2():
    p_5k = replace(CORTO, horizonte_ticks=25, ha_por_parcela=hectareas_a_factor_parcela(5_000))
    p_3k = replace(CORTO, horizonte_ticks=25, ha_por_parcela=hectareas_a_factor_parcela(3_000))
    df_5k = correr_lote(Configuracion(p_5k, modo="v2"), escenarios=("base",), semillas=(1000,))
    df_3k = correr_lote(Configuracion(p_3k, modo="v2"), escenarios=("base",), semillas=(1000,))
    razon = df_3k["coca_ilicita"].iloc[-1] / df_5k["coca_ilicita"].iloc[-1]
    assert np.isclose(razon, 3_000 / 5_000, rtol=1e-4)


def test_cambio_de_armados_y_subsidios_repercute_en_simulacion_v2():
    p_base = replace(CORTO, escenario="total-buena", horizonte_ticks=30, num_armados=100)
    sub_doble = {k: v * 2 for k, v in Parametros().subsidios.items()}
    p_sub = replace(p_base, subsidios=sub_doble)
    df_base = correr_lote(
        Configuracion(p_base, modo="v2"), escenarios=("total-buena",), semillas=(1000,)
    )
    df_sub = correr_lote(
        Configuracion(p_sub, modo="v2"), escenarios=("total-buena",), semillas=(1000,)
    )
    assert df_base["armados_activos"].iloc[0] == 100
    assert df_sub["riqueza_prom"].iloc[-1] > df_base["riqueza_prom"].iloc[-1]


def test_correr_lote_y_csv_exportado_cumplen_contrato_validar():
    config = Configuracion(Parametros(), modo="v1")
    df = correr_lote(config, escenarios=("base", "parcial"), semillas=(1000, 1001))
    assert sorted(df["run_id"].unique().tolist()) == [1, 2, 3, 4]
    contrato.validar(df)

    csv_bytes = serializar_csv(df)
    assert csv_bytes.startswith(b"\xef\xbb\xbf")  # UTF-8 con BOM para Excel en español
    leido = pd.read_csv(io.BytesIO(csv_bytes))
    assert list(leido.columns) == list(contrato.COLUMNAS_OFICIALES)
    assert not leido.columns[0].startswith("\ufeff")
    contrato.validar(leido)


@pytest.mark.parametrize("modo", MODOS_PRECALCULADOS)
def test_precalculados_cumplen_contrato_validar_completo(modo):
    ruta = ruta_precalculado(PRECALCULADO, modo)
    if not ruta.exists():
        pytest.skip(f"Sin lote precalculado para {modo}")
    df = pd.read_csv(ruta)
    assert sorted(df["run_id"].unique().tolist()) == list(range(1, 26))
    contrato.validar(df)

    sub = buscar_lote(
        cargar_precalculados(PRECALCULADO),
        configuracion_por_defecto(modo),
        ("base", "total-realista"),
        SEMILLAS_PRECALCULADAS,
    )
    assert sub is not None
    assert sorted(sub["run_id"].unique().tolist()) == list(range(1, 11))
    contrato.validar(sub)


def test_llave_lote_normaliza_parametros_inactivos():
    # En v1, cambiar un parámetro exclusivo de v2 no debe perder la caché.
    c_v1_def = configuracion_por_defecto("v1")
    c_v1_ha = Configuracion(
        replace(Parametros(), ha_por_parcela=hectareas_a_factor_parcela(100_000)), modo="v1"
    )
    assert llave_lote(c_v1_def, ESCENARIOS, SEMILLAS_PRECALCULADAS) == llave_lote(
        c_v1_ha, ESCENARIOS, SEMILLAS_PRECALCULADAS
    )

    # En legacy, cambiar los parámetros fijados por E14 no debe perder la caché.
    c_leg_def = configuracion_por_defecto("legacy")
    c_leg_e14 = Configuracion(
        replace(Parametros(), legitimidad=0.9, cumplimiento=0.2, horizonte_ticks=24, vision=8),
        modo="legacy",
    )
    assert llave_lote(c_leg_def, ESCENARIOS, SEMILLAS_PRECALCULADAS) == llave_lote(
        c_leg_e14, ESCENARIOS, SEMILLAS_PRECALCULADAS
    )

    # En v2, "version" y "shapley" con mismos pesos producen la misma llave.
    c_v2_ver = configuracion_por_defecto("v2")
    c_v2_sh = Configuracion(Parametros(), modo="v2", coaliciones="shapley")
    assert llave_lote(c_v2_ver, ESCENARIOS, SEMILLAS_PRECALCULADAS) == llave_lote(
        c_v2_sh, ESCENARIOS, SEMILLAS_PRECALCULADAS
    )

    # Sin coaliciones, los pesos de Shapley no alteran la llave.
    c_sin_a = Configuracion(Parametros(), modo="v2", coaliciones="ninguna")
    c_sin_b = Configuracion(
        Parametros(), modo="v2", coaliciones="ninguna", shapley=ParametrosShapley(alfa2=0.9)
    )
    assert llave_lote(c_sin_a, ESCENARIOS, (1000,)) == llave_lote(c_sin_b, ESCENARIOS, (1000,))


def test_parametros_solo_v2_modificados():
    assert parametros_solo_v2_modificados(Configuracion(Parametros(), modo="v1")) == []
    solo_agentes = replace(Parametros(), num_campesinos=500, num_armados=250)
    assert parametros_solo_v2_modificados(Configuracion(solo_agentes, modo="v1")) == []
    con_v2 = replace(
        Parametros(),
        ha_por_parcela=hectareas_a_factor_parcela(150_000),
        sensibilidad_confianza=0.05,
    )
    lista = parametros_solo_v2_modificados(Configuracion(con_v2, modo="v1"))
    assert len(lista) == 2
    assert any("Hectáreas" in x for x in lista)
    assert any("confianza" in x for x in lista)


def test_configuracion_json_ida_y_vuelta_conserva_todo_y_metadatos():
    sub = {"AAI": 1200, "ATI": 900, "SA": 600, "PPCC": 2500, "PPCL": 3500}
    params = replace(
        Parametros(),
        escenario="total-buena",
        semilla=2028,
        horizonte_ticks=96,
        inicio_legalizacion=12,
        num_campesinos=600,
        num_policias=80,
        num_armados=250,
        vision=4,
        legitimidad=0.45,
        cumplimiento=0.90,
        prob_erradicacion=0.12,
        impuesto_legal=0.20,
        precio_hoja_coca=2500,
        precio_pasta_coca=2_500_000,
        precio_cacao=3200,
        precio_clorhidrato=90_000_000,
        costo_procesamiento=600_000,
        subsidios=sub,
        tasa_crecimiento=0.11,
        violencia_sd=0.20,
        umbral_movimiento=0.35,
        ha_por_parcela=hectareas_a_factor_parcela(150_000),
        epsilon_inicial=0.10,
        sensibilidad_confianza=0.045,
        tasa_abandono_coca=0.15,
        efecto_erradicacion_stock=0.75,
        tasa_reincorporacion_policia=0.20,
    )
    original = Configuracion(
        params=params,
        modo="v2",
        coaliciones="shapley",
        shapley=ParametrosShapley(alfa2=0.20, alfa10=0.15, beta=0.25),
    )
    texto = configuracion_a_json(original, n_corridas=7, descripcion="Escenario 2028")
    crudo = json.loads(texto)
    assert crudo["schema_version"] == SCHEMA_VERSION_JSON
    assert crudo["version_paquete"]
    assert crudo["exportado_utc"].endswith("Z")
    assert len(crudo["sha256_parametros"]) == 64
    assert crudo["descripcion"] == "Escenario 2028"

    res = cargar_configuracion_json(texto)
    assert res.corridas == 7
    assert res.config == original
    assert res.descripcion == "Escenario 2028"
    assert res.avisos == ()
    assert llave_lote(res.config, ESCENARIOS, (2028,)) == llave_lote(original, ESCENARIOS, (2028,))

    # UTF-8 con BOM (Windows Notepad) debe cargar limpio
    res_bom = cargar_configuracion_json(texto.encode("utf-8-sig"))
    assert res_bom.config == original

    # Edición manual dejando la huella vieja no bloquea, pero emite aviso explícito
    crudo["parametros"]["num_armados"] = 180
    res_editado = cargar_configuracion_json(json.dumps(crudo))
    assert res_editado.config.params.num_armados == 180
    assert any("SHA-256" in a for a in res_editado.avisos)


def test_configuracion_json_avisa_inicio_mayor_o_igual_horizonte():
    payload = json.dumps({"modo": "v2", "parametros": {"inicio_legalizacion": 48, "horizonte_ticks": 24}})
    res = cargar_configuracion_json(payload)
    assert any("nunca" in a or "no llegará a activarse" in a for a in res.avisos)


def test_configuracion_json_rechaza_tamano_excesivo():
    gigante = b'{"descripcion": "' + (b"a" * MAX_BYTES_JSON) + b'"}'
    with pytest.raises(ValueError, match="tamaño máximo"):
        cargar_configuracion_json(gigante)


@pytest.mark.parametrize("texto_invalido", [
    "{no-json",
    "[]",
    '{"formato": "desconocido"}',
    '{"schema_version": "9.9"}',
    '{"clave_extra_raiz": 1}',
    '{"modo": "v9"}',
    '{"escenario": "inexistente"}',
    '{"corridas": true}',
    '{"corridas": 50}',
    '{"parametros": {"legitimid": 0.8}}',
    '{"parametros": {"num_campesinos": 0}}',
    '{"parametros": {"num_campesinos": 50000}}',
    '{"parametros": {"horizonte_ticks": 25}}',
    '{"parametros": {"legitimidad": 1.5}}',
    '{"parametros": {"legitimidad": NaN}}',
    '{"parametros": {"legitimidad": Infinity}}',
    '{"parametros": {"subsidios": {"AAI": -10}}}',
    '{"parametros": {"subsidios": {"OTRO": 500}}}',
    '{"shapley": {"gamma": 0.2}}',
])
def test_configuracion_json_rechaza_entradas_invalidas(texto_invalido):
    with pytest.raises((ValueError, TypeError)):
        configuracion_desde_json(texto_invalido)


def test_avisos_parametros_inactivos_cubren_escenarios_y_mecanismos():
    # inicio >= horizonte
    c_ini = Configuracion(replace(Parametros(), inicio_legalizacion=36, horizonte_ticks=24), modo="v2")
    assert any("nunca se activará" in a for a in avisos_parametros_inactivos(c_ini, ["total-realista"]))

    # cumplimiento en total-buena
    c_tb = Configuracion(replace(Parametros(), cumplimiento=0.50), modo="v2")
    assert any("total-buena" in a for a in avisos_parametros_inactivos(c_tb, ["total-buena"]))

    # subsidios en base (v2 vs v1 E10)
    sub = dict(Parametros().subsidios)
    sub["AAI"] = 2000
    c_base_v2 = Configuracion(replace(Parametros(), subsidios=sub), modo="v2")
    assert any("no alteran esta simulación" in a for a in avisos_parametros_inactivos(c_base_v2, ["base"]))
    c_base_v1 = Configuracion(replace(Parametros(), subsidios=sub), modo="v1")
    assert any("E10" in a for a in avisos_parametros_inactivos(c_base_v1, ["base"]))

    # Shapley en Sin coaliciones
    c_sh = Configuracion(
        Parametros(), modo="v2", coaliciones="ninguna", shapley=ParametrosShapley(alfa2=0.5)
    )
    assert any("Shapley" in a for a in avisos_parametros_inactivos(c_sh, ["total-realista"]))


def test_mapa_incluye_departamentos_coords_y_paleta_okabe_ito():
    corrida = correr_con_mapas(Configuracion(replace(CORTO, horizonte_ticks=12), modo="v2"))
    assert corrida.departamentos.shape == (50, 50)
    assert corrida.pxcor.shape == (50, 50)
    assert corrida.pycor.shape == (50, 50)
    assert int((corrida.departamentos == "Nariño").sum()) == 20
    assert int((corrida.departamentos == "Cauca").sum()) == 16
    assert int((corrida.departamentos == "Fuera de Colombia").sum()) == 1864
    assert len(set(PALETA_ESTADO_MAPA.values())) == 4
    assert PALETA_ESTADO_MAPA[COCA_ILICITA] == "#d55e00"
    assert PALETA_ESTADO_MAPA[COCA_LEGAL] == "#0072b2"


def test_limites_banda_visual_y_resumen_inmutable():
    assert limites_banda_visual("porc_coop", "v2") == (0.0, 100.0)
    assert limites_banda_visual("coca_ilicita", "v2") == (0.0, None)
    assert limites_banda_visual("grievance_prom", "v2") == (-1.0, 1.0)
    assert limites_banda_visual("grievance_prom", "v1") == (None, None)
    # Con n=2, resumen() conserva el cálculo matemático exacto (sin recorte).
    df = pd.DataFrame({"escenario": ["base", "base"], "tick": [0, 0], "porc_coop": [80.0, 99.0]})
    r = resumen(df, "porc_coop").iloc[0]
    assert r["superior"] > 100.0


def test_conteo_modificados_y_presets_pais():
    assert conteo_modificados_por_grupo(Configuracion(Parametros(), modo="v2")) == {
        "shapley": 0, "agentes": 0, "precios": 0, "dinamica": 0,
    }
    presets = presets_pais()
    assert len(presets) >= 3
    for preset in presets:
        assert preset.config.modo == "v2"
        assert 1 <= preset.corridas <= 20
    assert conteo_modificados_por_grupo(presets[1].config)["agentes"] == 3


def test_procesos_disponibles_respeta_limite_memoria_cgroup(monkeypatch):
    monkeypatch.delenv("COCA_PROCESOS", raising=False)
    monkeypatch.setattr("coca_abm.tablero._limite_memoria_cgroup_bytes", lambda: int(1.0 * 1024**3))
    assert procesos_disponibles(maximo=8) == 1
    monkeypatch.setattr("coca_abm.tablero._limite_memoria_cgroup_bytes", lambda: int(2.0 * 1024**3))
    assert procesos_disponibles(maximo=8) <= 2


def test_renumerar_run_ids_conserva_orden():
    df = pd.DataFrame({
        "escenario": ["parcial", "parcial", "base", "base"],
        "semilla": [1001, 1001, 1000, 1000],
        "run_id": [1, 1, 1, 1],
        "tick": [0, 1, 0, 1],
    })
    out = renumerar_run_ids(df)
    assert out["run_id"].tolist() == [1, 1, 2, 2]


def test_buscar_lote_reutiliza_subconjunto_de_semillas_precalculadas():
    ruta = Path(__file__).resolve().parents[1] / "app" / "precalculado"
    guardados = cargar_precalculados(ruta)
    cfg = Configuracion(Parametros(), modo="v2")
    sub = buscar_lote(guardados, cfg, ["total-realista", "base"], [1000, 1002])
    assert sub is not None
    contrato.validar(sub)
    assert sorted(sub["semilla"].unique().tolist()) == [1000, 1002]
    assert sorted(sub["run_id"].unique().tolist()) == [1, 2, 3, 4]
    # Si cambia cualquier parámetro activo, NO reutiliza el precalculado.
    cfg_mod = Configuracion(replace(Parametros(), num_armados=499), modo="v2")
    assert buscar_lote(guardados, cfg_mod, ["total-realista"], [1000]) is None


def test_conteo_modificados_simulacion_y_lectura_ejecutiva():
    assert conteo_modificados_simulacion(Configuracion(Parametros(), modo="v2")) == 0
    cfg_alt = Configuracion(
        replace(Parametros(), inicio_legalizacion=36, horizonte_ticks=60), modo="v1"
    )
    assert conteo_modificados_simulacion(cfg_alt) == 3

    df_v2 = pd.read_csv(PRECALCULADO / "lote_v2.csv.gz")
    sub = df_v2[df_v2["escenario"] == "total-realista"]
    texto = lectura_ejecutiva(sub, "total-realista", "v2", 24)
    assert "total-realista" in texto
    assert "hectáreas" in texto
    assert "mes 100" in texto

    df_leg = pd.read_csv(PRECALCULADO / "lote_legacy.csv.gz")
    texto_leg = lectura_ejecutiva(df_leg[df_leg["escenario"] == "base"], "base", "legacy", 24)
    assert "parcelas" in texto_leg
    assert "E14" in texto_leg


def test_sintesis_comparativa_y_resumen_hitos_sobre_precalculados():
    df_v2 = pd.read_csv(PRECALCULADO / "lote_v2.csv.gz")
    hallazgos = sintesis_comparativa(df_v2, "v2")
    assert len(hallazgos) == 3
    titulos = [h[0] for h in hallazgos]
    assert titulos == [
        "Menor coca ilícita al cierre",
        "Mayor legitimidad estatal",
        "Menor presencia armada",
    ]
    for _, ganador, valor, detalle in hallazgos:
        assert ganador in ESCENARIOS
        assert valor and detalle

    sub = df_v2[df_v2["escenario"] == "total-realista"]
    hitos = resumen_hitos(sub, indicadores("v2"))
    assert hitos["Mes"].tolist() == [0, 24, 60, 100, 120]
    assert any("hectáreas" in c for c in hitos.columns)


def test_resumen_territorial_mapa_en_v2_y_legacy():
    cfg_v2 = Configuracion(replace(Parametros(), horizonte_ticks=6, num_campesinos=60), modo="v2")
    corrida_v2 = correr_con_mapas(cfg_v2)
    res_v2 = resumen_territorial_mapa(corrida_v2, "v2")
    assert res_v2["ultimo_mes"] == 6
    assert res_v2["total_colombia"] == 636
    assert (
        int(res_v2["ilicita_fin"]) + int(res_v2["legal_fin"]) + int(res_v2["sin_coca_fin"])
        == int(res_v2["total_colombia"])
    )
    assert isinstance(res_v2["top_departamentos"], pd.DataFrame)
    assert len(res_v2["top_departamentos"]) <= 8

    cfg_leg = Configuracion(replace(Parametros(), num_campesinos=40), modo="legacy")
    corrida_leg = correr_con_mapas(cfg_leg)
    res_leg = resumen_territorial_mapa(corrida_leg, "legacy")
    assert res_leg["top_departamentos"].empty


def test_parcial_personalizado_legaliza_solo_departamentos_elegidos_en_v1_v2_y_respeta_legacy():
    cat = catalogo_departamentos()
    elegidos = ("Putumayo", "Caquetá")
    esperadas = cat["Putumayo"] + cat["Caquetá"]

    for modo in ("v1", "v2"):
        p = replace(
            Parametros(),
            escenario="parcial",
            semilla=1000,
            horizonte_ticks=6,
            inicio_legalizacion=2,
            num_campesinos=40,
            departamentos_parcial=elegidos,
        )
        m = Configuracion(p, modo=modo).modelo()
        for _ in range(3):
            m.step()
        mascara_elegidos = m.entorno.mascara_departamentos(*elegidos)
        mascara_default = m.entorno.mascara_departamentos(*DEPARTAMENTOS_PARCIAL_DEFECTO)
        assert int(m.entorno.legalizado.sum()) == esperadas
        assert np.array_equal(m.entorno.legalizado, mascara_elegidos)
        assert not np.any(m.entorno.legalizado & mascara_default)

    # 5 enclaves históricos en v2 legalizan exactamente 100 parcelas
    p_enc = replace(
        Parametros(),
        escenario="parcial",
        semilla=1000,
        horizonte_ticks=4,
        inicio_legalizacion=2,
        num_campesinos=40,
        departamentos_parcial=ENCLAVES_HISTORICOS,
    )
    m_enc = Configuracion(p_enc, modo="v2").modelo()
    for _ in range(3):
        m_enc.step()
    assert int(m_enc.entorno.legalizado.sum()) == 100

    # En legacy (E01), cambiar departamentos_parcial no altera la fidelidad bit a bit de v0
    p_leg_base = replace(Parametros(), escenario="parcial", semilla=1000, num_campesinos=40)
    p_leg_mod = replace(p_leg_base, departamentos_parcial=elegidos)
    df_a = Configuracion(p_leg_base, modo="legacy").modelo().ejecutar(validar_salida=False)
    df_b = Configuracion(p_leg_mod, modo="legacy").modelo().ejecutar(validar_salida=False)
    pd.testing.assert_frame_equal(df_a, df_b)


def test_llave_lote_y_buscar_lote_normalizan_departamentos_parcial():
    guardados = cargar_precalculados(PRECALCULADO)
    # Orden inverso ("Cauca", "Nariño") equivale a ("Nariño", "Cauca") y acierta en precalculado
    cfg_inv = Configuracion(
        replace(Parametros(), departamentos_parcial=("Cauca", "Nariño")), modo="v2"
    )
    cfg_def = Configuracion(Parametros(), modo="v2")
    assert llave_lote(cfg_inv, ("parcial",), (1000,)) == llave_lote(cfg_def, ("parcial",), (1000,))
    assert buscar_lote(guardados, cfg_inv, ("parcial",), (1000,)) is not None

    # Personalizar departamentos NO provoca falso fallo de caché fuera de parcial ni en legacy
    cfg_put = Configuracion(
        replace(Parametros(), departamentos_parcial=("Putumayo", "Antioquia")), modo="v2"
    )
    assert llave_lote(cfg_put, ("total-realista",), (1000,)) == llave_lote(
        cfg_def, ("total-realista",), (1000,)
    )
    assert buscar_lote(guardados, cfg_put, ("total-realista",), (1000,)) is not None
    assert buscar_lote(guardados, cfg_put, ("parcial",), (1000,)) is None

    cfg_leg = Configuracion(
        replace(Parametros(), departamentos_parcial=("Putumayo",)), modo="legacy"
    )
    assert buscar_lote(guardados, cfg_leg, ("parcial",), (1000,)) is not None


def test_json_departamentos_parcial_retrocompatibilidad_y_validacion_estricta():
    cfg = Configuracion(
        replace(
            Parametros(),
            escenario="parcial",
            semilla=1000,
            departamentos_parcial=("Putumayo", "Antioquia"),
        ),
        modo="v2",
    )
    texto = configuracion_a_json(cfg, n_corridas=2, descripcion="Prueba parcial")
    res = cargar_configuracion_json(texto)
    assert not res.avisos
    assert set(res.config.params.departamentos_parcial) == {"Antioquia", "Putumayo"}

    # Retrocompatibilidad: JSON previo sin la clave departamentos_parcial asume línea base sin fallo
    crudo_antiguo = json.loads(configuracion_a_json(Configuracion(Parametros(), modo="v2"), 5))
    del crudo_antiguo["parametros"]["departamentos_parcial"]
    # Recalcular SHA antiguo sin la clave para comprobar ausencia de falso aviso
    from coca_abm.tablero import _sha256_bloque

    bloque_antiguo = {
        k: crudo_antiguo[k]
        for k in ("modo", "escenario", "corridas", "semilla", "coaliciones", "shapley", "parametros")
    }
    crudo_antiguo["sha256_parametros"] = _sha256_bloque(bloque_antiguo)
    res_ant = cargar_configuracion_json(json.dumps(crudo_antiguo))
    assert res_ant.config.params.departamentos_parcial == DEPARTAMENTOS_PARCIAL_DEFECTO
    assert not res_ant.avisos

    # Casos inválidos rechazados estrictamente
    base_json = json.loads(texto)
    for mal_valor, exc_tipo in (
        ([], ValueError),
        (["Narino"], ValueError),
        (["San Andrés"], ValueError),
        ("Nariño", TypeError),
        ([True], TypeError),
        ([123], TypeError),
        ([None], TypeError),
        (["Nariño"] * 35, ValueError),
    ):
        caso = json.loads(json.dumps(base_json))
        caso["parametros"]["departamentos_parcial"] = mal_valor
        with pytest.raises(exc_tipo):
            cargar_configuracion_json(json.dumps(caso))


def test_avisos_resumen_y_contrato_csv_parcial_personalizado():
    assert resumen_seleccion_departamentos(ENCLAVES_HISTORICOS)[:2] == (5, 100)
    assert "5 de 31 departamentos · 100 de 636 parcelas" in texto_resumen_departamentos(
        ENCLAVES_HISTORICOS
    )

    cfg_put = Configuracion(
        replace(Parametros(), escenario="parcial", departamentos_parcial=("Putumayo", "Antioquia")),
        modo="v2",
    )
    av_leg = avisos_parametros_inactivos(replace(cfg_put, modo="legacy"), ["parcial"])
    assert any("E01" in a for a in av_leg)
    av_otro = avisos_parametros_inactivos(cfg_put, ["total-realista"])
    assert any("solo aplican al escenario «parcial»" in a for a in av_otro)
    av_comp = avisos_parametros_inactivos(cfg_put, ["base", "total-buena"])
    assert any("no está incluido" in a for a in av_comp)

    cfg_31 = Configuracion(
        replace(Parametros(), escenario="parcial", departamentos_parcial=DEPARTAMENTOS_COLOMBIA),
        modo="v2",
    )
    av_31 = avisos_parametros_inactivos(cfg_31, ["parcial"])
    assert any("31 departamentos" in a for a in av_31)

    # CSV exportado de parcial personalizado pasa contrato.validar() con 0 errores
    cfg_csv = Configuracion(
        replace(
            Parametros(),
            escenario="parcial",
            semilla=1000,
            horizonte_ticks=120,
            num_campesinos=40,
            departamentos_parcial=("Putumayo", "Antioquia"),
        ),
        modo="v2",
    )
    lote = correr_lote(cfg_csv, ["parcial"], [1000])
    raw = serializar_csv(lote)
    df_csv = pd.read_csv(io.BytesIO(raw))
    contrato.validar(df_csv)
    assert "Putumayo" in lectura_ejecutiva(
        df_csv, "parcial", "v2", 24, departamentos_parcial=("Putumayo", "Antioquia")
    )


def test_temas_ui_simetria_claves_y_validacion():
    assert set(TEMAS_UI) == set(TEMAS_VALIDOS) == {"claro", "oscuro"}
    assert set(TEMAS_UI["claro"]) == set(TEMAS_UI["oscuro"])
    assert len(TEMAS_UI["claro"]) >= 40
    assert obtener_tema_ui("claro") is TEMAS_UI["claro"]
    assert obtener_tema_ui("oscuro") is TEMAS_UI["oscuro"]

    assert set(COLORES_ESCENARIO_TEMA) == {"claro", "oscuro"}
    for tema in TEMAS_VALIDOS:
        assert set(colores_escenario_tema(tema)) == set(ESCENARIOS)
        assert set(paleta_estado_mapa_tema(tema)) == {FUERA, SIN_COCA, COCA_ILICITA, COCA_LEGAL}

    for fn in (obtener_tema_ui, colores_escenario_tema, paleta_estado_mapa_tema):
        with pytest.raises(ValueError, match="Tema desconocido"):
            fn("sepia")
    with pytest.raises(ValueError, match="Color hexadecimal"):
        luminancia_relativa("#123")


def test_contraste_wcag_22_aa_modo_claro_y_oscuro():
    """Verifica programáticamente WCAG 2.2 AA (>= 4,5:1 texto; >= 3,0:1 series y bordes)."""
    assert ratio_contraste_wcag("#FFFFFF", "#000000") == pytest.approx(21.0)

    for tema in TEMAS_VALIDOS:
        t = obtener_tema_ui(tema)
        for fondo in ("fondo_app", "fondo_sidebar", "fondo_tarjeta", "fondo_elevado"):
            for texto in ("texto_primario", "texto_secundario", "texto_sutil", "acento_texto"):
                ratio = ratio_contraste_wcag(t[texto], t[fondo])
                assert ratio >= 4.5, f"{tema}: {texto} vs {fondo} = {ratio:.2f} < 4.5"

        pares_aa = (
            ("texto_sobre_primario", "primario", 4.5),
            ("chip_texto", "chip_bg", 4.5),
            ("chip_primario_texto", "chip_primario_bg", 4.5),
            ("chip_ok_texto", "chip_ok_bg", 4.5),
            ("chip_warn_texto", "chip_warn_bg", 4.5),
            ("info_texto", "info_bg", 4.5),
            ("aviso_texto", "aviso_bg", 4.5),
            ("exito_texto", "exito_bg", 4.5),
            ("error_texto", "error_bg", 4.5),
            ("hover_text", "hover_bg", 4.5),
            ("hito_text", "plot_bg", 4.5),
            ("borde_interactivo", "fondo_app", 3.0),
            ("borde_interactivo", "fondo_tarjeta", 3.0),
            ("axis_color", "plot_bg", 3.0),
        )
        for fg, bg, umbral in pares_aa:
            ratio = ratio_contraste_wcag(t[fg], t[bg])
            assert ratio >= umbral, f"{tema}: {fg} vs {bg} = {ratio:.2f} < {umbral}"

        for esc, color_curva in colores_escenario_tema(tema).items():
            for bg in ("fondo_app", "plot_bg"):
                ratio = ratio_contraste_wcag(color_curva, t[bg])
                assert ratio >= 3.0, f"{tema} curva {esc}: {ratio:.2f} < 3.0 vs {bg}"

        pal_mapa = paleta_estado_mapa_tema(tema)
        for cat in (COCA_ILICITA, COCA_LEGAL):
            assert ratio_contraste_wcag(pal_mapa[cat], pal_mapa[FUERA]) >= 3.0


def test_tema_es_solo_presentacion_y_no_contamina_cache_json_ni_csv():
    """El estado visual de tema no existe en Configuracion ni altera caché o exportaciones."""
    cfg = Configuracion(replace(Parametros(), horizonte_ticks=12, num_campesinos=40), modo="v2")
    k1 = llave_lote(cfg, ("total-realista",), (1000,))
    j1 = json.loads(configuracion_a_json(cfg, n_corridas=1))
    assert "tema" not in k1 and "tema_ui" not in k1
    assert "tema" not in j1 and "tema_ui" not in j1
    assert "tema_ui" not in j1["parametros"]

    df = correr_lote(cfg, ["total-realista"], [1000])
    csv_bytes = serializar_csv(df)
    leido = pd.read_csv(io.BytesIO(csv_bytes))
    contrato.validar(leido, estructura=False)  # horizonte corto (12): solo esquema e invariantes
    assert "tema_ui" not in leido.columns
