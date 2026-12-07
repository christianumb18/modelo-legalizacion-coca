"""Agente `Campesino` (`breed [campesinos campesino]` en NetLogo)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import mesa

from coca_abm.economy import (
    actualizar_confianza_v2,
    aplicar_choque_violencia,
    calcular_ingresos_y_agravio,
    calcular_pago_dilema,
    calcular_riesgo,
    subsidio_mensual_base_v2,
)
from coca_abm.learning import (
    PoliticaQLearningLineal,
    actualizar_q_tabular,
    construir_caracteristicas,
    construir_caracteristicas_v2,
    recompensa_normalizada_v2,
)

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
        self.state_features: tuple[float, ...] = (0.0, 0.0, 0.05)

        self.politica_q: PoliticaQLearningLineal = PoliticaQLearningLineal(
            alpha=self.alpha,
            gamma=self.gamma,
            epsilon=float(model.params_efectivos.epsilon_inicial),
        )
        self._features_v2: tuple[float, float, float, float] = (1.0, 0.0, 0.0, 0.05)
        self._riesgo_ilicito_actual: float = 0.0
        self.subsidios_atrasados_acum: float = 0.0
        self.erradicado_este_tick: bool = False
        self._vio_programa_v2: bool = False
        self._vio_pago_retro_v2: bool = False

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
    ) -> tuple[float, float]:
        """Evalúa ingresos candidatos, agravio y riesgo percibido en el parche actual."""
        ent = self.model.entorno
        f, c = self.fila, self.columna
        legalizado = bool(ent.legalizado[f, c])
        modo = self.model.modo
        sorteo_hcl = float(self.rng.random()) if u_hcl is None else u_hcl
        sorteo_rama = float(self.rng.random()) if u_rama is None else u_rama
        econ_alt = float(ent.economia_alternativa[f, c]) if modo == "v2" else 0.5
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
            modo=modo,
            legalizacion=self.model.legalizacion,
            economia_alternativa=econ_alt,
        )
        riesgo_ilicito = calcular_riesgo(
            presencia_ilicita=float(ent.presencia_ilicita[f, c]),
            violencia=float(ent.violencia[f, c]),
            aversion_riesgo=self.aversion_riesgo,
            legalizacion=self.model.legalizacion,
            legalizado=legalizado,
            prob_erradicacion=self.model.params_efectivos.prob_erradicacion,
            modo=modo,
            estado="coca_ilicita",
        )
        self._riesgo_ilicito_actual = riesgo_ilicito
        self.net_risk = riesgo_ilicito
        return sorteo_hcl, sorteo_rama

    def decidir_cultivo(
        self, u_hcl: float | None = None, u_rama: float | None = None
    ) -> int:
        """Elige cultivo y devuelve `1` si hubo transición de ilícito a legal."""
        modo = self.model.modo
        if modo != "legacy":
            # ERR-06 (corrige E17): guardar el estado previo antes de decidir
            self.estado_anterior = self.estado

        sorteo_hcl, sorteo_rama = self.calcular_grievance_y_riesgo(u_hcl=u_hcl, u_rama=u_rama)
        if modo == "legacy" or not self.vecinos:
            vecinos = self.actualizar_vecinos()
        else:
            # En NetLogo `decidir-cultivo` lee `count vecinos` del último recálculo
            # (`setup-agentes` en el tick 1 o `cosechar-y-mover` del tick previo).
            vecinos = self.vecinos

        if modo == "v2":
            ent = self.model.entorno
            f, c = self.fila, self.columna
            legalizado = bool(ent.legalizado[f, c])
            en_programa = bool(self.model.legalizacion and legalizado)
            if en_programa and not self._vio_programa_v2:
                self._vio_programa_v2 = True
                self.politica_q.reactivar_exploracion(
                    self.model.params_efectivos.epsilon_inicial
                )
            elif (
                en_programa
                and self.model.pago_subsidios_atrasados
                and not self._vio_pago_retro_v2
            ):
                self._vio_pago_retro_v2 = True
                self.politica_q.reactivar_exploracion(
                    0.5 * self.model.params_efectivos.epsilon_inicial
                )
            features_v2 = construir_caracteristicas_v2(
                self.grievance, self._riesgo_ilicito_actual, len(vecinos)
            )
            self._features_v2 = features_v2
            self.state_features = features_v2[1:]
            # ERR-03 y ERR-10: decisión individual sin forzar coca_legal por decreto
            self.estado = self.politica_q.elegir_accion(features_v2, en_programa, self.rng)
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
                modo="v2",
                legalizacion=self.model.legalizacion,
                economia_alternativa=float(ent.economia_alternativa[f, c]),
            )
            self.net_risk = (
                self._riesgo_ilicito_actual if self.estado == "coca_ilicita" else 0.0
            )
            return int(
                self.estado != self.estado_anterior
                and self.estado in ("coca_legal", "cacao")
                and self.estado_anterior == "coca_ilicita"
            )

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
        """Acumula pago en riqueza, actualiza aprendizaje e intenta migrar de parche."""
        self.riqueza += self.pago
        modo = self.model.modo
        p = self.model.params_efectivos
        ent = self.model.entorno

        if modo == "v2":
            legalizado_prev = bool(ent.legalizado[self.fila, self.columna])
            if (
                self.model.legalizacion
                and legalizado_prev
                and self.estado in ("cacao", "coca_legal")
                and self.model.cumplimiento_actual < 1.0
            ):
                # ERR-02 (E04): acumula la fracción retenida de subsidios para pago diferido
                impago = (1.0 - self.model.cumplimiento_actual) * subsidio_mensual_base_v2(
                    p.subsidios
                )
                self.subsidios_atrasados_acum += impago
            num_vecinos_turno = max(len(self.vecinos), 1)
            ingreso_propio = (
                self.ingreso_ilicito
                if self.estado == "coca_ilicita"
                else (self.ingreso_legal + self.subsidios)
            )
            recompensa_v2 = recompensa_normalizada_v2(
                pago=self.pago,
                escala=p.escala,
                num_vecinos=num_vecinos_turno,
                net_risk=self.net_risk,
                grievance=self.grievance,
                estado=self.estado,
                ingreso_propio=ingreso_propio,
            )
        else:
            recompensa_v2 = 0.0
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
        if sorteo_mov < p.umbral_movimiento:
            celdas = self.model.celdas_destino_campesinos
            if len(celdas) > 0:
                idx = int(self.rng.integers(len(celdas)))
                self.model.mover_campesino_a_celda(self, int(celdas[idx, 0]), int(celdas[idx, 1]))
        if modo != "legacy":
            # Línea 516 de NetLogo: `set vecinos campesinos in-radius effective_vision`
            self.actualizar_vecinos(forzar=True)

        if modo == "v2":
            f_sig, c_sig = self.fila, self.columna
            leg_sig = bool(ent.legalizado[f_sig, c_sig])
            en_prog_sig = bool(self.model.legalizacion and leg_sig)
            riesgo_sig = calcular_riesgo(
                presencia_ilicita=float(ent.presencia_ilicita[f_sig, c_sig]),
                violencia=float(ent.violencia[f_sig, c_sig]),
                aversion_riesgo=self.aversion_riesgo,
                legalizacion=self.model.legalizacion,
                legalizado=leg_sig,
                prob_erradicacion=p.prob_erradicacion,
                modo="v2",
                estado="coca_ilicita",
            )
            features_sig = construir_caracteristicas_v2(
                self.grievance, riesgo_sig, len(self.vecinos)
            )
            self.politica_q.actualizar_td(
                accion=self.estado,
                features=self._features_v2,
                recompensa=recompensa_v2,
                features_sig=features_sig,
                en_parche_habilitado_sig=en_prog_sig,
            )
            self.q_cacao = self.politica_q.valor_q("cacao", features_sig)
            self.q_coca = max(
                self.politica_q.valor_q("coca_ilicita", features_sig),
                self.politica_q.valor_q("coca_legal", features_sig),
            )

    def actualizar_confianza_institucional(self, bono_retroactivo: float = 0.0) -> None:
        """Actualiza `self.confianza` al cierre del paso en `modo == 'v2'` (`ERR-08`)."""
        ent = self.model.entorno
        f, c = self.fila, self.columna
        legalizado = bool(ent.legalizado[f, c])
        errad_sin_prog = bool(
            self.erradicado_este_tick and not (self.model.legalizacion and legalizado)
        )
        self.confianza = actualizar_confianza_v2(
            confianza=self.confianza,
            estado=self.estado,
            legalizacion=self.model.legalizacion,
            legalizado=legalizado,
            cumplimiento_actual=self.model.cumplimiento_actual,
            violencia=float(ent.violencia[f, c]),
            sensibilidad_confianza=self.model.params_efectivos.sensibilidad_confianza,
            erradicado_sin_programa=errad_sin_prog,
            bono_retroactivo=bono_retroactivo,
        )
        self.erradicado_este_tick = False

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
