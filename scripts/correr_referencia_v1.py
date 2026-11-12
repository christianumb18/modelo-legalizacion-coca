"""Corre el lote oficial de NetLogo v1 y lo guarda en el formato del contrato de interfaz.

Ejecuta el experimento `referencia_v1_5x50` (5 escenarios x semillas 1000..1049, 250
corridas) de `netlogo/Legalizacion_Coca_Colombia_v1.nlogo` con NetLogo 6.4.0 sin interfaz
(decisión D-04), convierte la tabla de BehaviorSpace a las 17 columnas de
`coca_abm.contrato` y la valida (esquema, invariantes y cobertura de las 250 corridas).
Requiere el shapefile en `netlogo/` (python scripts/descargar_shapefile.py).

Uso:
    python scripts/correr_referencia_v1.py [--netlogo "C:/Program Files/NetLogo 6.4.0"] [--hilos 8]
    python scripts/correr_referencia_v1.py --tabla salida_behaviorspace.csv   # solo convierte
"""

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd

from coca_abm import contrato

RAIZ = Path(__file__).resolve().parents[1]
MODELO = RAIZ / "netlogo" / "Legalizacion_Coca_Colombia_v1.nlogo"
SALIDA = RAIZ / "data" / "referencia" / "referencia_v1_5x50.csv"
NETLOGO = Path("C:/Program Files/NetLogo 6.4.0")
EXPERIMENTO = "referencia_v1_5x50"


def correr_netlogo(netlogo: Path, tabla: Path, hilos: int) -> None:
    jar = next((netlogo / "app").glob("netlogo-*.jar"))
    java = netlogo / "runtime" / "bin" / "java.exe"
    if not java.exists():
        java = Path(shutil.which("java") or "java")
    subprocess.run([
        str(java), "-XX:MaxRAMPercentage=50", "-Dfile.encoding=UTF-8",
        f"-Dnetlogo.extensions.dir={netlogo / 'extensions'}",
        "--add-exports=java.base/java.lang=ALL-UNNAMED",
        "--add-exports=java.desktop/sun.awt=ALL-UNNAMED",
        "--add-exports=java.desktop/sun.java2d=ALL-UNNAMED",
        "-classpath", str(jar), "org.nlogo.headless.Main",
        "--model", str(MODELO), "--experiment", EXPERIMENTO,
        "--table", str(tabla), "--threads", str(hilos),
    ], cwd=MODELO.parent, check=True)


def convertir(tabla: Path) -> pd.DataFrame:
    crudo = pd.read_csv(tabla, skiprows=6)
    df = contrato.desde_behaviorspace(crudo, "v1").sort_values(["run_id", "tick"])
    df = df.reset_index(drop=True)
    contrato.validar(df)
    contrato.validar_cobertura_oficial(df, "v1")
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--netlogo", type=Path, default=NETLOGO,
                        help="carpeta de instalación de NetLogo 6.4.0")
    parser.add_argument("--hilos", type=int, default=4, help="corridas en paralelo")
    parser.add_argument("--tabla", type=Path,
                        help="tabla de BehaviorSpace ya generada (no corre NetLogo)")
    args = parser.parse_args()

    if args.tabla:
        df = convertir(args.tabla)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            tabla = Path(tmp) / "tabla.csv"
            correr_netlogo(args.netlogo, tabla, args.hilos)
            df = convertir(tabla)
    df.to_csv(SALIDA, index=False, lineterminator="\n")
    print(f"{SALIDA.relative_to(RAIZ)}: {df['run_id'].nunique()} corridas, {len(df)} filas")


if __name__ == "__main__":
    main()
