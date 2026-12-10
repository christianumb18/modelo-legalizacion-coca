"""Corre y guarda los lotes con los que abre la aplicación web.

Para cada versión del modelo (v1, v2 y legacy) corre la configuración inicial de la barra
lateral con los 5 escenarios y las semillas 1000..1004, y la guarda en
`app/precalculado/lote_<modo>.csv.gz`. En Streamlit Community Cloud cada corrida tarda varios
segundos; con estos archivos la primera vista de la app carga al instante.

Hay que volver a correrlo cuando cambie el comportamiento del modelo. La prueba
`tests/test_tablero.py::test_precalculados_coinciden_con_el_modelo` avisa si quedaron viejos.

Uso:  python scripts/precalcular_app.py [--procesos N]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ / "src") not in sys.path:
    sys.path.insert(0, str(RAIZ / "src"))

from coca_abm import ESCENARIOS
from coca_abm.tablero import (
    MODOS_PRECALCULADOS,
    SEMILLAS_PRECALCULADAS,
    configuracion_por_defecto,
    correr_lote,
    procesos_disponibles,
    ruta_precalculado,
)

CARPETA = RAIZ / "app" / "precalculado"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--procesos", type=int, default=procesos_disponibles())
    args = parser.parse_args()

    CARPETA.mkdir(parents=True, exist_ok=True)
    for modo in MODOS_PRECALCULADOS:
        inicio = time.perf_counter()
        df = correr_lote(configuracion_por_defecto(modo), ESCENARIOS, SEMILLAS_PRECALCULADAS,
                         procesos=args.procesos)
        ruta = ruta_precalculado(CARPETA, modo)
        df.to_csv(ruta, index=False, compression={"method": "gzip", "mtime": 0})
        print(f"{modo}: {len(df)} filas en {time.perf_counter() - inicio:.0f} s -> {ruta}",
              flush=True)


if __name__ == "__main__":
    main()
