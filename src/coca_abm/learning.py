"""Reglas de aprendizaje por refuerzo de los campesinos.

Reproduce los dos mecanismos que coexisten en `Legalizacion_Coca_Colombia_v0.nlogo` (E11):
1. `PesosLinealesQ`: aproximación lineal con vectores globales `weights_cacao` y `weights_coca`
   (`1 x 3`, inicializados en 0.1 y recortados a `[-100, 100]`) que gobierna `decidir-cultivo`.
2. `actualizar_q_tabular`: regla Q-learning escalar en `cosechar-y-mover`, que en `v0` y `v1`
   actualiza `q_cacao` y `q_coca` sin intervenir en la decisión (se unificará en `v2`, ERR-10).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

PESO_INICIAL = 0.1
LIMITE_PESO = 100.0


def construir_caracteristicas(
    grievance: float, net_risk: float, num_vecinos: int
) -> tuple[float, float, float]:
    """Tupla `(grievance, net_risk, num_vecinos / 20)` de `decidir-cultivo` (líneas 572–574)."""
    return (grievance, net_risk, num_vecinos * 0.05)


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
