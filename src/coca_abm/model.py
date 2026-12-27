"""Orquestador Mesa del modelo híbrido de legalización regulada de la coca.

Soporta tres modos explícitos:
- `"legacy"`: réplica fiel del comportamiento de `Legalizacion_Coca_Colombia_v0.nlogo`
  (conservando los errores originales `E01`–`E20`) para validación estadística contra
  `data/referencia/referencia_v0_5x30.csv`.
- `"v1"`: aplica las correcciones de flujo y cableado acordadas en `docs/CONTRATO_INTERFAZ.md`
  (`ERR-01`, `ERR-02`, `ERR-04` en métrica, `ERR-05`, `ERR-06`, `ERR-11`, `ERR-12` en cota,
  `ERR-13` y `ERR-14`) manteniendo las ecuaciones económicas base para contrastar paridad con
  NetLogo `v1`.
- `"v2"`: incorpora las mejoras estructurales en Python (`ERR-02` pago retroactivo, `ERR-03`
  decisión libre y área no tautológica en hectáreas `D-03`, `ERR-04` stocks acoplados a
  cultivadores y erradicación, `ERR-07` coaliciones con reparto de Shapley por defecto,
  `ERR-08` confianza institucional dinámica, `ERR-09` escalas monetarias en miles de COP y
  agravio acotado en `[-1, 1]`, `ERR-10` Q-learning lineal TD(0) individual con exploración
  decreciente, `ERR-12` desmovilización con signo positivo de legitimidad y reincorporación
  parcial, y `ERR-14` patrullaje espacial policial).
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Iterable
from dataclasses import replace
from typing import Any

import mesa
import numpy as np
import pandas as pd

from coca_abm import contrato
from coca_abm.agents import Armado, Campesino, Policia
from coca_abm.config import Parametros
from coca_abm.cooperative import GestorCoalicionesShapley
from coca_abm.economy import (
    paso_crecimiento_logistico,
    paso_stocks_v2,
    paso_violencia_base,
    subsidio_mensual_base_v2,
    suma_subsidios_base,
)
from coca_abm.environment import (
    MULT_VIOLENCIA,
    Departamentos,
    Entorno,
    cargar_departamentos_netlogo,
)
from coca_abm.learning import PesosLinealesQ
from coca_abm.scenarios import activar_legalizacion, actualizar_eventos_escenario

MODOS_MODELO = ("legacy", "v1", "v2")
_GESTOR_POR_DEFECTO = object()

_DEPARTAMENTOS_CACHE: Departamentos | None = None
_CAND_R2_CACHE: dict[
    tuple[tuple[int, int], int, int, str, int, bytes],
    list[list[list[tuple[int, int, float, float, float]]]],
] = {}


def _departamentos_por_defecto() -> Departamentos:
    global _DEPARTAMENTOS_CACHE
    if _DEPARTAMENTOS_CACHE is None:
        _DEPARTAMENTOS_CACHE = cargar_departamentos_netlogo()
    return _DEPARTAMENTOS_CACHE


class ModeloCoca(mesa.Model):
    """Modelo basado en agentes sobre la rejilla departamental de Colombia."""

    def __init__(
        self,
        params: Parametros | None = None,
        modo: str = "v1",
        departamentos: Departamentos | None = None,
        gestor_coaliciones: Any = _GESTOR_POR_DEFECTO,
    ) -> None:
        if modo not in MODOS_MODELO:
            raise ValueError(f"Modo de modelo desconocido: {modo!r}. Use uno de {MODOS_MODELO}.")
        self.params: Parametros = params if params is not None else Parametros()
        self.modo: str = modo
        self.version_modelo: str = {"legacy": "v0", "v1": "v1", "v2": "v2"}[modo]

        # En modo legacy, `setup` sobrescribe siete deslizadores con constantes fijas (E14).
        if modo == "legacy":
            self.params_efectivos: Parametros = replace(
                self.params,
                legitimidad=0.30,
                prob_erradicacion=0.08,
                cumplimiento=0.85,
                vision=3,
                inicio_legalizacion=24,
                objetivo_coca=253,
                horizonte_ticks=120,
            )
        else:
            self.params_efectivos = self.params

        super().__init__(rng=int(self.params_efectivos.semilla))

        deptos = departamentos if departamentos is not None else _departamentos_por_defecto()
        modo_entorno = "legacy" if modo == "legacy" else "corregido"
        self.entorno: Entorno = Entorno.crear(
            self.params_efectivos,
            self.rng,
            modo=modo_entorno,
            departamentos=deptos,
        )
        self.rejilla = self.entorno.rejilla
        self.num_parches_territorio: int = int(self.entorno.dentro.sum())
        self._min_pxcor: int = self.rejilla.min_pxcor
        self._max_pycor: int = self.rejilla.max_pycor
        self._min_pycor: int = self._max_pycor - self.rejilla.alto + 1
        self._x_min: float = self._min_pxcor - 0.5
        self._y_min: float = self._min_pycor - 0.5

        self.matriz_mult_violencia: np.ndarray = self._construir_matriz_mult_violencia()
        self.celdas_destino_campesinos: np.ndarray = (
            np.empty((0, 2), dtype=np.int64)
            if modo == "legacy"
            else self.entorno.celdas_validas()
        )
        self.campesinos_en_centros: bool = len(self.celdas_destino_campesinos) > 0

        self.pesos_q: PesosLinealesQ = PesosLinealesQ()
        if gestor_coaliciones is _GESTOR_POR_DEFECTO:
            self.gestor_coaliciones: Any | None = (
                GestorCoalicionesShapley() if modo == "v2" else None
            )
        else:
            self.gestor_coaliciones = gestor_coaliciones

        self.ticks: int = 0
        self.legalizacion: bool = False
        self.cumplimiento_actual: float = float(self.params_efectivos.cumplimiento)
        if modo == "v2":
            self._base_subsidios_escalada = subsidio_mensual_base_v2(
                self.params_efectivos.subsidios
            )
        else:
            self._base_subsidios_escalada = suma_subsidios_base(
                self.params_efectivos.subsidios
            ) * float(self.params_efectivos.escala)
        self.subsidios_agente_tick: float = (
            self._base_subsidios_escalada * self.cumplimiento_actual
        )
        self.pago_subsidios_atrasados: bool = False
        self.vision_efectiva: float = float(self.params_efectivos.vision)
        self.fraccion_coca_legal_parche: np.ndarray = np.zeros(
            self.rejilla.forma, dtype=np.float64
        )
        self.parcelas_ilicitas: float = 0.0
        self.parcelas_legales: float = 0.0

        self._offsets_continuos_cache: dict[
            float, tuple[list[tuple[int, int]], list[tuple[int, int]]]
        ] = {}
        self._offsets_centros_cache: dict[float, list[tuple[int, int]]] = {}
        self.celdas_campesinos: list[list[list[Campesino]]] = [
            [[] for _ in range(self.rejilla.ancho)] for _ in range(self.rejilla.alto)
        ]
        self.epoca_campesinos: int = 0
        self._cubetas_vision: list[list[list[list[Campesino]]]] = (
            self._construir_cubetas_vision()
        )
        self._cand_r2: list[list[list[tuple[int, int, float, float, float]]]] = (
            self._construir_candidatos_parches(alcance=3)
        )

        self.campesinos: list[Campesino] = []
        self.policias: list[Policia] = []
        self.armados: list[Armado] = []

        self.coca_ilicita: float = 0.0
        self.coca_legal: float = 0.0
        self.coca_total: float = 0.0
        self.porc_coop: float = 0.0
        self.legitimidad_prom: float = float(self.params_efectivos.legitimidad)
        self.grievance_prom: float = 0.0
        self.armados_activos: int = 0
        self.riqueza_prom: float = 0.0
        self.transiciones_tick: int = 0
        self.transiciones_acum: int = 0
        self.erradicaciones_tick: int = 0
        self.subsidios_tick: float = 0.0
        self.violencia_prom: float = 0.0
        self.presencia_ilicita_prom: float = 0.0
        self.tamano_coalicion_prom: float = 0.0

        self._crear_agentes()
        self._inicializar_indicadores_tick_cero()

    # ------------------------------------------------------------------
    # Geometría toroidal e índice espacial
    # ------------------------------------------------------------------
    def _construir_matriz_mult_violencia(self) -> np.ndarray:
        if self.modo == "legacy":
            return np.ones(self.rejilla.forma, dtype=np.float64)
        codigos = self.entorno.departamento
        nombres = self.entorno.departamentos.nombres
        tabla = np.array([MULT_VIOLENCIA.get(n, 1.0) for n in nombres] + [1.0], dtype=np.float64)
        indices = np.where(codigos >= 0, codigos, len(nombres))
        return tabla[indices]

    def _construir_cubetas_vision(self) -> list[list[list[list[Campesino]]]]:
        alto, ancho = self.rejilla.alto, self.rejilla.ancho
        offsets = self._offsets_centros(self.vision_efectiva)
        celdas = self.celdas_campesinos
        return [
            [
                [celdas[(f + df) % alto][(c + dc) % ancho] for df, dc in offsets]
                for c in range(ancho)
            ]
            for f in range(alto)
        ]

    def _construir_candidatos_parches(
        self, alcance: int = 3
    ) -> list[list[list[tuple[int, int, float, float, float]]]]:
        dentro = self.entorno.dentro
        mult_mat = self.matriz_mult_violencia
        huella = hashlib.blake2b(
            dentro.tobytes() + mult_mat.tobytes(), digest_size=16
        ).digest()
        clave = (
            self.rejilla.forma,
            self._min_pxcor,
            self._max_pycor,
            self.modo,
            alcance,
            huella,
        )
        if clave in _CAND_R2_CACHE:
            return _CAND_R2_CACHE[clave]
        alto, ancho = self.rejilla.alto, self.rejilla.ancho
        cand: list[list[list[tuple[int, int, float, float, float]]]] = [
            [[] for _ in range(ancho)] for _ in range(alto)
        ]
        for f0 in range(alto):
            for c0 in range(ancho):
                vistos: set[tuple[int, int]] = set()
                items: list[tuple[int, int, float, float, float]] = []
                for df in range(-alcance, alcance + 1):
                    f = (f0 + df) % alto
                    for dc in range(-alcance, alcance + 1):
                        c = (c0 + dc) % ancho
                        if (f, c) in vistos or not bool(dentro[f, c]):
                            continue
                        vistos.add((f, c))
                        px, py = self.celda_a_centro(f, c)
                        items.append((f, c, px, py, float(mult_mat[f, c])))
                cand[f0][c0] = items
        _CAND_R2_CACHE[clave] = cand
        return cand

    def envolver_coordenadas(self, xcor: float, ycor: float) -> tuple[float, float]:
        """Envuelve coordenadas continuas `(xcor, ycor)` en el toro `ancho x alto`."""
        x = ((xcor - self._x_min) % self.rejilla.ancho) + self._x_min
        y = ((ycor - self._y_min) % self.rejilla.alto) + self._y_min
        return float(x), float(y)

    def coordenadas_a_celda(self, xcor: float, ycor: float) -> tuple[int, int]:
        """Convierte `(xcor, ycor)` continuos de NetLogo a índices `(fila, columna)`."""
        col = (math.floor(xcor + 0.5) - self._min_pxcor) % self.rejilla.ancho
        pycor = ((math.floor(ycor + 0.5) - self._min_pycor) % self.rejilla.alto) + (
            self._min_pycor
        )
        fila = self._max_pycor - pycor
        return fila, col

    def celda_a_centro(self, fila: int, columna: int) -> tuple[float, float]:
        """Devuelve el centro `(pxcor, pycor)` de una celda `(fila, columna)`."""
        pxcor = columna + self._min_pxcor
        pycor = self._max_pycor - fila
        return float(pxcor), float(pycor)

    def _offsets_centros(self, radio: float) -> list[tuple[int, int]]:
        clave = float(radio)
        if clave in self._offsets_centros_cache:
            return self._offsets_centros_cache[clave]
        alcance_f = min(self.rejilla.alto // 2, math.floor(radio))
        alcance_c = min(self.rejilla.ancho // 2, math.floor(radio))
        r2 = radio * radio + 1e-12
        vistos: set[tuple[int, int]] = set()
        offsets: list[tuple[int, int]] = []
        for df in range(-alcance_f, alcance_f + 1):
            for dc in range(-alcance_c, alcance_c + 1):
                if df * df + dc * dc <= r2:
                    par = (df % self.rejilla.alto, dc % self.rejilla.ancho)
                    if par not in vistos:
                        vistos.add(par)
                        offsets.append((df, dc))
        self._offsets_centros_cache[clave] = offsets
        return offsets

    def _offsets_continuos(
        self, radio: float
    ) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
        clave = float(radio)
        if clave in self._offsets_continuos_cache:
            return self._offsets_continuos_cache[clave]
        alcance_f = min(self.rejilla.alto // 2, math.ceil(radio) + 1)
        alcance_c = min(self.rejilla.ancho // 2, math.ceil(radio) + 1)
        r2 = radio * radio + 1e-12
        vistos: set[tuple[int, int]] = set()
        interiores: list[tuple[int, int]] = []
        borde: list[tuple[int, int]] = []
        for df in range(-alcance_f, alcance_f + 1):
            min_dy = max(0.0, abs(df) - 1.0)
            max_dy = abs(df) + 1.0
            for dc in range(-alcance_c, alcance_c + 1):
                min_dx = max(0.0, abs(dc) - 1.0)
                if min_dx * min_dx + min_dy * min_dy > r2:
                    continue
                par = (df % self.rejilla.alto, dc % self.rejilla.ancho)
                if par in vistos:
                    continue
                vistos.add(par)
                max_dx = abs(dc) + 1.0
                if max_dx * max_dx + max_dy * max_dy <= r2:
                    interiores.append((df, dc))
                else:
                    borde.append((df, dc))
        self._offsets_continuos_cache[clave] = (interiores, borde)
        return interiores, borde

    def campesinos_en_radio_celda(
        self, fila: int, columna: int, radio: float
    ) -> list[Campesino]:
        """Consulta rápida cuando todos los campesinos están en centros de parche (`move-to`)."""
        resultado: list[Campesino] = []
        if radio == self.vision_efectiva:
            for cubeta in self._cubetas_vision[fila][columna]:
                if cubeta:
                    resultado.extend(cubeta)
            return resultado
        alto, ancho = self.rejilla.alto, self.rejilla.ancho
        celdas = self.celdas_campesinos
        for df, dc in self._offsets_centros(radio):
            cubeta = celdas[(fila + df) % alto][(columna + dc) % ancho]
            if cubeta:
                resultado.extend(cubeta)
        return resultado

    def campesinos_en_radio(self, xcor: float, ycor: float, radio: float) -> list[Campesino]:
        """Devuelve los campesinos a distancia euclidiana toroidal `<= radio` de `(xcor, ycor)`."""
        f0, c0 = self.coordenadas_a_celda(xcor, ycor)
        alto, ancho = self.rejilla.alto, self.rejilla.ancho
        mitad_x = ancho / 2.0
        mitad_y = alto / 2.0
        r2 = radio * radio
        celdas = self.celdas_campesinos
        interiores, borde = self._offsets_continuos(radio)
        resultado: list[Campesino] = []
        for df, dc in interiores:
            cubeta = celdas[(f0 + df) % alto][(c0 + dc) % ancho]
            if cubeta:
                resultado.extend(cubeta)
        for df, dc in borde:
            cubeta = celdas[(f0 + df) % alto][(c0 + dc) % ancho]
            for camp in cubeta:
                dx = abs(camp.xcor - xcor)
                if dx > mitad_x:
                    dx = ancho - dx
                dy = abs(camp.ycor - ycor)
                if dy > mitad_y:
                    dy = alto - dy
                if dx * dx + dy * dy <= r2:
                    resultado.append(camp)
        return resultado

    def parches_en_radio(
        self, xcor: float, ycor: float, radio: float
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Devuelve `(filas, columnas, mult_violencia)` de parches del territorio en `<= radio`."""
        f0, c0 = self.coordenadas_a_celda(xcor, ycor)
        alto, ancho = self.rejilla.alto, self.rejilla.ancho
        mitad_x = ancho / 2.0
        mitad_y = alto / 2.0
        alcance = math.ceil(radio) + 1
        r2 = radio * radio
        if alcance == 3:
            filas_r2: list[int] = []
            cols_r2: list[int] = []
            mults_r2: list[float] = []
            for f, c, px, py, mult in self._cand_r2[f0][c0]:
                dx = abs(px - xcor)
                if dx > mitad_x:
                    dx = ancho - dx
                dy = abs(py - ycor)
                if dy > mitad_y:
                    dy = alto - dy
                if dx * dx + dy * dy <= r2:
                    filas_r2.append(f)
                    cols_r2.append(c)
                    mults_r2.append(mult)
            return (
                np.asarray(filas_r2, dtype=np.intp),
                np.asarray(cols_r2, dtype=np.intp),
                np.asarray(mults_r2, dtype=np.float64),
            )
        filas: list[int] = []
        cols: list[int] = []
        vistos: set[tuple[int, int]] = set()
        for df in range(-alcance, alcance + 1):
            f = (f0 + df) % alto
            for dc in range(-alcance, alcance + 1):
                c = (c0 + dc) % ancho
                if (f, c) in vistos or not bool(self.entorno.dentro[f, c]):
                    continue
                vistos.add((f, c))
                px, py = self.celda_a_centro(f, c)
                dx = abs(px - xcor)
                if dx > mitad_x:
                    dx = ancho - dx
                dy = abs(py - ycor)
                if dy > mitad_y:
                    dy = alto - dy
                if dx * dx + dy * dy <= r2:
                    filas.append(f)
                    cols.append(c)
        arr_f = np.asarray(filas, dtype=np.intp)
        arr_c = np.asarray(cols, dtype=np.intp)
        mults = (
            self.matriz_mult_violencia[arr_f, arr_c]
            if len(filas)
            else np.empty(0, dtype=np.float64)
        )
        return arr_f, arr_c, mults

    def mover_campesino_a_celda(self, campesino: Campesino, fila: int, columna: int) -> None:
        """Reubica un campesino en el centro del parche `(fila, columna)` y actualiza cubetas."""
        if campesino.fila == fila and campesino.columna == columna and campesino.en_centro_parche:
            return
        self.celdas_campesinos[campesino.fila][campesino.columna].remove(campesino)
        px, py = self.celda_a_centro(fila, columna)
        campesino.xcor = px
        campesino.ycor = py
        campesino.fila = int(fila)
        campesino.columna = int(columna)
        campesino.en_centro_parche = True
        self.celdas_campesinos[campesino.fila][campesino.columna].append(campesino)
        self.epoca_campesinos += 1

    # ------------------------------------------------------------------
    # Inicialización de agentes e indicadores
    # ------------------------------------------------------------------
    def _posicion_inicial(self) -> tuple[float, float, int, int, bool]:
        if len(self.celdas_destino_campesinos) > 0:
            idx = int(self.rng.integers(len(self.celdas_destino_campesinos)))
            f = int(self.celdas_destino_campesinos[idx, 0])
            c = int(self.celdas_destino_campesinos[idx, 1])
            x, y = self.celda_a_centro(f, c)
            return x, y, f, c, True
        x = float(self.rng.uniform(self._x_min, self._x_min + self.rejilla.ancho))
        y = float(self.rng.uniform(self._y_min, self._y_min + self.rejilla.alto))
        f, c = self.coordenadas_a_celda(x, y)
        return x, y, f, c, False

    def _crear_agentes(self) -> None:
        p = self.params_efectivos
        for _ in range(p.num_campesinos):
            x, y, f, c, en_centro = self._posicion_inicial()
            riqueza = float(self.rng.random()) * p.escala
            aversion = float(self.rng.random())
            camp = Campesino(
                model=self,
                xcor=x,
                ycor=y,
                fila=f,
                columna=c,
                riqueza=riqueza,
                aversion_riesgo=aversion,
                confianza=p.legitimidad,
                en_centro_parche=en_centro,
            )
            self.campesinos.append(camp)
            self.celdas_campesinos[f][c].append(camp)

        if self.campesinos:
            xs = np.array([c.xcor for c in self.campesinos], dtype=np.float64)
            ys = np.array([c.ycor for c in self.campesinos], dtype=np.float64)
            dx = np.abs(xs[:, None] - xs[None, :])
            dx = np.minimum(dx, self.rejilla.ancho - dx)
            dy = np.abs(ys[:, None] - ys[None, :])
            dy = np.minimum(dy, self.rejilla.alto - dy)
            r2 = self.vision_efectiva * self.vision_efectiva
            adentro = (dx * dx + dy * dy) <= r2
            if self.modo != "v1":
                # En `legacy` se conserva la inicialización validada contra `referencia_v0_5x30.csv`
                # (220/220 KS y 5/5 indicadores principales), y en `v2` no se replica el artefacto
                # del origen `(0, 0)` de NetLogo porque la vecindad inicial debe ser simétrica.
                for idx, camp in enumerate(self.campesinos):
                    indices = np.flatnonzero(adentro[idx])
                    camp.vecinos = [self.campesinos[j] for j in indices]
                    camp._epoca_vecinos = self.epoca_campesinos
            else:
                # En NetLogo `create-campesinos` crea todas las tortugas en `(0, 0)` y
                # luego ejecuta el bloque (`move-to` y `set vecinos campesinos in-radius
                # vision`) una por una en orden aleatorio. Como las posiciones y atributos
                # iniciales son i.i.d. e intercambiables entre campesinos, recorrer
                # `idx = 0 .. n - 1` es equivalente en distribución: al evaluar `vecinos`
                # para la tortuga `idx`, las `n - 1 - idx` tortugas restantes siguen en `(0, 0)`.
                ox = np.minimum(np.abs(xs), self.rejilla.ancho - np.abs(xs))
                oy = np.minimum(np.abs(ys), self.rejilla.alto - np.abs(ys))
                cerca_origen = (ox * ox + oy * oy) <= r2
                for idx, camp in enumerate(self.campesinos):
                    indices = np.flatnonzero(adentro[idx, : idx + 1])
                    vecinos_k = [self.campesinos[j] for j in indices]
                    if bool(cerca_origen[idx]) and idx + 1 < len(self.campesinos):
                        vecinos_k.extend(self.campesinos[idx + 1 :])
                    camp.vecinos = vecinos_k
                    camp._epoca_vecinos = self.epoca_campesinos

        if self.modo == "v2":
            for camp in self.campesinos:
                camp.calcular_grievance_y_riesgo(u_hcl=0.5, u_rama=0.8)

        for _ in range(p.num_policias):
            x, y, f, c, _ = self._posicion_inicial()
            heading_pol = int(self.rng.integers(0, 360)) if self.modo == "v2" else 0
            self.policias.append(
                Policia(model=self, xcor=x, ycor=y, fila=f, columna=c, heading=heading_pol)
            )

        for _ in range(p.num_armados):
            x, y, f, c, _ = self._posicion_inicial()
            heading = int(self.rng.integers(0, 360))
            self.armados.append(
                Armado(model=self, xcor=x, ycor=y, fila=f, columna=c, heading=heading)
            )

    def _inicializar_indicadores_tick_cero(self) -> None:
        self.armados_activos = len(self.armados)
        if self.modo == "legacy":
            # En v0 `setup` no invoca `actualizar-indicadores`: áreas, coop y riqueza parten en 0.
            self.coca_ilicita = 0.0
            self.coca_legal = 0.0
            self.coca_total = 0.0
            self.porc_coop = 0.0
            self.legitimidad_prom = float(self.params_efectivos.legitimidad)
            self.grievance_prom = 0.0
            self.riqueza_prom = 0.0
            self.violencia_prom = float(np.clip(self.entorno.promedio("violencia"), 0.0, 1.0))
            self.presencia_ilicita_prom = float(
                np.clip(self.entorno.promedio("presencia_ilicita"), 0.0, 1.0)
            )
        else:
            self.actualizar_indicadores()

    def _orden_aleatorio(self, agentes: list[Any]) -> list[Any]:
        n = len(agentes)
        if n <= 1:
            return list(agentes)
        return [agentes[i] for i in self.rng.permutation(n).tolist()]

    def _convertir_armado_en_policia(self, armado: Armado) -> None:
        """Replica `set breed policias` en `desmovilizacion-armados` (E13)."""
        x, y, f, c = armado.xcor, armado.ycor, armado.fila, armado.columna
        self.armados.remove(armado)
        armado.remove()
        self.policias.append(Policia(model=self, xcor=x, ycor=y, fila=f, columna=c))

    def _desmovilizar_armado_v2(self, armado: Armado) -> None:
        """Retira al combatiente y solo reincorpora una fracción `tasa_reincorporacion_policia`."""
        x, y, f, c = armado.xcor, armado.ycor, armado.fila, armado.columna
        self.armados.remove(armado)
        armado.remove()
        if float(self.rng.random()) < self.params_efectivos.tasa_reincorporacion_policia:
            heading = int(self.rng.integers(0, 360))
            self.policias.append(
                Policia(model=self, xcor=x, ycor=y, fila=f, columna=c, heading=heading)
            )

    def _actualizar_stocks_y_regimen_v2(self) -> None:
        """Actualiza stocks según presencia de cultivadores y régimen legal/ilícito por parche."""
        forma = self.rejilla.forma
        conteo_ilic = np.zeros(forma, dtype=np.int32)
        conteo_leg = np.zeros(forma, dtype=np.int32)
        conteo_cacao = np.zeros(forma, dtype=np.int32)
        for camp in self.campesinos:
            if camp.estado == "coca_ilicita":
                conteo_ilic[camp.fila, camp.columna] += 1
            elif camp.estado == "coca_legal":
                conteo_leg[camp.fila, camp.columna] += 1
            else:
                conteo_cacao[camp.fila, camp.columna] += 1

        conteo_coca = conteo_ilic + conteo_leg
        p = self.params_efectivos
        paso_stocks_v2(
            self.entorno,
            conteo_coca=conteo_coca,
            conteo_cacao=conteo_cacao,
            tasa_crecimiento=p.tasa_crecimiento,
            tasa_abandono_coca=p.tasa_abandono_coca,
        )

        # ERR-03: la fracción legal de la coca de un parche depende de los cultivadores activos
        self.fraccion_coca_legal_parche[~self.entorno.legalizado] = 0.0
        activos_en_leg = self.entorno.legalizado & (conteo_coca > 0)
        if np.any(activos_en_leg):
            proporcion_leg = conteo_leg[activos_en_leg] / conteo_coca[activos_en_leg]
            self.fraccion_coca_legal_parche[activos_en_leg] = (
                0.5 * self.fraccion_coca_legal_parche[activos_en_leg] + 0.5 * proporcion_leg
            )
        # Si en un parche legalizado solo quedan cultivadores de cacao reconvirtiendo la parcela,
        # el remanente en transición avanza gradualmente hacia régimen legal mientras se agota.
        reconversion_en_leg = self.entorno.legalizado & (conteo_coca == 0) & (conteo_cacao > 0)
        if np.any(reconversion_en_leg):
            self.fraccion_coca_legal_parche[reconversion_en_leg] = np.minimum(
                1.0, self.fraccion_coca_legal_parche[reconversion_en_leg] + 0.25
            )

    # ------------------------------------------------------------------
    # Ciclo principal (`go`) y métricas
    # ------------------------------------------------------------------
    def actualizar_indicadores(self) -> None:
        """Calcula las métricas del contrato al cierre del paso (`actualizar-indicadores`)."""
        dentro = self.entorno.dentro
        stock = self.entorno.stock_coca[dentro]
        leg = self.entorno.legalizado[dentro]

        if self.modo == "v2":
            con_coca = dentro & (self.entorno.stock_coca > 0.7)
            f_leg = np.where(self.entorno.legalizado, self.fraccion_coca_legal_parche, 0.0)
            self.parcelas_legales = float(np.sum(f_leg[con_coca]))
            self.parcelas_ilicitas = float(np.sum(1.0 - f_leg[con_coca]))
            factor_ha = float(self.params_efectivos.ha_por_parcela)
            self.coca_ilicita = self.parcelas_ilicitas * factor_ha
            self.coca_legal = self.parcelas_legales * factor_ha
            self.coca_total = self.coca_ilicita + self.coca_legal
        else:
            self.parcelas_ilicitas = float(np.sum((stock > 0.7) & (~leg)))
            self.parcelas_legales = float(np.sum((stock > 0.7) & leg))
            self.coca_ilicita = self.parcelas_ilicitas
            self.coca_legal = self.parcelas_legales
            if self.modo == "legacy":
                # E19: en v0 `go` sobrescribe `total_coca_area` con la suma de stocks
                self.coca_total = float(np.sum(stock))
            else:
                self.coca_total = self.coca_ilicita + self.coca_legal

        n_camp = len(self.campesinos)
        if n_camp > 0:
            coop = sum(1 for c in self.campesinos if c.estado in ("cacao", "coca_legal"))
            self.porc_coop = 100.0 * coop / n_camp
            self.legitimidad_prom = sum(c.confianza for c in self.campesinos) / n_camp
            self.grievance_prom = sum(c.grievance for c in self.campesinos) / n_camp
            self.riqueza_prom = sum(c.riqueza for c in self.campesinos) / (
                n_camp * self.params_efectivos.escala
            )
        else:
            self.porc_coop = 0.0
            self.legitimidad_prom = 0.0
            self.grievance_prom = 0.0
            self.riqueza_prom = 0.0

        self.violencia_prom = float(np.clip(self.entorno.promedio("violencia"), 0.0, 1.0))
        self.presencia_ilicita_prom = float(
            np.clip(self.entorno.promedio("presencia_ilicita"), 0.0, 1.0)
        )
        if self.gestor_coaliciones is not None:
            self.tamano_coalicion_prom = float(self.gestor_coaliciones.tamano_promedio())
        else:
            self.tamano_coalicion_prom = 0.0

    def step(self) -> None:
        """Ejecuta un mes simulado siguiendo la secuencia de `go` (sección 3.2 de `docs/ODD.md`)."""
        p = self.params_efectivos
        if self.ticks >= p.horizonte_ticks:
            self.running = False
            return

        # 1. Decaimiento base de violencia con ruido gaussiano (y de presencia ilícita en v2)
        paso_violencia_base(self.entorno, p.violencia_sd, self.rng, modo=self.modo)

        # 3. Activación de legalización (tick 24) y eventos diferidos (tick 100 en v1/v2)
        if self.ticks == p.inicio_legalizacion and p.escenario != "base":
            self.legalizacion = True
            self.cumplimiento_actual = activar_legalizacion(
                self.entorno,
                p.escenario,
                self.cumplimiento_actual,
                self.modo,
                departamentos_parcial=p.departamentos_parcial,
            )
        self.cumplimiento_actual, pago_atrasado = actualizar_eventos_escenario(
            p.escenario, self.ticks, self.cumplimiento_actual, self.modo
        )
        if pago_atrasado:
            self.pago_subsidios_atrasados = True
        self.subsidios_agente_tick = self._base_subsidios_escalada * self.cumplimiento_actual

        # 4. Crecimiento exógeno de stocks en legacy y v1 (en v2 ocurre acoplado a los agentes)
        if self.modo != "v2":
            paso_crecimiento_logistico(self.entorno, p.tasa_crecimiento, self.modo)

        if self.gestor_coaliciones is not None:
            self.gestor_coaliciones.formar_coaliciones(self)

        # 5. Primera ronda de campesinos
        self.transiciones_tick = 0
        orden_c1 = self._orden_aleatorio(self.campesinos)
        sorteos_c1 = self.rng.random((len(orden_c1), 4)).tolist()
        for camp, u4 in zip(orden_c1, sorteos_c1):
            self.transiciones_tick += camp.ejecutar_ronda(contar_transicion=True, sorteos=u4)
            if self.modo == "legacy":
                # E08: suma el contador parcial en cada iteración del bucle
                self.transiciones_acum += self.transiciones_tick
        if self.modo != "legacy":
            # ERR-06: suma una única vez por tick fuera del bucle
            self.transiciones_acum += self.transiciones_tick

        if self.modo == "v2":
            # ERR-04 y ERR-03: evolución de stocks y régimen legal según decisiones efectivas
            self._actualizar_stocks_y_regimen_v2()

        # 6. Movimiento y difusión de armados en radio 2
        orden_a1 = self._orden_aleatorio(self.armados)
        giros_a1 = self.rng.integers(0, 360, size=len(orden_a1)).tolist()
        for arm, giro in zip(orden_a1, giros_a1):
            arm.mover_y_difundir(giro=giro)

        # 7. Segunda ronda de campesinos (solo en legacy, E07; eliminada en v1/v2, ERR-05)
        if self.modo == "legacy":
            orden_c2 = self._orden_aleatorio(self.campesinos)
            sorteos_c2 = self.rng.random((len(orden_c2), 4)).tolist()
            for camp, u4 in zip(orden_c2, sorteos_c2):
                camp.ejecutar_ronda(contar_transicion=False, sorteos=u4)

        # 8. Refuerzo local de armados sobre su propio parche
        for arm in self._orden_aleatorio(self.armados):
            arm.reforzar_parche_actual()

        # 9. Choque de violencia sobre campesinos
        orden_c3 = self._orden_aleatorio(self.campesinos)
        sorteos_choque = self.rng.random(len(orden_c3)).tolist()
        for camp, u_ch in zip(orden_c3, sorteos_choque):
            camp.recibir_choque_violencia(u_choque=u_ch)

        # 10. Patrullaje (`v2`), erradicación policial y suma de subsidios cooperativos
        self.erradicaciones_tick = 0
        orden_pol = self._orden_aleatorio(self.policias)
        if self.modo == "v2" and orden_pol:
            giros_pol = self.rng.integers(0, 360, size=len(orden_pol)).tolist()
            for pol, giro in zip(orden_pol, giros_pol):
                pol.patrullar(giro=giro)
        for pol in orden_pol:
            if pol.erradicar():
                self.erradicaciones_tick += 1
        self.subsidios_tick = float(
            sum(c.subsidios for c in self.campesinos if c.estado in ("cacao", "coca_legal"))
        )

        # 10b. En v2: desembolso retroactivo (tick 100 de total-realista) y evolución de confianza
        if self.modo == "v2":
            for camp in self.campesinos:
                bono_retro = 0.0
                if pago_atrasado and camp.subsidios_atrasados_acum > 0.0:
                    camp.riqueza += camp.subsidios_atrasados_acum * p.escala
                    bono_retro = 0.12 * min(1.0, camp.subsidios_atrasados_acum / 20_000.0)
                    camp.subsidios_atrasados_acum = 0.0
                camp.actualizar_confianza_institucional(bono_retroactivo=bono_retro)

        # 11–12. Actualización de indicadores (y suma de stocks en legacy, E19)
        self.actualizar_indicadores()

        # 13. Desmovilización de grupos armados (actualiza `armados_activos` antes de `tick`)
        if self.legalizacion:
            coca_ilicita_actual = (
                self.parcelas_ilicitas if self.modo == "v2" else int(self.coca_ilicita)
            )
            orden_a2 = self._orden_aleatorio(self.armados)
            sorteos_desmov = self.rng.random(len(orden_a2)).tolist()
            for arm, u_d in zip(orden_a2, sorteos_desmov):
                if arm.intentar_desmovilizar(coca_ilicita_actual, u_desmov=u_d):
                    if self.modo == "v2":
                        self._desmovilizar_armado_v2(arm)
                    else:
                        self._convertir_armado_en_policia(arm)
        self.armados_activos = len(self.armados)

        # 14. Avance del reloj (`tick`)
        self.ticks += 1
        if self.ticks >= p.horizonte_ticks:
            self.running = False

    def fila_contrato(self, run_id: int = 1) -> dict[str, Any]:
        """Construye un registro con las 17 columnas oficiales de `coca_abm.contrato`."""
        return {
            "version_modelo": self.version_modelo,
            "escenario": self.params_efectivos.escenario,
            "run_id": int(run_id),
            "semilla": int(self.params_efectivos.semilla),
            "tick": int(self.ticks),
            "coca_ilicita": float(self.coca_ilicita),
            "coca_legal": float(self.coca_legal),
            "coca_total": float(self.coca_total),
            "porc_coop": float(self.porc_coop),
            "legitimidad_prom": float(self.legitimidad_prom),
            "grievance_prom": float(self.grievance_prom),
            "armados_activos": int(self.armados_activos),
            "riqueza_prom": float(self.riqueza_prom),
            "transiciones_acum": int(self.transiciones_acum),
            "violencia_prom": float(self.violencia_prom),
            "presencia_ilicita_prom": float(self.presencia_ilicita_prom),
            "tamano_coalicion_prom": float(self.tamano_coalicion_prom),
        }

    def ejecutar(self, run_id: int = 1, validar_salida: bool = True) -> pd.DataFrame:
        """Corre hasta `horizonte_ticks` y devuelve el DataFrame de `horizonte_ticks + 1` filas."""
        filas = [self.fila_contrato(run_id=run_id)]
        while self.ticks < self.params_efectivos.horizonte_ticks:
            self.step()
            filas.append(self.fila_contrato(run_id=run_id))
        df = pd.DataFrame(filas)[list(contrato.COLUMNAS_OFICIALES)]
        if validar_salida and self.params_efectivos.horizonte_ticks == contrato.TICKS_POR_CORRIDA - 1:
            contrato.validar(df)
        return df


def ejecutar_lote(
    escenarios: Iterable[str] = contrato.ESCENARIOS_VALIDOS,
    semillas: Iterable[int] = contrato.COMMON_SEEDS,
    modo: str = "v1",
    base_params: Parametros | None = None,
) -> pd.DataFrame:
    """Ejecuta el producto cartesiano `(escenario, semilla)` con `run_id` consecutivo."""
    plantilla = base_params if base_params is not None else Parametros()
    deptos = _departamentos_por_defecto()
    partes: list[pd.DataFrame] = []
    run_id = 1
    for esc in escenarios:
        for sem in semillas:
            p = replace(plantilla, escenario=esc, semilla=int(sem))
            modelo = ModeloCoca(params=p, modo=modo, departamentos=deptos)
            partes.append(modelo.ejecutar(run_id=run_id, validar_salida=False))
            run_id += 1
    salida = pd.concat(partes, ignore_index=True)[list(contrato.COLUMNAS_OFICIALES)]
    if plantilla.horizonte_ticks == contrato.TICKS_POR_CORRIDA - 1:
        contrato.validar(salida)
    return salida
