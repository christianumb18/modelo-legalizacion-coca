"""Descarga el shapefile GADM 4.1 de Colombia (nivel 1, departamentos).

Lo deja en data/gis/ (para Python) y lo copia a netlogo/ (NetLogo lo busca junto al modelo).
GADM es de uso libre para fines académicos y no comerciales; no se redistribuye en el repositorio.

Uso:  python scripts/descargar_shapefile.py
"""

import shutil
import urllib.request
import zipfile
from pathlib import Path

URL = "https://geodata.ucdavis.edu/gadm/gadm4.1/shp/gadm41_COL_shp.zip"
RAIZ = Path(__file__).resolve().parents[1]
DESTINO = RAIZ / "data" / "gis"
NETLOGO = RAIZ / "netlogo"
EXTENSIONES = (".shp", ".shx", ".dbf", ".prj", ".cpg")


def main() -> None:
    DESTINO.mkdir(parents=True, exist_ok=True)
    zip_path = DESTINO / "gadm41_COL_shp.zip"
    if not zip_path.exists():
        print(f"Descargando {URL} ...")
        urllib.request.urlretrieve(URL, zip_path)
    with zipfile.ZipFile(zip_path) as z:
        for ext in EXTENSIONES:
            nombre = f"gadm41_COL_1{ext}"
            with z.open(nombre) as origen, open(DESTINO / nombre, "wb") as salida:
                shutil.copyfileobj(origen, salida)
            shutil.copy2(DESTINO / nombre, NETLOGO / nombre)
            print(f"  {nombre} -> data/gis/ y netlogo/")
    print("Listo.")


if __name__ == "__main__":
    main()
