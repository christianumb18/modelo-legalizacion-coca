"""Parámetros del modelo.

Los valores por defecto replican el modelo NetLogo v0 (ver docs/REGISTRO_DE_CAMBIOS.md).
Cualquier cambio de valor por defecto debe registrarse allí.
"""

from dataclasses import asdict, dataclass, field

ESCENARIOS = ("base", "parcial", "total-mala", "total-buena", "total-realista")


@dataclass
class Parametros:
    # Escenario y reproducibilidad
    escenario: str = "base"
    semilla: int = 42
    horizonte_ticks: int = 120
    inicio_legalizacion: int = 24

    # Agentes
    num_campesinos: int = 994
    num_policias: int = 69
    num_armados: int = 500
    vision: int = 3

    # Política
    legitimidad: float = 0.30
    cumplimiento: float = 0.85
    prob_erradicacion: float = 0.08
    impuesto_legal: float = 0.15
    objetivo_coca: int = 253

    # Precios (COP, valores del modelo original)
    precio_hoja_coca: float = 2164
    precio_pasta_coca: float = 2_164_216
    precio_cacao: float = 2450
    precio_clorhidrato: float = 80_000_000
    costo_procesamiento: float = 500_000

    # Subsidios PNIS (unidades del modelo original; pendiente de precisar, ver E10)
    subsidios: dict = field(default_factory=lambda: {
        "AAI": 1000, "ATI": 800, "SA": 500, "PPCC": 2000, "PPCL": 3000,
    })

    # Dinámica del entorno
    tasa_crecimiento: float = 0.09
    violencia_sd: float = 0.25
    umbral_movimiento: float = 0.40
    escala: int = 100

    # Mundo (50 x 50 parches, igual que v0)
    ancho: int = 50
    alto: int = 50

    def __post_init__(self) -> None:
        if self.escenario not in ESCENARIOS:
            raise ValueError(f"Escenario desconocido: {self.escenario!r}. Use uno de {ESCENARIOS}.")
        for nombre in ("legitimidad", "cumplimiento", "prob_erradicacion", "impuesto_legal"):
            valor = getattr(self, nombre)
            if not 0 <= valor <= 1:
                raise ValueError(f"{nombre} debe estar entre 0 y 1 (recibido {valor}).")

    def como_dict(self) -> dict:
        return asdict(self)
