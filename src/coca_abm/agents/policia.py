"""Agente `Policia` (`breed [policias policia]` en NetLogo)."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import mesa

from coca_abm.environment import SIN_DEPARTAMENTO

if TYPE_CHECKING:
    from coca_abm.agents.campesino import Campesino
    from coca_abm.model import ModeloCoca

_SIN_TABLA = tuple(math.sin(math.radians(g)) for g in range(360))
_COS_TABLA = tuple(math.cos(math.radians(g)) for g in range(360))


class Policia(mesa.Agent):
    """Agente estatal que patrulla (`v2`) y erradica cultivos ilícitos en radio 2."""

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
        self._vecinos_r2: list[Campesino] = []
        self._epoca_r2: int = -1

    def patrullar(self, giro: int | None = None) -> None:
        """Desplaza al policía 1 unidad dentro del territorio en `modo == 'v2'` (`ERR-14`)."""
        delta_giro = int(self.rng.integers(0, 360)) if giro is None else giro
        self.heading = (self.heading + delta_giro) % 360
        nx, ny = self.model.envolver_coordenadas(
            self.xcor + _SIN_TABLA[self.heading],
            self.ycor + _COS_TABLA[self.heading],
        )
        nf, nc = self.model.coordenadas_a_celda(nx, ny)
        if int(self.model.entorno.departamento[nf, nc]) != SIN_DEPARTAMENTO:
            self.xcor, self.ycor = nx, ny
            self.fila, self.columna = nf, nc
            self._epoca_r2 = -1
        f, c = self.fila, self.columna
        if bool(self.model.entorno.dentro[f, c]):
            self.model.entorno.presencia_ilicita[f, c] = max(
                0.0, float(self.model.entorno.presencia_ilicita[f, c]) - 0.10
            )

    def _campesinos_cercanos(self) -> list[Campesino]:
        if self._epoca_r2 != self.model.epoca_campesinos:
            self._vecinos_r2 = self.model.campesinos_en_radio(self.xcor, self.ycor, 2.0)
            self._epoca_r2 = self.model.epoca_campesinos
        return self._vecinos_r2

    def erradicar(self) -> bool:
        """Intenta erradicar a un campesino con `coca_ilicita` en radio 2 (`ERR-14`)."""
        modo = self.model.modo
        if modo != "legacy":
            p_errad = self.model.params_efectivos.prob_erradicacion
            if float(self.rng.random()) >= p_errad:
                return False

        ilicitos = [c for c in self._campesinos_cercanos() if c.estado == "coca_ilicita"]
        if not ilicitos:
            return False

        objetivo = (
            ilicitos[0]
            if len(ilicitos) == 1
            else ilicitos[int(self.rng.integers(len(ilicitos)))]
        )
        objetivo.estado = "cacao"
        if modo == "v2":
            # ERR-04 y ERR-14: la erradicación reduce efectivamente el stock de coca del parche
            f, c = objetivo.fila, objetivo.columna
            factor = 1.0 - self.model.params_efectivos.efecto_erradicacion_stock
            self.model.entorno.stock_coca[f, c] = max(
                0.0, float(self.model.entorno.stock_coca[f, c]) * factor
            )
            objetivo.erradicado_este_tick = True
        return True
