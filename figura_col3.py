"""Figura: bosque nativo quemado según cada colección de MapBiomas Chile."""
import pandas as pd, numpy as np, matplotlib.pyplot as plt
plt.rcParams.update({"savefig.dpi": 200, "font.size": 9.5, "font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
b = pd.read_csv("resultados_col3/bosque_solidez.csv").set_index("analisis"); c = pd.read_csv("resultados_col3/comparacion_col2_col3.csv")
v = lambda n: tuple(b.loc[n, ["ATT", "IC_inf", "IC_sup"]])
h = lambda d: tuple(100 * pd.read_csv(d + "heterogeneidad_grupo.csv").set_index("grupo").loc["Bosque", ["ATT", "IC_inf", "IC_sup"]])
def g(col):
    r = c[(c.base == "todos los pares") & (c.analisis == "degradación") & (c.desenlace == col)].iloc[0]; return tuple(100 * r[["ATT", "IC_inf", "IC_sup"]].astype(float))
C1, C2, C2m, C3 = "#9AA5B1", "#B23A1F", "#E0A08F", "#1F3A5F"
A = [("2014–2021, k = 1–3", [("Colección 1", C1, h("resultados/")), ("Colección 2", C2, h("resultados_col2/")),
      ("Colección 2, píxeles de la Col. 3", C2m, v("Col2 mismos píxeles, regla conservadora")), ("Colección 3", C3, v("Col3, regla conservadora"))]),
     ("2022–2023, k = 1\n(sin censura)", [("Colección 2, píxeles de la Col. 3", C2m, v("Col2 mismos píxeles, cohortes (2022, 2023), k=1")), ("Colección 3", C3, v("Col3, cohortes (2022, 2023), k=1"))])]
fig, (a, d) = plt.subplots(1, 2, figsize=(9.6, 3.9), gridspec_kw={"width_ratios": [2.2, 1.2]})
y, ticks, vistos = 0, [], set()
for et, fs in A:
    y0 = y
    for n, col, x in fs:
        a.errorbar(x[0], -y, xerr=[[x[0]-x[1]], [x[2]-x[0]]], fmt="o", color=col, capsize=2.5, ms=6, label=None if n in vistos else n); vistos.add(n)
        a.annotate(f"{x[0]:+.1f}".replace(".", ",").replace("-", "−"), (x[2], -y), xytext=(6, -3), textcoords="offset points", fontsize=8.5); y += 1
    ticks.append((-(y0 + y - 1) / 2, et)); y += .8
a.axvline(0, color="0.3", lw=.8); a.set_yticks([t[0] for t in ticks], [t[1] for t in ticks]); a.tick_params(axis="y", length=0)
a.set_xlabel("Efecto (pp)"); a.set_title("a) Paso a uso antrópico", loc="left", fontsize=10, fontweight="bold")
a.legend(frameon=False, fontsize=8.5, loc="upper center", bbox_to_anchor=(.5, -.17), ncol=2)
for i, (col, x) in enumerate([(C2m, g("Col2")), (C3, g("Col3"))]):
    d.errorbar(x[0], -i, xerr=[[x[0]-x[1]], [x[2]-x[0]]], fmt="o", color=col, capsize=2.5, ms=6)
    d.annotate(f"{x[0]:+.1f}".replace(".", ","), (x[2], -i), xytext=(6, -3), textcoords="offset points", fontsize=8.5)
d.set_ylim(-1.6, .6); d.set_xlim(-2, 33); d.set_yticks([0, -1], ["Colección 2,\npíxeles Col. 3", "Colección 3"]); d.tick_params(axis="y", length=0); d.axvline(0, color="0.3", lw=.8)
d.set_xlabel("Efecto (pp)"); d.set_title("b) Degradación a matorral\no pastizal, k = 1–3", loc="left", fontsize=10, fontweight="bold")
fig.tight_layout(); fig.savefig("figuras_col3/fig9_bosque_por_coleccion.png", bbox_inches="tight")
