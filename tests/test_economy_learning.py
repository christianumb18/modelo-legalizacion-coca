"""Pruebas deterministas de Nivel 1 (`< 1e-6`) para `economy.py` y `learning.py`."""

from __future__ import annotations

import numpy as np
import pytest

from coca_abm.config import Parametros
from coca_abm.economy import (
    aplicar_choque_violencia,
    calcular_ingresos_y_agravio,
    calcular_pago_dilema,
    calcular_riesgo,
    crecimiento_logistico,
    paso_crecimiento_logistico,
    paso_violencia_base,
    probabilidad_desmovilizacion,
    suma_subsidios_base,
)
from coca_abm.environment import Entorno
from coca_abm.learning import (
    PesosLinealesQ,
    actualizar_q_tabular,
    construir_caracteristicas,
)


def test_crecimiento_logistico_precision_y_techo():
    s0, r, k = 10.0, 0.09, 120.0
    esperado = 10.0 + 0.09 * 10.0 * (1.0 - 10.0 / 120.0)
    assert abs(crecimiento_logistico(s0, r, k) - esperado) < 1e-12
    assert crecimiento_logistico(119.9, 1.5, 120.0) == pytest.approx(120.0, abs=1e-12)


def test_paso_crecimiento_respeta_nan_y_modo_violencia():
    params = Parametros()
    ent_v1 = Entorno.crear(params, np.random.default_rng(42), modo="corregido")
    ent_leg = Entorno.crear(params, np.random.default_rng(42), modo="legacy")
    ent_v1.violencia[ent_v1.dentro] = 0.8
    ent_leg.violencia[:] = 0.8

    paso_crecimiento_logistico(ent_v1, params.tasa_crecimiento, modo="v1")
    paso_crecimiento_logistico(ent_leg, params.tasa_crecimiento, modo="legacy")

    assert np.isnan(ent_v1.stock_coca[~ent_v1.dentro]).all()
    assert np.allclose(ent_v1.violencia[ent_v1.dentro], 0.8, atol=1e-12)
    assert np.allclose(ent_leg.violencia, 0.8 * 0.95 * 0.95, atol=1e-12)


def test_paso_violencia_base_acota_entre_0_y_1():
    params = Parametros(violencia_sd=2.0)
    ent = Entorno.crear(params, np.random.default_rng(10), modo="corregido")
    paso_violencia_base(ent, params.violencia_sd, np.random.default_rng(99))
    d = ent.dentro
    assert ((ent.violencia[d] >= 0.0) & (ent.violencia[d] <= 1.0)).all()
    assert np.isnan(ent.violencia[~d]).all()


def test_ingresos_y_agravio_cuatro_ramas_deterministas():
    p = Parametros()
    assert suma_subsidios_base(p.subsidios) == 7300.0

    # Rama hoja (u_hcl >= 0.1, u_rama >= 0.35) en parche no legalizado
    il, ii, sub, gr = calcular_ingresos_y_agravio(
        stock_coca=20.0,
        stock_cacao=10.0,
        capacidad=100.0,
        legalizado=False,
        estado="coca_ilicita",
        confianza=0.30,
        cumplimiento_actual=0.85,
        params=p,
        u_hcl=0.50,
        u_rama=0.80,
    )
    assert sub == pytest.approx(620_500.0, abs=1e-9)
    assert ii == pytest.approx(20.0 * 2164.0 / 100.0, abs=1e-9)
    assert il == pytest.approx(10.0 * 2450.0 / 100.0, abs=1e-9)
    esperado_gr = ((ii - (il + sub)) / (ii + 1.0)) * 0.70
    assert gr == pytest.approx(esperado_gr, abs=1e-9)

    # Rama pasta sin HCl (u_hcl >= 0.1, u_rama < 0.35): ingreso ilícito negativo por E18
    _, ii_pasta, _, _ = calcular_ingresos_y_agravio(
        stock_coca=100.0,
        stock_cacao=10.0,
        capacidad=100.0,
        legalizado=False,
        estado="coca_ilicita",
        confianza=0.30,
        cumplimiento_actual=0.85,
        params=p,
        u_hcl=0.50,
        u_rama=0.20,
    )
    esperado_pasta = 100.0 * 10.3 * 2_164_216 / 100.0 - 500_000 * 100.0
    assert ii_pasta == pytest.approx(esperado_pasta, abs=1e-6)
    assert ii_pasta < -2e7

    # Rama pasta + HCl en parche legalizado con estado="coca_legal": transfiere neto de impuesto
    il_leg, ii_leg, sub_leg, gr_leg = calcular_ingresos_y_agravio(
        stock_coca=50.0,
        stock_cacao=10.0,
        capacidad=100.0,
        legalizado=True,
        estado="coca_legal",
        confianza=0.30,
        cumplimiento_actual=1.0,
        params=p,
        u_hcl=0.05,
        u_rama=0.10,
    )
    pasta = 50.0 * 10.3 * 2_164_216 / 100.0 - 500_000 * 50.0
    hcl = 50.0 * 1.03 * 80_000_000 / 100.0 - 1_000_000.0
    cacao = 10.0 * 2450.0 / 100.0
    assert ii_leg == 0.0
    assert il_leg == pytest.approx(cacao + (pasta + hcl) * 0.85, abs=1e-6)
    assert sub_leg == pytest.approx(730_000.0, abs=1e-9)
    assert gr_leg == pytest.approx(-(il_leg + sub_leg) * 0.70, abs=1e-6)


def test_calcular_riesgo_legalizado_vs_no_legalizado():
    assert calcular_riesgo(0.4, 0.6, 0.5, True, True, 0.08) == 0.0
    esperado = 0.5 * (0.08 * (1.0 - 0.4) + 0.6 * 0.2)
    assert calcular_riesgo(0.4, 0.6, 0.5, False, True, 0.08) == pytest.approx(
        esperado, abs=1e-12
    )


def test_calcular_pago_dilema_cooperador_y_desertor():
    assert calcular_pago_dilema(True, 4, 2, 100.0, 50.0, 300.0, 100.0) == pytest.approx(
        4 * 150.0 * 100.0, abs=1e-9
    )
    assert calcular_pago_dilema(False, 4, 2, 100.0, 50.0, 300.0, 100.0) == pytest.approx(
        (4 * 300.0 + 2 * 150.0) * 100.0, abs=1e-9
    )


def test_v1_choque_de_violencia_resta_diez_por_ciento():
    riq_leg, gr_leg = aplicar_choque_violencia(1_000.0, 0.2, escala=100.0, modo="legacy")
    riq_v1, gr_v1 = aplicar_choque_violencia(1_000.0, 0.2, escala=100.0, modo="v1")
    assert riq_leg == 0.0
    assert riq_v1 == pytest.approx(900.0, abs=1e-12)
    assert gr_leg == pytest.approx(0.25, abs=1e-12)
    assert gr_v1 == pytest.approx(0.25, abs=1e-12)


def test_probabilidad_desmovilizacion_legacy_negativa_y_v1_acotada():
    p_leg = probabilidad_desmovilizacion(2055.77, 0.30, modo="legacy")
    p_v1 = probabilidad_desmovilizacion(2055.77, 0.30, modo="v1")
    assert p_leg < 0.0
    assert p_v1 == 0.0
    assert probabilidad_desmovilizacion(0, 0.30, modo="v1") == pytest.approx(0.027, abs=1e-12)


def test_pesos_lineales_q_empate_actualizacion_y_recorte():
    pesos = PesosLinealesQ()
    f = construir_caracteristicas(2.0, 0.5, 10)
    assert f == pytest.approx((2.0, 0.5, 0.5), abs=1e-12)

    # Con pesos iguales (0.1), el empate elige "coca_ilicita"
    qc, qk, estado = pesos.evaluar(f)
    assert qc == pytest.approx(0.3, abs=1e-12)
    assert qk == pytest.approx(0.3, abs=1e-12)
    assert estado == "coca_ilicita"

    # Actualización de "coca_legal" cae en la rama de weights_coca y recorta en ±100
    pesos.actualizar("coca_legal", (10.0, 1.0, 1.0), pago_previo=5e6, escala=100.0,
                     alpha=0.1, q_cacao_approx=qc, q_coca_approx=qk)
    assert pesos.weights_coca[0] == 100.0
    assert pesos.weights_cacao == [0.1, 0.1, 0.1]


def test_actualizar_q_tabular():
    qc, qk = actualizar_q_tabular(1.0, 2.0, "cacao", pago=10.0, net_risk=0.5, alpha=0.1, gamma=0.9)
    esperado = 1.0 + 0.1 * ((10.0 - 0.5) + 0.9 * 2.0 - 1.0)
    assert qc == pytest.approx(esperado, abs=1e-12)
    assert qk == 2.0
