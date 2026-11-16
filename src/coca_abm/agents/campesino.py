"""Agente `Campesino` (`breed [campesinos campesino]` en NetLogo)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import mesa

from coca_abm.economy import (
    aplicar_choque_violencia,
    calcular_ingresos_y_agravio,
    calcular_pago_dilema,
    calcular_riesgo,
)
from coca_abm.learning import actualizar_q_tabular, construir_caracteristicas

if TYPE_CHECKING:
    from coca_abm.model import ModeloCoca


class Campesino(mesa.Agent):
    """Productor rural que decide entre cacao, coca ilícita y coca legal."""

    model: ModeloCoca

    def __init__(
        self,
        model: ModeloCoca,
        xcor: float,
        ycor: float,
        fila: int,
        columna: int,
        riqueza: float,
        aversion_riesgo: float,
        confianza: float,
        en_centro_parche: bool = False,
    ) -> None:
        super().__init__(model)
        self.xcor: float = float(xcor)
        self.ycor: float = float(ycor)
        self.fila: int = int(fila)
        self.columna: int = int(columna)
        self.en_centro_parche: bool = bool(en_centro_parche)

        self.estado: str = "cacao"
        self.estado_anterior: str = "cacao"
        self.riqueza: float = float(riqueza)
        self.aversion_riesgo: float = float(aversion_riesgo)
        self.confianza: float = float(confianza)

        self.grievance: float = 0.0
        self.net_risk: float = 0.0
        self.ingreso_legal: float = 0.0
        self.ingreso_ilicito: float = 0.0
        self.subsidios: float = 0.0
        self.pago: float = 0.0

        self.q_cacao: float = 0.0
        self.q_coca: float = 0.0
        self.alpha: float = 0.1
        self.gamma: float = 0.9
        self.coalicion_id: int = 0
        self.state_features: tuple[float, float, float] = (0.0, 0.0, 0.05)

        self.vecinos: list[Campesino] = []
        self._epoca_vecinos: int = -1

    def actualizar_vecinos(self, forzar: bool = False) -> list[Campesino]:
        """Devuelve `campesinos in-radius vision` (incluido el propio agente)."""
        if forzar or self._epoca_vecinos != self.model.epoca_campesinos:
            if self.en_centro_parche and self.model.campesinos_en_centros:
                self.vecinos = self.model.campesinos_en_radio_celda(
                    self.fila, self.columna, self.model.vision_efectiva
                )
            else:
                self.vecinos = self.model.campesinos_en_radio(
                    self.xcor, self.ycor, self.model.vision_efectiva
                )
            self._epoca_vecinos = self.model.epoca_campesinos
        return self.vecinos

    def calcular_grievance_y_riesgo(
        self, u_hcl: float | None = None, u_rama: float | None = None
    ) -> None:
        """Evalúa ingresos candidatos, agravio y riesgo percibido en el parche actual."""
        ent = self.model.entorno
        f, c = self.fila, self.columna
        legalizado = bool(ent.legalizado[f, c])
        sorteo_hcl = float(self.rng.random()) if u_hcl is None else u_hcl
        sorteo_rama = float(self.rng.random()) if u_rama is None else u_rama
        (
            self.ingreso_legal,
            self.ingreso_ilicito,
            self.subsidios,
            self.grievance,
        ) = calcular_ingresos_y_agravio(
            stock_coca=float(ent.stock_coca[f, c]),
            stock_cacao=float(ent.stock_cacao[f, c]),
            capacidad=float(ent.capacidad[f, c]),
            legalizado=legalizado,
            estado=self.estado,
            confianza=self.confianza,
            cumplimiento_actual=self.model.cumplimiento_actual,
            params=self.model.params_efectivos,
            u_hcl=sorteo_hcl,
            u_rama=sorteo_rama,
            subsidios_precalculados=self.model.subsidios_agente_tick,
        )
        self.net_risk = calcular_riesgo(
            presencia_ilicita=float(ent.presencia_ilicita[f, c]),
            violencia=float(ent.violencia[f, c]),
            aversion_riesgo=self.aversion_riesgo,
            legalizacion=self.model.legalizacion,
            legalizado=legalizado,
            prob_erradicacion=self.model.params_efectivos.prob_erradicacion,
        )

    def decidir_cultivo(
        self, u_hcl: float | None = None, u_rama: float | None = None
    ) -> int:
        """Elige cultivo con la aproximación lineal y devuelve `1` si hubo transición a legal."""
        if self.model.modo != "legacy":
            # ERR-06 (corrige E17): guardar el estado previo antes de decidir
            self.estado_anterior = self.estado

        self.calcular_grievance_y_riesgo(u_hcl=u_hcl, u_rama=u_rama)
        if self.model.modo == "legacy" or not self.vecinos:
            vecinos = self.actualizar_vecinos()
        else:
            # En NetLogo `decidir-cultivo` lee `count vecinos` del último recálculo
            # (`setup-agentes` en el tick 1 o `cosechar-y-mover` del tick previo).
            vecinos = self.vecinos
        features = construir_caracteristicas(self.grievance, self.net_risk, len(vecinos))
        self.state_features = features

        pesos = self.model.pesos_q
        q_cacao_approx, q_coca_approx, nuevo_estado = pesos.evaluar(features)
        if self.model.legalizacion and bool(self.model.entorno.legalizado[self.fila, self.columna]):
            # E05 conservado en legacy y v1 (se separa en v2, ERR-03)
            nuevo_estado = "coca_legal"
        self.estado = nuevo_estado

        transicion = int(
            self.estado != self.estado_anterior
            and self.estado in ("coca_legal", "cacao")
            and self.estado_anterior == "coca_ilicita"
        )
        pesos.actualizar(
            estado=self.estado,
            features=features,
            pago_previo=self.pago,
            escala=self.model.params_efectivos.escala,
            alpha=self.alpha,
            q_cacao_approx=q_cacao_approx,
            q_coca_approx=q_coca_approx,
        )
        return transicion

    def jugar_dilema(self, u_imitacion: float | None = None) -> None:
        """Calcula el pago cooperativo/no cooperativo en vecindad e imita al vecino más rico."""
        vecinos = self.actualizar_vecinos(forzar=(self.model.modo != "legacy"))
        num_c = 0
        max_riqueza = -1e308
        for v in vecinos:
            if v.estado in ("cacao", "coca_legal"):
                num_c += 1
            max_riqueza = max(max_riqueza, v.riqueza)
        num_d = len(vecinos) - num_c
        es_coop = self.estado in ("cacao", "coca_legal")

        if self.coalicion_id > 0 and self.model.gestor_coaliciones is not None:
            self.pago = float(
                self.model.gestor_coaliciones.calcular_pago(self, es_coop, num_c, num_d)
            )
        else:
            self.pago = calcular_pago_dilema(
                es_cooperador=es_coop,
                num_c=num_c,
                num_d=num_d,
                ingreso_legal=self.ingreso_legal,
                subsidios=self.subsidios,
                ingreso_ilicito=self.ingreso_ilicito,
                escala=self.model.params_efectivos.escala,
            )

        sorteo_imit = float(self.rng.random()) if u_imitacion is None else u_imitacion
        if sorteo_imit < 0.25:
            mejores = [v for v in vecinos if v.riqueza == max_riqueza]
            mejor = (
                mejores[0]
                if len(mejores) == 1
                else mejores[int(self.rng.integers(len(mejores)))]
            )
            self.aversion_riesgo = mejor.aversion_riesgo

    def cosechar_y_mover(self, u_movimiento: float | None = None) -> None:
        """Acumula pago en riqueza, actualiza `q_cacao`/`q_coca` e intenta migrar de parche."""
        self.riqueza += self.pago
        self.q_cacao, self.q_coca = actualizar_q_tabular(
            q_cacao=self.q_cacao,
            q_coca=self.q_coca,
            estado=self.estado,
            pago=self.pago,
            net_risk=self.net_risk,
            alpha=self.alpha,
            gamma=self.gamma,
        )
        sorteo_mov = float(self.rng.random()) if u_movimiento is None else u_movimiento
        if sorteo_mov < self.model.params_efectivos.umbral_movimiento:
            celdas = self.model.celdas_destino_campesinos
            if len(celdas) > 0:
                idx = int(self.rng.integers(len(celdas)))
                self.model.mover_campesino_a_celda(self, int(celdas[idx, 0]), int(celdas[idx, 1]))
        if self.model.modo != "legacy":
            # Línea 516 de NetLogo: `set vecinos campesinos in-radius effective_vision`
            self.actualizar_vecinos(forzar=True)

    def ejecutar_ronda(
        self,
        contar_transicion: bool = True,
        sorteos: tuple[float, float, float, float] | None = None,
    ) -> int:
        """Ejecuta una ronda completa de decisión, dilema y cosecha."""
        u_hcl, u_rama, u_imit, u_mov = sorteos if sorteos is not None else (None, None, None, None)
        transicion = 0
        if (
            contar_transicion
            and self.model.modo == "legacy"
            and self.estado != self.estado_anterior
            and self.estado in ("coca_legal", "cacao")
            and self.estado_anterior == "coca_ilicita"
        ):
            transicion += 1
        transicion_decidir = self.decidir_cultivo(u_hcl=u_hcl, u_rama=u_rama)
        if contar_transicion:
            transicion += transicion_decidir
        self.jugar_dilema(u_imitacion=u_imit)
        self.cosechar_y_mover(u_movimiento=u_mov)
        return transicion

    def recibir_choque_violencia(self, u_choque: float | None = None) -> None:
        """Aplica el evento de pérdida patrimonial si `violencia > 0.7` con probabilidad 0.05."""
        if float(self.model.entorno.violencia[self.fila, self.columna]) > 0.7:
            sorteo = float(self.rng.random()) if u_choque is None else u_choque
            if sorteo < 0.05:
                self.riqueza, self.grievance = aplicar_choque_violencia(
                    riqueza=self.riqueza,
                    grievance=self.grievance,
                    escala=self.model.params_efectivos.escala,
                    modo=self.model.modo,
                )
