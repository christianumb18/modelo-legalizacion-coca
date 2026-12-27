"""Políticas y eventos por escenario (`base`, `parcial`, `total-*`).

Implementa `activar-legalizacion` (tick `inicio_legalizacion`) y los eventos diferidos por tick
de `go` distinguiendo el comportamiento original `"legacy"` (`v0`, con E01 y E04) del cableado
corregido en `"v1"` (`ERR-01` y `ERR-02`).
"""

from __future__ import annotations

from collections.abc import Sequence

from coca_abm.config import ESCENARIOS
from coca_abm.environment import DEPARTAMENTOS_PARCIAL, Entorno


def activar_legalizacion(
    entorno: Entorno,
    escenario: str,
    cumplimiento_actual: float,
    modo: str = "v1",
    departamentos_parcial: Sequence[str] = DEPARTAMENTOS_PARCIAL,
) -> float:
    """Marca parches legalizados y devuelve el nuevo `cumplimiento_actual` (`activar-legalizacion`).

    - En `parcial`, delega en `entorno.legalizar(*departamentos_parcial)` (por defecto Nariño y
      Cauca: 0 parches en `legacy` por E01; 36 parches en `v1` y `v2`).
    - En `total-*`, legaliza todo el territorio (`entorno.dentro`: 2.500 parches en `legacy`
      y 636 parches de Colombia en `v1`).
    - En `total-realista`, `legacy` sube `cumplimiento` a 1.0 desde el tick 24 (E04), mientras
      que `v1` conserva el valor base (0.85) hasta el tick 100 (`ERR-02`).
    """
    if escenario not in ESCENARIOS:
        raise ValueError(f"Escenario desconocido: {escenario!r}. Use uno de {ESCENARIOS}.")
    if escenario == "base":
        return float(cumplimiento_actual)

    if escenario == "parcial":
        entorno.legalizar(*departamentos_parcial)
    else:
        entorno.legalizado[entorno.dentro] = True

    if escenario == "total-buena":
        return 1.0
    if escenario == "total-mala":
        return 0.60
    if escenario == "total-realista":
        return 1.0 if modo == "legacy" else float(cumplimiento_actual)
    return float(cumplimiento_actual)


def actualizar_eventos_escenario(
    escenario: str,
    ticks: int,
    cumplimiento_actual: float,
    modo: str = "v1",
) -> tuple[float, bool]:
    """Evalúa eventos diferidos dentro de `go` (devuelve `(cumplimiento_actual, pago_atrasado)`).

    En `"v1"` activa el aumento a `cumplimiento = 1.0` cuando `escenario == "total-realista"`
    y `ticks == 100` (`ERR-02`). En `"legacy"` esa condición era inalcanzable (E04).
    """
    if modo != "legacy" and escenario == "total-realista" and ticks == 100:
        return 1.0, True
    return float(cumplimiento_actual), False
