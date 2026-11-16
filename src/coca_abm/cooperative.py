"""Juego cooperativo: núcleo de teoría de juegos y coaliciones de campesinos.

Tiene tres partes:

1. Núcleo de teoría de juegos, independiente del modelo: `JuegoCooperativo` (función
   característica v(S) sobre hasta `MAX_JUGADORES` jugadores), valor de Shapley exacto por
   permutaciones y núcleo (core) con `scipy.optimize.linprog`.
2. `GestorCoalicionesNetLogo`: réplica de `formar-coaliciones` y de la rama en coalición de
   `jugar-dilema` de `netlogo/Legalizacion_Coca_Colombia_v0.nlogo`, para conectar en
   `ModeloCoca(gestor_coaliciones=...)`. Reproduce los errores del código original (E22, E23)
   y solo corrige lo necesario para que corra (E06, E21). Ver docs/REGISTRO_DE_CAMBIOS.md.

3. `GestorCoalicionesShapley` (v2): la misma regla de formación con tope de 5 miembros y
   reparto por valor de Shapley de la v(S) de la tesis (corrige E22 y E23, C25).
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import combinations, permutations
from math import factorial
from typing import TYPE_CHECKING

import numpy as np
from scipy.optimize import linprog

from coca_abm.economy import calcular_pago_dilema

if TYPE_CHECKING:
    from coca_abm.agents.campesino import Campesino
    from coca_abm.model import ModeloCoca

MAX_JUGADORES = 5  # Shapley exacto por permutaciones: 5! = 120 órdenes
TOLERANCIA = 1e-9


# ---------------------------------------------------------------------------------------
# Núcleo de teoría de juegos
# ---------------------------------------------------------------------------------------
class JuegoCooperativo:
    """Juego cooperativo con utilidad transferible (N, v).

    `valor` es una función que recibe una coalición (`frozenset` de jugadores) y devuelve
    v(S), o un diccionario {coalición: v(S)}; en el diccionario, las coaliciones que faltan
    valen 0. Por convención v(∅) = 0.
    """

    def __init__(
        self,
        jugadores: Sequence[Hashable],
        valor: Callable[[frozenset], float] | Mapping[frozenset, float],
    ) -> None:
        if len(set(jugadores)) != len(jugadores):
            raise ValueError("Los jugadores deben ser distintos.")
        if not 1 <= len(jugadores) <= MAX_JUGADORES:
            raise ValueError(f"El juego admite de 1 a {MAX_JUGADORES} jugadores.")
        self.jugadores: tuple[Hashable, ...] = tuple(jugadores)
        if isinstance(valor, Mapping):
            tabla = {frozenset(s): float(v) for s, v in valor.items()}
            self._funcion = lambda s: tabla.get(s, 0.0)
        else:
            self._funcion = valor
        self._cache: dict[frozenset, float] = {}
        if self.v(frozenset()) != 0:
            raise ValueError("v(∅) debe valer 0.")

    def v(self, coalicion: Iterable[Hashable]) -> float:
        s = frozenset(coalicion)
        if s not in self._cache:
            self._cache[s] = float(self._funcion(s))
        return self._cache[s]

    def coaliciones(self) -> list[frozenset]:
        """Todas las coaliciones no vacías."""
        return [frozenset(c) for k in range(1, len(self.jugadores) + 1)
                for c in combinations(self.jugadores, k)]

    @property
    def gran_coalicion(self) -> frozenset:
        return frozenset(self.jugadores)


def shapley(juego: JuegoCooperativo) -> dict[Hashable, float]:
    """Valor de Shapley exacto: contribución marginal promedio sobre todos los órdenes."""
    totales = dict.fromkeys(juego.jugadores, 0.0)
    for orden in permutations(juego.jugadores):
        previa: set[Hashable] = set()
        for jugador in orden:
            totales[jugador] += juego.v(previa | {jugador}) - juego.v(previa)
            previa.add(jugador)
    n_ordenes = factorial(len(juego.jugadores))
    return {j: total / n_ordenes for j, total in totales.items()}


def es_superaditivo(juego: JuegoCooperativo, tol: float = TOLERANCIA) -> bool:
    """v(S ∪ T) ≥ v(S) + v(T) para toda pareja de coaliciones disjuntas."""
    coaliciones = juego.coaliciones()
    return all(
        juego.v(s | t) >= juego.v(s) + juego.v(t) - tol
        for i, s in enumerate(coaliciones)
        for t in coaliciones[i + 1:]
        if not s & t
    )


def en_nucleo(juego: JuegoCooperativo, reparto: Mapping[Hashable, float],
              tol: float = 1e-7) -> bool:
    """El reparto es eficiente (suma v(N)) y ninguna coalición recibe menos que v(S).

    `tol` es relativa a la escala del juego (max |v(S)|, mínimo 1).
    """
    escala = max(1.0, *(abs(juego.v(s)) for s in juego.coaliciones()))
    tol = tol * escala
    if abs(sum(reparto[j] for j in juego.jugadores) - juego.v(juego.gran_coalicion)) > tol:
        return False
    return all(sum(reparto[j] for j in s) >= juego.v(s) - tol for s in juego.coaliciones())


@dataclass(frozen=True)
class ResultadoNucleo:
    no_vacio: bool
    reparto: dict[Hashable, float] | None = None


def nucleo(juego: JuegoCooperativo) -> ResultadoNucleo:
    """Busca un reparto del núcleo con programación lineal.

    Resuelve: Σ x_i = v(N) y Σ_{i∈S} x_i ≥ v(S) para toda coalición S. El núcleo es no vacío
    si y solo si el problema es factible; en ese caso devuelve uno de sus repartos.
    """
    jugadores = juego.jugadores
    n = len(jugadores)
    # Se resuelve en unidades de max |v(S)|: con valores de 10⁹ las tolerancias absolutas del
    # solver declaran infactibles problemas que sí lo son
    escala = max(1.0, *(abs(juego.v(s)) for s in juego.coaliciones()))
    filas, cotas = [], []
    for s in juego.coaliciones():
        if s == juego.gran_coalicion:
            continue
        filas.append([-1.0 if j in s else 0.0 for j in jugadores])  # -Σx_S ≤ -v(S)
        cotas.append(-juego.v(s) / escala)
    res = linprog(
        c=np.zeros(n),
        A_ub=np.array(filas) if filas else None,
        b_ub=np.array(cotas) if cotas else None,
        A_eq=np.ones((1, n)),
        b_eq=[juego.v(juego.gran_coalicion) / escala],
        bounds=[(None, None)] * n,
        method="highs",
    )
    if res.status != 0:
        return ResultadoNucleo(no_vacio=False)
    return ResultadoNucleo(no_vacio=True,
                           reparto=dict(zip(jugadores, (float(x) * escala for x in res.x))))


# ---------------------------------------------------------------------------------------
# Réplica de las coaliciones de NetLogo v0
# ---------------------------------------------------------------------------------------
UMBRAL_CONFIANZA = 0.5  # `formar-coaliciones`: campesinos con confianza > 0.5
UMBRAL_SALIDA = 0.9  # `jugar-dilema`: se disuelve si pago < 0.9 · pago individual


@dataclass
class GestorCoalicionesNetLogo:
    """Réplica de `formar-coaliciones` y del pago en coalición de `jugar-dilema`.

    Correcciones mínimas para que el mecanismo corra:
    - E06: el modelo llama a `formar_coaliciones` en cada tick, antes del dilema (en NetLogo
      el procedimiento existe pero nunca se llama).
    - E21: los `coalicion_id` se reinician al formar coaliciones (NetLogo vacía la lista
      `coaliciones` pero deja los identificadores, que quedarían colgando).
    - E06: `tamano_promedio` devuelve el tamaño medio real (NetLogo lo sobrescribe con 0).

    Errores del original que se reproducen a propósito:
    - E22: no hay tope de tamaño; la coalición toma a todos los vecinos elegibles.
    - E23: el pago usa variables locales del agente que calcula, así que cada miembro cobra
      el beneficio total de la coalición dividido entre n², sin importar qué hizo cada uno.

    Mientras la confianza siga fija en `legitimidad` (E02), solo se forman coaliciones si el
    deslizador `legitimidad` supera `UMBRAL_CONFIANZA` (posible en v1, donde E14 está
    corregido).
    """

    umbral_confianza: float = UMBRAL_CONFIANZA
    coaliciones: list[list[Campesino]] = field(default_factory=list)
    formadas_tick: int = 0
    disueltas_tick: int = 0
    _tamano_promedio: float = 0.0

    def formar_coaliciones(self, modelo: ModeloCoca) -> None:
        """`formar-coaliciones` (líneas 410–425 de v0)."""
        for campesino in modelo.campesinos:  # [E21] reinicio de identificadores
            campesino.coalicion_id = 0
        self.coaliciones = []
        self.disueltas_tick = 0
        elegibles = [c for c in modelo.campesinos if c.confianza > self.umbral_confianza]
        for campesino in modelo._orden_aleatorio(elegibles):
            # `vecinos` es el conjunto guardado en el último recálculo, como en NetLogo, e
            # incluye al propio campesino (`in-radius`)
            potenciales = [v for v in campesino.vecinos
                           if v.confianza > self.umbral_confianza and v.coalicion_id == 0]
            if len(potenciales) >= 2:
                # `turtle-set self potenciales`: sin duplicados; el campesino puede venir de
                # otra coalición y queda en las dos listas con el identificador nuevo
                nueva = list({id(m): m for m in [campesino, *potenciales]}.values())
                id_coalicion = len(self.coaliciones) + 1
                for miembro in nueva:
                    miembro.coalicion_id = id_coalicion
                self.coaliciones.append(nueva)
        self.formadas_tick = len(self.coaliciones)
        self._tamano_promedio = (
            float(np.mean([len(c) for c in self.coaliciones])) if self.coaliciones else 0.0
        )

    def calcular_pago(self, campesino: Campesino, es_coop: bool, num_c: int, num_d: int) -> float:
        """Rama `coalicion_id > 0` de `jugar-dilema` (líneas 476–486 de v0)."""
        escala = campesino.model.params_efectivos.escala
        mi_coalicion = self.coaliciones[campesino.coalicion_id - 1]
        n = len(mi_coalicion)
        # [E23] `mi_coalicion with [action_mia = "C"]` evalúa la acción del que calcula: el
        # filtro deja a todos los miembros o a ninguno
        if es_coop:
            beneficio_total = sum(m.ingreso_legal + m.subsidios for m in mi_coalicion) * escala
        else:
            beneficio_total = sum(m.ingreso_ilicito for m in mi_coalicion) * escala * 0.5
        contribucion = (
            campesino.ingreso_legal + campesino.subsidios if es_coop else campesino.ingreso_ilicito
        )
        # [E23] `sum [contribucion] of mi_coalicion` suma n veces la contribución propia
        pago = (beneficio_total / n) * (contribucion / (n * contribucion))
        pago_individual = (
            num_c * (campesino.ingreso_legal + campesino.subsidios) * escala
            + num_d * campesino.ingreso_ilicito * 0.5 * escala
        )
        if pago < pago_individual * UMBRAL_SALIDA:
            for miembro in mi_coalicion:
                miembro.coalicion_id = 0
            self.disueltas_tick += 1
            pago = pago_individual
        return float(pago)

    def tamano_promedio(self) -> float:
        """Tamaño medio de las coaliciones formadas en el tick (corrige el 0 fijo de E06)."""
        return self._tamano_promedio


# ---------------------------------------------------------------------------------------
# v2: reparto por Shapley con la v(S) de la tesis
# ---------------------------------------------------------------------------------------
@dataclass(frozen=True)
class ParametrosShapley:
    """Parámetros de la v(S) de la tesis. La tesis no da sus valores: son supuestos (C25).

    v(S) = Σ_{i∈S} [b_i + (α₂·X₂ᵢ + α₁₀·X₁₀ᵢ)·|b_i|] + B(S) − E(S), donde b_i es el pago
    individual del dilema de NetLogo (lo que el campesino gana fuera de la coalición),
    B(S) = β · cumplimiento · max(Σ b_i, 0) · (|S| − 1)/(tamano_maximo − 1) si ningún miembro
    cultiva coca ilícita, y E(S) = Σ_{i ilícito} prob_erradicacion · (1 − presencia_ilicita_i)
    · confianza_i · max(b_i, 0).
    """

    alfa2: float = 0.1  # peso de V₂, viabilidad de alternativas (economia_alternativa)
    alfa10: float = 0.1  # peso de V₁₀, factores socioeconómicos (riqueza normalizada)
    beta: float = 0.1  # prima por cero desvíos B(S)
    umbral_confianza: float = UMBRAL_CONFIANZA
    tamano_maximo: int = MAX_JUGADORES
    umbral_salida: float = UMBRAL_SALIDA


@dataclass
class _DatosMiembro:
    base: float  # b_i: pago individual del dilema
    aporte: float  # (α₂·X₂ᵢ + α₁₀·X₁₀ᵢ)·|b_i|
    sancion: float  # E_i: sanción esperada si cultiva coca ilícita
    ilicito: bool


@dataclass
class GestorCoalicionesShapley:
    """Coaliciones de NetLogo con tope de tamaño y reparto por valor de Shapley (v2).

    Conserva la regla de `formar-coaliciones` (vecinos con confianza > umbral, sin coalición,
    formadas en cada tick antes del dilema) con un tope de `tamano_maximo` miembros elegidos
    al azar (corrige E22). Cada miembro cobra su valor de Shapley de la v(S) de la tesis
    (corrige E23) y la coalición se disuelve si alguno recibe menos que su pago individual
    menos el 10 % de su valor absoluto (regla de salida de NetLogo).
    """

    parametros: ParametrosShapley = field(default_factory=ParametrosShapley)
    registrar_nucleo: bool = False
    coaliciones: list[list[Campesino]] = field(default_factory=list)
    formadas_tick: int = 0
    disueltas_tick: int = 0
    evaluadas_tick: int = 0
    nucleo_no_vacio_tick: int = 0
    shapley_en_nucleo_tick: int = 0
    _tamano_promedio: float = 0.0
    _riqueza_normalizada: dict[int, float] = field(default_factory=dict)
    _repartos: dict[int, dict[int, float]] = field(default_factory=dict)

    def formar_coaliciones(self, modelo: ModeloCoca) -> None:
        p = self.parametros
        for campesino in modelo.campesinos:
            campesino.coalicion_id = 0
        self.coaliciones, self._repartos = [], {}
        self.disueltas_tick = self.evaluadas_tick = 0
        self.nucleo_no_vacio_tick = self.shapley_en_nucleo_tick = 0
        # X₁₀: posición de la riqueza entre 0 y 1 (rango percentil)
        orden = np.argsort(np.argsort([c.riqueza for c in modelo.campesinos]))
        n = max(len(modelo.campesinos) - 1, 1)
        self._riqueza_normalizada = {id(c): r / n for c, r in zip(modelo.campesinos, orden)}

        elegibles = [c for c in modelo.campesinos if c.confianza > p.umbral_confianza]
        for campesino in modelo._orden_aleatorio(elegibles):
            if campesino.coalicion_id != 0:
                continue
            otros = [v for v in campesino.vecinos if v is not campesino
                     and v.confianza > p.umbral_confianza and v.coalicion_id == 0]
            if not otros:
                continue  # NetLogo exige 2 potenciales contando al propio campesino
            k = min(p.tamano_maximo - 1, len(otros))
            elegidos = [otros[i] for i in modelo.rng.choice(len(otros), size=k, replace=False)]
            nueva = [campesino, *elegidos]
            for miembro in nueva:
                miembro.coalicion_id = len(self.coaliciones) + 1
            self.coaliciones.append(nueva)
        self.formadas_tick = len(self.coaliciones)
        self._tamano_promedio = (
            float(np.mean([len(c) for c in self.coaliciones])) if self.coaliciones else 0.0
        )

    def _datos(self, miembro: Campesino) -> _DatosMiembro:
        p, modelo = self.parametros, miembro.model
        params = modelo.params_efectivos
        es_coop = miembro.estado in ("cacao", "coca_legal")
        vecinos = miembro.actualizar_vecinos()
        num_c = sum(1 for v in vecinos if v.estado in ("cacao", "coca_legal"))
        base = calcular_pago_dilema(es_coop, num_c, len(vecinos) - num_c, miembro.ingreso_legal,
                                    miembro.subsidios, miembro.ingreso_ilicito, params.escala)
        f, c = miembro.fila, miembro.columna
        x2 = float(modelo.entorno.economia_alternativa[f, c])
        x10 = self._riqueza_normalizada.get(id(miembro), 0.0)
        aporte = (p.alfa2 * x2 + p.alfa10 * x10) * abs(base)
        sancion = 0.0
        if not es_coop:
            # E_i: pérdida esperada del pago del desertor. La probabilidad de detección combina
            # el monitoreo (prob_erradicacion), V₁ (presencia ilícita) y V₃ (confianza)
            presencia = float(modelo.entorno.presencia_ilicita[f, c])
            deteccion = params.prob_erradicacion * (1.0 - presencia) * miembro.confianza
            sancion = deteccion * max(base, 0.0)
        return _DatosMiembro(base, aporte, sancion, not es_coop)

    def juego(self, miembros: Sequence[Campesino]) -> JuegoCooperativo:
        """Juego cooperativo de la coalición con la v(S) de la tesis (jugadores 0..n−1)."""
        p = self.parametros
        datos = [self._datos(m) for m in miembros]
        cumplimiento = miembros[0].model.cumplimiento_actual

        def v(s: frozenset) -> float:
            if not s:
                return 0.0
            valor = sum(datos[i].base + datos[i].aporte - datos[i].sancion for i in s)
            if not any(datos[i].ilicito for i in s):  # B(S): prima por cero desvíos
                bases = max(sum(datos[i].base for i in s), 0.0)
                valor += p.beta * cumplimiento * bases * (len(s) - 1) / (p.tamano_maximo - 1)
            return valor

        return JuegoCooperativo(range(len(miembros)), v)

    def _reparto(self, id_coalicion: int) -> dict[int, float]:
        if id_coalicion not in self._repartos:
            miembros = self.coaliciones[id_coalicion - 1]
            juego = self.juego(miembros)
            phi = shapley(juego)
            self._repartos[id_coalicion] = {id(m): phi[i] for i, m in enumerate(miembros)}
            self.evaluadas_tick += 1
            if self.registrar_nucleo:
                resultado = nucleo(juego)
                self.nucleo_no_vacio_tick += resultado.no_vacio
                self.shapley_en_nucleo_tick += en_nucleo(juego, phi)
        return self._repartos[id_coalicion]

    def calcular_pago(self, campesino: Campesino, es_coop: bool, num_c: int, num_d: int) -> float:
        params = campesino.model.params_efectivos
        individual = calcular_pago_dilema(es_coop, num_c, num_d, campesino.ingreso_legal,
                                          campesino.subsidios, campesino.ingreso_ilicito,
                                          params.escala)
        id_coalicion = campesino.coalicion_id
        phi = self._reparto(id_coalicion)[id(campesino)]
        margen = (1.0 - self.parametros.umbral_salida) * abs(individual)
        if phi < individual - margen:
            for miembro in self.coaliciones[id_coalicion - 1]:
                miembro.coalicion_id = 0
            self.disueltas_tick += 1
            return float(individual)
        return float(phi)

    def tamano_promedio(self) -> float:
        return self._tamano_promedio
