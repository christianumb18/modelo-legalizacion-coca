"""Pruebas de paridad estadística entre Python `v1` y NetLogo `v1`."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from coca_abm import ModeloCoca, Parametros, contrato
from coca_abm.environment import departamentos_respaldo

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


def test_cache_candidatos_parches_distingue_rejillas_distintas():
    """`_CAND_R2_CACHE` usa forma y contenido, sin colisionar entre rejillas 50x50 y 41x41."""
    p = Parametros(
        escenario="base",
        semilla=1000,
        num_campesinos=10,
        num_policias=1,
        num_armados=1,
        horizonte_ticks=2,
    )
    m50 = ModeloCoca(p, modo="v1")
    m41 = ModeloCoca(p, modo="v1", departamentos=departamentos_respaldo())

    assert len(m50._cand_r2) == 50 and len(m50._cand_r2[0]) == 50
    assert len(m41._cand_r2) == 41 and len(m41._cand_r2[0]) == 41
    f41, c41, _ = m41.parches_en_radio(0.0, 0.0, 2.0)
    assert len(f41) > 0 and int(f41.max()) < 41 and int(c41.max()) < 41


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

    # Criterio por par (<= 2 de 4 ticks rechazados) contando una vez los ticks congelados
    firma = (
        tabla["media_nl"].round(10).astype(str)
        + "|"
        + tabla["std_nl"].round(10).astype(str)
        + "|"
        + tabla["media_py"].round(10).astype(str)
        + "|"
        + tabla["std_py"].round(10).astype(str)
    )
    sin_congelados = tabla.assign(_firma=firma).drop_duplicates(
        ["escenario", "indicador", "_firma"]
    )
    fallos_por_par = sin_congelados.groupby(["escenario", "indicador"])["ks_pasa"].apply(
        lambda s: int((~s).sum())
    )
    assert (fallos_por_par <= 2).all()

    # Con ERR-04 corregido en v1, coca_total pasa TOST en los 20 contrastes (5 escenarios x 4 ticks)
    sub_coca_total = tabla[tabla["indicador"] == "coca_total"]
    assert len(sub_coca_total) == 20
    assert sub_coca_total["tost_pasa"].all()
