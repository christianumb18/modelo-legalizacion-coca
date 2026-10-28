"""Exporta desde NetLogo el departamento que `gis:apply-coverage` asigna a cada parche.

Genera data/referencia/departamentos_netlogo_50x50.csv, la rejilla de departamentos que usa
el entorno en Python (src/coca_abm/environment.py). Así ambos modelos comparten el mismo
territorio: 636 parches dentro de Colombia, Nariño 20 y Cauca 16.

El modelo del repositorio no se modifica: se copia junto con el shapefile a una carpeta
temporal, se le agrega un experimento que solo ejecuta `setup-gis` y escribe el CSV, y se
corre NetLogo sin interfaz. Requiere el shapefile (python scripts/descargar_shapefile.py).

Usa NetLogo 6.4.0, la versión oficial de las corridas (decisión D-04). Si la instalación no
trae Java propio (runtime/bin/java.exe), usa el `java` del PATH.

Uso:  python scripts/exportar_rejilla_netlogo.py [--netlogo "C:/Program Files/NetLogo 6.4.0"]
"""

import argparse
import csv
import shutil
import subprocess
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MODELO = RAIZ / "netlogo" / "Legalizacion_Coca_Colombia_v0.nlogo"
GIS = RAIZ / "data" / "gis"
SALIDA = RAIZ / "data" / "referencia" / "departamentos_netlogo_50x50.csv"
NETLOGO = Path("C:/Program Files/NetLogo 6.4.0")

EXPERIMENTO = """  <experiment name="exportar_rejilla" repetitions="1" runMetricsEveryStep="false">
    <setup>ca setup-gis
file-open "rejilla.csv"
ask patches [ file-print (word pxcor "," pycor "," departamento) ]
file-close</setup>
    <go>stop</go>
    <timeLimit steps="1"/>
    <metric>count patches</metric>
  </experiment>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--netlogo", type=Path, default=NETLOGO,
                        help="carpeta de instalación de NetLogo")
    args = parser.parse_args()
    jar = next((args.netlogo / "app").glob("netlogo-*.jar"))
    java = args.netlogo / "runtime" / "bin" / "java.exe"
    if not java.exists():
        java = Path(shutil.which("java") or "java")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        modelo = tmp / MODELO.name
        texto = MODELO.read_text(encoding="utf-8")
        modelo.write_text(texto.replace("<experiments>\n", "<experiments>\n" + EXPERIMENTO, 1),
                          encoding="utf-8")
        for archivo in GIS.glob("gadm41_COL_1.*"):
            shutil.copy2(archivo, tmp / archivo.name)

        subprocess.run([
            str(java), "-Dfile.encoding=UTF-8",
            f"-Dnetlogo.extensions.dir={args.netlogo / 'extensions'}",
            "--add-exports=java.base/java.lang=ALL-UNNAMED",
            "--add-exports=java.desktop/sun.awt=ALL-UNNAMED",
            "--add-exports=java.desktop/sun.java2d=ALL-UNNAMED",
            "-classpath", str(jar), "org.nlogo.headless.Main",
            "--model", str(modelo), "--experiment", "exportar_rejilla",
            "--table", str(tmp / "tabla.csv"), "--threads", "1",
        ], cwd=tmp, check=True)

        filas = []
        with open(tmp / "rejilla.csv", encoding="utf-8") as f:
            for pxcor, pycor, departamento in csv.reader(f):
                # Fuera de Colombia `gis:apply-coverage` deja NaN, no "" (E16).
                if departamento == "NaN":
                    departamento = ""
                filas.append((int(pxcor), int(pycor), departamento))

    filas.sort(key=lambda fila: (-fila[1], fila[0]))
    with open(SALIDA, "w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f, lineterminator="\n")
        escritor.writerow(["pxcor", "pycor", "departamento"])
        escritor.writerows(filas)
    dentro = sum(1 for *_, d in filas if d)
    print(f"{SALIDA.relative_to(RAIZ)}: {len(filas)} parches, {dentro} dentro de Colombia")


if __name__ == "__main__":
    main()
