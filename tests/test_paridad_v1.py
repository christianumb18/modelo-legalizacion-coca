"""Pruebas de paridad estadística entre Python `v1` y NetLogo `v1`."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from coca_abm import ModeloCoca, Parametros, contrato

RAIZ = Path(__file__).resolve().parents[1]
CSV_PARIDAD_V1 = RAIZ / "docs" / "paridad_v1_python.csv"
MD_PARIDAD_V1 = RAIZ / "docs" / "reporte_paridad_v1.md"


def test_ciclo_vecinos_v1_actualiza_al_cerrar_cosechar_y_mover():
    """En modo `v1`, `cosechar_y_mover` deja actualizado `camp.vecinos` como en NetLogo."""
    m = ModeloCoca(
        Parametros(
            escenario="base",
            semilla=1000,
            num_campesinos=60,
            num_policias=5,
            num_armados=10,
            horizonte_ticks=5,
        ),
        modo="v1",
    )
    m.step()
    for camp in m.campesinos:
        assert camp in camp.vecinos
        assert camp._epoca_vecinos >= 0
    assert max(c._epoca_vecinos for c in m.campesinos) == m.epoca_campesinos


def test_reporte_paridad_v1_cumple_criterios_del_contrato():
    """Verifica el CSV y el reporte de paridad contra `referencia_v1_5x50.csv`."""
    assert CSV_PARIDAD_V1.exists(), "Ejecutar scripts/verificar_paridad_v1.py antes de pytest"
    assert MD_PARIDAD_V1.exists(), "Ejecutar scripts/verificar_paridad_v1.py antes de pytest"

    tabla = pd.read_csv(CSV_PARIDAD_V1)
    assert set(tabla["escenario"]) == set(contrato.ESCENARIOS_VALIDOS)
    assert len(tabla) == 5 * 11 * 4  # 220 contrastes

    # Criterio de CLAUDE.md: >= 3 de 5 indicadores principales con KS p >= 0.05 por escenario
    for esc in contrato.ESCENARIOS_VALIDOS:
        sub_princ = tabla[(tabla["escenario"] == esc) & tabla["es_principal"]]
        aprobados_esc = (sub_princ.groupby("indicador")["ks_pasa"].sum() >= 2).sum()
        assert aprobados_esc >= 3, f"{esc}: solo {aprobados_esc}/5 indicadores principales aprueban KS"

    # Criterio del contrato: NMAE <= 0.10 en las 55 series y <= 10 % de rechazos globales en KS
    assert (tabla["nmae_serie"] <= contrato.NMAE_MAXIMO).all()
    tasa_rechazo_ks = 1.0 - float(tabla["ks_pasa"].mean())
    assert tasa_rechazo_ks <= 0.10

    # Con ERR-04 corregido en v1, coca_total pasa TOST en los 20 contrastes (5 escenarios x 4 ticks)
    sub_coca_total = tabla[tabla["indicador"] == "coca_total"]
    assert len(sub_coca_total) == 20
    assert sub_coca_total["tost_pasa"].all()
