"""Pruebas del juego cooperativo: núcleo de teoría de juegos y réplica de las coaliciones."""

from dataclasses import replace
from itertools import combinations
from math import factorial
from types import SimpleNamespace

import numpy as np
import pytest

from coca_abm import ModeloCoca, Parametros
from coca_abm.cooperative import (
    GestorCoalicionesNetLogo,
    JuegoCooperativo,
    en_nucleo,
    es_superaditivo,
    nucleo,
    shapley,
)


def fs(*jugadores):
    return frozenset(jugadores)


def shapley_por_subconjuntos(juego):
    """Fórmula cerrada φ_i = Σ |S|!(n−|S|−1)!/n! · [v(S∪{i}) − v(S)], para contrastar."""
    n = len(juego.jugadores)
    resultado = {}
    for i in juego.jugadores:
        otros = [j for j in juego.jugadores if j != i]
        resultado[i] = sum(
            factorial(k) * factorial(n - k - 1) / factorial(n)
            * (juego.v(set(s) | {i}) - juego.v(s))
            for k in range(n)
            for s in combinations(otros, k)
        )
    return resultado


# --- Casos conocidos (≥ 5, objetivo específico 2) ----------------------------------------
def test_caso_de_referencia_del_proyecto():
    juego = JuegoCooperativo("ABC", {
        fs("A"): 4, fs("B"): 3, fs("C"): 2,
        fs("A", "B"): 10, fs("A", "C"): 8, fs("B", "C"): 7, fs("A", "B", "C"): 15,
    })
    phi = shapley(juego)
    assert phi["A"] == pytest.approx(6.1667, abs=1e-4)
    assert phi["B"] == pytest.approx(5.1667, abs=1e-4)
    assert phi["C"] == pytest.approx(3.6667, abs=1e-4)
    assert en_nucleo(juego, phi)
    assert es_superaditivo(juego)


def test_juego_simetrico_reparte_por_igual():
    juego = JuegoCooperativo(range(4), lambda s: len(s) ** 2)
    assert all(v == pytest.approx(4.0) for v in shapley(juego).values())


def test_jugador_nulo_recibe_cero():
    base = {fs("A"): 1, fs("B"): 2, fs("A", "B"): 5}
    juego = JuegoCooperativo("ABD", lambda s: base.get(s - {"D"}, 0.0))
    phi = shapley(juego)
    assert phi["D"] == pytest.approx(0.0)
    assert phi["A"] + phi["B"] == pytest.approx(5.0)


def test_juego_de_los_guantes():
    # A tiene un guante izquierdo; B y C, uno derecho. Un par vale 1.
    juego = JuegoCooperativo("ABC", lambda s: float("A" in s and bool(s & {"B", "C"})))
    phi = shapley(juego)
    assert phi == pytest.approx({"A": 2 / 3, "B": 1 / 6, "C": 1 / 6})
    resultado = nucleo(juego)
    assert resultado.no_vacio
    assert resultado.reparto == pytest.approx({"A": 1.0, "B": 0.0, "C": 0.0}, abs=1e-7)
    assert not en_nucleo(juego, phi)  # Shapley no siempre está en el núcleo


def test_juego_de_mayoria_tiene_nucleo_vacio():
    juego = JuegoCooperativo("ABC", lambda s: float(len(s) >= 2))
    assert shapley(juego) == pytest.approx({"A": 1 / 3, "B": 1 / 3, "C": 1 / 3})
    assert not nucleo(juego).no_vacio


def test_juego_aditivo_reparte_el_valor_individual():
    individual = {"A": 1.5, "B": -2.0, "C": 4.0, "D": 0.5, "E": 3.0}
    juego = JuegoCooperativo("ABCDE", lambda s: sum(individual[j] for j in s))
    assert shapley(juego) == pytest.approx(individual)
    assert nucleo(juego).reparto == pytest.approx(individual, abs=1e-7)


# --- Propiedades en juegos aleatorios ----------------------------------------------------
@pytest.mark.parametrize("semilla", range(20))
def test_propiedades_en_juegos_aleatorios(semilla):
    rng = np.random.default_rng(semilla)
    jugadores = list(range(int(rng.integers(1, 6))))
    tabla = {frozenset(c): float(rng.normal(0, 10)) for k in range(1, len(jugadores) + 1)
             for c in combinations(jugadores, k)}
    juego = JuegoCooperativo(jugadores, tabla)
    phi = shapley(juego)
    assert sum(phi.values()) == pytest.approx(juego.v(jugadores))  # eficiencia
    assert phi == pytest.approx(shapley_por_subconjuntos(juego))
    resultado = nucleo(juego)
    if resultado.no_vacio:
        assert en_nucleo(juego, resultado.reparto)


def test_validaciones():
    with pytest.raises(ValueError):
        JuegoCooperativo(range(6), lambda s: len(s))
    with pytest.raises(ValueError):
        JuegoCooperativo("AB", lambda s: 1.0)  # v(∅) ≠ 0
    with pytest.raises(ValueError):
        JuegoCooperativo("AA", lambda s: len(s))


# --- Réplica de formar-coaliciones y del pago en coalición -------------------------------
def campesino(confianza=0.6, ingreso_legal=1.0, subsidios=2.0, ingreso_ilicito=4.0):
    modelo = SimpleNamespace(params_efectivos=SimpleNamespace(escala=100))
    return SimpleNamespace(confianza=confianza, coalicion_id=0, vecinos=[], model=modelo,
                           ingreso_legal=ingreso_legal, subsidios=subsidios,
                           ingreso_ilicito=ingreso_ilicito)


def modelo_falso(campesinos):
    return SimpleNamespace(campesinos=campesinos, _orden_aleatorio=list)


def test_forma_coalicion_con_todos_los_vecinos_elegibles_sin_tope():
    grupo = [campesino() for _ in range(7)]
    for c in grupo:
        c.vecinos = grupo  # `in-radius` incluye al propio campesino
    gestor = GestorCoalicionesNetLogo()
    gestor.formar_coaliciones(modelo_falso(grupo))
    assert gestor.formadas_tick == 1
    assert len(gestor.coaliciones[0]) == 7  # E22: sin tope de 5
    assert {c.coalicion_id for c in grupo} == {1}
    assert gestor.tamano_promedio() == 7


def test_sin_confianza_suficiente_no_hay_coaliciones():
    grupo = [campesino(confianza=0.3) for _ in range(5)]
    for c in grupo:
        c.vecinos = grupo
    gestor = GestorCoalicionesNetLogo()
    gestor.formar_coaliciones(modelo_falso(grupo))
    assert gestor.coaliciones == [] and gestor.tamano_promedio() == 0


def test_hacen_falta_dos_potenciales_contando_al_propio_campesino():
    a, b, c = campesino(), campesino(), campesino(confianza=0.3)
    a.vecinos, b.vecinos, c.vecinos = [a, c], [b, c], [a, b, c]
    gestor = GestorCoalicionesNetLogo()
    gestor.formar_coaliciones(modelo_falso([a, b, c]))
    assert gestor.coaliciones == []  # cada uno solo se tiene a sí mismo como potencial


def test_reinicia_identificadores_en_cada_llamada():
    grupo = [campesino() for _ in range(3)]
    for c in grupo:
        c.vecinos = grupo
        c.coalicion_id = 9  # identificador colgante de un tick anterior (E21)
    gestor = GestorCoalicionesNetLogo()
    gestor.formar_coaliciones(modelo_falso(grupo))
    assert {c.coalicion_id for c in grupo} == {1}


def test_pago_en_coalicion_es_beneficio_total_entre_n_al_cuadrado():
    grupo = [campesino(ingreso_legal=float(i)) for i in range(1, 5)]
    for c in grupo:
        c.vecinos = grupo
    gestor = GestorCoalicionesNetLogo()
    gestor.formar_coaliciones(modelo_falso(grupo))
    beneficio = sum(c.ingreso_legal + c.subsidios for c in grupo) * 100
    # con num_c = 0 el pago individual es 0 y la coalición no se disuelve
    pago = gestor.calcular_pago(grupo[0], es_coop=True, num_c=0, num_d=0)
    assert pago == pytest.approx(beneficio / 16)  # E23: igual para todos los miembros
    assert gestor.calcular_pago(grupo[3], True, 0, 0) == pytest.approx(pago)


def test_pago_de_desertor_usa_la_mitad_del_ingreso_ilicito():
    grupo = [campesino() for _ in range(2)]
    for c in grupo:
        c.vecinos = grupo
    gestor = GestorCoalicionesNetLogo()
    gestor.formar_coaliciones(modelo_falso(grupo))
    assert gestor.calcular_pago(grupo[0], False, 0, 0) == pytest.approx(2 * 4 * 100 * 0.5 / 4)


def test_se_disuelve_si_el_pago_baja_del_90_por_ciento_del_individual():
    grupo = [campesino() for _ in range(3)]
    for c in grupo:
        c.vecinos = grupo
    gestor = GestorCoalicionesNetLogo()
    gestor.formar_coaliciones(modelo_falso(grupo))
    pago = gestor.calcular_pago(grupo[0], es_coop=True, num_c=3, num_d=0)
    assert pago == pytest.approx(3 * 3 * 100)  # se queda con el pago individual
    assert {c.coalicion_id for c in grupo} == {0}
    assert gestor.disueltas_tick == 1


# --- Integración con ModeloCoca ----------------------------------------------------------
def correr(legitimidad, modo="v1", ticks=30):
    p = replace(Parametros(), escenario="total-buena", semilla=1000, legitimidad=legitimidad,
                horizonte_ticks=ticks)
    gestor = GestorCoalicionesNetLogo()
    df = ModeloCoca(params=p, modo=modo, gestor_coaliciones=gestor).ejecutar(validar_salida=False)
    return df, gestor


def test_con_legitimidad_por_defecto_no_se_forman_coaliciones():
    df, _ = correr(0.30)
    assert (df["tamano_coalicion_prom"] == 0).all()


def test_con_legitimidad_06_se_forman_coaliciones_en_v1():
    df, gestor = correr(0.60)
    assert (df.loc[df["tick"] > 0, "tamano_coalicion_prom"] > 0).all()
    assert gestor.formadas_tick > 0


def test_en_legacy_setup_pisa_la_legitimidad_y_no_hay_coaliciones():
    df, _ = correr(0.60, modo="legacy")  # E14 conservado en legacy
    assert (df["tamano_coalicion_prom"] == 0).all()
