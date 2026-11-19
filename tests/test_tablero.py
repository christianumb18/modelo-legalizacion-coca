"""Pruebas de la lógica de la aplicación web (`coca_abm.tablero`)."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from coca_abm import Parametros, contrato
from coca_abm.tablero import (
    COCA_ILICITA,
    COCA_LEGAL,
    FUERA,
    INDICADORES,
    Configuracion,
    correr_con_mapas,
    correr_lote,
    formatear,
    resumen,
)

CORTO = replace(Parametros(), horizonte_ticks=30)


def test_indicadores_son_columnas_del_contrato():
    assert set(INDICADORES) <= set(contrato.COLUMNAS_OFICIALES)
    assert len(INDICADORES) >= 4


def test_coaliciones_invalidas():
    with pytest.raises(ValueError):
        Configuracion(CORTO, coaliciones="otra")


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
