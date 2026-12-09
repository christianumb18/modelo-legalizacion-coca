"""Pruebas unitarias, por propiedades y de integración para `modo='v2'` (`docs/ERRATA_tesis.md`)."""

from __future__ import annotations

import numpy as np
import pytest

from coca_abm import HA_POR_PARCELA, ModeloCoca, Parametros, contrato
from coca_abm.cooperative import JuegoCooperativo, shapley
from coca_abm.economy import (
    calcular_ingresos_y_agravio,
    paso_stocks_v2,
    probabilidad_desmovilizacion,
)
from coca_abm.environment import SIN_DEPARTAMENTO, Entorno
from coca_abm.learning import PoliticaQLearningLineal


def _params_v2(**kwargs) -> Parametros:
    base = {
        "num_campesinos": 140,
        "num_policias": 18,
        "num_armados": 60,
        "semilla": 1000,
        "horizonte_ticks": 120,
    }
    base.update(kwargs)
    return Parametros(**base)


def test_v2_subsidios_cero_en_base():
    """ERR-09 (E10): en `base` ningún campesino recibe subsidios estatales."""
    m = ModeloCoca(_params_v2(escenario="base", horizonte_ticks=25), modo="v2")
    for _ in range(25):
        m.step()
        assert m.subsidios_tick == 0.0
        assert all(c.subsidios == 0.0 for c in m.campesinos)


@pytest.mark.parametrize("semilla", range(25))
def test_v2_grievance_acotado_en_menos_uno_a_uno_y_riqueza_no_negativa(semilla: int):
    """ERR-09 (E10, E18): `grievance` permanece en `[-1, 1]` e ingresos ilícitos no son negativos."""
    rng = np.random.default_rng(semilla)
    p = Parametros()
    for estado in ("cacao", "coca_legal", "coca_ilicita"):
        il, ii, sub, gr = calcular_ingresos_y_agravio(
            stock_coca=float(rng.uniform(0.0, 200.0)),
            stock_cacao=float(rng.uniform(0.0, 200.0)),
            capacidad=float(rng.uniform(80.0, 250.0)),
            legalizado=bool(rng.integers(0, 2)),
            estado=estado,
            confianza=float(rng.uniform(0.0, 1.0)),
            cumplimiento_actual=float(rng.uniform(0.0, 1.0)),
            params=p,
            u_hcl=float(rng.random()),
            u_rama=float(rng.random()),
            modo="v2",
            legalizacion=bool(rng.integers(0, 2)),
            economia_alternativa=float(rng.uniform(0.0, 1.0)),
        )
        assert -1.0 <= gr <= 1.0
        assert il >= 0.0 and ii >= 0.0 and sub >= 0.0


@pytest.mark.parametrize("semilla_q", [100, 1234, 4242])
def test_v2_entorno_estacionario_converge_a_la_accion_optima(semilla_q: int):
    """ERR-10 (E11): TD(0) lineal individual converge a la acción de mayor retorno esperado."""
    rng = np.random.default_rng(semilla_q)
    q_pol = PoliticaQLearningLineal(
        alpha=0.22, gamma=0.8, epsilon=0.35, epsilon_min=0.08, decaimiento_epsilon=0.995
    )
    feat = (1.0, -0.5, 0.2, 0.4)
    recompensas = {"cacao": 0.85, "coca_legal": 0.55, "coca_ilicita": -0.25}

    for _ in range(600):
        acc = q_pol.elegir_accion(feat, en_parche_habilitado=True, rng=rng)
        r = recompensas[acc] + float(rng.normal(0.0, 0.03))
        q_pol.actualizar_td(acc, feat, r, feat, en_parche_habilitado_sig=True)

    # Al evaluar sin exploración (u_exploracion=1.0), elige la acción óptima ("cacao")
    assert q_pol.elegir_accion(feat, True, rng, u_exploracion=1.0) == "cacao"
    assert q_pol.valor_q("cacao", feat) > q_pol.valor_q("coca_legal", feat)
    assert q_pol.valor_q("coca_legal", feat) > q_pol.valor_q("coca_ilicita", feat)
    assert q_pol.norma_infinito() < 25.0


def test_v2_pesos_acotados_sin_recorte_forzado():
    """ERR-10 (E11): tras 120 ticks completos, ningún peso individual diverge ni satura en ±100."""
    m = ModeloCoca(_params_v2(escenario="total-buena", horizonte_ticks=120), modo="v2")
    df = m.ejecutar(run_id=1)
    contrato.validar(df)
    max_norma = max(c.politica_q.norma_infinito() for c in m.campesinos)
    assert max_norma < 50.0
    assert (df["riqueza_prom"] >= 0.0).all()
    assert ((df["grievance_prom"] >= -1.0) & (df["grievance_prom"] <= 1.0)).all()


def test_v2_total_con_cumplimiento_cero_no_anula_la_coca_ilicita():
    """ERR-03 (E05): decretar legalización total con `cumplimiento = 0` no elimina la coca ilícita."""
    p = _params_v2(
        escenario="parcial",
        cumplimiento=0.0,
        inicio_legalizacion=10,
        horizonte_ticks=35,
    )
    m = ModeloCoca(p, modo="v2")
    # Habilitar todos los parches pero con cumplimiento nulo
    for _ in range(10):
        m.step()
    m.legalizacion = True
    m.entorno.legalizado[m.entorno.dentro] = True
    m.cumplimiento_actual = 0.0
    for _ in range(25):
        m.step()
    assert m.coca_ilicita > 0.0
    assert m.porc_coop < 95.0


def test_v2_cooperacion_menor_a_100_con_cumplimiento_060():
    """ERR-03 (E05): en `total-mala` (`cumplimiento = 0.60`), la cooperación no salta a 100 %."""
    m = ModeloCoca(_params_v2(escenario="total-mala", horizonte_ticks=60), modo="v2")
    df = m.ejecutar(validar_salida=False)
    post = df[df["tick"] >= 25]
    assert (post["porc_coop"] < 100.0).all()
    assert post["coca_ilicita"].iloc[-1] > 0.0


def test_v2_erradicar_reduce_stock_coca():
    """ERR-04 y ERR-14: la erradicación policial descuenta `stock_coca` en el parche."""
    p = _params_v2(
        escenario="base",
        num_campesinos=10,
        num_policias=5,
        num_armados=0,
        prob_erradicacion=1.0,
    )
    m = ModeloCoca(p, modo="v2", gestor_coaliciones=None)
    camp = m.campesinos[0]
    pol = m.policias[0]
    m.mover_campesino_a_celda(camp, pol.fila, pol.columna)
    camp.estado = "coca_ilicita"
    m.entorno.stock_coca[pol.fila, pol.columna] = 40.0

    ok = pol.erradicar()
    assert ok is True
    assert camp.estado == "cacao"
    assert m.entorno.stock_coca[pol.fila, pol.columna] == pytest.approx(
        40.0 * (1.0 - p.efecto_erradicacion_stock)
    )


def test_v2_stocks_decaen_sin_cultivadores_y_unidades_en_hectareas():
    """ERR-04 y D-03: sin cultivadores el stock de coca decae y las áreas están en hectáreas."""
    p = Parametros()
    ent = Entorno.crear(p, np.random.default_rng(7), modo="corregido")
    ent.stock_coca[ent.dentro] = 10.0
    ceros = np.zeros(ent.rejilla.forma, dtype=np.int32)
    paso_stocks_v2(ent, ceros, ceros, p.tasa_crecimiento, p.tasa_abandono_coca)
    assert np.allclose(ent.stock_coca[ent.dentro], 10.0 * (1.0 - p.tasa_abandono_coca))

    m = ModeloCoca(_params_v2(escenario="base", horizonte_ticks=15), modo="v2")
    df = m.ejecutar(validar_salida=False)
    assert m.coca_total == pytest.approx((m.parcelas_ilicitas + m.parcelas_legales) * HA_POR_PARCELA)
    assert np.allclose(df["coca_total"], df["coca_ilicita"] + df["coca_legal"])


def test_v2_legitimidad_tiene_varianza_temporal():
    """ERR-08 (E02): la legitimidad evoluciona en el tiempo y deja de ser constante."""
    df_buena = ModeloCoca(_params_v2(escenario="total-buena"), modo="v2").ejecutar(1)
    assert df_buena["legitimidad_prom"].std() > 0.05


def test_v2_total_buena_supera_a_total_mala_en_legitimidad():
    """ERR-08 (E02): el cumplimiento pleno (`total-buena`) supera en legitimidad a `total-mala`."""
    df_mala = ModeloCoca(_params_v2(escenario="total-mala"), modo="v2").ejecutar(1)
    df_buena = ModeloCoca(_params_v2(escenario="total-buena"), modo="v2").ejecutar(2)
    assert df_buena["legitimidad_prom"].iloc[-1] > df_mala["legitimidad_prom"].iloc[-1] + 0.15


def test_v2_shapley_eficiencia():
    """ERR-07 (E06): la suma de pagos de Shapley coincide con `v(N)`."""
    juego = JuegoCooperativo(
        ("A", "B", "C"),
        lambda s: 0.0 if not s else float(10 * len(s) + (5 if len(s) >= 2 else 0)),
    )
    phi = shapley(juego)
    assert sum(phi.values()) == pytest.approx(juego.v(juego.gran_coalicion))


def test_v2_shapley_jugador_nulo_y_simetria():
    """ERR-07 (E06): un jugador nulo recibe 0 y dos jugadores simétricos reciben el mismo pago."""
    juego = JuegoCooperativo(
        ("sim1", "sim2", "nulo"),
        lambda s: 12.0 if {"sim1", "sim2"} <= s else (4.0 if ("sim1" in s or "sim2" in s) else 0.0),
    )
    phi = shapley(juego)
    assert phi["nulo"] == pytest.approx(0.0)
    assert phi["sim1"] == pytest.approx(phi["sim2"])
    assert phi["sim1"] == pytest.approx(6.0)


def test_v2_juego_de_4_jugadores_con_shapley_conocido():
    """ERR-07 (E06): juego de guantes de 4 jugadores `{L1, L2, R1, R2}` con solución cerrada."""
    # v(S) = min(|S cap {L1, L2}|, |S cap {R1, R2}|); por simetría y eficiencia cada uno recibe 0.5
    juego = JuegoCooperativo(
        ("L1", "L2", "R1", "R2"),
        lambda s: float(min(len(s & {"L1", "L2"}), len(s & {"R1", "R2"}))),
    )
    phi = shapley(juego)
    for j in ("L1", "L2", "R1", "R2"):
        assert phi[j] == pytest.approx(0.5)


def test_v2_activa_coaliciones_shapley_endogenamente_con_legitimidad_inicial_030():
    """ERR-07 y ERR-08: en `total-buena` la confianza supera 0.5 y forma coaliciones sin subir slider."""
    m = ModeloCoca(_params_v2(escenario="total-buena", legitimidad=0.30), modo="v2")
    df = m.ejecutar(1)
    assert df.loc[df["tick"] == 0, "tamano_coalicion_prom"].iloc[0] == 0.0
    assert df.loc[df["tick"] >= 90, "tamano_coalicion_prom"].max() >= 2.0


def test_v2_total_realista_desembolsa_subsidios_atrasados_en_tick_100():
    """ERR-02 (E04): `total-realista` acumula subsidios retenidos y los liquida en el tick 100."""
    m = ModeloCoca(_params_v2(escenario="total-realista", horizonte_ticks=105), modo="v2")
    while m.ticks < 100:
        m.step()
    atrasados_previos = sum(c.subsidios_atrasados_acum for c in m.campesinos)
    riq_99 = m.riqueza_prom
    assert atrasados_previos > 0.0

    m.step()  # ejecuta el paso con ticks == 100 -> avanza a tick 101
    assert m.pago_subsidios_atrasados is True
    assert m.cumplimiento_actual == pytest.approx(1.0)
    assert sum(c.subsidios_atrasados_acum for c in m.campesinos) == 0.0
    assert m.riqueza_prom > riq_99


def test_v2_probabilidad_desmovilizacion_crece_con_legitimidad_y_policias_patrullan():
    """ERR-12 y ERR-14: mayor legitimidad eleva desmovilización y policías se desplazan en Colombia."""
    p_baja = probabilidad_desmovilizacion(100.0, 0.20, modo="v2", coca_ilicita_max=636.0)
    p_alta = probabilidad_desmovilizacion(100.0, 0.80, modo="v2", coca_ilicita_max=636.0)
    assert 0.0 <= p_baja < p_alta <= 1.0

    m = ModeloCoca(_params_v2(escenario="base", horizonte_ticks=5), modo="v2")
    pos_ini = [(pol.xcor, pol.ycor) for pol in m.policias]
    for _ in range(5):
        m.step()
    pos_fin = [(pol.xcor, pol.ycor) for pol in m.policias]
    assert pos_fin != pos_ini
    for pol in m.policias:
        assert bool(m.entorno.dentro[pol.fila, pol.columna])
        assert int(m.entorno.departamento[pol.fila, pol.columna]) != SIN_DEPARTAMENTO
