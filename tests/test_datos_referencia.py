"""Verifica que el conjunto de referencia del modelo NetLogo v0 esté completo."""

from pathlib import Path

import pandas as pd

from coca_abm import ESCENARIOS

REF = Path(__file__).resolve().parents[1] / "data" / "referencia" / "referencia_v0_5x30.csv"


def cargar():
    return pd.read_csv(REF, skiprows=6)


def test_150_corridas_de_121_ticks():
    df = cargar()
    assert df["[run number]"].nunique() == 150
    assert df.groupby("[run number]")["[step]"].count().eq(121).all()


def test_30_semillas_por_escenario():
    df = cargar()
    corridas = df.drop_duplicates("[run number]")
    assert set(corridas["escenario"]) == set(ESCENARIOS)
    assert corridas.groupby("escenario")["semilla"].nunique().eq(30).all()
