"""Reglas de aprendizaje por refuerzo de los campesinos.

Soporta:
1. En `legacy` y `v1` (`E11` conservado):
   - `PesosLinealesQ`: aproximación lineal con vectores globales `weights_cacao` y `weights_coca`
     (`1 x 3`, inicializados en 0.1 y recortados a `[-100, 100]`) que gobierna `decidir-cultivo`.
   - `actualizar_q_tabular`: regla escalar en `cosechar-y-mover` sin efecto en la decisión.
2. En `v2` (`ERR-10`, corrige `E11`):
   - `PoliticaQLearningLineal`: aproximación lineal TD(0) semi-gradiente normalizada **individual
     por campesino**, con características acotadas en `[-1, 1]`, exploración `epsilon`-greedy
     decreciente, descuento `gamma = 0.9` sobre el estado siguiente `(s, a, r, s')` y pesos
     naturalmente acotados sin recorte artificial.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

PESO_INICIAL = 0.1
LIMITE_PESO = 100.0
ACCIONES_NO_LEGALIZADO: tuple[str, ...] = ("cacao", "coca_ilicita")
ACCIONES_LEGALIZADO: tuple[str, ...] = ("cacao", "coca_legal", "coca_ilicita")


def construir_caracteristicas(
    grievance: float, net_risk: float, num_vecinos: int
) -> tuple[float, float, float]:
    """Tupla `(grievance, net_risk, num_vecinos / 20)` de `decidir-cultivo` (líneas 572–574)."""
    return (grievance, net_risk, num_vecinos * 0.05)


def construir_caracteristicas_v2(
    grievance: float, net_risk: float, num_vecinos: int
) -> tuple[float, float, float, float]:
    """Vector acotado `(1.0, grievance, net_risk, densidad_vecinal)` para Q-learning `v2`."""
    g = min(1.0, max(-1.0, float(grievance)))
    r = min(1.0, max(0.0, float(net_risk)))
    d = min(1.0, max(0.0, float(num_vecinos) * 0.05))
    return (1.0, g, r, d)


@dataclass
class PesosLinealesQ:
    """Pesos lineales compartidos entre campesinos (`weights-cacao` y `weights-coca`)."""

    weights_cacao: list[float] = field(default_factory=lambda: [PESO_INICIAL] * 3)
    weights_coca: list[float] = field(default_factory=lambda: [PESO_INICIAL] * 3)

    def evaluar(self, features: Sequence[float]) -> tuple[float, float, str]:
        """Calcula `(q_cacao_approx, q_coca_approx, estado_elegido)` (líneas 576–580).

        En caso de empate (`q_cacao <= q_coca`), NetLogo elige `"coca_ilicita"`.
        """
        f0, f1, f2 = features[0], features[1], features[2]
        wc = self.weights_cacao
        wk = self.weights_coca
        q_cacao = wc[0] * f0 + wc[1] * f1 + wc[2] * f2
        q_coca = wk[0] * f0 + wk[1] * f1 + wk[2] * f2
        estado = "cacao" if q_cacao > q_coca else "coca_ilicita"
        return q_cacao, q_coca, estado

    def actualizar(
        self,
        estado: str,
        features: Sequence[float],
        pago_previo: float,
        escala: float,
        alpha: float,
        q_cacao_approx: float,
        q_coca_approx: float,
    ) -> None:
        """Actualiza en línea el vector de la acción efectiva y recorta a `[-100, 100]`.

        En NetLogo (líneas 591–601), tanto `"coca_ilicita"` como `"coca_legal"` caen en la
        rama `else` y actualizan `weights-coca` contra `q-coca-approx`.
        """
        reward = pago_previo / escala
        q_activo = q_cacao_approx if estado == "cacao" else q_coca_approx
        paso = alpha * (reward - q_activo)
        destino = self.weights_cacao if estado == "cacao" else self.weights_coca
        v0 = destino[0] + paso * features[0]
        v1 = destino[1] + paso * features[1]
        v2 = destino[2] + paso * features[2]
        destino[0] = min(LIMITE_PESO, max(-LIMITE_PESO, v0))
        destino[1] = min(LIMITE_PESO, max(-LIMITE_PESO, v1))
        destino[2] = min(LIMITE_PESO, max(-LIMITE_PESO, v2))


def actualizar_q_tabular(
    q_cacao: float,
    q_coca: float,
    estado: str,
    pago: float,
    net_risk: float,
    alpha: float = 0.1,
    gamma: float = 0.9,
) -> tuple[float, float]:
    """Actualización escalar en `cosechar-y-mover` (líneas 502–508)."""
    recompensa = pago - net_risk
    max_q_futuro = max(q_cacao, q_coca)
    if estado == "cacao":
        q_cacao = q_cacao + alpha * (recompensa + gamma * max_q_futuro - q_cacao)
    else:
        q_coca = q_coca + alpha * (recompensa + gamma * max_q_futuro - q_coca)
    return q_cacao, q_coca


def recompensa_normalizada_v2(
    pago: float,
    escala: float,
    num_vecinos: int,
    net_risk: float,
    grievance: float,
    estado: str,
    ingreso_propio: float = 0.0,
    escala_monetaria: float = 1800.0,
) -> float:
    """Transforma el ingreso propio, el pago vecinal/coalicional, el riesgo y el agravio.

    Combina el retorno directo del hogar (`ingreso_propio`, en miles de COP mensuales) con el
    retorno medio del juego vecinal o cooperativo `(pago / escala) / max(num_vecinos, 1)` para
    evitar bloqueos artificiales cuando un productor transita primero en su vecindad o está
    aislado, mapeando el resultado a `(-1, 1)` mediante `m / (|m| + escala_monetaria)`.
    """
    vecinos_ef = max(int(num_vecinos), 1)
    ingreso_vecinal = (float(pago) / float(escala)) / vecinos_ef
    ingreso_efectivo = 0.65 * float(ingreso_propio) + 0.35 * ingreso_vecinal
    r_econ = ingreso_efectivo / (abs(ingreso_efectivo) + escala_monetaria)
    if estado == "coca_ilicita":
        return float(r_econ - 1.2 * net_risk + 0.45 * grievance)
    return float(r_econ - 0.45 * grievance)


@dataclass
class PoliticaQLearningLineal:
    """Aproximación lineal TD(0) individual por agente para `v2` (`ERR-10`)."""

    alpha: float = 0.12
    gamma: float = 0.9
    epsilon: float = 0.15
    epsilon_min: float = 0.04
    decaimiento_epsilon: float = 0.99
    c_ucb: float = 0.45
    pesos: dict[str, list[float]] = field(
        default_factory=lambda: {
            "cacao": [0.20, 0.0, 0.0, 0.0],
            "coca_legal": [0.20, 0.0, 0.0, 0.0],
            "coca_ilicita": [0.20, 0.0, 0.0, 0.0],
        }
    )
    visitas: dict[str, int] = field(
        default_factory=lambda: {"cacao": 0, "coca_legal": 0, "coca_ilicita": 0}
    )
    pasos_totales: int = 0

    def valor_q(self, accion: str, features: Sequence[float]) -> float:
        w = self.pesos[accion]
        return float(w[0] * features[0] + w[1] * features[1] + w[2] * features[2] + w[3] * features[3])

    def acciones_disponibles(self, en_parche_habilitado: bool) -> tuple[str, ...]:
        return ACCIONES_LEGALIZADO if en_parche_habilitado else ACCIONES_NO_LEGALIZADO

    def reactivar_exploracion(self, nuevo_epsilon: float) -> None:
        """Eleva temporalmente `epsilon` ante un cambio de régimen institucional en el parche."""
        self.epsilon = max(self.epsilon, float(nuevo_epsilon))

    def elegir_accion(
        self,
        features: Sequence[float],
        en_parche_habilitado: bool,
        rng: np.random.Generator,
        u_exploracion: float | None = None,
    ) -> str:
        """Política `epsilon`-greedy con bono UCB decreciente sobre acciones poco visitadas."""
        acciones = self.acciones_disponibles(en_parche_habilitado)
        sorteo = float(rng.random()) if u_exploracion is None else float(u_exploracion)
        if sorteo < self.epsilon:
            return acciones[int(rng.integers(len(acciones)))]
        usar_bono = u_exploracion is None and self.c_ucb > 0.0
        log_t = math.log(self.pasos_totales + 2.0) if usar_bono else 0.0
        valores = [
            self.valor_q(acc, features)
            + (
                self.c_ucb * math.sqrt(log_t / (self.visitas[acc] + 1.0))
                if usar_bono
                else 0.0
            )
            for acc in acciones
        ]
        mejor_q = max(valores)
        empatadas = [acc for acc, q_val in zip(acciones, valores) if abs(q_val - mejor_q) <= 1e-12]
        if len(empatadas) == 1:
            return empatadas[0]
        return empatadas[int(rng.integers(len(empatadas)))]

    def actualizar_td(
        self,
        accion: str,
        features: Sequence[float],
        recompensa: float,
        features_sig: Sequence[float],
        en_parche_habilitado_sig: bool,
    ) -> float:
        """Paso semi-gradiente TD(0) normalizado por `||features||^2 >= 1` sin recorte forzado."""
        self.visitas[accion] = self.visitas.get(accion, 0) + 1
        self.pasos_totales += 1
        acciones_sig = self.acciones_disponibles(en_parche_habilitado_sig)
        max_q_sig = max(self.valor_q(a, features_sig) for a in acciones_sig)
        q_actual = self.valor_q(accion, features)
        error_td = float(recompensa) + self.gamma * max_q_sig - q_actual
        norma2 = (
            features[0] * features[0]
            + features[1] * features[1]
            + features[2] * features[2]
            + features[3] * features[3]
        )
        paso = (self.alpha / max(norma2, 1.0)) * error_td
        w = self.pesos[accion]
        w[0] += paso * features[0]
        w[1] += paso * features[1]
        w[2] += paso * features[2]
        w[3] += paso * features[3]
        self.epsilon = max(self.epsilon_min, self.epsilon * self.decaimiento_epsilon)
        return error_td

    def norma_infinito(self) -> float:
        return max(abs(v) for vec in self.pesos.values() for v in vec)
