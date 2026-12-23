"""Genera verdor_landsat.js: serie de verano (dic-mar) de NDVI y NBR de Landsat, 2009-2025, para pares emparejados
de bosque nativo quemado y no quemado (Colección 2, cohortes 2014-2021). No usa mapas de MapBiomas como desenlace.

Uso: python verdor_landsat.py -> pegar el .js en Earth Engine y lanzar su única tarea.
Muestra: hasta 500 pares por región, con probabilidad proporcional a la superficie que representa cada píxel quemado.
"""
import json
import numpy as np, pandas as pd
import fuegocausal as fc
exec(open("prep_col2.py").read())
pares, _ = fc.panel_apilado(df, cohortes=range(2014, 2022), grupos=["Bosque"], verbose=False)
pares = pares.reset_index(drop=True); pares["region"] = df.region.to_numpy()[pares.i_trat]; pares["w"] = df.w_muestral.to_numpy()[pares.i_trat]
rng = np.random.default_rng(2026); S = []
for r, x in pares.groupby("region"):
    n = min(500, len(x))
    if len(x) < 100: print("omitida", r, len(x)); continue
    j = rng.choice(len(x), n, replace=True, p=x.w / x.w.sum())           # con reposición: muestra autoponderada en la región
    S.append(x.iloc[j].assign(w_region=x.w.sum() / n))
S = pd.concat(S).reset_index(drop=True); S.to_csv("datos/col2/pares_verdor.csv", index=False)
ids = np.unique(np.r_[S.i_trat, S.i_ctrl]); print(len(S), "pares;", len(ids), "píxeles"); print(pd.crosstab(S.region, S.cohorte, margins=True))
P = [[int(i), round(float(df.lon[i]), 5), round(float(df.lat[i]), 5)] for i in ids]
js = """// Verdor (NDVI y NBR) de Landsat en pares de bosque nativo quemado y no quemado.
// Pegar en https://code.earthengine.google.com, pulsar Run, revisar la consola y lanzar la tarea.
// Salida: Google Drive, carpeta premio_mapbiomas_col3, archivo verdor_landsat.csv
var P = __P__;   // [id, lon, lat]
var A0 = 2009, A1 = 2025;                       // verano t = 1 dic (t-1) a 31 mar (t)
var pts = ee.FeatureCollection(ee.List(P).map(function (p) {
  p = ee.List(p);
  return ee.Feature(ee.Geometry.Point([p.getNumber(1), p.getNumber(2)]), {id: p.getNumber(0)});
}));
var ZONA = ee.Geometry.Rectangle([-74, -40, -69.5, -31.8]);
function indices(nir, red, swir2) {             // enmascara nubes, sombras y nieve; aplica la escala de Collection 2
  return function (im) {
    var qa = im.select("QA_PIXEL");
    var ok = qa.bitwiseAnd(1 << 1).eq(0).and(qa.bitwiseAnd(1 << 3).eq(0)).and(qa.bitwiseAnd(1 << 4).eq(0)).and(qa.bitwiseAnd(1 << 5).eq(0));
    var r = im.select([nir, red, swir2], ["n", "r", "s"]).multiply(0.0000275).add(-0.2);
    var val = r.gt(0).and(r.lt(1)).reduce(ee.Reducer.min());
    return r.normalizedDifference(["n", "r"]).rename("ndvi").addBands(r.normalizedDifference(["n", "s"]).rename("nbr"))
      .updateMask(ok).updateMask(val).toFloat();
  };
}
function col(id, a, b, f) { return ee.ImageCollection(id).filterBounds(ZONA).filterDate(a, b).map(f); }
var tm = indices("SR_B4", "SR_B3", "SR_B7"), oli = indices("SR_B5", "SR_B4", "SR_B7");
function verano(t) {
  var a = (t - 1) + "-12-01", b = t + "-04-01", c = ee.ImageCollection([]);
  if (t <= 2011) c = c.merge(col("LANDSAT/LT05/C02/T1_L2", a, b, tm));
  if (t <= 2021) c = c.merge(col("LANDSAT/LE07/C02/T1_L2", a, b, tm));
  if (t >= 2014) c = c.merge(col("LANDSAT/LC08/C02/T1_L2", a, b, oli));
  if (t >= 2022) c = c.merge(col("LANDSAT/LC09/C02/T1_L2", a, b, oli));
  return c;
}
var salida = ee.FeatureCollection([]);
for (var t = A0; t <= A1; t++) {
  var c = verano(t);
  if (t === A0 || t === 2017 || t === A1) print("Imágenes del verano " + t + " (debe ser mayor que 0):", c.size());
  var img = c.median().addBands(c.select("nbr").count().rename("n_obs").toFloat()).unmask(-9).set("anio", t);
  salida = salida.merge(img.reduceRegions({collection: pts, reducer: ee.Reducer.first(), scale: 30, tileScale: 4})
    .map((function (y) { return function (f) { return f.set("anio", y); }; })(t)));
}
print("Píxeles (debe ser " + P.length + "):", pts.size());
print("Ejemplo, un píxel en 2017 (ndvi y nbr entre -1 y 1):", verano(2017).median().reduceRegion({reducer: ee.Reducer.first(), geometry: ee.Geometry.Point([P[0][1], P[0][2]]), scale: 30}));
Export.table.toDrive({collection: salida, description: "verdor_landsat", folder: "premio_mapbiomas_col3",
  fileNamePrefix: "verdor_landsat", fileFormat: "CSV", selectors: ["id", "anio", "ndvi", "nbr", "n_obs"]});
"""
open("verdor_landsat.js", "w").write(js.replace("__P__", json.dumps(P, separators=(",", ":"))))
