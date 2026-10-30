"""Agentes del modelo híbrido en Mesa (`Campesino`, `Policia` y `Armado`)."""

from coca_abm.agents.armado import Armado
from coca_abm.agents.campesino import Campesino
from coca_abm.agents.policia import Policia

__all__ = ["Armado", "Campesino", "Policia"]
