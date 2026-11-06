"""Agente `Policia` (`breed [policias policia]` en NetLogo)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import mesa

if TYPE_CHECKING:
    from coca_abm.agents.campesino import Campesino
    from coca_abm.model import ModeloCoca


class Policia(mesa.Agent):
    """Agente estatal que erradica cultivos ilícitos en radio 2."""

    model: ModeloCoca

    def __init__(
        self,
        model: ModeloCoca,
        xcor: float,
        ycor: float,
        fila: int,
        columna: int,
    ) -> None:
        super().__init__(model)
        self.xcor: float = float(xcor)
        self.ycor: float = float(ycor)
        self.fila: int = int(fila)
        self.columna: int = int(columna)
        self._vecinos_r2: list[Campesino] = []
        self._epoca_r2: int = -1

    def _campesinos_cercanos(self) -> list[Campesino]:
        if self._epoca_r2 != self.model.epoca_campesinos:
            self._vecinos_r2 = self.model.campesinos_en_radio(self.xcor, self.ycor, 2.0)
            self._epoca_r2 = self.model.epoca_campesinos
        return self._vecinos_r2

    def erradicar(self) -> bool:
        """Intenta erradicar a un campesino con `coca_ilicita` en radio 2 (`ERR-14` en `v1`)."""
        if self.model.modo != "legacy":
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
        return True
