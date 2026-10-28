import numpy as np
import pytest

from coca_abm import Parametros
from coca_abm.environment import (
    DEPARTAMENTOS_PARCIAL,
    SHAPEFILE,
    SIN_DEPARTAMENTO,
    Entorno,
    Rejilla,
    cargar_departamentos_netlogo,
    departamentos_respaldo,
    rasterizar_departamentos,
)

VARIABLES = ("stock_coca", "stock_cacao", "capacidad", "presencia_ilicita",
             "economia_alternativa", "violencia")


def crear(modo, semilla=42, **kwargs):
    return Entorno.crear(Parametros(), np.random.default_rng(semilla), modo, **kwargs)


def test_rejilla_igual_a_netlogo():
    r = Rejilla()
    assert r.forma == (50, 50)
    assert r.a_patch(0, 0) == (-25, 24)
    assert r.a_patch(49, 49) == (24, -25)
    assert r.a_celda(-25, 24) == (0, 0)
    assert Rejilla(41, 41).a_patch(0, 0) == (-20, 20)


def test_rejilla_ida_y_vuelta():
    r = Rejilla()
    filas, columnas = np.indices(r.forma).reshape(2, -1)
    f, c = r.a_celda(*r.a_patch(filas, columnas))
    assert (f == filas).all() and (c == columnas).all()


def test_envolvente_conserva_proporcion():
    x0, x1, y0, y1 = Rejilla().envolvente((-81.84, -4.23, -66.84, 15.91))
    assert x1 - x0 == pytest.approx(y1 - y0)
    assert (y0, y1) == pytest.approx((-4.23, 15.91))
    assert (x0 + x1) / 2 == pytest.approx(-74.34)


def test_rejilla_netlogo_departamentos():
    d = cargar_departamentos_netlogo()
    conteo = d.conteo()
    assert d.codigos.shape == (50, 50)
    assert (d.codigos >= 0).sum() == 636
    assert conteo["Nariño"] == 20 and conteo["Cauca"] == 16
    assert len(conteo) == 31
    assert "Bogotá D.C." not in conteo and "San Andrés y Providencia" not in conteo


def test_modo_corregido_nulo_fuera_de_colombia():
    e = crear("corregido")
    assert e.dentro.sum() == 636
    for nombre in VARIABLES:
        matriz = getattr(e, nombre)
        assert np.isnan(matriz[~e.dentro]).all()
        assert not np.isnan(matriz[e.dentro]).any()
    assert (e.departamento[~e.dentro] == SIN_DEPARTAMENTO).all()
    assert not e.legalizado.any()


def test_modo_corregido_rangos():
    e = crear("corregido")
    d = e.dentro
    assert ((e.violencia[d] >= 0) & (e.violencia[d] <= 1)).all()
    assert ((e.capacidad[d] >= 100) & (e.capacidad[d] <= 100 + e.stock_coca[d].max() * 100)).all()
    assert ((e.stock_coca[d] >= 0) & (e.stock_coca[d] < 1.5)).all()


def test_promedio_solo_sobre_el_territorio():
    e = crear("corregido")
    assert e.promedio("violencia") == pytest.approx(np.nanmean(e.violencia))


def test_parcial_legaliza_narino_y_cauca():
    e = crear("corregido")
    assert e.legalizar(*DEPARTAMENTOS_PARCIAL) == 36
    assert e.legalizado.sum() == 36


def test_modo_legacy_reproduce_e01_y_e16():
    e = crear("legacy")
    assert e.dentro.all()
    assert len(e.celdas_validas()) == 2500
    assert (e.departamento == SIN_DEPARTAMENTO).all()
    assert e.legalizar(*DEPARTAMENTOS_PARCIAL) == 0
    # Sin el bloque por departamento, la capacidad es 100 + random 50 y la violencia no se acota
    assert set(np.unique(e.capacidad)) <= set(range(100, 150))
    assert not np.isnan(e.violencia).any()


def test_modo_legacy_sin_e01():
    e = crear("legacy_sin_e01")
    assert e.dentro.all()
    assert e.legalizar(*DEPARTAMENTOS_PARCIAL) == 36
    assert ((e.violencia >= 0) & (e.violencia <= 1)).all()


def test_misma_semilla_mismo_entorno():
    a, b = crear("corregido", 7), crear("corregido", 7)
    for nombre in VARIABLES:
        np.testing.assert_array_equal(getattr(a, nombre), getattr(b, nombre))
    assert not np.array_equal(a.stock_coca, crear("corregido", 8).stock_coca, equal_nan=True)


def test_modo_invalido():
    with pytest.raises(ValueError):
        crear("otro")


def test_respaldo_rectangular():
    e = crear("corregido", departamentos=departamentos_respaldo())
    assert e.rejilla.forma == (41, 41)
    assert e.dentro.sum() == 41 * 41


@pytest.mark.skipif(not SHAPEFILE.exists(), reason="requiere scripts/descargar_shapefile.py")
def test_rasterizacion_propia_contra_netlogo():
    netlogo = cargar_departamentos_netlogo()
    propia = rasterizar_departamentos()
    dentro_nl = netlogo.codigos >= 0
    # Incluye todos los parches de NetLogo (más algunos de borde)
    assert (propia.codigos[dentro_nl] >= 0).all()
    nombres_nl = np.array(netlogo.nombres)[netlogo.codigos[dentro_nl]]
    nombres_py = np.array(propia.nombres)[propia.codigos[dentro_nl]]
    assert (nombres_nl == nombres_py).mean() >= 0.99
    assert propia.conteo()["Nariño"] >= 20
