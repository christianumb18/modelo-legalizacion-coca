"""Reglas económicas, de riesgo, crecimiento de cultivos, confianza y dilema individual.

Separa las ecuaciones deterministas del modelo para verificarlas con precisión numérica
(Nivel 1 de `docs/CONTRATO_INTERFAZ.md`) y distinguir entre:
- `"legacy"` (`v0`, errores originales conservados),
- `"v1"` (correcciones de cableado acordadas con NetLogo `v1`),
- `"v2"` (mejoras estructurales: escalas en miles de COP, agravio en `[-1, 1]`, stocks
  acoplados a cultivadores, decaimiento de presencia ilícita, confianza dinámica y
  desmovilización con signo positivo de legitimidad).
"""

from __future__ import annotations

import numpy as np

from coca_abm.config import Parametros
from coca_abm.environment import Entorno

CLAVES_SUBSIDIOS_PNIS = ("AAI", "ATI", "SA", "PPCC", "PPCL")
MESES_POR_SEMESTRE = 6.0


def paso_violencia_base(
    entorno: Entorno,
    violencia_sd: float,
    rng: np.random.Generator,
    modo: str = "v1",
) -> None:
    """Primer decaimiento de violencia del tick; en `v2` atenúa también `presencia_ilicita`."""
    dentro = entorno.dentro
    ruido = rng.normal(0.0, violencia_sd / 5.0, size=int(dentro.sum()))
    entorno.violencia[dentro] = np.clip(entorno.violencia[dentro] * 0.95 + ruido, 0.0, 1.0)
    if modo == "v2":
        # Evita la saturación irreversible en 1.0 cuando los armados se desmovilizan o migran
        entorno.presencia_ilicita[dentro] = np.clip(
            entorno.presencia_ilicita[dentro] * 0.85, 0.0, 1.0
        )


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


def paso_stocks_v2(
    entorno: Entorno,
    conteo_coca: np.ndarray,
    conteo_cacao: np.ndarray,
    tasa_crecimiento: float,
    tasa_abandono_coca: float,
) -> None:
    """Evolución de `stock_coca` y `stock_cacao` acoplada a los agentes en `v2` (`ERR-04`).

    - Donde hay campesinos cultivando coca (`conteo_coca > 0`), el stock crece logísticamente
      con siembra activa y cosecha parcial sostenible.
    - Donde ningún campesino cultiva coca (`conteo_coca == 0`), el cultivo decae por abandono
      y más rápido aún si hay reconversión activa a cacao (`conteo_cacao > 0`).
    """
    dentro = entorno.dentro
    cap = entorno.capacidad[dentro]
    s_coca = entorno.stock_coca[dentro]
    s_cacao = entorno.stock_cacao[dentro]
    n_coca = conteo_coca[dentro]
    n_cacao = conteo_cacao[dentro]

    con_coca = n_coca > 0
    r_coca = tasa_crecimiento * np.minimum(1.0 + 0.25 * np.maximum(n_coca - 1, 0), 2.0)
    crec_coca = (
        s_coca
        + r_coca * s_coca * (1.0 - s_coca / cap)
        + 0.05 * np.minimum(n_coca, 3)
        - 0.02 * s_coca
    )
    perdida_coca = tasa_abandono_coca + np.where(n_cacao > 0, 0.16, 0.0)
    dec_coca = s_coca * np.clip(1.0 - perdida_coca, 0.0, 1.0)
    entorno.stock_coca[dentro] = np.clip(np.where(con_coca, crec_coca, dec_coca), 0.0, cap)

    con_cacao = n_cacao > 0
    r_cacao = tasa_crecimiento * np.minimum(1.0 + 0.25 * np.maximum(n_cacao - 1, 0), 2.0)
    crec_cacao = (
        s_cacao + r_cacao * s_cacao * (1.0 - s_cacao / cap) + 0.25 * np.minimum(n_cacao, 3)
    )
    dec_cacao = s_cacao * 0.96
    entorno.stock_cacao[dentro] = np.clip(np.where(con_cacao, crec_cacao, dec_cacao), 0.0, cap)


def suma_subsidios_base(subsidios_cfg: dict[str, float]) -> float:
    """Suma de las cinco transferencias PNIS activas en `calcular-grievance`."""
    return float(sum(subsidios_cfg[k] for k in CLAVES_SUBSIDIOS_PNIS))


def subsidio_mensual_base_v2(subsidios_cfg: dict[str, float]) -> float:
    """Equivalente mensual en miles de COP del paquete semestral PNIS (`ERR-09`)."""
    return suma_subsidios_base(subsidios_cfg) / MESES_POR_SEMESTRE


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
    modo: str = "v1",
    legalizacion: bool = False,
    economia_alternativa: float = 0.5,
) -> tuple[float, float, float, float]:
    """Evalúa `(ingreso_legal, ingreso_ilicito, subsidios, grievance)` con sorteos explícitos.

    En `"legacy"` y `"v1"` replica exactamente `calcular-grievance` (líneas 447–461).
    En `"v2"` (`ERR-09`, corrige `E10` y `E18`):
    - unifica partidas en miles de COP mensuales (dividiendo por 1.000 los precios expresados
      en COP por kg y normalizando el costo de pasta por `capacidad`),
    - otorga subsidios solo en parches con `legalizacion and legalizado` a campesinos que
      cooperan (`"cacao"` o `"coca_legal"`), sin multiplicar por `escala`,
    - acota `grievance` simétricamente en `[-1, 1]`.
    """
    cap_segura = max(capacidad, 1.0)
    if modo != "v2":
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

    # --- Modo v2 (miles de COP mensuales por hogar) ---
    razon_coca = min(max(stock_coca / cap_segura, 0.0), 1.0)
    razon_cacao = min(max(stock_cacao / cap_segura, 0.0), 1.0)
    econ_alt = min(max(float(economia_alternativa), 0.0), 1.0)

    factor_coca = 0.35 + 0.65 * razon_coca
    factor_cacao = 0.30 + 0.70 * razon_cacao

    ingreso_hoja = factor_coca * float(params.precio_hoja_coca)
    costo_proc_mensual = float(params.costo_procesamiento) / (1000.0 * MESES_POR_SEMESTRE)
    rend_pasta_mensual = 10.3 / MESES_POR_SEMESTRE
    rend_hcl_mensual = 1.03 / MESES_POR_SEMESTRE
    ingreso_pasta = max(
        0.0,
        factor_coca
        * (rend_pasta_mensual * (float(params.precio_pasta_coca) / 1000.0) - costo_proc_mensual),
    )
    ingreso_hcl = (
        max(
            0.0,
            factor_coca * rend_hcl_mensual * (float(params.precio_clorhidrato) / 1000.0)
            - 2.0 * costo_proc_mensual,
        )
        if u_hcl < 0.1
        else 0.0
    )
    retorno_ilicito = (ingreso_pasta + ingreso_hcl) if u_rama < 0.35 else ingreso_hoja
    ingreso_cacao = factor_cacao * float(params.precio_cacao) * (0.25 + 1.35 * econ_alt)

    en_programa = bool(legalizacion and legalizado)
    subsidio_base = (
        subsidio_mensual_base_v2(params.subsidios) * cumplimiento_actual
        if subsidios_precalculados is None
        else subsidios_precalculados
    )
    subsidio_disp = subsidio_base if en_programa else 0.0
    ingreso_coca_regulada = (
        ingreso_hoja * (1.0 - params.impuesto_legal) + 0.40 * ingreso_cacao
        if en_programa
        else 0.0
    )
    mejor_legal_disp = max(ingreso_cacao, ingreso_coca_regulada) + subsidio_disp

    conf_acotada = min(max(float(confianza), 0.0), 1.0)
    grievance = (
        (retorno_ilicito - mejor_legal_disp) / (retorno_ilicito + mejor_legal_disp + 1.0)
    ) * (1.0 - conf_acotada)
    grievance = float(np.clip(grievance, -1.0, 1.0))

    if estado == "cacao":
        return float(ingreso_cacao), 0.0, float(subsidio_disp), grievance
    if en_programa and estado == "coca_legal":
        return float(ingreso_coca_regulada), 0.0, float(subsidio_disp), grievance
    return 0.0, float(retorno_ilicito), 0.0, grievance


def calcular_riesgo(
    presencia_ilicita: float,
    violencia: float,
    aversion_riesgo: float,
    legalizacion: bool,
    legalizado: bool,
    prob_erradicacion: float,
    modo: str = "v1",
    estado: str = "coca_ilicita",
) -> float:
    """Calcula `net_risk`; en `v2` quien cultiva coca ilícita mantiene riesgo en zona legalizada."""
    if modo != "v2":
        if legalizacion and legalizado:
            riesgo_arresto = 0.0
        else:
            riesgo_arresto = prob_erradicacion * (1.0 - presencia_ilicita) + violencia * 0.2
        return float(aversion_riesgo * riesgo_arresto)

    if estado in ("cacao", "coca_legal"):
        return 0.0
    if legalizacion and legalizado:
        # Mayor fiscalización estatal sobre desvíos ilícitos dentro de zonas reguladas
        riesgo_arresto = min(
            1.0, 1.5 * prob_erradicacion * (1.0 - 0.5 * presencia_ilicita) + violencia * 0.15
        )
    else:
        riesgo_arresto = min(
            1.0, prob_erradicacion * (1.0 - presencia_ilicita) + violencia * 0.2
        )
    return float(np.clip(aversion_riesgo * riesgo_arresto, 0.0, 1.0))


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
    En `"v1"` y `"v2"` descuenta únicamente el 10 % (`ERR-13`), y en `"v2"` mantiene
    `grievance` dentro de `[-1, 1]`.
    """
    factor_perdida = 0.1 * escala if modo == "legacy" else 0.10
    nueva_riqueza = max(0.0, riqueza - riqueza * factor_perdida)
    nuevo_gr = grievance + 0.05
    if modo == "v2":
        nuevo_gr = min(1.0, nuevo_gr)
    return float(nueva_riqueza), float(nuevo_gr)


def actualizar_confianza_v2(
    confianza: float,
    estado: str,
    legalizacion: bool,
    legalizado: bool,
    cumplimiento_actual: float,
    violencia: float,
    sensibilidad_confianza: float,
    erradicado_sin_programa: bool = False,
    bono_retroactivo: float = 0.0,
) -> float:
    """Actualiza `confianza` en `[0, 1]` para `v2` (`ERR-08`, corrige `E02`).

    Usa relajación gradual hacia un nivel objetivo endógeno determinado por el cumplimiento
    estatal efectivo (`cumplimiento_actual`), la participación cooperativa y la seguridad local,
    con penalización puntual por erradicación forzosa sin programa y prima de credibilidad ante
    pagos retroactivos.
    """
    viol = min(max(float(violencia), 0.0), 1.0)
    if legalizacion and legalizado:
        es_coop = estado in ("cacao", "coca_legal")
        meta = float(
            np.clip(
                1.30 * cumplimiento_actual - 0.52 - 0.12 * viol - (0.0 if es_coop else 0.06),
                0.05,
                0.95,
            )
        )
        tasa = min(1.0, sensibilidad_confianza * (1.4 if es_coop else 0.6))
    else:
        meta = float(np.clip(0.28 - 0.12 * viol, 0.05, 0.50))
        tasa = min(1.0, sensibilidad_confianza * 0.45)

    nueva = confianza + tasa * (meta - confianza) + bono_retroactivo
    if erradicado_sin_programa:
        nueva -= 0.04
    return float(np.clip(nueva, 0.0, 1.0))


def probabilidad_desmovilizacion(
    coca_ilicita_actual: float,
    legitimidad_local: float,
    modo: str = "v1",
    coca_ilicita_max: float = 300.0,
) -> float:
    """Probabilidad de desmovilización de un armado (`desmovilizacion-armados`, líneas 375–381).

    - En `"legacy"` puede ser negativa cuando `coca_ilicita_actual > 450` (E20).
    - En `"v1"` se acota a `[0, 1]` conservando `coca_ilicita_max = 300` (`ERR-12`).
    - En `"v2"` usa el techo territorial efectivo (`coca_ilicita_max = 636` parches de Colombia)
      y corrige el signo de la legitimidad local (`+ 0.015 * legitimidad_local`), de modo que
      mayor legitimidad institucional incrementa la desmovilización.
    """
    if modo == "v2":
        techo = max(float(coca_ilicita_max), 1.0)
        prob = (
            0.002
            + 0.018 * (1.0 - coca_ilicita_actual / techo)
            + 0.015 * legitimidad_local
        )
        return float(np.clip(prob, 0.0, 1.0))

    prob = (
        0.002
        + 0.018 * (1.0 - coca_ilicita_actual / coca_ilicita_max)
        + 0.01 * (1.0 - legitimidad_local)
    )
    if modo != "legacy":
        prob = float(np.clip(prob, 0.0, 1.0))
    return float(prob)
