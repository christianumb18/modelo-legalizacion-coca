"""Parámetros del modelo.

Los valores por defecto replican el modelo NetLogo v0 (ver docs/REGISTRO_DE_CAMBIOS.md).
Cualquier cambio de valor por defecto debe registrarse allí.
"""

from dataclasses import asdict, dataclass, field

ESCENARIOS = ("base", "parcial", "total-mala", "total-buena", "total-realista")

# Decisión D-03 (docs/CONTRATO_INTERFAZ.md): factor parcelas -> hectáreas equivalentes en v2,
# calibrado sobre la media en el tick 24 de las 250 corridas de referencia_v1_5x50.csv
# (557.68 parcelas con stock_coca > 0.7 -> 253.000 ha reportadas por UNODC 2023).
PARCELAS_REFERENCIA_V1_TICK24: float = 557.68
HA_POR_PARCELA: float = round(253_000.0 / PARCELAS_REFERENCIA_V1_TICK24, 6)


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

    # Subsidios PNIS (unidades del modelo original; en v2 se interpretan en miles de COP, E10)
    subsidios: dict = field(default_factory=lambda: {
        "AAI": 1000, "ATI": 800, "SA": 500, "PPCC": 2000, "PPCL": 3000,
    })

    # Dinámica del entorno
    tasa_crecimiento: float = 0.09
    violencia_sd: float = 0.25
    umbral_movimiento: float = 0.40
    escala: int = 100

    # Parámetros estructurales adicionales para v2 (ignorados en legacy y v1)
    ha_por_parcela: float = HA_POR_PARCELA
    epsilon_inicial: float = 0.15
    sensibilidad_confianza: float = 0.035
    tasa_abandono_coca: float = 0.12
    efecto_erradicacion_stock: float = 0.65
    tasa_reincorporacion_policia: float = 0.10

    # Mundo (50 x 50 parches, igual que v0)
    ancho: int = 50
    alto: int = 50

    def __post_init__(self) -> None:
        if self.escenario not in ESCENARIOS:
            raise ValueError(f"Escenario desconocido: {self.escenario!r}. Use uno de {ESCENARIOS}.")
        for nombre in (
            "legitimidad",
            "cumplimiento",
            "prob_erradicacion",
            "impuesto_legal",
            "epsilon_inicial",
            "tasa_abandono_coca",
            "efecto_erradicacion_stock",
            "tasa_reincorporacion_policia",
        ):
            valor = getattr(self, nombre)
            if not 0 <= valor <= 1:
                raise ValueError(f"{nombre} debe estar entre 0 y 1 (recibido {valor}).")
        if self.ha_por_parcela <= 0:
            raise ValueError(f"ha_por_parcela debe ser positivo (recibido {self.ha_por_parcela}).")
        if self.sensibilidad_confianza < 0:
            raise ValueError(
                f"sensibilidad_confianza debe ser >= 0 (recibido {self.sensibilidad_confianza})."
            )

    def como_dict(self) -> dict:
        return asdict(self)
