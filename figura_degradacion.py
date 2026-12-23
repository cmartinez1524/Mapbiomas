"""Figura: hectáreas de bosque nativo degradadas por el fuego, persistencia y mapa por celdas (Colección 2)."""
import numpy as np, pandas as pd, geopandas as gpd, matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
plt.rcParams.update({"savefig.dpi": 200, "font.size": 9.5, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False})
H = pd.read_csv("resultados_col2/hectareas_degradadas.csv"); C = pd.read_csv("resultados_col2/degradacion_celdas.csv")
a = H[(H.horizonte == "k=3") & (H.region != "Total")].set_index("region").sort_values("ha"); p = H[H.horizonte.str.startswith("k=7")].set_index("region").loc[a.index]
es = lambda x, d=0: f"{x:,.{d}f}".replace(",", "·").replace(".", ",").replace("·", ".")
fig = plt.figure(figsize=(10.2, 5.4)); gs = fig.add_gridspec(1, 3, width_ratios=[1.25, .95, 1.15], wspace=.12)
A = fig.add_subplot(gs[0]); B = fig.add_subplot(gs[1]); M = fig.add_subplot(gs[2]); y = np.arange(len(a))
A.barh(y, a.ha, .5, color="#2A78D6"); A.errorbar(a.ha, y, xerr=[a.ha-a.ha_inf, a.ha_sup-a.ha], fmt="none", ecolor="0.35", lw=1, capsize=2)
for i, (v, s) in enumerate(zip(a.ha, a.ha_sup)): A.text(s+250, i, es(round(v, -2)), va="center", fontsize=9)
A.set_yticks(y, a.index); A.set_xlim(0, 17500); A.set_xticks([0, 5000, 10000, 15000], ["0", "5.000", "10.000", "15.000"]); A.set_xlabel("Hectáreas (barra: IC 95 %)")
A.set_title("a) Bosque degradado tres años\ndespués, incendios 2014–2021", loc="left", fontsize=9.5, fontweight="bold")
B.errorbar(p.efecto_pp, y, xerr=[p.efecto_pp-p.pp_inf, p.pp_sup-p.efecto_pp], fmt="o", ms=7, color="#2A78D6", ecolor="0.35", lw=1, capsize=2)
for i, v in enumerate(p.efecto_pp): B.text(v, i+.17, "+"+es(v), ha="center", fontsize=8.5)
B.axvline(0, color="0.5", lw=.8); B.set_yticks([]); B.set_xlim(-1, 52); B.set_xlabel("Efecto (pp; barra: IC 95 %)")
B.set_title("b) Lo que persiste a siete\naños, incendios 2014–2017", loc="left", fontsize=9.5, fontweight="bold")
for x in (A, B): x.tick_params(axis="y", length=0); x.grid(axis="x", color="0.9", lw=.7); x.set_axisbelow(True); x.set_ylim(-.6, len(a)-.35)
R = gpd.read_file("datos/regiones_zona_estudio.geojson"); R = R[R.region.isin(a.index)]; R.plot(ax=M, color="#F4F4F2", edgecolor="0.6", lw=.6)
cm = LinearSegmentedColormap.from_list("azul", ["#CDE2FB", "#6DA7EC", "#2A78D6", "#184F95", "#0D366B"])
from shapely.geometry import box
C = gpd.GeoDataFrame(C[C.ha > 0], geometry=[box(x-.125, z-.125, x+.125, z+.125) for x, z in zip(C[C.ha > 0].lon, C[C.ha > 0].lat)])
C.plot(ax=M, column="ha", cmap=cm, vmin=0, vmax=2000, edgecolor="white", lw=.6)
s = plt.cm.ScalarMappable(norm=plt.Normalize(0, 2000), cmap=cm)
cb = fig.colorbar(s, ax=M, orientation="horizontal", shrink=.7, pad=.03, extend="max"); cb.set_ticks([0, 1000, 2000], labels=["0", "1.000", "2.000"]); cb.set_label("Hectáreas por celda"); cb.outline.set_visible(False)
M.set_aspect(1/np.cos(np.deg2rad(35.5))); M.set_axis_off(); M.set_title("c) Dónde se concentra\n(celdas de 0,25°)", loc="left", fontsize=9.5, fontweight="bold")
for _, r in R.iterrows(): 
    q = r.geometry.representative_point(); M.text(-69.75 if r.region != "Metropolitana" else -69.7, q.y, r.region, fontsize=7.5, color="0.3", va="center")
fig.savefig("figuras_col2/fig10_degradacion_hectareas.png", bbox_inches="tight")
