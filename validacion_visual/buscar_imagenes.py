"""Busca las imágenes satelitales de alta resolución disponibles para cada punto de la muestra de validación.

Uso:  python validacion_visual/buscar_imagenes.py      (desde la raíz del repositorio; necesita internet, sin cuenta)
Consulta el archivo público World Imagery Wayback de Esri: para cada punto recorre las versiones publicadas desde 2014,
se queda con las que muestran una imagen distinta y anota la FECHA DE CAPTURA (no la de publicación) y la resolución.
Escribe imagenes.json y arma la página revisar_puntos.html con la plantilla. No usa ni guarda el grupo de cada punto.
Con el argumento «pagina» solo rearma la página, sin volver a consultar.
"""
import json, math, sys, time, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

Z = 17                                                        # ~1 m por píxel; existe desde 2014 en toda la zona
CONF = "https://s3-us-west-2.amazonaws.com/config.maptiles.arcgis.com/waybackconfig.json"
BASE = "https://wayback.maptiles.arcgis.com/arcgis/rest/services/World_Imagery"


def bajar(url, intentos=3):
    for i in range(intentos):
        try:
            return json.load(u.urlopen(url, timeout=30))
        except Exception:
            if i == intentos - 1: return None
            time.sleep(1 + i)


def punto(r):
    n = 2 ** Z; x = int((r.lon + 180) / 360 * n); y = int((1 - math.asinh(math.tan(math.radians(r.lat))) / math.pi) / 2 * n)
    i, fechas = 0, {}
    while i < len(VER):
        m = bajar(f"{BASE}/MapServer/tilemap/{VER[i][1]}/{Z}/{y}/{x}")
        if not m or not m.get("data") or not m["data"][0]: break
        v = m.get("select", [VER[i][1]])[0]; i = POS.get(int(v), i)      # versión en que esa imagen apareció por primera vez
        q = bajar(f"{VER[i][2]}/6/query?f=json&geometry={r.lon},{r.lat}&geometryType=esriGeometryPoint&inSR=4326&spatialRel=esriSpatialRelIntersects&outFields=SRC_DATE2,SRC_RES&returnGeometry=false")
        a = [f["attributes"] for f in (q or {}).get("features", []) if f["attributes"].get("SRC_DATE2")]
        if a:
            f = time.strftime("%Y-%m-%d", time.gmtime(a[0]["SRC_DATE2"] / 1000)); fechas[f] = (VER[i][1], a[0].get("SRC_RES"))
        d = VER[i][0]; i += 1                                        # salta al menos cinco meses: basta un par de imágenes por año
        while i < len(VER) and (pd.Timestamp(d) - pd.Timestamp(VER[i][0])).days < 150: i += 1
    return r.id, [dict(fecha=f, version=v, res=s) for f, (v, s) in sorted(fechas.items())]


def pagina(P):
    S = json.load(open("validacion_visual/imagenes.json"))
    d = [dict(id=r.id, anio=int(r.anio_incendio), region=r.region, lon=r.lon, lat=r.lat, img=S.get(r.id, [])) for r in P.itertuples()]
    h = open("validacion_visual/plantilla_revision.html", encoding="utf-8").read().replace("/*DATOS*/[]", json.dumps(d, ensure_ascii=False, separators=(",", ":")))
    open("validacion_visual/revisar_puntos.html", "w", encoding="utf-8").write(h)


if __name__ == "__main__":
    P = pd.read_csv("validacion_visual/muestra_validacion.csv", encoding="utf-8-sig")
    if sys.argv[1:] != ["pagina"]:
        conf = bajar(CONF); VER = sorted(((v["itemTitle"][-11:-1], int(k), v["metadataLayerUrl"]) for k, v in conf.items()), reverse=True); POS = {k: i for i, (_, k, _) in enumerate(VER)}
        with ThreadPoolExecutor(24) as ex: S = dict(ex.map(punto, P.itertuples()))
        json.dump(S, open("validacion_visual/imagenes.json", "w"), indent=0)
        g = P.set_index("id").anio_incendio; antes = sum(any(int(i["fecha"][:4]) < g[k] for i in v) for k, v in S.items()); desp = sum(any(int(i["fecha"][:4]) >= g[k] + 2 for i in v) for k, v in S.items())
        print(f"{len(S)} puntos | con imagen anterior al año del incendio: {antes} | con imagen dos años después o más: {desp} | sin imagen: {sum(not v for v in S.values())}")
    pagina(P)
