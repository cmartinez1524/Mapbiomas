"""Colección 3: solidez del resultado en bosque nativo (cotas, cohortes recientes, placebo, acuerdo entre colecciones)."""
import numpy as np, pandas as pd, sys
import fuegocausal as fc
from scipy.spatial import cKDTree
exec(open("prep_col3.py").read())
RES = "resultados_col3/"; A = fc.RESULTADOS[list(fc.RESULTADOS)[0]]; A2 = {18, 15, 24}
B = ["Bosque"]; f = []
d2 = df.copy()
for y in range(1999, 2025): d2[f"lulc_{y}"] = df[f"c2_{y}"]
for y in (1996, 1997, 1998): d2[f"lulc_{y}"] = df.c2_1999
d2["lulc_2025"] = df.c2_2024
def add(n, dif, k0=1, k1=3):
    r = fc.att_promedio_post(dif, k0, k1, n_boot=300).iloc[0]
    f.append(dict(analisis=n, ATT=100*r.ATT, IC_inf=100*r.IC_inf, IC_sup=100*r.IC_sup, n=r.n_trat, bloques=r.n_bloques))
D = lambda d, p, a: fc.diferencias_por_tratado(d, p, a, k_min=-3, k_max=6)
main = range(2014, 2022)
for regla in ["conservadora", "estricta"]:
    p, b = fc.panel_apilado(df, cohortes=main, grupos=B, regla_control=regla, verbose=False)
    add(f"Col3, regla {regla}", D(df, p, A)); add(f"Col2 mismos píxeles, regla {regla}", D(d2, p, A2))
    if regla == "conservadora": pm, bm = p, b
for kn, cal in [(3, .2), (1, .05)]:
    p, b = fc.panel_apilado(df, cohortes=main, grupos=B, k_vecinos=kn, caliper_sd=cal, verbose=False)
    add(f"Col3, {kn} vecinos, caliper {cal}", D(df, p, A))
for c in [(2022,), (2023,), (2024,), (2022, 2023)]:
    p, _ = fc.panel_apilado(df, cohortes=c, grupos=B, verbose=False)
    add(f"Col3, cohortes {c}, k=1", D(df, p, A), 1, 1)
    if max(c) < 2024:
        add(f"Col2 mismos píxeles, cohortes {c}, k=1", D(d2, p, A2), 1, 1); add(f"Col3, cohortes {c}, k=2", D(df, p, A), 2, 2)
# placebo espacial para las cohortes recientes
xy = np.c_[df.lon*111.32*np.cos(np.deg2rad(df.lat.mean())), df.lat*110.57]; ff = df.fire_first.to_numpy(); nq = df.fire_count.to_numpy() == 0
dq, _ = cKDTree(xy[~nq]).query(xy); enc = np.flatnonzero(np.isin(ff, [2022, 2023])); dc, j = cKDTree(xy[enc]).query(xy)
q = df.copy(); q["fire_first"], q["fire_count"], q["w_muestral"] = -1, 1, 1.0
s = nq & (dc < 1); q.loc[s, "fire_first"] = ff[enc][j[s]]; q.loc[nq & (dq > 5), "fire_count"] = 0
p, _ = fc.panel_apilado(q, cohortes=(2022, 2023), grupos=B, verbose=False); add("Placebo espacial Col3, cohortes 2022-2023, k=1", D(q, p, A), 1, 1)
f = pd.DataFrame(f); f.to_csv(RES + "bosque_solidez.csv", index=False); print(f.round(2).to_string())
print(bm.assign(a=bm.SMD_despues.abs()).groupby("covariable").apply(lambda x: np.average(x.a, weights=x.n_trat)).round(3).to_dict())
# focos regionales, mismas parejas leídas en cada colección
R = []
for per, c, k0, k1 in [("2014-2021, k=1-3", main, 1, 3), ("2022-2023, k=1", (2022, 2023), 1, 1)]:
    p, _ = fc.panel_apilado(df, cohortes=c, grupos=B, verbose=False)
    for col, d, a in [("Col3", df, A), ("Col2 mismos píxeles", d2, A2)]:
        x = D(d, p, a); x["region"] = df.region.to_numpy()[x.i_trat.to_numpy()]
        R.append(fc.att_promedio_post(x, k0, k1, por="region", n_boot=300).assign(periodo=per, desenlace=col))
R = pd.concat(R).query("n_trat>=200")[["periodo", "desenlace", "region", "ATT", "IC_inf", "IC_sup", "n_trat", "n_bloques"]]
R.to_csv(RES + "bosque_region.csv", index=False); print(R.round(4).to_string())
# acuerdo píxel a píxel en k=3: bosque quemado que la Col.2 da como convertido
t = pm.drop_duplicates("i_trat"); i = t.i_trat.to_numpy(); g = t.cohorte.to_numpy()
L3 = fc.matriz_lulc(df); L2 = df[[f"c2_{y}" for y in range(1999, 2025)]].to_numpy()
b2 = np.isin(L2[i, g-1-1999], [3, 59, 60, 67]); u3 = np.isin(L3[i, g+3-1996], list(A)); u2 = np.isin(L2[i, g+3-1999], list(A2))
print("bosque Col3 que era bosque en Col2 en g-1", b2.mean().round(3)); print(pd.crosstab(u2[b2], u3[b2], rownames=["Col2 convertido"], colnames=["Col3 convertido"]))
pd.crosstab(u2[b2], u3[b2]).to_csv(RES + "acuerdo_conversion_bosque_k3.csv")
print("clase Col3 en k=3 de los convertidos en Col2:", pd.Series(L3[i, g+3-1996][b2 & u2]).map(fc.CLASES).value_counts(normalize=True).round(2).to_dict())
