"""Agente `Armado` (`breed [armados armado]` en NetLogo)."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import mesa
import numpy as np

from coca_abm.economy import probabilidad_desmovilizacion
from coca_abm.environment import SIN_DEPARTAMENTO

if TYPE_CHECKING:
    from coca_abm.agents.campesino import Campesino
    from coca_abm.model import ModeloCoca

_SIN_TABLA = tuple(math.sin(math.radians(g)) for g in range(360))
_COS_TABLA = tuple(math.cos(math.radians(g)) for g in range(360))


class Armado(mesa.Agent):
    """Actor armado ilegal que incrementa presencia ilícita y violencia y puede desmovilizarse."""

    model: ModeloCoca

    def __init__(
        self,
        model: ModeloCoca,
        xcor: float,
        ycor: float,
        fila: int,
        columna: int,
        heading: int = 0,
    ) -> None:
        super().__init__(model)
        self.xcor: float = float(xcor)
        self.ycor: float = float(ycor)
        self.fila: int = int(fila)
        self.columna: int = int(columna)
        self.heading: int = int(heading) % 360

        self._cache_parches_r2: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
        self._campesinos_r5: list[Campesino] = []
        self._epoca_r5: int = -1

    def mover_y_difundir(self, giro: int | None = None) -> None:
        """Gira, intenta avanzar 1 parche y eleva violencia y presencia ilícita en radio 2."""
        delta_giro = int(self.rng.integers(0, 360)) if giro is None else giro
        self.heading = (self.heading + delta_giro) % 360
        nx, ny = self.model.envolver_coordenadas(
            self.xcor + _SIN_TABLA[self.heading],
            self.ycor + _COS_TABLA[self.heading],
        )
        nf, nc = self.model.coordenadas_a_celda(nx, ny)
        # En legacy todos los parches tienen SIN_DEPARTAMENTO (E01) -> equivale a `back 1`
        if int(self.model.entorno.departamento[nf, nc]) != SIN_DEPARTAMENTO:
            self.xcor, self.ycor = nx, ny
            self.fila, self.columna = nf, nc
            self._cache_parches_r2 = None
            self._epoca_r5 = -1

        if self._cache_parches_r2 is None:
            self._cache_parches_r2 = self.model.parches_en_radio(self.xcor, self.ycor, 2.0)

        filas, cols, mults = self._cache_parches_r2
        n_parches = len(filas)
        if n_parches == 0:
            return
        ent = self.model.entorno
        ent.presencia_ilicita[filas, cols] = np.minimum(
            1.0, ent.presencia_ilicita[filas, cols] + 0.05
        )
        ruido = self.rng.normal(0.0, self.model.params_efectivos.violencia_sd, size=n_parches)
        ent.violencia[filas, cols] = np.minimum(
            1.0, ent.violencia[filas, cols] + 0.1 * mults + ruido
        )

    def reforzar_parche_actual(self) -> None:
        """Segundo bloque de `armados` en `go` (líneas 351–354): refuerzo en `patch-here`."""
        ent = self.model.entorno
        f, c = self.fila, self.columna
        if not bool(ent.dentro[f, c]):
            return
        p_val = float(ent.presencia_ilicita[f, c]) + 0.05
        ent.presencia_ilicita[f, c] = min(p_val, 1.0)
        v_val = float(ent.violencia[f, c]) + 0.1
        ent.violencia[f, c] = min(v_val, 1.0)

    def intentar_desmovilizar(
        self, coca_ilicita_actual: float, u_desmov: float | None = None
    ) -> bool:
        """Evalúa si el armado se desmoviliza en el tick actual (`ERR-12`)."""
        if self.model.modo == "v2" and not bool(
            self.model.entorno.legalizado[self.fila, self.columna]
        ):
            return False
        if self._epoca_r5 != self.model.epoca_campesinos:
            self._campesinos_r5 = self.model.campesinos_en_radio(self.xcor, self.ycor, 5.0)
            self._epoca_r5 = self.model.epoca_campesinos

        cercanos = self._campesinos_r5
        if cercanos:
            legitimidad_local = sum(c.confianza for c in cercanos) / len(cercanos)
        elif self.model.modo == "v2":
            legitimidad_local = self.model.legitimidad_prom
        else:
            legitimidad_local = self.model.params_efectivos.legitimidad

        techo = (
            float(self.model.num_parches_territorio)
            if self.model.modo == "v2"
            else 300.0
        )
        prob = probabilidad_desmovilizacion(
            coca_ilicita_actual=coca_ilicita_actual,
            legitimidad_local=legitimidad_local,
            modo=self.model.modo,
            coca_ilicita_max=techo,
        )
        sorteo = float(self.rng.random()) if u_desmov is None else u_desmov
        return sorteo < prob
