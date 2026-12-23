"""Hectáreas de bosque nativo degradadas (a matorral, pastizal o estepa) atribuibles al fuego, por región. Uso: python hectareas_degradadas.py"""
import sys, numpy as np, pandas as pd, fuegocausal as fc
exec(open("prep_col2.py").read()); D = fc.RESULTADOS["Degradación a matorral/pastizal"]
P, _ = fc.panel_apilado(df, cohortes=range(2014, 2022), grupos=["Bosque"], verbose=False)
x = fc.diferencias_por_tratado(df, P, D, k_min=-3, k_max=8); x["region"] = df.region.to_numpy()[x.i_trat]
def ha(z, n=1000, s=5):
    """Efecto (pp) y hectáreas = suma(w·d); bootstrap por bloques. Las hectáreas quemadas se tratan como conocidas."""
    g = z.assign(wd=z.w*z.d).groupby("bloque")[["wd", "w"]].sum().to_numpy(); r = np.random.default_rng(s); H = z.w.sum()
    b = np.array([(lambda q: q[0]/q[1])(g[r.integers(0, len(g), len(g))].sum(0)) for _ in range(n)]); e = g[:,0].sum()/g[:,1].sum(); lo, hi = np.quantile(b, [.025, .975])
    return dict(ha_quemadas=H, efecto_pp=100*e, pp_inf=100*lo, pp_sup=100*hi, ha=e*H, ha_inf=lo*H, ha_sup=hi*H, n=z.i_trat.nunique(), bloques=len(g))
F = []
for nom, k, c in [("k=1", 1, 2021), ("k=3", 3, 2021), ("k=7 (cohortes 2014-2017)", 7, 2017)]:
    z = x[(x.k == k) & (x.cohorte <= c)]
    F.append(dict(horizonte=nom, region="Total", **ha(z)))
    F += [dict(horizonte=nom, region=r, **ha(q)) for r, q in z.groupby("region") if q.i_trat.nunique() >= 100]
F = pd.DataFrame(F); F.to_csv("resultados_col2/hectareas_degradadas.csv", index=False); print(F.round(1).to_string())
z = x[x.k == 3]; print("por cohorte\n", z.assign(wd=z.w*z.d).groupby("cohorte")[["wd","w"]].sum().assign(pp=lambda t: 100*t.wd/t.w).round(1))
# celdas de 0,25° para orientar la priorización
z = z.assign(cx=np.floor(df.lon.to_numpy()[z.i_trat]/.25)*.25+.125, cy=np.floor(df.lat.to_numpy()[z.i_trat]/.25)*.25+.125)
C = pd.DataFrame([dict(lon=a, lat=b, region=q.region.mode()[0], **{k: v for k, v in ha(q, 300).items()}) for (a, b), q in z.groupby(["cx", "cy"]) if q.i_trat.nunique() >= 30])
C.sort_values("ha", ascending=False).to_csv("resultados_col2/degradacion_celdas.csv", index=False); print(len(C), "celdas;", (z.groupby(["cx","cy"]).size()>0).sum(), "con datos;", C.ha.sum()/ (F[(F.horizonte=="k=3")&(F.region=="Total")].ha.item())); print(C.sort_values("ha", ascending=False).head(14).round(2).to_string())
