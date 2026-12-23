"""Figura: efecto del fuego sobre el verdor del bosque nativo medido con Landsat, sin clasificación de cobertura."""
import numpy as np, pandas as pd, matplotlib.pyplot as plt
plt.rcParams.update({"savefig.dpi": 200, "font.size": 9.5, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
R = pd.read_csv("resultados_col2/verdor_efectos.csv"); E = pd.read_csv("resultados_col2/verdor_recuperacion.csv")
fig, (A, B, C) = plt.subplots(1, 3, figsize=(11.4, 4.3), gridspec_kw=dict(width_ratios=[1.1, 1.1, .85], wspace=.42))
es = lambda x: f"{x:.2f}".replace(".", ",").replace("-", "−")
def curva(ax, v, g, c, et, xy):
    r = R[(R.indice == v) & (R.grupo == g)].sort_values("k"); ax.fill_between(r.k, r.IC_inf, r.IC_sup, color=c, alpha=.18, lw=0); ax.plot(r.k, r.efecto, color=c, lw=2)
    ax.plot(r.k, r.efecto, "o", ms=4, color=c); ax.text(*xy, et, fontsize=9, color="0.15", va="center")
curva(A, "nbr", "2014-2017", "#2A78D6", "NBR", (1.75, -.32)); curva(A, "ndvi", "2014-2017", "#EB6834", "NDVI", (1.2, -.08))
curva(B, "nbr", "sigue bosque, 2014-2017", "#1BAF7A", "El mapa lo ve\ncomo bosque", (.75, -.045)); curva(B, "nbr", "degradado, 2014-2017", "#4A3AA7", "El mapa lo ve como\nmatorral o pastizal", (2.5, -.4))
for ax, t in [(A, "a) Efecto sobre dos índices\nde vegetación"), (B, "b) Efecto sobre el NBR según lo\nque dice el mapa a los tres años")]:
    ax.axhline(0, color="0.5", lw=.8); ax.axvline(-.5, color="0.5", lw=.8, ls=":"); ax.set_ylim(-.49, .05); ax.set_xticks(range(-4, 9, 2)); ax.set_xlabel("Veranos desde el incendio"); ax.set_title(t, loc="left", fontsize=9.5, fontweight="bold")
    ax.set_yticks([-.4, -.3, -.2, -.1, 0], ["−0,4", "−0,3", "−0,2", "−0,1", "0"]); ax.grid(axis="y", color="0.92", lw=.7); ax.set_axisbelow(True)
B.set_ylabel("Efecto en el NBR"); A.set_ylabel("Efecto en el índice"); e = E[(E.indice == "nbr") & E.grupo.isin(R.grupo) & (E.grupo != "total")].sort_values("efecto_k7", ascending=False); y = np.arange(len(e))
C.errorbar(e.efecto_k7, y, xerr=[e.efecto_k7-e.IC_inf, e.IC_sup-e.efecto_k7], fmt="o", ms=7, color="#2A78D6", ecolor="0.35", lw=1, capsize=2); C.axvline(0, color="0.5", lw=.8)
for i, v in enumerate(e.efecto_k7): C.text(v, i+.2, es(v), ha="center", fontsize=8.5)
C.set_yticks(y, e.grupo); C.tick_params(axis="y", length=0); C.spines["left"].set_visible(False); C.set_xticks([-.2, -.1, 0], ["−0,2", "−0,1", "0"]); C.set_ylim(-.5, len(e)-.3); C.set_xlabel("Efecto en el NBR (barra: IC 95 %)"); C.grid(axis="x", color="0.92", lw=.7); C.set_axisbelow(True)
C.set_title("c) Lo que falta recuperar\na los siete años", loc="left", fontsize=9.5, fontweight="bold")
fig.savefig("figuras_col2/fig11_verdor_landsat.png", bbox_inches="tight")
