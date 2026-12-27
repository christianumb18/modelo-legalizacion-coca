import pytest

from coca_abm import ESCENARIOS, Parametros
from coca_abm.config import (
    DEPARTAMENTOS_COLOMBIA,
    DEPARTAMENTOS_PARCIAL_DEFECTO,
    ENCLAVES_HISTORICOS,
    catalogo_departamentos,
)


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


def test_catalogo_31_departamentos_y_validacion_parcial():
    cat = catalogo_departamentos()
    assert len(cat) == 31
    assert sum(cat.values()) == 636
    assert len(DEPARTAMENTOS_COLOMBIA) == 31
    assert DEPARTAMENTOS_PARCIAL_DEFECTO == ("Nariño", "Cauca")
    assert cat["Nariño"] + cat["Cauca"] == 36
    assert sum(cat[d] for d in ENCLAVES_HISTORICOS) == 100

    p = Parametros(departamentos_parcial=["Putumayo", "Antioquia", "Putumayo"])
    assert p.departamentos_parcial == ("Putumayo", "Antioquia")

    for invalido, exc_tipo in (
        ([], ValueError),
        ((), ValueError),
        ("Nariño", TypeError),
        (["San Andrés"], ValueError),
        (["Narino"], ValueError),
        ([True], TypeError),
        ([123], TypeError),
        ([None], TypeError),
    ):
        with pytest.raises(exc_tipo):
            Parametros(departamentos_parcial=invalido)  # type: ignore[arg-type]
