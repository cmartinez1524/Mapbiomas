"""Efecto del fuego sobre el verdor (NDVI) y la estructura (NBR) del bosque nativo con Landsat directo. Uso: python analisis_verdor.py"""
import numpy as np, pandas as pd, fuegocausal as fc
exec(open("prep_col2.py").read())
V = pd.read_csv("datos/col2/verdor_landsat.csv"); S = pd.read_csv("datos/col2/pares_verdor.csv")
V.loc[V.ndvi < -1, ["ndvi", "nbr"]] = np.nan
print("filas", len(V), "píxeles", V.id.nunique(), "duplicados", V.duplicated(["id", "anio"]).sum(), "| sin dato por verano:", V.groupby("anio").nbr.apply(lambda x: x.isna().mean()).round(3).to_dict()); print("obs mediana", V.groupby("anio").n_obs.median().to_dict())
S["bloque"] = df.bloque.to_numpy()[S.i_trat]; S["w"] = S.w_region; L = fc.matriz_lulc(df); D = list(fc.RESULTADOS["Degradación a matorral/pastizal"])
S["clase3"] = np.where(np.isin(L[S.i_trat, S.cohorte+3-1999], D), "degradado", np.where(np.isin(L[S.i_trat, S.cohorte+3-1999], [3,59,60,67]), "sigue bosque", "otro"))
KS = range(-5, 9); X = {}
for v in ["nbr", "ndvi"]:
    T = V.pivot(index="id", columns="anio", values=v).reindex(columns=range(2005, 2031)); A = T.to_numpy(); pos = pd.Series(range(len(T)), T.index)
    f = lambda i, k: A[pos.loc[i].to_numpy(), (S.cohorte + k - 2005).to_numpy()]
    for lado, c in [("t", S.i_trat), ("c", S.i_ctrl)]:
        base = np.nanmean([f(c, k) for k in (-3, -2, -1)], axis=0); X[v, lado, "base"] = base
        for k in KS: X[v, lado, k] = f(c, k)
B = S.bloque.astype("category").cat.codes.to_numpy(); nb = B.max()+1
def media(d, m=None, n=500):
    ok = ~np.isnan(d) & (np.ones(len(d), bool) if m is None else m); w = S.w.to_numpy()*ok; x = np.where(ok, d, 0)
    s, q = np.bincount(B, w*x, nb), np.bincount(B, w, nb); u = np.flatnonzero(q); r = np.random.default_rng(3)
    j = u[r.integers(0, len(u), (n, len(u)))]; b = s[j].sum(1)/q[j].sum(1); return s.sum()/q.sum(), *np.quantile(b, [.025, .975]), int(ok.sum())
did = lambda v, k: (X[v,"t",k]-X[v,"t","base"]) - (X[v,"c",k]-X[v,"c","base"])
R = []
for v in ["nbr", "ndvi"]:
    print(v, "nivel previo quemados/controles", round(media(X[v,"t","base"])[0],3), round(media(X[v,"c","base"])[0],3))
    for nom, m in [("todas", None), ("2014-2017", (S.cohorte<=2017).to_numpy()), ("degradado (Col. 2)", (S.clase3=="degradado").to_numpy()), ("sigue bosque (Col. 2)", (S.clase3=="sigue bosque").to_numpy()),
                   ("degradado, 2014-2017", ((S.clase3=="degradado")&(S.cohorte<=2017)).to_numpy()), ("sigue bosque, 2014-2017", ((S.clase3=="sigue bosque")&(S.cohorte<=2017)).to_numpy())]:
        for k in KS: R.append(dict(indice=v, grupo=nom, k=k, **dict(zip(["efecto","IC_inf","IC_sup","n"], media(did(v,k), m)))))
    for r in sorted(S.region.unique()):
        for k in (1, 3, 7): R.append(dict(indice=v, grupo=r, k=k, **dict(zip(["efecto","IC_inf","IC_sup","n"], media(did(v,k), (S.region==r).to_numpy())))))
R = pd.DataFrame(R); R.to_csv("resultados_col2/verdor_efectos.csv", index=False)
print(R[R.grupo.isin(["todas","2014-2017","degradado (Col. 2)","sigue bosque (Col. 2)"])].pivot_table(index="k", columns=["indice","grupo"], values="efecto").round(3).to_string())
print(R[(R.grupo.isin(["todas","2014-2017"]))&(R.k.isin([-4,-1,1,2,3,5,7]))].round(3).to_string()); print(R[(R.indice=="nbr")&R.grupo.isin(S.region.unique())].round(3).to_string())
# proporción con daño: caída de NBR mayor que la del 95 % de los controles de su región y verano
Q = []
for et, m0, KK in [("todas", np.ones(len(S), bool), (1, 2, 3)), ("2014-2017", (S.cohorte<=2017).to_numpy(), (1, 3, 5, 7))]:
    for k in KK:
        dt, dc = X["nbr","t",k]-X["nbr","t","base"], X["nbr","c",k]-X["nbr","c","base"]
        g = S.region + "_" + S.cohorte.astype(str); u = pd.Series(dc).groupby(S.region).transform(lambda x: x.quantile(.05)).to_numpy()
        e = np.where(np.isnan(dt)|np.isnan(dc), np.nan, (dt<u).astype(float)-(dc<u).astype(float)); a = np.where(np.isnan(dt), np.nan, (dt<u).astype(float))
        z = media(e, m0); Q.append(dict(grupo=et, k=k, exceso_pp=100*z[0], IC_inf=100*z[1], IC_sup=100*z[2], pct_quemados=100*media(a, m0)[0], n=z[3]))
        if k == 3 and et == "todas":
            for c in ["degradado", "sigue bosque", "otro"]: print("con daño fuerte en k=3 |", c, [round(100*q, 1) for q in media(a, (S.clase3==c).to_numpy())[:3]], (S.clase3==c).sum())
Q = pd.DataFrame(Q); Q.to_csv("resultados_col2/verdor_dano_fuerte.csv", index=False); print(Q.round(1).to_string())
# --- recuperación relativa (k = 7 frente a k = 1), sensibilidad y regiones, cohortes 2014-2017
c17 = (S.cohorte <= 2017).to_numpy(); w = S.w.to_numpy(); r = np.random.default_rng(3); E = []
def razon(v, m, n=1000):
    d1, d7 = did(v,1), did(v,7); ok = m & ~np.isnan(d1) & ~np.isnan(d7)
    g = np.stack([np.bincount(B, w*ok*np.where(ok, d, 0), nb) for d in (d1, d7)]); u = np.flatnonzero(np.bincount(B, ok, nb)); b = g[:, u[r.integers(0, len(u), (n, len(u)))]].sum(2)
    return 100*g[1].sum()/g[0].sum(), *np.quantile(100*b[1]/b[0], [.025, .975]), len(u)
for v in ["nbr", "ndvi"]:
    for nom, m in [("total", c17), ("sin destinos 'otro'", c17 & (S.clase3 != "otro").to_numpy())] + [(q, c17 & (S.region == q).to_numpy()) for q in sorted(S.region.unique())]:
        e = media(did(v,7), m); z = razon(v, m)
        E.append(dict(indice=v, grupo=nom, efecto_k7=e[0], IC_inf=e[1], IC_sup=e[2], n=e[3], caida_restante_pct=z[0], resto_inf=z[1], resto_sup=z[2], bloques=z[3]))
E = pd.DataFrame(E); E.to_csv("resultados_col2/verdor_recuperacion.csv", index=False); print(E.round(3).to_string())
print("reparto por destino Col. 2 en k=3 (ponderado)", (S.groupby("clase3").w.sum()/S.w.sum()).round(3).to_dict())
D7 = np.where(np.isin(L[S.i_trat, S.cohorte+3-1999], D), 1, 0); print("mapa: efecto degradación k=3 en estos pares", media(100*(D7 - np.isin(L[S.i_ctrl, S.cohorte+3-1999], D)).astype(float))[:3])
m7 = lambda i: np.isin(L[i, np.minimum(S.cohorte+7, 2024)-1999], D).astype(float); print("mapa k=7, 2014-2017", media(100*(m7(S.i_trat)-m7(S.i_ctrl)), c17)[:3])
for nom, m in [("mapa dice degradado en k=7", m7(S.i_trat)==1), ("mapa dice no degradado en k=7", m7(S.i_trat)==0)]: print(nom, "NBR k=7", np.round(media(did("nbr",7), c17 & m), 3))
