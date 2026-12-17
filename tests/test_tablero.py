"""Pruebas de la lógica de la aplicación web (`coca_abm.tablero`)."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from coca_abm import ESCENARIOS, Parametros, contrato
from coca_abm.cooperative import GestorCoalicionesShapley
from coca_abm.tablero import (
    COCA_ILICITA,
    COCA_LEGAL,
    FUERA,
    INDICADORES,
    MODOS_PRECALCULADOS,
    PATRONES_ESCENARIO,
    SEMILLAS_PRECALCULADAS,
    Configuracion,
    buscar_lote,
    cargar_precalculados,
    configuracion_por_defecto,
    correr_con_mapas,
    correr_lote,
    formatear,
    indicadores,
    llave_lote,
    procesos_disponibles,
    resumen,
    ruta_precalculado,
)

CORTO = replace(Parametros(), horizonte_ticks=30)
PRECALCULADO = Path(__file__).resolve().parents[1] / "app" / "precalculado"


def test_llave_no_depende_del_escenario_ni_la_semilla_de_params():
    a = Configuracion(replace(CORTO, escenario="base", semilla=7))
    b = Configuracion(replace(CORTO, escenario="total-buena", semilla=1000))
    assert llave_lote(a, ("base",), (1000,)) == llave_lote(b, ("base",), [1000])
    assert llave_lote(a, ("base",), (1000,)) != llave_lote(a, ("base",), (1001,))
    assert llave_lote(a, ("base",), (1000,)) != llave_lote(Configuracion(CORTO, modo="v2"),
                                                           ("base",), (1000,))


def test_buscar_lote_toma_escenarios_de_un_lote_completo():
    config = Configuracion(CORTO)
    completo = pd.DataFrame({"escenario": list(ESCENARIOS) * 2, "tick": [0] * 5 + [1] * 5})
    guardados = {llave_lote(config, ESCENARIOS, (1000,)): completo}
    parcial = buscar_lote(guardados, config, ("total-buena", "base"), (1000,))
    assert list(parcial["escenario"]) == ["total-buena", "total-buena", "base", "base"]
    assert buscar_lote(guardados, config, ("base",), (1001,)) is None
    assert buscar_lote({}, config, ("base",), (1000,)) is None


def test_procesos_disponibles(monkeypatch):
    monkeypatch.setenv("COCA_PROCESOS", "3")
    assert procesos_disponibles() == 3
    monkeypatch.delenv("COCA_PROCESOS")
    assert 1 <= procesos_disponibles(maximo=4) <= 4


@pytest.mark.parametrize("modo", MODOS_PRECALCULADOS)
def test_precalculados_coinciden_con_el_modelo(modo):
    # Si falla, el modelo cambió: volver a correr scripts/precalcular_app.py.
    if not ruta_precalculado(PRECALCULADO, modo).exists():
        pytest.skip(f"Sin lote precalculado para {modo}")
    config = configuracion_por_defecto(modo)
    lote = buscar_lote(cargar_precalculados(PRECALCULADO), config, ("total-realista",),
                       SEMILLAS_PRECALCULADAS)
    semilla = SEMILLAS_PRECALCULADAS[0]
    guardado = lote[lote["semilla"] == semilla].reset_index(drop=True)
    nuevo = correr_lote(config, ("total-realista",), (semilla,))
    pd.testing.assert_frame_equal(guardado, nuevo, check_dtype=False, rtol=1e-9)


def test_indicadores_son_columnas_del_contrato():
    assert set(INDICADORES) <= set(contrato.COLUMNAS_OFICIALES)
    assert len(INDICADORES) >= 4


def test_patrones_escenario_cubren_todos_los_escenarios():
    assert set(PATRONES_ESCENARIO) == set(ESCENARIOS)
    assert len(set(PATRONES_ESCENARIO.values())) == len(ESCENARIOS)


def test_coaliciones_invalidas():
    with pytest.raises(ValueError):
        Configuracion(CORTO, coaliciones="otra")


@pytest.mark.parametrize(("modo", "con_shapley"), [("legacy", False), ("v1", False), ("v2", True)])
def test_coaliciones_segun_la_version(modo, con_shapley):
    # Por defecto la app usa lo mismo que ModeloCoca: Shapley solo en v2 (C30).
    gestor = Configuracion(CORTO, modo=modo).modelo().gestor_coaliciones
    assert isinstance(gestor, GestorCoalicionesShapley) == con_shapley
    assert con_shapley or gestor is None
    assert Configuracion(CORTO, modo=modo, coaliciones="ninguna").modelo().gestor_coaliciones is None


def test_unidades_de_v2():
    assert indicadores("v1") is INDICADORES
    v2 = indicadores("v2")
    assert v2.keys() == INDICADORES.keys()
    assert v2["coca_ilicita"][1] == "hectáreas"
    assert v2["riqueza_prom"][1] == "miles de COP por hogar"
    assert v2["porc_coop"] == INDICADORES["porc_coop"]


def test_mapa_v2_pinta_coca_ilicita_dentro_de_la_zona_legalizada():
    # En v2 legalizar solo habilita: con cumplimiento de 0,60 sigue habiendo coca ilícita (C28),
    # y el mapa no debe pintar todo de verde como en v1.
    config = Configuracion(replace(CORTO, escenario="total-mala", horizonte_ticks=40), modo="v2")
    corrida = correr_con_mapas(config)
    final = corrida.datos.iloc[-1]
    ilicitas_mapa = int((corrida.estado[-1] == COCA_ILICITA).sum())
    ilicitas_indicador = final["coca_ilicita"] / final["coca_total"] * \
        int(np.isin(corrida.estado[-1], (COCA_ILICITA, COCA_LEGAL)).sum())
    assert ilicitas_mapa > 0
    assert abs(ilicitas_mapa - ilicitas_indicador) < 0.15 * 636


def test_lote_v2_corre_y_cumple_el_contrato():
    df = correr_lote(Configuracion(CORTO, modo="v2"), escenarios=("total-buena",), semillas=(1000,))
    assert len(df) == CORTO.horizonte_ticks + 1
    assert (df["riqueza_prom"] > 0).all()
    assert df["grievance_prom"].between(-1, 1).all()


def test_lote_corre_cada_escenario_con_cada_semilla_y_reporta_progreso():
    avances = []
    df = correr_lote(Configuracion(CORTO), escenarios=("base", "parcial"),
                     semillas=(1000, 1001), progreso=lambda f, _: avances.append(f))
    assert df.groupby(["escenario", "semilla"]).size().eq(31).all()
    assert len(df.drop_duplicates(["escenario", "semilla"])) == 4
    assert avances[0] == 0 and avances[-1] == 1.0


def test_lote_es_reproducible():
    a = correr_lote(Configuracion(CORTO), escenarios=("base",), semillas=(1000,))
    b = correr_lote(Configuracion(CORTO), escenarios=("base",), semillas=(1000,))
    pd.testing.assert_frame_equal(a, b)


def test_los_parametros_de_la_app_cambian_el_resultado():
    base = correr_lote(Configuracion(CORTO), escenarios=("total-buena",))
    alta = correr_lote(Configuracion(replace(CORTO, legitimidad=0.6), coaliciones="shapley"),
                       escenarios=("total-buena",))
    assert base["tamano_coalicion_prom"].max() == 0
    assert alta["tamano_coalicion_prom"].iloc[-1] > 0


def test_lote_en_paralelo_da_lo_mismo_que_en_serie():
    config = Configuracion(CORTO)
    serie = correr_lote(config, escenarios=("base", "total-buena"), semillas=(1000, 1001))
    paralelo = correr_lote(config, escenarios=("base", "total-buena"), semillas=(1000, 1001),
                           procesos=2)
    pd.testing.assert_frame_equal(serie, paralelo)


@pytest.mark.parametrize(("valor", "texto"), [
    (12345.678, "12.345,7"),
    (-0.25, "−0,2"),
    (3.0, "3,0"),
    (-9_865_116_234.0, "−9,87 × 10⁹"),
    (1_500_000.0, "1,50 × 10⁶"),
    (float("nan"), "—"),
])
def test_formatear_en_espanol(valor, texto):
    assert formatear(valor) == texto


def test_resumen_con_intervalo_de_confianza():
    df = pd.DataFrame({"escenario": ["base"] * 4, "tick": [0, 0, 1, 1],
                       "porc_coop": [10.0, 20.0, 30.0, 30.0]})
    r = resumen(df, "porc_coop").set_index("tick")
    assert r.loc[0, "media"] == 15 and r.loc[0, "n"] == 2
    assert r.loc[0, "inferior"] < 15 < r.loc[0, "superior"]
    assert r.loc[1, "inferior"] == r.loc[1, "superior"] == 30  # sin variación


def test_resumen_con_una_sola_semilla_no_tiene_margen():
    df = pd.DataFrame({"escenario": ["base"], "tick": [0], "porc_coop": [12.0]})
    r = resumen(df, "porc_coop").iloc[0]
    assert r["inferior"] == r["superior"] == 12


def test_mapas_por_tick_coinciden_con_los_indicadores():
    config = Configuracion(replace(CORTO, escenario="parcial"))
    corrida = correr_con_mapas(config)
    assert corrida.estado.shape == (31, 50, 50)
    assert (corrida.estado == FUERA).sum(axis=(1, 2)).tolist() == [1864] * 31
    ilicitas = (corrida.estado == COCA_ILICITA).sum(axis=(1, 2))
    legales = (corrida.estado == COCA_LEGAL).sum(axis=(1, 2))
    np.testing.assert_array_equal(ilicitas, corrida.datos["coca_ilicita"])
    np.testing.assert_array_equal(legales, corrida.datos["coca_legal"])
    assert np.isnan(corrida.violencia[:, corrida.estado[0] == FUERA]).all()
    assert corrida.campesinos_ilicitos[-1].sum() == round(
        994 * (1 - corrida.datos["porc_coop"].iloc[-1] / 100))
