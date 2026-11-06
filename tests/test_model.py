"""Pruebas de integración de `ModeloCoca` (`legacy` y `v1`) y validación estadística contra `v0`."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from coca_abm import ESCENARIOS, ModeloCoca, Parametros, contrato, ejecutar_lote

RAIZ = Path(__file__).resolve().parents[1]
CSV_VALIDACION = RAIZ / "docs" / "validacion_v0_python.csv"


def _params_integracion(**kwargs) -> Parametros:
    base = {"num_campesinos": 80, "num_policias": 12, "num_armados": 40, "semilla": 1001}
    base.update(kwargs)
    return Parametros(**base)


def test_modo_invalido_lanza_error():
    with pytest.raises(ValueError, match="Modo de modelo desconocido"):
        ModeloCoca(modo="invalido")


@pytest.mark.parametrize("modo", ["legacy", "v1"])
@pytest.mark.parametrize("escenario", ["base", "parcial", "total-realista"])
def test_corrida_120_ticks_cumple_contrato_oficial(modo: str, escenario: str):
    df = ModeloCoca(_params_integracion(escenario=escenario), modo=modo).ejecutar(run_id=1)
    contrato.validar(df)
    assert len(df) == contrato.TICKS_POR_CORRIDA
    assert df["version_modelo"].iloc[0] == ("v0" if modo == "legacy" else "v1")


def test_legacy_reproduce_firmas_estructurales_de_v0():
    sem = 12
    df_base = ModeloCoca(_params_integracion(escenario="base", semilla=sem), modo="legacy").ejecutar(1)
    df_parc = ModeloCoca(_params_integracion(escenario="parcial", semilla=sem), modo="legacy").ejecutar(2)
    df_buena = ModeloCoca(_params_integracion(escenario="total-buena", semilla=sem), modo="legacy").ejecutar(3)
    df_real = ModeloCoca(_params_integracion(escenario="total-realista", semilla=sem), modo="legacy").ejecutar(4)

    # E01 + E03: base y parcial tienen idéntica trayectoria de coca
    assert np.array_equal(df_base["coca_ilicita"].to_numpy(), df_parc["coca_ilicita"].to_numpy())
    assert (df_parc["coca_legal"] == 0.0).all()

    # E04: total-buena y total-realista son idénticos semilla a semilla
    assert df_buena.drop(columns=["escenario", "run_id"]).equals(
        df_real.drop(columns=["escenario", "run_id"])
    )

    # E05, E02, E17, E19
    assert (df_buena.loc[df_buena["tick"] >= 25, "coca_ilicita"] == 0.0).all()
    assert (df_buena.loc[df_buena["tick"] >= 25, "porc_coop"] == 100.0).all()
    assert np.allclose(df_buena["legitimidad_prom"], 0.30, atol=1e-12)
    assert (df_buena["transiciones_acum"] == 0).all()
    assert df_base["coca_total"].iloc[-1] > 1e5


def test_v1_corrige_colapsos_de_parcial_y_total_realista():
    sem = 1005
    df_base = ModeloCoca(_params_integracion(escenario="base", semilla=sem), modo="v1").ejecutar(1)
    df_parc = ModeloCoca(_params_integracion(escenario="parcial", semilla=sem), modo="v1").ejecutar(2)
    df_buena = ModeloCoca(_params_integracion(escenario="total-buena", semilla=sem), modo="v1").ejecutar(3)
    df_real = ModeloCoca(_params_integracion(escenario="total-realista", semilla=sem), modo="v1").ejecutar(4)

    # En v1 parcial legaliza 36 parches de Nariño y Cauca y satura en 636 parches totales
    assert df_parc["coca_legal"].iloc[-1] == 36.0
    assert df_base["coca_ilicita"].iloc[-1] == 636.0
    assert df_parc["coca_ilicita"].iloc[-1] == 600.0

    # En v1 total-realista difiere de total-buena antes del tick 101 (cumplimiento 0.85 vs 1.0)
    assert not np.allclose(
        df_buena.loc[df_buena["tick"] == 60, "grievance_prom"],
        df_real.loc[df_real["tick"] == 60, "grievance_prom"],
    )


def test_geometria_toroidal_continua_y_centros_coinciden():
    m = ModeloCoca(_params_integracion(num_campesinos=40, num_policias=0, num_armados=0), modo="v1")
    # Colocar dos agentes en esquinas opuestas que se tocan al envolver el toro (-25, 24) y (24, -25)
    c0, c1 = m.campesinos[0], m.campesinos[1]
    m.mover_campesino_a_celda(c0, 0, 0)
    m.mover_campesino_a_celda(c1, 49, 49)

    por_celda = set(m.campesinos_en_radio_celda(0, 0, 2.0))
    por_cont = set(m.campesinos_en_radio(c0.xcor, c0.ycor, 2.0))
    assert por_celda == por_cont
    assert c0 in por_celda and c1 in por_celda


def test_ejecutar_lote_numera_run_id_y_valida():
    base = _params_integracion()
    lote = ejecutar_lote(
        escenarios=("base", "parcial"),
        semillas=(1000, 1001),
        modo="v1",
        base_params=base,
    )
    contrato.validar(lote)
    assert sorted(lote["run_id"].unique().tolist()) == [1, 2, 3, 4]


def test_reporte_validacion_estadistica_contra_netlogo_v0():
    assert CSV_VALIDACION.exists(), "Ejecutar scripts/validar_modelo_v0.py antes de pytest"
    tabla = pd.read_csv(CSV_VALIDACION)
    assert set(tabla["escenario"]) == set(ESCENARIOS)
    assert len(tabla) == 5 * 11 * 4  # 220 contrastes

    # Criterio de CLAUDE.md: Kolmogorov-Smirnov (alfa=0.05) en >= 3 de 5 indicadores principales
    for esc in ESCENARIOS:
        sub_princ = tabla[(tabla["escenario"] == esc) & tabla["es_principal"]]
        aprobados_esc = (sub_princ.groupby("indicador")["ks_pasa"].sum() >= 2).sum()
        assert aprobados_esc >= 3, f"{esc}: solo {aprobados_esc}/5 indicadores principales aprueban KS"

    # Criterio del contrato: NMAE <= 0.10 y <= 10 % de rechazos globales en KS
    assert (tabla["nmae_serie"] <= contrato.NMAE_MAXIMO).all()
    tasa_rechazo_ks = 1.0 - float(tabla["ks_pasa"].mean())
    assert tasa_rechazo_ks <= 0.10
