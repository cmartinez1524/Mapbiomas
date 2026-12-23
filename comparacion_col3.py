"""Colección 3: comparación con la Colección 2 sobre los MISMOS píxeles, frutales y viñas, e incendio de 2024.

Uso: python comparacion_col3.py   (requiere datos/col3/; escribe en resultados_col3/)
"""
import os
import numpy as np, pandas as pd
import fuegocausal as fc
exec(open("prep_col3.py").read())
RES = "resultados_col3/"; os.makedirs(RES, exist_ok=True)
R3 = fc.RESULTADOS; ANT = R3[list(R3)[0]]; DEG = R3["Degradación a matorral/pastizal"]
ANT2, DEG2 = {18, 15, 24}, {66, 12, 63}
pares, _ = fc.panel_apilado(df, cohortes=range(2014, 2022), verbose=False)
d2 = df.copy()                                   # mismos píxeles y pares, desenlace leído en la Colección 2
d2[[f"lulc_{y}" for y in range(1999, 2025)]] = df[[f"c2_{y}" for y in range(1999, 2025)]].to_numpy()
for y in (1996, 1997, 1998, 2025): d2[f"lulc_{y}"] = d2[f"lulc_{min(max(y, 1999), 2024)}"]
L2 = df[[f"c2_{y}" for y in range(1999, 2025)]].to_numpy()
G2 = {"Bosque": {3, 59, 60, 67}, "Matorral": {66}, "Pastizal/estepa": {12, 63}, "Silvicultura": {9}}


def fila(nombre, dif, **kw):
    r = fc.att_promedio_post(dif, 1, 3, n_boot=300, **kw)
    return r.assign(analisis=nombre)


def mismos(p):                                   # pares cuyos dos píxeles tienen el mismo grupo basal también en la Col. 2
    ok = np.zeros(len(p), bool)
    for (g, gr), s in p.groupby(["cohorte", "grupo"]):
        c = np.isin(L2[:, [g - 2 - 1999, g - 1 - 1999]], list(G2[gr])).all(1)
        ok[p.index.get_indexer(s.index)] = c[s.i_trat] & c[s.i_ctrl]
    return p[ok]


out = []
for base, p in [("todos los pares", pares), ("mismo grupo basal en ambas", mismos(pares))]:
    for col, d, a, g in [("Col3", df, ANT, DEG), ("Col2", d2, ANT2, DEG2)]:
        dif = fc.diferencias_por_tratado(d, p, a)
        out += [fila("antrópico", dif).assign(grupo="Todos", desenlace=col, base=base),
                fila("antrópico", dif, por="grupo").assign(desenlace=col, base=base)]
        b = fc.diferencias_por_tratado(d, p[p.grupo == "Bosque"], g)
        out.append(fila("degradación", b).assign(grupo="Bosque", desenlace=col, base=base))
cmp_ = pd.concat(out)[["base", "analisis", "grupo", "desenlace", "ATT", "IC_inf", "IC_sup", "n_trat"]]
cmp_.to_csv(RES + "comparacion_col2_col3.csv", index=False)
print(cmp_.round(4).to_string())

# ---- destino agrícola del bosque nativo quemado ----
pb = pares[pares.grupo == "Bosque"]; fr = []
for nom, s in [("Cultivo perenne", {36}), ("Cultivo temporal", {19}), ("Mosaico agropecuario", {21}), ("Pastura", {15}), ("Infraestructura", {24})]:
    dif = fc.diferencias_por_tratado(df, pb, s)
    fr.append(fila(nom, dif).assign(ventana="k=1-3"))
    fr.append(fc.att_promedio_post(dif, 4, 6, n_boot=300).assign(analisis=nom, ventana="k=4-6"))
fr = pd.concat(fr)[["analisis", "ventana", "ATT", "IC_inf", "IC_sup", "n_trat"]]
fr.to_csv(RES + "destino_agricola_bosque.csv", index=False); print(fr.round(4).to_string())

# ---- incendio de 2024 (k = 0 y 1; 2025 es el último año de la serie: preliminar) ----
p24, _ = fc.panel_apilado(df, cohortes=[2024], verbose=False); f = []
VINA = df.lon.between(-71.62, -71.35) & df.lat.between(-33.18, -32.95)
zonas = {"Todas": np.ones(len(df), bool), "Valparaíso": (df.region == "Valparaíso").to_numpy(), "Viña del Mar y alrededores": VINA.to_numpy()}
for nom, s in [("antrópico", ANT), ("infraestructura", {24}), ("degradación (bosque)", DEG)]:
    dif = fc.diferencias_por_tratado(df, p24, s, k_min=-3, k_max=1)
    if nom.startswith("degr"): dif = dif[dif.grupo == "Bosque"]
    for z, m in zonas.items():
        x = dif[m[dif.i_trat.to_numpy()]]
        if x.i_trat.nunique() >= 30:
            f.append(fc.att_event_study(x, n_boot=300).query("k>=0").assign(desenlace=nom, zona=z))
f = pd.concat(f)[["desenlace", "zona", "k", "ATT", "IC_inf", "IC_sup", "n_trat", "n_bloques"]]
f.to_csv(RES + "incendio_2024.csv", index=False); print(f.round(4).to_string())
