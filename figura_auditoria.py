"""Figura de solidez: cómo cambian los resultados del bosque nativo bajo las pruebas de la auditoría (auditoria.py)."""
import pandas as pd, matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8a949e", "savefig.dpi": 200})
TINTA, SUAVE, AZUL, CLARO = "#1c2733", "#5b6876", "#1F5A94", "#8FB4D9"
R = "resultados_auditoria/"
D, B, S, C, A = (pd.read_csv(f"{R}col2_{f}.csv") for f in ("degradacion", "bosque_estable", "sin_cohorte", "controles_lejanos", "ajuste_sesgo"))
I = pd.read_csv(f"{R}col2_inferencia.csv")


def filas(k):
    n = f"Degradación del bosque, k={k}"; f = []
    pon = lambda t, r: f.append((t, 100 * r.ATT, 100 * r.IC_inf, 100 * r.IC_sup))
    d = D[D.k == k].set_index("prueba"); b = B[B.resultado == n].set_index("exigencia"); s = S[S.resultado == n].set_index("cohorte_excluida"); c = C[C.resultado == n].set_index("km_minimo")
    pon("Especificación del informe", d.loc["Definición del informe: matorral, pastizal o estepa"])
    i = I[(I.resultado == n) & (I.metodo == "con re-emparejamiento")].set_index("bloque_km"); pon("Re-emparejando, bloques de 10 km", i.loc[10]); pon("Re-emparejando, bloques de 50 km", i.loc[50])
    pon("Deja de ser bosque (a cualquier clase)", d.loc["Deja de ser bosque (cualquier clase)"]); pon("Solo quemados una vez", d.loc["Quemados una sola vez en 2013-2025"])
    pon("Bosque en los 10 años previos", b.loc["bosque 10 años previos"]); pon("Nunca plantación antes del incendio", b.loc["nunca silvicultura antes del incendio"])
    pon("Controles a más de 5 km de una quema", c.loc[5]); a = A[A.resultado == n].iloc[0]; f.append(("Con corrección de sesgo residual", 100 * a.ATT_corregido, 100 * a.IC_inf, 100 * a.IC_sup))
    pon("Sin los incendios de 2015", s.loc["2015"]); pon("Sin los incendios de 2017", s.loc["2017"]); return f


fig, ejes = plt.subplots(1, 2, figsize=(9.6, 4.5), sharey=True)
for ax, k, t in zip(ejes, (3, 7), ("a) A los tres años", "b) A los siete años")):
    f = filas(k); y = range(len(f))[::-1]; ax.axvspan(f[0][2], f[0][3], color="#E9F0F7", lw=0); ax.axvline(0, color="#8a949e", lw=.8)
    for j, (n, m, a, b) in zip(y, f):
        col = AZUL if n != "Especificación del informe" else TINTA; ax.plot([a, b], [j, j], color=col, lw=2, solid_capstyle="round"); ax.plot(m, j, "o", color=col, ms=6.5, mec="white", mew=1)
        ax.text(48.5, j, f"{m:.1f}".replace(".", ","), va="center", ha="right", color=TINTA, fontsize=9)
    ax.set_xlim(-2, 49); ax.set_xticks(range(0, 41, 10)); ax.set_xlabel("Efecto del fuego sobre la degradación (pp)", color=SUAVE); ax.set_title(t, loc="left", fontsize=10.5, fontweight="bold", color=TINTA); ax.tick_params(colors=SUAVE, length=0)
    ax.set_yticks(list(y), [x[0] for x in f], color=TINTA); ax.spines["left"].set_visible(False)
fig.tight_layout(w_pad=2); fig.savefig("figuras_col2/fig12_solidez.png", bbox_inches="tight", facecolor="white")

# ---- balance de covariables con nombres legibles (Figura 1 del informe)
N = dict(lat="Latitud", lon="Longitud", elev="Elevación", slope="Pendiente", northness="Orientación norte-sur", eastness="Orientación este-oeste", log_dist_road="Distancia a caminos", log_dist_urb="Distancia a zona urbana",
         log_dist_agr="Distancia a agricultura", log_dist_silv="Distancia a plantaciones", n_cambios_pre="Cambios previos de cobertura")
b = pd.read_csv("resultados_col2/balance.csv").sort_values("Antes"); fig, ax = plt.subplots(figsize=(7.4, 3.9)); y = range(len(b))
ax.axvline(.1, color="#8a949e", lw=1, ls=(0, (4, 3))); ax.text(.105, len(b) - .45, "umbral 0,1", color=SUAVE, fontsize=8.5, va="center")
ax.hlines(y, b["Después"], b["Antes"], color="#d5dce3", lw=2); ax.plot(b["Antes"], y, "o", color="white", mec=AZUL, mew=1.6, ms=7, label="Antes del emparejamiento"); ax.plot(b["Después"], y, "o", color=AZUL, mec="white", mew=1, ms=7.5, label="Después")
ax.set_yticks(list(y), [N[c] for c in b.covariable], color=TINTA); ax.set_xticks([0, .1, .2, .3, .4, .5], ["0", "0,1", "0,2", "0,3", "0,4", "0,5"]); ax.set_xlim(0, .58); ax.set_ylim(-.6, len(b))
ax.set_xlabel("Diferencia de medias estandarizada (valor absoluto)", color=SUAVE); ax.tick_params(colors=SUAVE, length=0); ax.tick_params(axis="y", labelcolor=TINTA); ax.spines["left"].set_visible(False); ax.legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig("figuras_col2/fig13_balance.png", bbox_inches="tight", facecolor="white")
