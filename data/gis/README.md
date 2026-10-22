# Shapefile de departamentos

El modelo usa GADM 4.1, Colombia, nivel 1 (`gadm41_COL_1.*`). No se versiona porque la licencia de GADM no permite redistribuirlo.

**Opción 1 (recomendada):** desde la raíz del repositorio, `python scripts/descargar_shapefile.py`.

**Opción 2 (manual):**
1. Entrar a gadm.org/download_country.html y elegir Colombia.
2. Descargar el formato *Shapefile* (`gadm41_COL_shp.zip`).
3. Copiar los cinco archivos `gadm41_COL_1.shp`, `.shx`, `.dbf`, `.prj` y `.cpg` a esta carpeta y también a `netlogo/`.
