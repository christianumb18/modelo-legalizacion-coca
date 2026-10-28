"""Evidencia automatizada de las erratas de v0 (docs/ERRATA_tesis.md).

Estas pruebas NO validan el modelo corregido: fijan el comportamiento defectuoso de v0 para
que cada afirmación de la errata sea verificable y para detectar si alguien cambia v0 por
accidente. `netlogo/Legalizacion_Coca_Colombia_v0.nlogo` y `data/referencia/` son de solo
lectura. Cuando exista v1, las pruebas de corrección (ver columna "Prueba de corrección" de
cada ficha) se escriben aparte y estas siguen describiendo v0.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import numpy as np
import pytest

from coca_abm import ESCENARIOS

RAIZ = Path(__file__).resolve().parents[1]
NLOGO = RAIZ / "netlogo" / "Legalizacion_Coca_Colombia_v0.nlogo"
REF_DIR = RAIZ / "data" / "referencia"
TOTALES = ("total-mala", "total-buena", "total-realista")


# ---------------------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------------------
def _codigo() -> str:
    """Código NetLogo sin comentarios ni la sección de interfaz."""
    texto = NLOGO.read_text(encoding="utf-8").split("@#$#@#$#@")[0]
    return "\n".join(re.sub(r";.*", "", linea) for linea in texto.splitlines())


def _procedimiento(nombre: str) -> str:
    patron = rf"^to {re.escape(nombre)}(?=[ \t\[]|$).*?^end\b"
    m = re.search(patron, _codigo(), re.DOTALL | re.MULTILINE)
    assert m, f"No existe el procedimiento {nombre}"
    return m.group(0)


def _veces(texto: str, patron: str) -> int:
    return len(re.findall(patron, texto))


@pytest.fixture(scope="module")
def datos():
    ruta = RAIZ / "scripts" / "auditar_referencia.py"
    spec = importlib.util.spec_from_file_location("auditar_referencia", ruta)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules["auditar_referencia"] = modulo
    spec.loader.exec_module(modulo)
    return modulo.auditar(REF_DIR)["df"]


def _serie(df, escenario, metrica, tick):
    sub = df[(df["escenario"] == escenario) & (df["tick"] == tick)]
    return sub.sort_values("semilla")[metrica].to_numpy(dtype=float)


# ---------------------------------------------------------------------------------------
# Evidencia estática: lectura del código v0
# ---------------------------------------------------------------------------------------
def test_err01_departamento_se_borra_despues_de_cargar_el_gis():
    setup = _procedimiento("setup")
    assert setup.index("setup-gis") < setup.index("setup-patches")
    assert _veces(_procedimiento("setup-patches"), r'set departamento ""') == 1


def test_err02_rama_del_tick_100_esta_dentro_de_activar_legalizacion():
    assert "ticks = 100" in _procedimiento("activar-legalizacion")
    go = _procedimiento("go")
    assert "ticks = 100" not in go
    assert _veces(_codigo(), r"activar-legalizacion\b") == 2  # llamada en go + definición
    assert re.search(r"if ticks = inicio_legalizacion and escenario != \"base\"\s*\[\s*activar-legalizacion", go)


def test_err02_total_realista_recibe_el_mismo_cumplimiento_que_total_buena():
    cuerpo = _procedimiento("activar-legalizacion")
    assert 'ifelse escenario = "total-buena" or escenario = "total-realista"' in cuerpo


def test_err03_cooperacion_forzada_e_indicador_tautologico():
    assert re.search(
        r'if legalizacion and \[legalizado\] of patch-here \[ set estado "coca_legal"',
        _procedimiento("decidir-cultivo"),
    )
    assert "stock_coca > 0.7 and not legalizado" in _procedimiento("actualizar-indicadores")
    assert "ask patches [ set legalizado true ]" in _procedimiento("activar-legalizacion")


def test_err04_ningun_procedimiento_de_agentes_modifica_los_stocks():
    for nombre in ("cosechar-y-mover", "erradicacion-y-subsidios", "decidir-cultivo", "jugar-dilema"):
        assert "set stock_coca" not in _procedimiento(nombre)
        assert "set stock_cacao" not in _procedimiento(nombre)


def test_err04_total_coca_area_se_define_de_dos_formas():
    assert "set total_coca_area count patches with [stock_coca > 0.7]" in _procedimiento("actualizar-indicadores")
    assert "set total_coca_area sum [stock_coca] of patches" in _procedimiento("go")


def test_err05_go_ejecuta_dos_veces_el_ciclo_del_campesino_y_decae_violencia_tres_veces():
    go = _procedimiento("go")
    assert _veces(go, r"cosechar-y-mover") == 2
    assert _veces(go, r"jugar-dilema") == 2
    assert _veces(go, r"violencia_level \* 0\.95") == 3


def test_err06_estado_anterior_nunca_se_actualiza_y_el_acumulado_esta_dentro_del_bucle():
    assert _veces(_codigo(), r"set estado_anterior") == 1
    assert "set estado_anterior \"cacao\"" in _procedimiento("setup-agentes")
    go = _procedimiento("go")
    bucle = go[go.index("ask campesinos ["):]
    primer_bucle = bucle[: bucle.index("]\n  ask armados")]
    assert "set transiciones_acumuladas transiciones_acumuladas + transiciones_tick" in primer_bucle


def test_err07_formar_coaliciones_nunca_se_invoca_y_termina_en_cero():
    assert _veces(_codigo(), r"formar-coaliciones") == 1  # solo la definición
    cuerpo = _procedimiento("formar-coaliciones").strip().splitlines()
    assert cuerpo[-2].strip() == "set tamano_coalicion_promedio 0"
    assert _veces(_codigo(), r"coalicion_id [>=]") >= 1
    for palabra in ("shapley", "nucleo", "núcleo"):
        assert palabra not in _codigo().lower()


def test_err08_confianza_solo_se_asigna_en_setup_y_evaluar_politica_no_se_llama():
    assert _veces(_codigo(), r"set confianza") == 1
    assert "set confianza legitimidad" in _procedimiento("setup-agentes")
    assert _veces(_codigo(), r"evaluar-politica") == 1


def test_err09_subsidios_sin_condicion_de_legalizacion_y_pasta_sin_dividir_por_capacidad():
    graviedad = _procedimiento("calcular-grievance")
    linea = next(l for l in graviedad.splitlines() if "set subsidios" in l)
    assert "scale_factor" in linea and "legalizacion" not in linea and "legalizado" not in linea
    assert "- (costo_procesamiento * stock_coca)" in graviedad
    assert _veces(_procedimiento("jugar-dilema"), r"scale_factor") >= 4


def test_err10_q_learning_global_sin_exploracion_y_con_variables_muertas():
    decidir = _procedimiento("decidir-cultivo")
    assert "weights-cacao" in decidir and "weights-coca" in decidir
    assert "q-cacao" in decidir and "q-coca" in decidir  # solo como nombres de variables locales
    assert "set weights-cacao matrix:plus" in decidir
    assert "max list (min list v 100) -100" in decidir
    assert "random" not in decidir  # sin exploración epsilon-greedy
    assert "set q-cacao" in _procedimiento("cosechar-y-mover")  # el Q individual no decide nada


def test_err11_setup_reescribe_los_sliders_y_la_sensibilidad_reinicia_los_parametros():
    setup = _procedimiento("setup")
    for sentencia in ("set cumplimiento 0.85", "set legitimidad 0.30", "set prob_eradication 0.08",
                      "set vision 3", "set inicio_legalizacion 24", "set objetivo_coca 253"):
        assert sentencia in setup
    assert "random-seed semilla" in setup  # C03: ya no es 42
    sens = _procedimiento("analizar-sensibilidad")
    assert "random-seed new-seed" in sens and re.search(r"^\s*setup\s*$", sens, re.MULTILINE)


def test_err12_desmovilizacion_convierte_en_policias_con_probabilidad_sin_acotar():
    cuerpo = _procedimiento("desmovilizacion-armados")
    assert "set breed policias" in cuerpo
    assert "let coca_ilicita_max 300" in cuerpo
    assert "0.002 + (0.018 * (1 - coca_ilicita_actual / coca_ilicita_max))" in cuerpo
    assert "max" not in cuerpo.replace("coca_ilicita_max", "")  # nada la acota por debajo de 0


def test_err13_el_choque_de_violencia_resta_riqueza_por_diez_por_escala():
    assert "riqueza - (riqueza * 0.1 * scale_factor)" in _procedimiento("go")


def test_err14_la_erradicacion_ignora_prob_eradication_y_los_policias_no_se_mueven():
    erradicacion = _procedimiento("erradicacion-y-subsidios")
    assert "prob_eradication" not in erradicacion
    assert "prob_eradication" in _procedimiento("calcular-riesgo")
    assert not re.search(r"\b(fd|rt|lt|move-to|setxy)\b", erradicacion)
    assert _veces(_procedimiento("go"), r"ask policias") == 0


# ---------------------------------------------------------------------------------------
# Evidencia numérica: las 150 corridas de data/referencia/
# ---------------------------------------------------------------------------------------
def test_err01_err04_base_y_parcial_tienen_la_misma_coca_semilla_a_semilla(datos):
    """Si parcial legalizara Nariño y Cauca, su coca ilícita diferiría de base."""
    for tick in (24, 60, 120):
        assert np.array_equal(_serie(datos, "base", "coca_ilicita", tick),
                              _serie(datos, "parcial", "coca_ilicita", tick))
        assert np.array_equal(_serie(datos, "base", "coca_legal", tick),
                              _serie(datos, "parcial", "coca_legal", tick))


def test_err02_total_buena_y_total_realista_son_identicas_semilla_a_semilla(datos):
    columnas = ["coca_ilicita", "coca_legal", "coca_total", "porc_coop", "legitimidad_prom",
                "grievance_prom", "armados_activos", "riqueza_prom", "transiciones_acum",
                "violencia_prom", "presencia_ilicita_prom", "erradicaciones_tick"]
    a = datos[datos["escenario"] == "total-buena"].sort_values(["semilla", "tick"])[columnas]
    b = datos[datos["escenario"] == "total-realista"].sort_values(["semilla", "tick"])[columnas]
    assert np.array_equal(a.to_numpy(), b.to_numpy())


def test_err02_total_mala_solo_difiere_en_agravio_y_riqueza(datos):
    mala = datos[datos["escenario"] == "total-mala"].sort_values(["semilla", "tick"])
    buena = datos[datos["escenario"] == "total-buena"].sort_values(["semilla", "tick"])
    iguales = ["coca_ilicita", "coca_legal", "coca_total", "porc_coop", "legitimidad_prom",
               "armados_activos", "transiciones_acum", "violencia_prom", "presencia_ilicita_prom"]
    assert np.array_equal(mala[iguales].to_numpy(), buena[iguales].to_numpy())
    assert not np.array_equal(mala["grievance_prom"].to_numpy(), buena["grievance_prom"].to_numpy())
    assert not np.array_equal(mala["riqueza_prom"].to_numpy(), buena["riqueza_prom"].to_numpy())


def test_err03_en_los_totales_la_coca_ilicita_es_cero_y_la_cooperacion_100_desde_el_tick_25(datos):
    for esc in TOTALES:
        for tick in range(25, 121):
            assert (_serie(datos, esc, "coca_ilicita", tick) == 0).all()
            assert (_serie(datos, esc, "porc_coop", tick) == 100).all()
        assert _serie(datos, esc, "coca_ilicita", 23).mean() > 1900  # antes de legalizar no era 0
        assert _serie(datos, esc, "porc_coop", 23).mean() < 50


def test_err04_la_coca_satura_en_2500_parcelas_y_coca_total_es_suma_de_stocks(datos):
    for esc in ("base", "parcial"):
        t120 = _serie(datos, esc, "coca_ilicita", 120)
        assert t120.min() >= 2499 and t120.max() <= 2500
    coca_total = _serie(datos, "base", "coca_total", 120)
    assert coca_total.min() > 1e5  # no son parcelas (máximo 2.500): es la suma de stocks (E19)
    assert _serie(datos, "base", "coca_total", 0).max() == 0


def test_err04_la_coca_de_cada_semilla_es_la_misma_en_todos_los_escenarios_hasta_el_tick_24(datos):
    for tick in range(25):
        referencia = _serie(datos, "base", "coca_ilicita", tick)
        for esc in ESCENARIOS:
            assert np.array_equal(_serie(datos, esc, "coca_ilicita", tick), referencia)


def test_err06_transiciones_acumuladas_siempre_cero(datos):
    assert (datos["transiciones_acum"] == 0).all()


def test_err08_la_legitimidad_es_constante_en_0_3(datos):
    assert np.allclose(datos["legitimidad_prom"], 0.3, atol=1e-12)


def test_err09_el_agravio_y_la_riqueza_tienen_escalas_incoherentes(datos):
    assert _serie(datos, "base", "grievance_prom", 120).mean() < 0           # subsidios en "base"
    assert _serie(datos, "total-buena", "grievance_prom", 120).mean() > 1e6
    assert _serie(datos, "base", "riqueza_prom", 120).mean() > 1e9
    assert _serie(datos, "total-buena", "riqueza_prom", 120).mean() < -1e9  # E18


def test_err09_subsidio_de_un_campesino_en_base_es_620500():
    """(1000+800+500+2000+3000) × cumplimiento 0,85 × scale_factor 100, también sin legalización."""
    assert (1000 + 800 + 500 + 2000 + 3000) * 0.85 * 100 == pytest.approx(620_500)


def test_err12_en_base_y_parcial_la_probabilidad_de_desmovilizar_es_negativa(datos):
    legitimidad = 0.30
    for coca in (2055.7667, 2499.9):
        prob = 0.002 + 0.018 * (1 - coca / 300) + 0.01 * (1 - legitimidad)
        assert prob < 0
    for esc in ("base", "parcial"):
        for tick in (24, 60, 100, 120):
            assert (_serie(datos, esc, "armados_activos", tick) == 500).all()


def test_err12_en_los_totales_los_armados_siguen_500_por_0_973_elevado_a_96(datos):
    """prob = 0,002 + 0,018 + 0,007 = 0,027 durante los 96 ticks con legalización activa."""
    esperado = 500 * (1 - 0.027) ** 96
    final = _serie(datos, "total-buena", "armados_activos", 120)
    assert esperado == pytest.approx(36.1, abs=0.1)
    assert final.mean() == pytest.approx(esperado, abs=2.5)  # 3 errores estándar (sd≈4,9, n=30)
    assert (_serie(datos, "total-buena", "armados_activos", 24) == 500).all()


def test_err14_los_policias_erradican_casi_el_maximo_posible_por_tick(datos):
    """Con 69 policías, el techo es 69 erradicaciones por tick; sin prob_eradication se acercan."""
    sub = datos[(datos["escenario"] == "base") & (datos["tick"] >= 40)]
    assert sub["erradicaciones_tick"].max() <= 69
    assert sub["erradicaciones_tick"].mean() > 55
