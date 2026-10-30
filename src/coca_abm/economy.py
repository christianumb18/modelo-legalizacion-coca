"""Reglas económicas, de riesgo, crecimiento logístico y dilema individual.

Separa las ecuaciones deterministas de `netlogo/Legalizacion_Coca_Colombia_v0.nlogo` para
verificarlas con precisión numérica (Nivel 1 de `docs/CONTRATO_INTERFAZ.md`) y distinguir
entre el modo `"legacy"` (`v0`) y las correcciones de cableado acordadas en `"v1"`.
"""

from __future__ import annotations

import numpy as np

from coca_abm.config import Parametros
from coca_abm.environment import Entorno

CLAVES_SUBSIDIOS_PNIS = ("AAI", "ATI", "SA", "PPCC", "PPCL")


def paso_violencia_base(
    entorno: Entorno,
    violencia_sd: float,
    rng: np.random.Generator,
) -> None:
    """Primer decaimiento de violencia del tick: `clip(0.95 * v + N(0, sd / 5), 0, 1)`."""
    dentro = entorno.dentro
    ruido = rng.normal(0.0, violencia_sd / 5.0, size=int(dentro.sum()))
    entorno.violencia[dentro] = np.clip(entorno.violencia[dentro] * 0.95 + ruido, 0.0, 1.0)


def crecimiento_logistico(stock: float | np.ndarray, tasa: float, capacidad: float | np.ndarray):
    """Un paso logístico `min(K, S + r * S * (1 - S / K))` (`go`, líneas 312–315)."""
    nuevo = stock + tasa * stock * (1.0 - stock / capacidad)
    return np.minimum(capacidad, nuevo)


def paso_crecimiento_logistico(
    entorno: Entorno,
    tasa_crecimiento: float,
    modo: str = "v1",
) -> None:
    """Actualiza `stock_coca` y `stock_cacao` sobre el territorio; en `legacy` conserva E07."""
    dentro = entorno.dentro
    cap = entorno.capacidad[dentro]
    entorno.stock_coca[dentro] = crecimiento_logistico(
        entorno.stock_coca[dentro], tasa_crecimiento, cap
    )
    entorno.stock_cacao[dentro] = crecimiento_logistico(
        entorno.stock_cacao[dentro], tasa_crecimiento, cap
    )
    if modo == "legacy":
        # E07: dos decaimientos adicionales por 0.95 en `go` (líneas 316–318)
        v = np.minimum(1.0, entorno.violencia[dentro] * 0.95)
        entorno.violencia[dentro] = np.minimum(1.0, v * 0.95)


def suma_subsidios_base(subsidios_cfg: dict[str, float]) -> float:
    """Suma de las cinco transferencias PNIS activas en `calcular-grievance`."""
    return float(sum(subsidios_cfg[k] for k in CLAVES_SUBSIDIOS_PNIS))


def calcular_ingresos_y_agravio(
    stock_coca: float,
    stock_cacao: float,
    capacidad: float,
    legalizado: bool,
    estado: str,
    confianza: float,
    cumplimiento_actual: float,
    params: Parametros,
    u_hcl: float,
    u_rama: float,
    subsidios_precalculados: float | None = None,
) -> tuple[float, float, float, float]:
    """Replica `calcular-grievance` (líneas 447–461) con sorteos uniformes explícitos.

    Recibe `u_hcl` y `u_rama` en `[0, 1)` para permitir pruebas deterministas exactas.
    Devuelve `(ingreso_legal, ingreso_ilicito, subsidios, grievance)`.
    """
    cap_segura = max(capacidad, 1.0)
    ingreso_coca = stock_coca * params.precio_hoja_coca / capacidad
    ingreso_pasta = (
        stock_coca * 10.3 * params.precio_pasta_coca / cap_segura
        - params.costo_procesamiento * stock_coca
    )
    ingreso_hcl = (
        (stock_coca * 1.03 * params.precio_clorhidrato / cap_segura)
        - (params.costo_procesamiento * 2.0)
        if u_hcl < 0.1
        else 0.0
    )
    ingreso_ilicito = (ingreso_pasta + ingreso_hcl) if u_rama < 0.35 else ingreso_coca
    ingreso_legal = stock_cacao * params.precio_cacao / cap_segura
    subsidios = (
        (suma_subsidios_base(params.subsidios) * cumplimiento_actual * params.escala)
        if subsidios_precalculados is None
        else subsidios_precalculados
    )

    if legalizado and estado == "coca_legal":
        ingreso_legal = ingreso_legal + ingreso_ilicito * (1.0 - params.impuesto_legal)
        ingreso_ilicito = 0.0

    grievance = (
        ((ingreso_ilicito - (ingreso_legal + subsidios)) / (ingreso_ilicito + 1.0))
        * (1.0 - confianza)
    )
    return ingreso_legal, ingreso_ilicito, subsidios, grievance


def calcular_riesgo(
    presencia_ilicita: float,
    violencia: float,
    aversion_riesgo: float,
    legalizacion: bool,
    legalizado: bool,
    prob_erradicacion: float,
) -> float:
    """Replica `calcular-riesgo` (líneas 463–468)."""
    if legalizacion and legalizado:
        riesgo_arresto = 0.0
    else:
        riesgo_arresto = prob_erradicacion * (1.0 - presencia_ilicita) + violencia * 0.2
    return float(aversion_riesgo * riesgo_arresto)


def calcular_pago_dilema(
    es_cooperador: bool,
    num_c: int,
    num_d: int,
    ingreso_legal: float,
    subsidios: float,
    ingreso_ilicito: float,
    escala: float,
) -> float:
    """Rama sin coalición de `jugar-dilema` (líneas 488–492)."""
    if es_cooperador:
        return float(num_c * (ingreso_legal + subsidios) * escala)
    return float(
        num_c * ingreso_ilicito * escala + num_d * (ingreso_ilicito * 0.5) * escala
    )


def aplicar_choque_violencia(
    riqueza: float,
    grievance: float,
    escala: float,
    modo: str = "v1",
) -> tuple[float, float]:
    """Choque sobre campesinos en parches con `violencia > 0.7` (`go`, líneas 356–359).

    En `"legacy"` multiplica la pérdida por `escala` (E09, anulando la riqueza).
    En `"v1"` descuenta únicamente el 10 % (`ERR-13`).
    """
    factor_perdida = 0.1 * escala if modo == "legacy" else 0.10
    nueva_riqueza = max(0.0, riqueza - riqueza * factor_perdida)
    return float(nueva_riqueza), float(grievance + 0.05)


def probabilidad_desmovilizacion(
    coca_ilicita_actual: float,
    legitimidad_local: float,
    modo: str = "v1",
    coca_ilicita_max: float = 300.0,
) -> float:
    """Probabilidad de desmovilización de un armado (`desmovilizacion-armados`, líneas 375–381).

    En `"legacy"` puede ser negativa cuando `coca_ilicita_actual > 300` (E20).
    En `"v1"` se acota a `[0, 1]` conservando `coca_ilicita_max = 300` (`ERR-12`).
    """
    prob = (
        0.002
        + 0.018 * (1.0 - coca_ilicita_actual / coca_ilicita_max)
        + 0.01 * (1.0 - legitimidad_local)
    )
    if modo != "legacy":
        prob = float(np.clip(prob, 0.0, 1.0))
    return float(prob)
