"""Pruebas de correcciones de cableado en `v1` frente a `legacy` (`docs/ERRATA_tesis.md`)."""

from __future__ import annotations

import numpy as np
import pytest

from coca_abm import ModeloCoca, Parametros
from coca_abm.environment import DEPARTAMENTOS_PARCIAL, SIN_DEPARTAMENTO
from coca_abm.scenarios import activar_legalizacion, actualizar_eventos_escenario


def _params_rapidos(**kwargs) -> Parametros:
    base = {"num_campesinos": 60, "num_policias": 15, "num_armados": 30, "semilla": 1000}
    base.update(kwargs)
    return Parametros(**base)


def test_v1_parcial_legaliza_solo_narino_y_cauca():
    m_v1 = ModeloCoca(_params_rapidos(escenario="parcial"), modo="v1")
    cumpl = activar_legalizacion(m_v1.entorno, "parcial", m_v1.cumplimiento_actual, modo="v1")
    assert cumpl == pytest.approx(0.85)
    assert int(m_v1.entorno.legalizado.sum()) == 36
    esperada = m_v1.entorno.mascara_departamentos(*DEPARTAMENTOS_PARCIAL)
    assert np.array_equal(m_v1.entorno.legalizado, esperada)

    m_leg = ModeloCoca(_params_rapidos(escenario="parcial"), modo="legacy")
    activar_legalizacion(m_leg.entorno, "parcial", m_leg.cumplimiento_actual, modo="legacy")
    assert int(m_leg.entorno.legalizado.sum()) == 0


def test_v1_agentes_solo_en_parches_con_departamento():
    m_v1 = ModeloCoca(_params_rapidos(escenario="base"), modo="v1")
    for grupo in (m_v1.campesinos, m_v1.policias, m_v1.armados):
        for ag in grupo:
            assert bool(m_v1.entorno.dentro[ag.fila, ag.columna])
            assert int(m_v1.entorno.departamento[ag.fila, ag.columna]) != SIN_DEPARTAMENTO

    pos_camp_ini = [(c.fila, c.columna) for c in m_v1.campesinos]
    pos_arm_ini = [(a.xcor, a.ycor) for a in m_v1.armados]
    for _ in range(5):
        m_v1.step()
    assert [(c.fila, c.columna) for c in m_v1.campesinos] != pos_camp_ini
    assert [(a.xcor, a.ycor) for a in m_v1.armados] != pos_arm_ini
    for ag in [*m_v1.campesinos, *m_v1.armados]:
        assert bool(m_v1.entorno.dentro[ag.fila, ag.columna])

    # En legacy (E01) todos los agentes permanecen inmóviles
    m_leg = ModeloCoca(_params_rapidos(escenario="base"), modo="legacy")
    pos_leg_camp = [(c.xcor, c.ycor) for c in m_leg.campesinos]
    pos_leg_arm = [(a.xcor, a.ycor) for a in m_leg.armados]
    for _ in range(5):
        m_leg.step()
    assert [(c.xcor, c.ycor) for c in m_leg.campesinos] == pos_leg_camp
    assert [(a.xcor, a.ycor) for a in m_leg.armados] == pos_leg_arm


def test_v1_total_realista_cumplimiento_085_hasta_tick_99_y_100_despues():
    m = ModeloCoca(
        _params_rapidos(escenario="total-realista", horizonte_ticks=105),
        modo="v1",
    )
    while m.ticks < 100:
        m.step()
        assert m.cumplimiento_actual == pytest.approx(0.85)
        assert not m.pago_subsidios_atrasados
    # En la llamada con ticks == 100 (paso 101) sube a 1.0
    m.step()
    assert m.ticks == 101
    assert m.cumplimiento_actual == pytest.approx(1.0)
    assert m.pago_subsidios_atrasados

    # En legacy sube a 1.0 desde el tick 24 (E04)
    c_leg, _ = actualizar_eventos_escenario("total-realista", 100, 0.85, modo="legacy")
    assert c_leg == pytest.approx(0.85)


def test_v1_una_decision_por_campesino_por_tick(monkeypatch):
    from coca_abm.agents import Campesino

    llamadas = {"legacy": 0, "v1": 0}
    original = Campesino.decidir_cultivo

    for modo in ("legacy", "v1"):
        m = ModeloCoca(_params_rapidos(num_campesinos=25), modo=modo)

        def contar(self, u_hcl=None, u_rama=None, _modo=modo):
            llamadas[_modo] += 1
            return original(self, u_hcl=u_hcl, u_rama=u_rama)

        monkeypatch.setattr(Campesino, "decidir_cultivo", contar)
        m.step()

    assert llamadas["v1"] == 25
    assert llamadas["legacy"] == 50


def test_v1_violencia_decae_una_vez_por_tick():
    p = _params_rapidos(num_campesinos=0, num_policias=0, num_armados=0, violencia_sd=0.0)
    m_v1 = ModeloCoca(p, modo="v1")
    m_leg = ModeloCoca(p, modo="legacy")
    m_v1.entorno.violencia[m_v1.entorno.dentro] = 0.80
    m_leg.entorno.violencia[:] = 0.80

    m_v1.step()
    m_leg.step()

    assert m_v1.violencia_prom == pytest.approx(0.80 * 0.95, abs=1e-12)
    assert m_leg.violencia_prom == pytest.approx(0.80 * (0.95**3), abs=1e-12)


def test_v1_diez_transiciones_forzadas_suman_diez():
    p = _params_rapidos(
        escenario="total-buena", num_campesinos=20, num_policias=0, num_armados=0
    )
    m = ModeloCoca(p, modo="v1")
    m.legalizacion = True
    m.entorno.legalizado[m.entorno.dentro] = True
    for idx, camp in enumerate(m.campesinos):
        camp.estado = "coca_ilicita" if idx < 10 else "cacao"

    m.step()
    assert m.transiciones_tick == 10
    assert m.transiciones_acum == 10


def test_v1_slider_cumplimiento_cambia_el_resultado():
    p_bajo = _params_rapidos(escenario="base", cumplimiento=0.20, horizonte_ticks=5)
    p_alto = _params_rapidos(escenario="base", cumplimiento=0.95, horizonte_ticks=5)

    df_bajo_v1 = ModeloCoca(p_bajo, modo="v1").ejecutar(validar_salida=False)
    df_alto_v1 = ModeloCoca(p_alto, modo="v1").ejecutar(validar_salida=False)
    assert not np.allclose(df_bajo_v1["grievance_prom"], df_alto_v1["grievance_prom"])

    # En legacy setup sobrescribe cumplimiento=0.85 (E14), dando exactamente la misma serie
    df_bajo_leg = ModeloCoca(p_bajo, modo="legacy").ejecutar(validar_salida=False)
    df_alto_leg = ModeloCoca(p_alto, modo="legacy").ejecutar(validar_salida=False)
    assert np.allclose(df_bajo_leg["grievance_prom"], df_alto_leg["grievance_prom"])


def test_v1_misma_semilla_misma_serie():
    p = _params_rapidos(escenario="parcial", semilla=1017, horizonte_ticks=15)
    df1 = ModeloCoca(p, modo="v1").ejecutar(validar_salida=False)
    df2 = ModeloCoca(p, modo="v1").ejecutar(validar_salida=False)
    assert df1.equals(df2)


def test_v1_prob_eradication_cero_no_erradica():
    p = _params_rapidos(
        escenario="base",
        num_campesinos=80,
        num_policias=40,
        num_armados=0,
        prob_erradicacion=0.0,
    )
    m_v1 = ModeloCoca(p, modo="v1")
    for c in m_v1.campesinos:
        c.estado = "coca_ilicita"
    # Forzar pesos a favor de coca_ilicita para que lleguen ilícitos al paso policial
    m_v1.pesos_q.weights_cacao = [-10.0, -10.0, -10.0]
    m_v1.pesos_q.weights_coca = [10.0, 10.0, 10.0]
    m_v1.step()
    assert m_v1.erradicaciones_tick == 0
