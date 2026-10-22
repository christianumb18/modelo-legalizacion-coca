import pytest

from coca_abm import ESCENARIOS, Parametros


def test_valores_por_defecto_replican_netlogo_v0():
    p = Parametros()
    assert p.num_campesinos == 994
    assert p.num_policias == 69
    assert p.num_armados == 500
    assert p.legitimidad == 0.30
    assert p.cumplimiento == 0.85
    assert p.horizonte_ticks == 120
    assert (p.ancho, p.alto) == (50, 50)


def test_cinco_escenarios():
    assert len(ESCENARIOS) == 5
    for esc in ESCENARIOS:
        assert Parametros(escenario=esc).escenario == esc


def test_escenario_invalido():
    with pytest.raises(ValueError):
        Parametros(escenario="otro")


def test_probabilidad_fuera_de_rango():
    with pytest.raises(ValueError):
        Parametros(cumplimiento=1.5)
