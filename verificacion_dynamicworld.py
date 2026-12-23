"""Genera verificacion_dynamicworld.js: revisa con Dynamic World (Google/WRI, Sentinel-2 10 m), fuente independiente
de MapBiomas, los píxeles de bosque nativo quemado en que las Colecciones 2 y 3 coinciden o discrepan.

Uso: python verificacion_dynamicworld.py  -> pegar el .js en Earth Engine y lanzar su única tarea.
Cohortes 2017-2023 (Dynamic World parte a mediados de 2015): se compara el año previo con k = 1 (2022-2023) o k = 3.
"""
import json
import numpy as np, pandas as pd
import fuegocausal as fc
exec(open("prep_col3.py").read())
A3, A2 = list(fc.RESULTADOS[list(fc.RESULTADOS)[0]]), [18, 15, 24]
L3 = fc.matriz_lulc(df); L2 = df[[f"c2_{y}" for y in range(1999, 2025)]].to_numpy()
rng = np.random.default_rng(2026); filas = []
for g in range(2017, 2024):
    k = 1 if g >= 2022 else 3
    m = (df.fire_first == g).to_numpy() & np.isin(L3[:, g-1-1996], [3, 67]) & np.isin(L2[:, g-1-1999], [3, 59, 60, 67])
    c2, c3 = np.isin(L2[:, g+k-1999], A2), np.isin(L3[:, g+k-1996], A3)
    for t, s in [("ambas", c2 & c3), ("solo_col2", c2 & ~c3), ("solo_col3", ~c2 & c3), ("ninguna", ~c2 & ~c3)]:
        i = np.flatnonzero(m & s); n = 40 if t == "ninguna" else 60
        for j in rng.choice(i, min(n, len(i)), replace=False):
            filas.append([int(j), round(df.lon[j], 6), round(df.lat[j], 6), g, k, t])
P = pd.DataFrame(filas, columns=["id", "lon", "lat", "g", "k", "tipo"])
P.to_csv("datos/col3/puntos_dynamicworld.csv", index=False); print(pd.crosstab(P.g, P.tipo, margins=True))
js = """// Verificación con Dynamic World. Pegar en https://code.earthengine.google.com, pulsar Run y lanzar la tarea.
// Salida: Google Drive, carpeta premio_mapbiomas_col3, archivo verificacion_dynamicworld.csv
var P = __P__;   // [id, lon, lat, año del incendio, k, tipo]
var B = ["water","trees","grass","flooded_vegetation","crops","shrub_and_scrub","built","bare","snow_and_ice"];
function dw(anio, geom) {             // probabilidad media de cada clase en el año (sin imágenes -> -1)
  var col = ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterDate(anio + "-01-01", (anio + 1) + "-01-01").filterBounds(geom).select(B);
  var vacia = ee.Image.constant(B.map(function () { return -1; })).rename(B).toFloat();
  return ee.Image(ee.Algorithms.If(col.size().gt(0), col.mean().unmask(-1).toFloat(), vacia));
}
var salida = ee.FeatureCollection([]);
[2017,2018,2019,2020,2021,2022,2023].forEach(function (g) {
  var pts = P.filter(function (p) { return p[3] === g; });
  if (!pts.length) return;
  var k = pts[0][4];
  var fc = ee.FeatureCollection(pts.map(function (p) {
    return ee.Feature(ee.Geometry.Point([p[1], p[2]]).buffer(15).bounds(), {id: p[0], g: g, k: k, tipo: p[5]}); }));
  var img = dw(g - 1, fc.geometry()).rename(B.map(function (b) { return "pre_" + b; }))
      .addBands(dw(g + k, fc.geometry()).rename(B.map(function (b) { return "post_" + b; })));
  salida = salida.merge(img.reduceRegions({collection: fc, reducer: ee.Reducer.mean(), scale: 10, tileScale: 4}));
});
print("Píxeles por revisar (debe ser " + P.length + "):", salida.size());
var COLS = ["id", "g", "k", "tipo"].concat(B.map(function (b) { return "pre_" + b; }), B.map(function (b) { return "post_" + b; }));
Export.table.toDrive({collection: salida, description: "verificacion_dynamicworld", folder: "premio_mapbiomas_col3",
  fileNamePrefix: "verificacion_dynamicworld", fileFormat: "CSV", selectors: COLS});
"""
open("verificacion_dynamicworld.js", "w").write(js.replace("__P__", json.dumps(P[["id","lon","lat","g","k","tipo"]].values.tolist())))
