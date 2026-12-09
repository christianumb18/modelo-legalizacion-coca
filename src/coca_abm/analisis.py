"""Diseño experimental en lote, barridos de política y sensibilidad global de Morris (`v2`).

Reemplaza el procedimiento inoperante `analizar-sensibilidad` de NetLogo (`E15` / `ERR-11`)
con herramientas reproducibles sobre `ModeloCoca(..., modo="v2")`:

1. **Lote experimental (`correr_lote_v2`, `resumir_trayectorias`, `resumir_tick`):** ejecuta
   múltiples semillas de `COMMON_SEEDS` sobre los cinco escenarios, valida cada corrida contra
   `coca_abm.contrato` y calcula medias e intervalos de confianza del 95 % (`t` de Student).
2. **Sensibilidad global de Morris (`SALib`):** evalúa siete parámetros clave (política PNIS,
   erradicación, legitimidad inicial, sensibilidad de confianza, abandono de coca y parámetros
   cooperativos de Shapley `alfa_coop` y `beta`) mediante trayectorias con números aleatorios
   comunes por trayectoria (CRN), reportando `mu`, `mu_star`, `mu_star_conf` (IC 95 %) y `sigma`.
3. **Barridos univariados de política (`correr_barrido_parametro`):** explora explícitamente
   `cumplimiento` y `prob_erradicacion` (`ERR-11`) con intervalos de confianza del 95 %.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from typing import Any

import numpy as np
import pandas as pd
from SALib.analyze import morris as morris_analyze
from SALib.sample import morris as morris_sample
from scipy import stats

from coca_abm import contrato
from coca_abm.config import ESCENARIOS, Parametros
from coca_abm.cooperative import GestorCoalicionesShapley, ParametrosShapley
from coca_abm.environment import Departamentos, cargar_departamentos_netlogo
from coca_abm.model import ModeloCoca

INDICADORES_LOTE: tuple[str, ...] = (
    "coca_ilicita",
    "coca_legal",
    "coca_total",
    "porc_coop",
    "legitimidad_prom",
    "grievance_prom",
    "armados_activos",
    "riqueza_prom",
    "transiciones_acum",
    "violencia_prom",
    "presencia_ilicita_prom",
    "tamano_coalicion_prom",
)

INDICADORES_MORRIS: tuple[str, ...] = (
    "coca_ilicita",
    "porc_coop",
    "legitimidad_prom",
    "armados_activos",
    "tamano_coalicion_prom",
)

ETIQUETAS_PARAMETROS_MORRIS: dict[str, str] = {
    "cumplimiento": "Cumplimiento PNIS",
    "prob_erradicacion": "Prob. erradicación",
    "legitimidad": "Legitimidad inicial",
    "sensibilidad_confianza": "Sensibilidad de confianza",
    "tasa_abandono_coca": "Tasa de abandono de coca",
    "alfa_coop": "Pesos cooperativos (α₂ = α₁₀)",
    "beta": "Prima cooperativa B(S) (β)",
}

PROBLEMA_MORRIS_V2: dict[str, Any] = {
    "num_vars": 7,
    "names": [
        "cumplimiento",
        "prob_erradicacion",
        "legitimidad",
        "sensibilidad_confianza",
        "tasa_abandono_coca",
        "alfa_coop",
        "beta",
    ],
    "bounds": [
        [0.40, 1.00],  # cumplimiento estatal PNIS (ticks 24–99 en total-realista)
        [0.02, 0.20],  # prob_erradicacion operativa policial
        [0.15, 0.65],  # legitimidad inicial (cruza el umbral 0.50 de coaliciones)
        [0.01, 0.06],  # velocidad de actualización de confianza institucional
        [0.04, 0.20],  # tasa de abandono de parches sin cultivadores de coca
        [0.00, 0.25],  # pesos cooperativos alfa2 = alfa10 en ParametrosShapley (C25)
        [0.00, 0.30],  # prima por cero desvíos beta en ParametrosShapley (C25)
    ],
}

_DEPTOS_WORKER: Departamentos | None = None


def _init_worker() -> None:
    global _DEPTOS_WORKER
    _DEPTOS_WORKER = cargar_departamentos_netlogo()


def estadisticos_ic95(valores: Sequence[float] | np.ndarray | pd.Series) -> dict[str, float]:
    """Calcula `n`, `media`, `de`, `ic95` (`t` de Student al 95 %), extremos y mediana."""
    arr = np.asarray(valores, dtype=np.float64)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n == 0:
        return {
            "n": 0,
            "media": float("nan"),
            "de": float("nan"),
            "ic95": float("nan"),
            "ic95_inf": float("nan"),
            "ic95_sup": float("nan"),
            "mediana": float("nan"),
        }
    media = float(np.mean(arr))
    mediana = float(np.median(arr))
    if n == 1:
        return {
            "n": 1,
            "media": media,
            "de": 0.0,
            "ic95": 0.0,
            "ic95_inf": media,
            "ic95_sup": media,
            "mediana": mediana,
        }
    de = float(np.std(arr, ddof=1))
    t_crit = float(stats.t.ppf(0.975, df=n - 1))
    ic95 = t_crit * de / math.sqrt(n)
    return {
        "n": n,
        "media": media,
        "de": de,
        "ic95": ic95,
        "ic95_inf": media - ic95,
        "ic95_sup": media + ic95,
        "mediana": mediana,
    }


def _ejecutar_corrida_lote(tarea: tuple[int, str, int, Parametros, bool]) -> pd.DataFrame:
    run_id, escenario, semilla, params_base, validar = tarea
    params = replace(params_base, escenario=escenario, semilla=int(semilla))
    modelo = ModeloCoca(params=params, modo="v2", departamentos=_DEPTOS_WORKER)
    return modelo.ejecutar(run_id=run_id, validar_salida=validar)


def correr_lote_v2(
    semillas: Sequence[int],
    escenarios: Sequence[str] = ESCENARIOS,
    max_workers: int = 1,
    params_base: Parametros | None = None,
    validar_salida: bool = True,
) -> pd.DataFrame:
    """Ejecuta un lote oficial en `modo="v2"` sobre `escenarios x semillas`."""
    base = params_base if params_base is not None else Parametros()
    tareas: list[tuple[int, str, int, Parametros, bool]] = []
    run_id = 1
    for esc in escenarios:
        for sem in semillas:
            tareas.append((run_id, esc, int(sem), base, validar_salida))
            run_id += 1

    if max_workers > 1 and len(tareas) > 1:
        with ProcessPoolExecutor(
            max_workers=min(max_workers, len(tareas)), initializer=_init_worker
        ) as pool:
            partes = list(pool.map(_ejecutar_corrida_lote, tareas))
    else:
        deptos = cargar_departamentos_netlogo()
        partes = []
        for rid, esc, sem, p_base, validar in tareas:
            modelo = ModeloCoca(
                params=replace(p_base, escenario=esc, semilla=sem),
                modo="v2",
                departamentos=deptos,
            )
            partes.append(modelo.ejecutar(run_id=rid, validar_salida=validar))

    return pd.concat(partes, ignore_index=True)


def resumir_trayectorias(
    df: pd.DataFrame,
    indicadores: Sequence[str] = INDICADORES_LOTE,
) -> pd.DataFrame:
    """Resume media, DE e IC 95 % por `(escenario, tick, indicador)`."""
    filas: list[dict[str, Any]] = []
    for (esc, tick), grupo in df.groupby(["escenario", "tick"], sort=False):
        for ind in indicadores:
            est = estadisticos_ic95(grupo[ind])
            filas.append(
                {
                    "escenario": esc,
                    "tick": int(tick),
                    "indicador": ind,
                    **est,
                }
            )
    return pd.DataFrame(filas)


def resumir_tick(
    df: pd.DataFrame,
    tick: int = 120,
    indicadores: Sequence[str] = INDICADORES_LOTE,
) -> pd.DataFrame:
    """Tabla resumen en un tick dado con variación porcentual frente a `base`."""
    sub = df[df["tick"] == tick]
    resumen = resumir_trayectorias(sub, indicadores=indicadores)
    base_medias = (
        resumen[resumen["escenario"] == "base"].set_index("indicador")["media"].to_dict()
    )
    cambios_pct: list[float] = []
    for fila in resumen.itertuples(index=False):
        ref = base_medias.get(fila.indicador, float("nan"))
        if np.isfinite(ref) and abs(ref) > 1e-9:
            cambios_pct.append(100.0 * (fila.media - ref) / abs(ref))
        else:
            cambios_pct.append(float("nan"))
    resumen["cambio_vs_base_pct"] = cambios_pct
    return resumen


# ----------------------------------------------------------------------
# Sensibilidad global de Morris (SALib)
# ----------------------------------------------------------------------
def construir_muestras_morris(
    n_trayectorias: int = 8,
    num_levels: int = 4,
    semilla: int = 2026,
    problema: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any], np.ndarray]:
    """Genera la matriz `X` de diseño de Morris (`n_trayectorias * (k + 1)` puntos)."""
    prob = dict(PROBLEMA_MORRIS_V2 if problema is None else problema)
    x_mat = morris_sample.sample(
        prob,
        N=int(n_trayectorias),
        num_levels=int(num_levels),
        local_optimization=True,
        seed=int(semilla),
    )
    return prob, np.asarray(x_mat, dtype=np.float64)


def _construir_modelo_desde_vector(
    nombres: Sequence[str],
    vector: Sequence[float],
    escenario: str,
    semilla: int,
    params_base: Parametros,
    departamentos: Departamentos | None,
) -> ModeloCoca:
    valores = dict(zip(nombres, (float(v) for v in vector)))
    campos_modelo: dict[str, Any] = {
        "escenario": escenario,
        "semilla": int(semilla),
    }
    for clave in (
        "cumplimiento",
        "prob_erradicacion",
        "legitimidad",
        "sensibilidad_confianza",
        "tasa_abandono_coca",
        "efecto_erradicacion_stock",
        "tasa_reincorporacion_policia",
        "impuesto_legal",
        "umbral_movimiento",
        "epsilon_inicial",
    ):
        if clave in valores:
            campos_modelo[clave] = valores[clave]

    params = replace(params_base, **campos_modelo)
    alfa_base = valores.get("alfa_coop", 0.1)
    p_shapley = ParametrosShapley(
        alfa2=valores.get("alfa2", alfa_base),
        alfa10=valores.get("alfa10", alfa_base),
        beta=valores.get("beta", 0.1),
    )
    return ModeloCoca(
        params=params,
        modo="v2",
        departamentos=departamentos,
        gestor_coaliciones=GestorCoalicionesShapley(p_shapley),
    )


def _evaluar_punto_morris(
    tarea: tuple[int, tuple[str, ...], list[float], str, int, Parametros, tuple[int, ...]]
) -> dict[str, Any]:
    idx, nombres, vector, escenario, semilla, params_base, ticks_eval = tarea
    modelo = _construir_modelo_desde_vector(
        nombres=nombres,
        vector=vector,
        escenario=escenario,
        semilla=semilla,
        params_base=params_base,
        departamentos=_DEPTOS_WORKER,
    )
    df = modelo.ejecutar(run_id=idx + 1, validar_salida=False)
    fila: dict[str, Any] = {
        "muestra_id": idx,
        "semilla": int(semilla),
        "escenario": escenario,
    }
    for nombre, val in zip(nombres, vector):
        fila[nombre] = float(val)
    for t in ticks_eval:
        reg = df[df["tick"] == t].iloc[0]
        for ind in INDICADORES_MORRIS:
            fila[f"{ind}_t{t}"] = float(reg[ind])
    return fila


def evaluar_morris_v2(
    x_mat: np.ndarray,
    problema: Mapping[str, Any] = PROBLEMA_MORRIS_V2,
    escenario: str = "total-realista",
    ticks_eval: Sequence[int] = (99, 120),
    semillas_trayectoria: Sequence[int] | None = None,
    params_base: Parametros | None = None,
    max_workers: int = 1,
) -> pd.DataFrame:
    """Evalúa cada punto de `x_mat` en `modo="v2"` usando CRN por trayectoria."""
    base = params_base if params_base is not None else Parametros()
    nombres = tuple(problema["names"])
    paso_tray = len(nombres) + 1
    semillas_ref = (
        tuple(contrato.COMMON_SEEDS)
        if semillas_trayectoria is None
        else tuple(int(s) for s in semillas_trayectoria)
    )
    ticks_tupla = tuple(int(t) for t in ticks_eval)

    tareas = []
    for idx, vec in enumerate(x_mat):
        tray_id = idx // paso_tray
        sem = semillas_ref[tray_id % len(semillas_ref)]
        tareas.append((idx, nombres, [float(v) for v in vec], escenario, sem, base, ticks_tupla))

    if max_workers > 1 and len(tareas) > 1:
        with ProcessPoolExecutor(
            max_workers=min(max_workers, len(tareas)), initializer=_init_worker
        ) as pool:
            filas = list(pool.map(_evaluar_punto_morris, tareas))
    else:
        deptos = cargar_departamentos_netlogo()
        filas = []
        for idx, noms, vec, esc, sem, p_base, t_eval in tareas:
            modelo = _construir_modelo_desde_vector(
                nombres=noms,
                vector=vec,
                escenario=esc,
                semilla=sem,
                params_base=p_base,
                departamentos=deptos,
            )
            df = modelo.ejecutar(run_id=idx + 1, validar_salida=False)
            fila: dict[str, Any] = {"muestra_id": idx, "semilla": int(sem), "escenario": esc}
            for nombre, val in zip(noms, vec):
                fila[nombre] = float(val)
            for t in t_eval:
                reg = df[df["tick"] == t].iloc[0]
                for ind in INDICADORES_MORRIS:
                    fila[f"{ind}_t{t}"] = float(reg[ind])
            filas.append(fila)

    return pd.DataFrame(filas).sort_values("muestra_id").reset_index(drop=True)


def analizar_morris(
    problema: Mapping[str, Any],
    x_mat: np.ndarray,
    df_evaluaciones: pd.DataFrame,
    ticks_eval: Sequence[int] = (99, 120),
    indicadores: Sequence[str] = INDICADORES_MORRIS,
    num_levels: int = 4,
    num_resamples: int = 500,
    semilla: int = 2026,
) -> pd.DataFrame:
    """Aplica `SALib.analyze.morris.analyze` a cada `(tick, indicador)`."""
    prob = dict(problema)
    filas: list[dict[str, Any]] = []
    for tick in ticks_eval:
        for ind in indicadores:
            col = f"{ind}_t{tick}"
            y_vec = df_evaluaciones[col].to_numpy(dtype=np.float64)
            si = morris_analyze.analyze(
                prob,
                x_mat,
                y_vec,
                num_resamples=int(num_resamples),
                conf_level=0.95,
                num_levels=int(num_levels),
                print_to_console=False,
                seed=int(semilla),
            )
            orden = np.argsort(-np.asarray(si["mu_star"], dtype=np.float64))
            rangos = {int(pos): int(r + 1) for r, pos in enumerate(orden)}
            for j, nombre in enumerate(si["names"]):
                mu = float(si["mu"][j])
                mu_star = float(si["mu_star"][j])
                mu_star_conf = float(si["mu_star_conf"][j])
                sigma = float(si["sigma"][j])
                razon = sigma / mu_star if mu_star > 1e-12 else 0.0
                filas.append(
                    {
                        "tick": int(tick),
                        "indicador": ind,
                        "parametro": str(nombre),
                        "etiqueta": ETIQUETAS_PARAMETROS_MORRIS.get(str(nombre), str(nombre)),
                        "rango_importancia": rangos[j],
                        "mu": mu,
                        "mu_star": mu_star,
                        "mu_star_conf": mu_star_conf,
                        "sigma": sigma,
                        "sigma_sobre_mu_star": razon,
                    }
                )
    return pd.DataFrame(filas)


# ----------------------------------------------------------------------
# Barridos univariados dirigidos (`ERR-11`: cumplimiento y erradicación)
# ----------------------------------------------------------------------
def _evaluar_punto_barrido(
    tarea: tuple[str, float, str, int, Parametros, tuple[int, ...]]
) -> list[dict[str, Any]]:
    parametro, valor, escenario, semilla, params_base, ticks_eval = tarea
    modelo = _construir_modelo_desde_vector(
        nombres=(parametro,),
        vector=(valor,),
        escenario=escenario,
        semilla=semilla,
        params_base=params_base,
        departamentos=_DEPTOS_WORKER,
    )
    df = modelo.ejecutar(run_id=1, validar_salida=False)
    salidas: list[dict[str, Any]] = []
    for t in ticks_eval:
        reg = df[df["tick"] == t].iloc[0]
        fila: dict[str, Any] = {
            "parametro": parametro,
            "valor": float(valor),
            "escenario": escenario,
            "semilla": int(semilla),
            "tick": int(t),
        }
        for ind in INDICADORES_MORRIS:
            fila[ind] = float(reg[ind])
        fila["coca_legal"] = float(reg["coca_legal"])
        fila["riqueza_prom"] = float(reg["riqueza_prom"])
        salidas.append(fila)
    return salidas


def correr_barrido_parametro(
    parametro: str,
    valores: Sequence[float],
    escenarios: Sequence[str],
    semillas: Sequence[int],
    ticks_eval: Sequence[int] = (99, 120),
    params_base: Parametros | None = None,
    max_workers: int = 1,
) -> pd.DataFrame:
    """Ejecuta un barrido 1D de `parametro` devolviendo media e IC 95 % por nivel."""
    base = params_base if params_base is not None else Parametros()
    ticks_tupla = tuple(int(t) for t in ticks_eval)
    tareas = [
        (parametro, float(val), esc, int(sem), base, ticks_tupla)
        for esc in escenarios
        for val in valores
        for sem in semillas
    ]

    filas_crudas: list[dict[str, Any]] = []
    if max_workers > 1 and len(tareas) > 1:
        with ProcessPoolExecutor(
            max_workers=min(max_workers, len(tareas)), initializer=_init_worker
        ) as pool:
            for bloque in pool.map(_evaluar_punto_barrido, tareas):
                filas_crudas.extend(bloque)
    else:
        deptos = cargar_departamentos_netlogo()
        for par, val, esc, sem, p_base, t_eval in tareas:
            modelo = _construir_modelo_desde_vector(
                nombres=(par,),
                vector=(val,),
                escenario=esc,
                semilla=sem,
                params_base=p_base,
                departamentos=deptos,
            )
            df = modelo.ejecutar(run_id=1, validar_salida=False)
            for t in t_eval:
                reg = df[df["tick"] == t].iloc[0]
                fila: dict[str, Any] = {
                    "parametro": par,
                    "valor": float(val),
                    "escenario": esc,
                    "semilla": int(sem),
                    "tick": int(t),
                }
                for ind in INDICADORES_MORRIS:
                    fila[ind] = float(reg[ind])
                fila["coca_legal"] = float(reg["coca_legal"])
                fila["riqueza_prom"] = float(reg["riqueza_prom"])
                filas_crudas.append(fila)

    df_crudo = pd.DataFrame(filas_crudas)
    ind_barrido = (*INDICADORES_MORRIS, "coca_legal", "riqueza_prom")
    resumen: list[dict[str, Any]] = []
    for (par, esc, tick, val), grupo in df_crudo.groupby(
        ["parametro", "escenario", "tick", "valor"], sort=True
    ):
        for ind in ind_barrido:
            est = estadisticos_ic95(grupo[ind])
            resumen.append(
                {
                    "parametro": par,
                    "escenario": esc,
                    "tick": int(tick),
                    "valor": float(val),
                    "indicador": ind,
                    **est,
                }
            )
    return pd.DataFrame(resumen)
