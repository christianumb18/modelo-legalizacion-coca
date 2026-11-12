"""Verifica las correcciones de NetLogo v1 (contrato, sección 4) y su lote de referencia."""

import re
from pathlib import Path

import pandas as pd
import pytest

from coca_abm import contrato

RAIZ = Path(__file__).resolve().parents[1]
V0 = RAIZ / "netlogo" / "Legalizacion_Coca_Colombia_v0.nlogo"
V1 = RAIZ / "netlogo" / "Legalizacion_Coca_Colombia_v1.nlogo"
REF_V1 = RAIZ / "data" / "referencia" / "referencia_v1_5x50.csv"


def codigo(ruta: Path = V1) -> str:
    texto = ruta.read_text(encoding="utf-8").split("@#$#@#$#@")[0]
    # Sin comentarios, para que las líneas eliminadas citadas en ellos no cuenten
    return "\n".join(linea.split(";")[0] for linea in texto.splitlines())


def procedimiento(nombre: str, ruta: Path = V1) -> str:
    m = re.search(rf"^to {re.escape(nombre)}\b.*?^end\b", codigo(ruta), re.DOTALL | re.MULTILINE)
    assert m, f"No existe el procedimiento {nombre}"
    return m.group(0)


@pytest.fixture(scope="module")
def v1():
    return pd.read_csv(REF_V1)


def tick(df, t):
    return df[df["tick"] == t].groupby("escenario")


# --- Código ------------------------------------------------------------------------------
def test_v0_no_cambia():
    assert 'set departamento ""' in procedimiento("setup-patches", V0)


def test_err01_conserva_departamento_y_limpia_nan():
    assert 'set departamento ""' not in procedimiento("setup-patches")
    assert 'if not is-string? departamento [ set departamento "" ]' in procedimiento("setup-gis")
    assert "ask territorio [ set legalizado true ]" in procedimiento("activar-legalizacion")


def test_err01_indicadores_sobre_el_territorio():
    ind = procedimiento("actualizar-indicadores")
    assert "mean [violencia_level] of territorio" in ind
    assert "count patches" not in ind


def test_err02_pago_atrasado_en_go():
    act = procedimiento("activar-legalizacion")
    assert "total-realista" not in act and "ticks = 100" not in act
    assert 'escenario = "total-realista" and ticks = 100' in procedimiento("go")


def test_err04_coca_total_es_conteo():
    assert "sum [stock_coca]" not in procedimiento("go")
    assert "set total_coca_area total_coca_ilicita_area + total_coca_legal_area" in procedimiento(
        "actualizar-indicadores"
    )


def test_err05_una_ronda_de_campesinos_y_un_decaimiento():
    go = procedimiento("go")
    assert go.count("decidir-cultivo") == 1
    assert go.count("violencia_level * 0.95") == 1


def test_err06_estado_anterior_y_transiciones_fuera_del_bucle():
    assert "set estado_anterior estado" in procedimiento("decidir-cultivo")
    go = procedimiento("go")
    bucle = go[go.index("ask campesinos"):go.index("set transiciones_acumuladas")]
    assert "transiciones_acumuladas" not in bucle


def test_err11_setup_no_pisa_deslizadores():
    setup = procedimiento("setup")
    for var in ("legitimidad", "cumplimiento", "prob_eradication", "vision",
                "inicio_legalizacion", "objetivo_coca", "simulation_horizon_ticks"):
        assert not re.search(rf"set {var} \S", setup), var
    assert "set cumplimiento_actual cumplimiento" in setup
    assert "set cumplimiento " not in procedimiento("activar-legalizacion")


def test_err12_probabilidad_acotada():
    assert "set prob_morir max list 0 (min list 1 prob_morir)" in procedimiento(
        "desmovilizacion-armados"
    )


def test_err13_choque_resta_10_por_ciento():
    assert "riqueza - (riqueza * 0.1))" in procedimiento("go")


def test_err14_erradicacion_usa_prob_eradication():
    assert "random-float 1 < prob_eradication" in procedimiento("erradicacion-y-subsidios")


def test_deslizador_semilla_admite_las_semillas_oficiales():
    interfaz = V1.read_text(encoding="utf-8").split("@#$#@#$#@")[1]
    assert re.search(r"\nsemilla\nsemilla\n0\n100000\n", interfaz)


# --- Lote de referencia ------------------------------------------------------------------
def test_referencia_v1_cumple_el_contrato(v1):
    contrato.validar(v1)
    contrato.validar_cobertura_oficial(v1, "v1")
    assert (v1["version_modelo"] == "v1").all()


def test_parcial_legaliza_36_parcelas_y_se_separa_de_base(v1):
    t120 = tick(v1, 120)
    assert (t120["coca_legal"].mean()["parcial"]) == 36
    assert t120["coca_legal"].mean()["base"] == 0


def test_total_realista_distinto_de_total_buena_antes_del_tick_100(v1):
    g60 = tick(v1, 60)["grievance_prom"].mean()
    assert g60["total-buena"] < g60["total-realista"] < g60["total-mala"]


def test_transiciones_ya_no_valen_cero(v1):
    assert (tick(v1, 120)["transiciones_acum"].min() > 0).all()


def test_sin_legalizacion_no_hay_desmovilizacion(v1):
    armados = tick(v1, 120)["armados_activos"]
    assert armados.min()["base"] == 500
    assert armados.max()["total-buena"] < 500
