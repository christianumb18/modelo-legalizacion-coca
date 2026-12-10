"""Pruebas unitarias y de integración del módulo `coca_abm.analisis` (lote, Morris y barridos)."""

from __future__ import annotations

import numpy as np
import pytest

from coca_abm.analisis import (
    INDICADORES_MORRIS,
    PROBLEMA_MORRIS_V2,
    analizar_morris,
    construir_muestras_morris,
    correr_barrido_parametro,
    correr_lote_v2,
    estadisticos_ic95,
    evaluar_morris_v2,
    resumir_tick,
    resumir_trayectorias,
)
from coca_abm.config import Parametros


def _params_rapidos(**kwargs) -> Parametros:
    base = {
        "num_campesinos": 60,
        "num_policias": 8,
        "num_armados": 20,
        "inicio_legalizacion": 10,
        "horizonte_ticks": 35,
        "semilla": 1000,
    }
    base.update(kwargs)
    return Parametros(**base)


def test_estadisticos_ic95_calcula_intervalo_y_casos_borde():
    est = estadisticos_ic95([10.0, 20.0, 30.0, 40.0])
    assert est["n"] == 4
    assert est["media"] == pytest.approx(25.0)
    assert est["ic95"] > 0.0
    assert est["ic95_inf"] < est["media"] < est["ic95_sup"]

    uno = estadisticos_ic95([42.0])
    assert uno["n"] == 1
    assert uno["ic95"] == 0.0
    assert uno["ic95_inf"] == uno["ic95_sup"] == 42.0

    vacio = estadisticos_ic95([float("nan")])
    assert vacio["n"] == 0
    assert np.isnan(vacio["media"])


def test_construir_muestras_morris_respeta_rangos_y_dimensiones():
    assert PROBLEMA_MORRIS_V2["num_vars"] >= 4
    prob, x1 = construir_muestras_morris(n_trayectorias=4, num_levels=4, semilla=123)
    _, x2 = construir_muestras_morris(n_trayectorias=4, num_levels=4, semilla=123)
    assert x1.shape == (4 * (prob["num_vars"] + 1), prob["num_vars"])
    np.testing.assert_allclose(x1, x2)
    for col, (lo, hi) in enumerate(prob["bounds"]):
        assert np.all(x1[:, col] >= lo - 1e-12)
        assert np.all(x1[:, col] <= hi + 1e-12)


def test_flujo_morris_salib_completo_en_v2():
    """Verifica el flujo extremo a extremo `SALib` (muestreo -> evaluación CRN -> análisis)."""
    prob_chico = {
        "num_vars": 4,
        "names": ["cumplimiento", "prob_erradicacion", "legitimidad", "beta"],
        "bounds": [[0.40, 1.00], [0.02, 0.20], [0.20, 0.60], [0.00, 0.25]],
    }
    prob, x_mat = construir_muestras_morris(
        n_trayectorias=2, num_levels=4, semilla=77, problema=prob_chico
    )
    df_eval = evaluar_morris_v2(
        x_mat=x_mat,
        problema=prob,
        escenario="total-realista",
        ticks_eval=(30,),
        semillas_trayectoria=(1000, 1001),
        params_base=_params_rapidos(horizonte_ticks=30),
        max_workers=1,
    )
    assert len(df_eval) == 2 * (4 + 1)
    # Verifica CRN: todos los puntos de la trayectoria 0 comparten semilla 1000
    assert (df_eval.iloc[:5]["semilla"] == 1000).all()
    assert (df_eval.iloc[5:]["semilla"] == 1001).all()

    df_si = analizar_morris(
        problema=prob,
        x_mat=x_mat,
        df_evaluaciones=df_eval,
        ticks_eval=(30,),
        indicadores=INDICADORES_MORRIS,
        num_levels=4,
        num_resamples=50,
        semilla=77,
    )
    assert len(df_si) == 4 * len(INDICADORES_MORRIS)
    assert (df_si["mu_star"] >= 0.0).all()
    assert (df_si["mu_star_conf"] >= 0.0).all()
    assert (df_si["sigma"] >= 0.0).all()
    assert set(df_si[df_si["indicador"] == "coca_ilicita"]["rango_importancia"]) == {1, 2, 3, 4}


def test_lote_v2_y_resumen_con_ic95():
    df = correr_lote_v2(
        semillas=(1000, 1001),
        escenarios=("base", "total-buena"),
        max_workers=1,
        params_base=_params_rapidos(horizonte_ticks=25),
        validar_salida=False,
    )
    tray = resumir_trayectorias(df, indicadores=("coca_ilicita", "legitimidad_prom"))
    assert len(tray) == 2 * 26 * 2
    assert (tray["ic95_inf"] <= tray["media"] + 1e-9).all()
    assert (tray["media"] <= tray["ic95_sup"] + 1e-9).all()

    r25 = resumir_tick(df, tick=25, indicadores=("coca_ilicita", "legitimidad_prom"))
    base_delta = r25[r25["escenario"] == "base"]["cambio_vs_base_pct"]
    assert np.allclose(base_delta, 0.0)


def test_barrido_parametro_cumplimiento_diferencia_extremos():
    df_bar = correr_barrido_parametro(
        parametro="cumplimiento",
        valores=(0.0, 1.0),
        escenarios=("total-realista",),
        semillas=(1000, 1001),
        ticks_eval=(35,),
        params_base=_params_rapidos(horizonte_ticks=35),
        max_workers=1,
    )
    leg = df_bar[df_bar["indicador"] == "legitimidad_prom"].set_index("valor")["media"]
    assert leg.loc[1.0] > leg.loc[0.0] + 0.10
