"""Contraste de las conversiones de bosque nativo quemado (Col. 2 y Col. 3) con Dynamic World."""
import numpy as np, pandas as pd
import fuegocausal as fc
exec(open("prep_col3.py").read())
V = pd.read_csv("datos/col3/verificacion_dynamicworld.csv")
B = ["water","trees","grass","flooded_vegetation","crops","shrub_and_scrub","built","bare","snow_and_ice"]
print(len(V), "sin imágenes pre/post:", (V.pre_trees < 0).sum(), (V.post_trees < 0).sum(), "nulos", V.isna().sum().sum())
V = V[(V.pre_trees >= 0) & (V.post_trees >= 0)].dropna().copy()
V["d_arboles"] = 100*(V.post_trees - V.pre_trees); V["d_cultivo_constr"] = 100*(V.post_crops + V.post_built - V.pre_crops - V.pre_built)
V["d_pasto"] = 100*(V.post_grass - V.pre_grass); V["d_arbusto"] = 100*(V.post_shrub_and_scrub - V.pre_shrub_and_scrub)
V["dom_pre"] = V[["pre_"+b for b in B]].idxmax(axis=1).str[4:]; V["dom_post"] = V[["post_"+b for b in B]].idxmax(axis=1).str[5:]
V["arbol_a_uso"] = 100.*(V.dom_post.isin(["crops","built"])); V["pierde_arbol"] = 100.*((V.dom_pre=="trees") & (V.dom_post!="trees")); V["sigue_arbol"] = 100.*(V.dom_post=="trees")
V["per"] = np.where(V.g >= 2022, "2022-2023 (k=1)", "2017-2021 (k=3)")
V["bloque"] = df.bloque.to_numpy()[V.id]; V["region"] = df.region.to_numpy()[V.id]
L3 = fc.matriz_lulc(df); L2 = df[[f"c2_{y}" for y in range(1999, 2025)]].to_numpy()
V["c2post"] = pd.Series(L2[V.id, V.g+V.k-1999], index=V.index).map({15:"Pastura",18:"Agricultura",24:"Infra"}).fillna("natural/silv"); V["c3post"] = pd.Series(L3[V.id, V.g+V.k-1996], index=V.index).map(fc.CLASES)
M = ["d_cultivo_constr","d_arboles","d_pasto","d_arbusto","arbol_a_uso","pierde_arbol","sigue_arbol"]
print(V.groupby("tipo")[["pre_trees","pre_shrub_and_scrub","pre_grass","pre_crops","post_trees","post_shrub_and_scrub","post_grass","post_crops","post_built","post_bare"]].mean().round(3).T)
print(V.groupby(["per","tipo"])[M].mean().round(1).to_string()); print(V.groupby(["per","tipo"]).size())
print(pd.crosstab([V.per, V.tipo], V.dom_post, normalize="index").round(2)); print(pd.crosstab(V.tipo, V.c2post)); print(pd.crosstab(V.tipo, V.c3post).T)
rng = np.random.default_rng(1); out = []
def dif(x, a, m, ref="ninguna"):                 # diferencia ajustada por año de incendio (ponderada por n del grupo a), IC por bloques
    def est(z):
        t = z[z.tipo.isin([a, ref])].groupby(["g","tipo"])[m].agg(["mean","size"]).unstack()
        ok = t.dropna(); return np.average(ok["mean"][a]-ok["mean"][ref], weights=ok["size"][a]) if len(ok) else np.nan
    gr = {k: v for k, v in x.groupby("bloque")}; ks = list(gr)
    bs = [est(pd.concat([gr[ks[i]] for i in rng.integers(0, len(ks), len(ks))])) for _ in range(200)]
    return est(x), *np.nanquantile(bs, [.025, .975])
for per, x in [("Todos", V)] + list(V.groupby("per")):
    for a in ["ambas", "solo_col2"]:
        for m in ["d_cultivo_constr","d_arboles","d_pasto","arbol_a_uso"]:
            e, lo, hi = dif(x, a, m); out.append(dict(periodo=per, grupo=a, medida=m, dif=e, IC_inf=lo, IC_sup=hi, n=(x.tipo==a).sum()))
o = pd.DataFrame(out); o.to_csv("resultados_col3/dynamicworld_contraste.csv", index=False); print(o.round(1).to_string())
V.groupby(["per","tipo"])[M].mean().join(V.groupby(["per","tipo"]).size().rename("n")).to_csv("resultados_col3/dynamicworld_grupos.csv")
print(V.groupby("tipo")[M].mean().round(1).to_string())
