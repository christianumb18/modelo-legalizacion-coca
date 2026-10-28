"""Pruebas del contrato de interfaz (docs/CONTRATO_INTERFAZ.md) y del script de auditoría."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from coca_abm import ESCENARIOS, contrato

RAIZ = Path(__file__).resolve().parents[1]
REF_DIR = RAIZ / "data" / "referencia"
REF = REF_DIR / "referencia_v0_5x30.csv"


def _cargar_script(nombre: str):
    ruta = RAIZ / "scripts" / f"{nombre}.py"
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nombre] = modulo
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="module")
def auditoria():
    return _cargar_script("auditar_referencia")


@pytest.fixture(scope="module")
def resultado(auditoria):
    return auditoria.auditar(REF_DIR)


@pytest.fixture(scope="module")
def v0() -> pd.DataFrame:
    return contrato.desde_behaviorspace(pd.read_csv(REF, skiprows=6), "v0")


def _corrida_sintetica(version="v1", escenario="base", semilla=1000, run_id=1) -> pd.DataFrame:
    n = contrato.TICKS_POR_CORRIDA
    df = pd.DataFrame({
        "version_modelo": version, "escenario": escenario, "run_id": run_id, "semilla": semilla,
        "tick": np.arange(n), "coca_ilicita": 10.0, "coca_legal": 5.0, "coca_total": 15.0,
        "porc_coop": 50.0, "legitimidad_prom": 0.3, "grievance_prom": 0.1,
        "armados_activos": 500, "riqueza_prom": 1.0, "transiciones_acum": 0,
        "violencia_prom": 0.4, "presencia_ilicita_prom": 0.3, "tamano_coalicion_prom": 0.0,
    })
    return df[list(contrato.COLUMNAS_OFICIALES)]


# ---------------------------------------------------------------------------------------
# Esquema de 17 columnas
# ---------------------------------------------------------------------------------------
def test_17_columnas_oficiales_sin_duplicados():
    assert len(contrato.COLUMNAS_OFICIALES) == 17
    assert len(set(contrato.COLUMNAS_OFICIALES)) == 17


def test_13_columnas_base_mas_4_nuevas():
    assert len(contrato.COLUMNAS_BASE_NETLOGO) == 13
    assert set(contrato.COLUMNAS_BASE_NETLOGO) <= set(contrato.COLUMNAS_OFICIALES)
    assert set(contrato.COLUMNAS_NUEVAS) == {
        "version_modelo", "run_id", "semilla", "tamano_coalicion_prom",
    }


def test_columnas_base_coinciden_con_el_encabezado_de_append_csv():
    """Las 13 columnas heredadas deben seguir siendo las que escribe `append-csv` en v0."""
    nlogo = (RAIZ / "netlogo" / "Legalizacion_Coca_Colombia_v0.nlogo").read_text(encoding="utf-8")
    encabezado = next(
        linea for linea in nlogo.splitlines() if linea.strip().startswith('file-print "tick,escenario')
    )
    columnas = encabezado.split('"')[1].split(",")
    assert tuple(columnas) == contrato.COLUMNAS_BASE_NETLOGO


def test_validador_acepta_corrida_sintetica_valida():
    contrato.validar(_corrida_sintetica())


@pytest.mark.parametrize(
    "mutacion",
    [
        lambda d: d.drop(columns=["semilla"]),
        lambda d: d[list(reversed(d.columns))],
        lambda d: d.assign(escenario="otro"),
        lambda d: d.assign(version_modelo="v9"),
        lambda d: d.assign(porc_coop=101.0),
        lambda d: d.assign(legitimidad_prom=-0.1),
        lambda d: d.assign(coca_total=99.0),  # rompe coca_total = ilicita + legal en v1
        lambda d: d.assign(armados_activos=-1),
        lambda d: d.assign(coca_ilicita=np.nan),
        lambda d: d.iloc[:-1],  # 120 filas en lugar de 121
    ],
)
def test_validador_rechaza_incumplimientos(mutacion):
    with pytest.raises(contrato.ContratoError):
        contrato.validar(mutacion(_corrida_sintetica()))


def test_invariante_coca_total_no_se_exige_en_v0():
    df = _corrida_sintetica(version="v0").assign(coca_total=99999.0)
    contrato.validar(df)  # E19: en v0 coca_total es la suma de stocks


# ---------------------------------------------------------------------------------------
# Adaptador sobre los datos reales de v0
# ---------------------------------------------------------------------------------------
def test_referencia_v0_cumple_el_contrato(v0):
    contrato.validar(v0)
    assert len(v0) == 150 * contrato.TICKS_POR_CORRIDA
    assert tuple(v0.columns) == contrato.COLUMNAS_OFICIALES


def test_run_id_de_referencia_sigue_el_orden_escenario_externo_semilla_interna(v0):
    """Justifica la fórmula run_id = N·i_escenario + posición de la semilla (sección 1)."""
    corridas = v0.drop_duplicates("run_id")
    indice = corridas["escenario"].map({e: i for i, e in enumerate(ESCENARIOS)})
    assert (corridas["run_id"] == 30 * indice + corridas["semilla"]).all()


def test_adaptador_exige_columnas_de_behaviorspace():
    with pytest.raises(contrato.ContratoError):
        contrato.desde_behaviorspace(pd.DataFrame({"escenario": ["base"]}))


# ---------------------------------------------------------------------------------------
# Semillas comunes y escenarios
# ---------------------------------------------------------------------------------------
def test_50_semillas_comunes_1000_a_1049():
    assert contrato.COMMON_SEEDS == list(range(1000, 1050))
    assert len(contrato.COMMON_SEEDS) == 50
    assert len(set(contrato.COMMON_SEEDS)) == 50


def test_5_escenarios_validos_y_250_corridas_por_version():
    assert contrato.ESCENARIOS_VALIDOS == (
        "base", "parcial", "total-mala", "total-buena", "total-realista",
    )
    assert contrato.CORRIDAS_POR_VERSION == 250


def test_cobertura_oficial_completa_y_incompleta():
    partes = []
    run_id = 1
    for esc in ESCENARIOS:
        for semilla in contrato.COMMON_SEEDS:
            partes.append(_corrida_sintetica("v1", esc, semilla, run_id))
            run_id += 1
    df = pd.concat(partes, ignore_index=True)
    contrato.validar_cobertura_oficial(df, "v1")
    with pytest.raises(contrato.ContratoError):
        contrato.validar_cobertura_oficial(df[df["semilla"] != 1049], "v1")


def test_ticks_de_control_estan_dentro_de_la_corrida():
    assert all(0 <= t < contrato.TICKS_POR_CORRIDA for t in contrato.TICKS_DE_CONTROL)


# ---------------------------------------------------------------------------------------
# Criterio de paridad (TOST de statsmodels, tal como lo exige el contrato)
# ---------------------------------------------------------------------------------------
def test_tost_acepta_muestras_equivalentes_y_rechaza_distintas():
    from statsmodels.stats.weightstats import ttost_ind

    rng = np.random.default_rng(contrato.COMMON_SEEDS[0])
    escala = 100.0
    delta = contrato.TOST_MARGEN_RELATIVO * escala
    a = rng.normal(44.0, 0.8, 50)
    b = rng.normal(44.2, 0.8, 50)
    lejana = rng.normal(60.0, 0.8, 50)
    p_equivalentes, _, _ = ttost_ind(a, b, -delta, delta, usevar="unequal")
    p_distintas, _, _ = ttost_ind(a, lejana, -delta, delta, usevar="unequal")
    assert p_equivalentes < contrato.TOST_ALFA
    assert p_distintas >= contrato.TOST_ALFA


def test_umbrales_del_contrato():
    assert contrato.NMAE_MAXIMO == 0.10
    assert contrato.TOST_ALFA == 0.05
    assert contrato.KS_ALFA == 0.05


# ---------------------------------------------------------------------------------------
# Script de auditoría
# ---------------------------------------------------------------------------------------
def test_auditoria_inventario(resultado):
    assert resultado["corridas_total"] == 150
    assert resultado["corridas_por_escenario"] == {e: 30 for e in ESCENARIOS}
    assert resultado["ticks_por_corrida"] == [121]
    for semillas in resultado["semillas_por_escenario"].values():
        assert semillas == list(range(1, 31))
    assert "resumen_referencia_v0.csv" in resultado["archivos_omitidos"]


def test_auditoria_columnas_extra_y_ausentes(resultado):
    assert set(resultado["columnas_extra_sin_contrato"]) == {"exportar_imagenes?", "erradicaciones_tick"}
    assert set(resultado["columnas_contrato_ausentes"]) == {"version_modelo", "tamano_coalicion_prom"}


def test_auditoria_replicas_no_son_clones(resultado):
    clones = resultado["clones"].set_index("escenario")
    assert not clones["clon_determinista"].any()
    assert (clones["trayectorias_distintas"] == 30).all()


def test_auditoria_tiene_todas_las_filas_de_varianza(resultado, auditoria):
    var = resultado["varianza"]
    esperado = len(ESCENARIOS) * len(auditoria.METRICAS) * len(auditoria.TICKS_AUDITORIA)
    assert len(var) == esperado
    assert (var["std"] >= 0).all()
    assert (var["minimo"] <= var["maximo"]).all()
    assert (var["iqr"] >= 0).all()


def test_auditoria_escribe_csv_y_reporte(tmp_path, auditoria):
    csv = tmp_path / "auditoria.csv"
    md = tmp_path / "auditoria.md"
    codigo = auditoria.main([
        "--directorio", str(REF_DIR), "--salida-csv", str(csv), "--salida-md", str(md),
    ])
    assert codigo == 0
    tabla = pd.read_csv(csv)
    assert tuple(tabla.columns) == auditoria.COLUMNAS_CSV
    assert {"varianza", "colapso", "evidencia", "clones"} <= set(tabla["seccion"])
    assert "## 4. Colapso entre escenarios" in md.read_text(encoding="utf-8")


def test_auditoria_falla_sin_tablas(tmp_path, auditoria):
    with pytest.raises(FileNotFoundError):
        auditoria.cargar_referencia(tmp_path)
