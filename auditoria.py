"""Auditoría del análisis: inferencia, confusión no observada, megaincendios, controles cercanos y definición de degradación.

Uso:  python auditoria.py col2     -> resultados_auditoria/col2_*.csv
      python auditoria.py col3     -> resultados_auditoria/col3_*.csv (bosque nativo -> uso antrópico y placebo)
      python auditoria.py landsat  -> resultados_auditoria/landsat_*.csv
Opcionales: 2.º argumento = réplicas del bootstrap con re-emparejamiento (por defecto 200); 3.º = etapas separadas por comas.

El bootstrap con re-emparejamiento sortea bloques espaciales COMPLETOS (quemados y controles), y en cada réplica vuelve a
ajustar el puntaje de propensión, el caliper y los vecinos. El bootstrap del informe sortea solo los quemados, con sus
controles fijos.
"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import norm
from sklearn.linear_model import LogisticRegression
import fuegocausal as fc

MODO = sys.argv[1] if len(sys.argv) > 1 else "col2"
B_REM = int(sys.argv[2]) if len(sys.argv) > 2 else 200
RES = "resultados_auditoria/"; os.makedirs(RES, exist_ok=True)
exec(open("prep_col3.py" if MODO == "col3" else "prep_col2.py").read())
Y0, Y1 = fc.LULC_Y0, fc.LULC_Y1
L = fc.matriz_lulc(df); W = df.w_muestral.to_numpy()
KM = np.c_[df.lon * 111.32 * np.cos(np.deg2rad(df.lat.mean())), df.lat * 110.57]
ANT = fc.RESULTADOS[list(fc.RESULTADOS)[0]]; DEG = fc.RESULTADOS["Degradación a matorral/pastizal"]
VIEJAS, NUEVAS = range(2014, 2022), range(2022, 2024)


def bloques(km):
    return pd.factorize(pd.Series(np.floor(KM[:, 0] / km).astype(int).astype(str)) + "_" + np.floor(KM[:, 1] / km).astype(int).astype(str))[0]


def desenlace(pares, clases, ks):
    """d_i promedio en ks (quemado menos control, respecto de k=-1). Un control por quemado."""
    g, it, ic = (pares[c].to_numpy() for c in ("cohorte", "i_trat", "i_ctrl")); s = list(clases)
    y = lambda i, k: np.isin(L[i, g + k - Y0], s).astype(float)
    yt = np.mean([y(it, k) for k in ks], axis=0) - y(it, -1); yc = np.mean([y(ic, k) for k in ks], axis=0) - y(ic, -1)
    return yt, yc


def boot(v, w, b, n=1000, semilla=7):
    """Media ponderada e IC 95 % (percentiles) sorteando bloques b."""
    b = pd.factorize(b)[0]; S = np.bincount(b, v * w); Q = np.bincount(b, w); r = np.random.default_rng(semilla)
    j = r.integers(0, len(S), (n, len(S))); z = S[j].sum(1) / Q[j].sum(1)
    return S.sum() / Q.sum(), *np.quantile(z, [.025, .975]), z.std(), len(S)


# ---- resultados principales: nombre -> (grupos, cohortes, clases, años k, regla)
P = {}
if MODO == "col2":
    P = {"Degradación del bosque, k=3": (["Bosque"], VIEJAS, DEG, [3], "conservadora"),
         "Degradación del bosque, k=7": (["Bosque"], range(2014, 2018), DEG, [7], "conservadora"),
         "Uso antrópico, promedio, cota inferior": (None, VIEJAS, ANT, [1, 2, 3], "conservadora"),
         "Uso antrópico, promedio, cota superior": (None, VIEJAS, ANT, [1, 2, 3], "estricta"),
         "Uso antrópico, bosque 2014-2021": (["Bosque"], VIEJAS, ANT, [1, 2, 3], "conservadora"),
         "Uso antrópico, bosque 2022-2023, k=1": (["Bosque"], NUEVAS, ANT, [1], "conservadora"),
         "Infraestructura, promedio": (None, VIEJAS, {24}, [1, 2, 3], "conservadora"),
         "Infraestructura, promedio, regla estricta": (None, VIEJAS, {24}, [1, 2, 3], "estricta"),
         "Infraestructura, 2022-2023, k=1": (None, NUEVAS, {24}, [1], "conservadora"),
         "Infraestructura, bosque 2022-2023, k=1": (["Bosque"], NUEVAS, {24}, [1], "conservadora")}
elif MODO == "col3":
    P = {"Uso antrópico, bosque 2014-2021": (["Bosque"], VIEJAS, ANT, [1, 2, 3], "conservadora"),
         "Uso antrópico, bosque 2022-2023, k=1": (["Bosque"], NUEVAS, ANT, [1], "conservadora"),
         "Infraestructura, promedio": (None, VIEJAS, {24}, [1, 2, 3], "conservadora"),
         "Infraestructura, 2022-2023, k=1": (None, NUEVAS, {24}, [1], "conservadora")}
_cache = {}
def pares_de(d, grupos, coh, regla, **kw):
    q = (id(d), tuple(grupos or []), tuple(coh), regla, tuple(kw.items()))
    if q not in _cache: _cache[q] = fc.panel_apilado(d, cohortes=coh, grupos=grupos, regla_control=regla, verbose=False, **kw)[0]
    return _cache[q]


# ---- bootstrap con re-emparejamiento (réplica completa del diseño)
def preparar(coh, regla):
    """Por experimento (cohorte x cobertura): índices, covariables y región codificada."""
    E = []; d = df.copy(); reg = pd.factorize(df.region, sort=True)[0]
    for g in coh:
        d["n_cambios_pre"] = fc.n_cambios(L, g - 8, g - 2); X = d[fc.COVARIABLES].to_numpy(float)
        for gr in fc.GRUPOS:
            it, ic = fc.construir_cohorte(d, L, g, gr, regla)
            if len(it) < 20 or len(ic) < 20: continue
            j = np.r_[it, ic]; E.append((g, gr, it, ic, X[j], reg[j]))
    return E


_E = {}                                     # se hereda por fork en los procesos hijos
def replica(a):
    """Una réplica: sortea bloques, re-empareja y devuelve {resultado: efecto} para los resultados de ese diseño."""
    clave, nombres, blq, semilla = a
    r = np.random.default_rng(semilla); nb = blq.max() + 1; m = np.bincount(r.integers(0, nb, nb), minlength=nb)[blq]   # multiplicidad de cada píxel
    num, den = dict.fromkeys(nombres, 0.0), dict.fromkeys(nombres, 0.0)
    for g, gr, it, ic, X, reg in _E[clave]:
        usan = [n for n in nombres if g in P[n][1] and (P[n][0] is None or gr in P[n][0])]
        if not usan: continue
        mj = m[np.r_[it, ic]]; nt = len(it); t = np.arange(len(mj)) < nt; ok = mj > 0
        if (ok & t).sum() < 20 or (ok & ~t).sum() < 20: continue
        x, u, mo, tr = X[ok], reg[ok], mj[ok].astype(float), t[ok]; mu = np.average(x, axis=0, weights=mo); sd = np.sqrt(np.average((x - mu) ** 2, axis=0, weights=mo))
        Z = np.hstack([(x - mu) / np.where(sd > 0, sd, 1), np.eye(reg.max() + 1)[u][:, 1:]]); pw = np.where(tr, 1.0, mo[tr].sum() / mo[~tr].sum()) * mo
        lo = LogisticRegression(max_iter=500).fit(Z, tr, sample_weight=pw).decision_function(Z).clip(-13.8, 13.8)
        mlo = np.average(lo, weights=mo); cal = .2 * np.sqrt(np.average((lo - mlo) ** 2, weights=mo)); orig = np.r_[it, ic][ok]
        T, C = [], []
        for q in np.unique(u[tr]):
            a_, c_ = np.flatnonzero(tr & (u == q)), np.flatnonzero(~tr & (u == q))
            if len(c_) < 2: continue
            c_ = c_[np.argsort(lo[c_])]; s = lo[c_]; p = np.searchsorted(s, lo[a_]).clip(1, len(s) - 1); p = np.where(np.abs(s[p - 1] - lo[a_]) <= np.abs(s[p] - lo[a_]), p - 1, p)
            dentro = np.abs(s[p] - lo[a_]) <= cal; T.append(a_[dentro]); C.append(c_[p[dentro]])
        if not T: continue
        T, C = np.concatenate(T), np.concatenate(C); i, c, w = orig[T], orig[C], W[orig[T]] * mo[T]
        for n in usan:
            y = lambda v, k: np.isin(L[v, g + k - Y0], list(P[n][2])).astype(float)
            d_ = np.mean([y(i, k) - y(c, k) for k in P[n][3]], axis=0) - (y(i, -1) - y(c, -1)); num[n] += (w * d_).sum(); den[n] += w.sum()
    return {n: num[n] / den[n] for n in nombres if den[n] > 0}


def inferencia():
    F = []; dis = {}
    for n, v in P.items(): dis.setdefault(("nuevas" if min(v[1]) >= 2022 else "viejas", v[4]), []).append(n)
    for clave, nombres in dis.items():
        _E.clear(); _E[clave] = preparar(NUEVAS if clave[0] == "nuevas" else VIEJAS, clave[1])
        for km in (5, 10, 20, 50):
            b = bloques(km)
            with ProcessPoolExecutor(int(os.environ.get("NUCLEOS", 4))) as ex:
                Z = pd.DataFrame(list(ex.map(replica, [(clave, nombres, b, 1000 + s) for s in range(B_REM)], chunksize=5)))
            for nom in nombres:
                gr, coh, cl, ks, regla = P[nom]; p = pares_de(df, gr, coh, regla); yt, yc = desenlace(p, cl, ks); e = boot(yt - yc, W[p.i_trat], b[p.i_trat.to_numpy()]); z = Z[nom].dropna().to_numpy()
                F.append(dict(resultado=nom, bloque_km=km, metodo="controles fijos", ATT=e[0], IC_inf=e[1], IC_sup=e[2], EE=e[3], bloques=e[4], replicas=1000))
                # IC normal centrado en la estimación; se guardan también los percentiles y la media de las réplicas
                F.append(dict(resultado=nom, bloque_km=km, metodo="con re-emparejamiento", ATT=e[0], IC_inf=e[0] - 1.96 * z.std(), IC_sup=e[0] + 1.96 * z.std(), EE=z.std(),
                              bloques=b.max() + 1, replicas=len(z), media_replicas=z.mean(), pct_inf=np.quantile(z, .025), pct_sup=np.quantile(z, .975)))
            pd.DataFrame(F).to_csv(f"{RES}{MODO}_inferencia.csv", index=False); print(clave, km, flush=True)


# ---- confusión no observada
def sensibilidad():
    F = []; b10 = bloques(10)
    for nom, (gr, coh, cl, ks, regla) in P.items():
        for k in ks if len(ks) == 1 else [3]:                       # desenlace binario: un solo año
            p = pares_de(df, gr, coh, regla); yt, yc = desenlace(p, cl, [k]); w = W[p.i_trat]; b = pd.factorize(b10[p.i_trat.to_numpy()])[0]
            q = np.stack([np.bincount(b, x * w) for x in (yt, yc, np.ones(len(w)), yt * (1 - yc), yc * (1 - yt))]); r = np.random.default_rng(5)
            z = q[:, r.integers(0, q.shape[1], (2000, q.shape[1]))].sum(2); s = q.sum(1)
            rr, rz = s[0] / s[1], z[0] / z[1]; gz = z[3] / z[4]; signo = 1 if rr >= 1 else -1
            ev = lambda x: (lambda v: v + np.sqrt(v * (v - 1)) if v > 1 else 1.0)(x if signo > 0 else 1 / x)
            lim = np.quantile(rz, .025 if signo > 0 else .975); lim_ = lim if signo > 0 else 1 / lim
            F.append(dict(resultado=nom, k=k, riesgo_quemados=s[0] / s[2], riesgo_controles=s[1] / s[2], RR=rr, RR_inf=np.quantile(rz, .025), RR_sup=np.quantile(rz, .975),
                          E_value=ev(rr), E_value_IC=1.0 if lim_ <= 1 else ev(lim), pares_discordantes=int(((yt + yc) == 1).sum()),
                          Gamma_puntual=s[3] / s[4], Gamma_critico=max(1.0, np.quantile(gz, .05)) if signo > 0 else np.nan))
    F = pd.DataFrame(F); F.to_csv(f"{RES}{MODO}_sensibilidad.csv", index=False); print(F.round(3).to_string(), flush=True)


# ---- megaincendios: sin una cohorte
def sin_cohorte():
    F = []; b = df.bloque.to_numpy()
    for nom, (gr, coh, cl, ks, regla) in P.items():
        p = pares_de(df, gr, coh, regla)
        for fuera in [None, *coh]:
            q = p[p.cohorte != fuera] if fuera else p; yt, yc = desenlace(q, cl, ks); w = W[q.i_trat]; e = boot(yt - yc, w, b[q.i_trat])
            F.append(dict(resultado=nom, cohorte_excluida=fuera or "ninguna", ATT=e[0], IC_inf=e[1], IC_sup=e[2], ha_quemadas=w.sum(), ha=e[0] * w.sum(), n=len(q)))
    F = pd.DataFrame(F); F.to_csv(f"{RES}{MODO}_sin_cohorte.csv", index=False); print(F.round(4).to_string(), flush=True)


# ---- controles cercanos al fuego
def controles_lejanos():
    """Distancia al píxel quemado MUESTREADO más cercano: cota superior de la distancia real a una quema."""
    F = []; nq = df.fire_count.to_numpy() == 0; dist, _ = cKDTree(KM[~nq]).query(KM); b = df.bloque.to_numpy()
    print("controles a <1, <2, <5 km de una quema muestreada:", [round((dist[nq] < x).mean(), 3) for x in (1, 2, 5)])
    for km in (0, 1, 2, 5):
        d = df.copy(); d.loc[nq & (dist < km), "fire_count"] = 1            # sale del grupo de controles
        for nom, (gr, coh, cl, ks, regla) in P.items():
            p, bal = fc.panel_apilado(d, cohortes=coh, grupos=gr, regla_control=regla, verbose=False); yt, yc = desenlace(p, cl, ks); e = boot(yt - yc, W[p.i_trat], b[p.i_trat])
            sm = bal.assign(a=bal.SMD_despues.abs()).groupby("covariable").apply(lambda x: np.average(x.a, weights=x.n_trat))
            F.append(dict(resultado=nom, km_minimo=km, ATT=e[0], IC_inf=e[1], IC_sup=e[2], n=len(p), ha_emparejadas=W[p.i_trat].sum(), SMD_max=sm.max(), covariable=sm.idxmax()))
        print(km, flush=True)
    F = pd.DataFrame(F); F.to_csv(f"{RES}{MODO}_controles_lejanos.csv", index=False); print(F.round(4).to_string(), flush=True)


# ---- comparaciones múltiples
def multiples():
    fam = {}; b = df.bloque.to_numpy(); reg = df.region.to_numpy()
    p = pares_de(df, None, VIEJAS, "conservadora"); yt, yc = desenlace(p, ANT, [1, 2, 3]); x = p.assign(d=yt - yc, w=W[p.i_trat], b=b[p.i_trat], region=reg[p.i_trat],
        dist=pd.cut(df.dist_urb.to_numpy()[p.i_trat], [-1, 1000, 3000, 10000, np.inf], labels=["<1 km", "1-3 km", "3-10 km", ">10 km"]).astype(str))
    x["rg"] = x.region + " | " + x.grupo
    fam["antrópico por región"] = x.groupby("region"); fam["antrópico por cobertura"] = x.groupby("grupo"); fam["antrópico por distancia"] = x.groupby("dist")
    fam["antrópico por región y cobertura (n>=800)"] = [(k, v) for k, v in x.groupby("rg") if len(v) >= 800]
    pb = pares_de(df, ["Bosque"], VIEJAS, "conservadora")
    for k, c in ((3, 2021), (7, 2017)):
        q = pb[pb.cohorte <= c]; yt, yc = desenlace(q, DEG, [k]); fam[f"degradación por región, k={k}"] = q.assign(d=yt - yc, w=W[q.i_trat], b=b[q.i_trat], region=reg[q.i_trat]).groupby("region")
    F = []
    for f, gs in fam.items():
        G = [dict(familia=f, grupo=k, n=len(v), **dict(zip(["ATT", "IC_inf", "IC_sup", "EE", "bloques"], boot(v.d.to_numpy(), v.w.to_numpy(), v.b)))) for k, v in gs]
        G = pd.DataFrame(G); G["p"] = 2 * norm.sf(np.abs(G.ATT / G.EE)); F.append(G)
    F = pd.concat(F, ignore_index=True); F["m"] = F.groupby("familia").p.transform("size"); rk = F.groupby("familia").p.rank(method="first")
    F["p_BH"] = F.p * F.m / rk; F["p_Holm"] = F.p * (F.m - rk + 1)
    for _, i in F.groupby("familia").groups.items():
        o = F.loc[i].sort_values("p").index; F.loc[o, "p_BH"] = np.minimum.accumulate(F.loc[o, "p_BH"][::-1])[::-1].clip(upper=1); F.loc[o, "p_Holm"] = np.maximum.accumulate(F.loc[o, "p_Holm"]).clip(upper=1)
    F.to_csv(f"{RES}{MODO}_multiples.csv", index=False); print(F.round(4).to_string(), flush=True)


# ---- la degradación bajo otras definiciones y pruebas
def degradacion():
    p = pares_de(df, ["Bosque"], VIEJAS, "conservadora"); b = df.bloque.to_numpy(); F = []
    def add(nom, q, v, k): F.append(dict(prueba=nom, k=k, n=len(q), ha_quemadas=W[q.i_trat].sum(), **dict(zip(["ATT", "IC_inf", "IC_sup"], boot(v, W[q.i_trat], b[q.i_trat])[:3])), tasa_quemados=np.nan, tasa_controles=np.nan))
    def simple(nom, q, cl, k):
        yt, yc = desenlace(q, cl, [k]); add(nom, q, yt - yc, k); w = W[q.i_trat]; F[-1].update(tasa_quemados=np.average(yt, weights=w), tasa_controles=np.average(yc, weights=w))
    BOS = fc.GRUPOS["Bosque"]
    for k, c in ((1, 2021), (3, 2021), (7, 2017)):
        q = p[p.cohorte <= c]; simple("Definición del informe: matorral, pastizal o estepa", q, DEG, k); simple("Solo matorral", q, {66}, k); simple("Solo pastizal o estepa", q, {12, 63}, k); simple("Pasa a silvicultura", q, {9}, k)
        yt, yc = desenlace(q, BOS, [k]); add("Deja de ser bosque (cualquier clase)", q, yc - yt, k); w = W[q.i_trat]; F[-1].update(tasa_quemados=np.average(-yt, weights=w), tasa_controles=np.average(-yc, weights=w))
        n1 = q[(df.fire_count.to_numpy()[q.i_trat] == 1)]; simple("Quemados una sola vez en 2013-2025", n1, DEG, k)
    s = list(DEG); g = p.cohorte.to_numpy(); tres = lambda i: np.all([np.isin(L[i, g + k - Y0], s) for k in (1, 2, 3)], axis=0).astype(float); q = p
    add("Tres años seguidos (k=1 a 3)", q, tres(q.i_trat.to_numpy()) - tres(q.i_ctrl.to_numpy()), 3); F[-1].update(tasa_quemados=np.average(tres(q.i_trat.to_numpy()), weights=W[q.i_trat]), tasa_controles=np.average(tres(q.i_ctrl.to_numpy()), weights=W[q.i_trat]))
    c = L[:, :]; m = c[p.i_trat, g - 1 - Y0] == c[p.i_ctrl, g - 1 - Y0]; simple("Pares con idéntica clase de bosque en k=-1", p[m], DEG, 3)
    for kn, cal in ((3, .2), (5, .1), (1, .05)):
        pk = pares_de(df, ["Bosque"], VIEJAS, "conservadora", k_vecinos=kn, caliper_sd=cal); d = fc.diferencias_por_tratado(df, pk, DEG, k_min=-1, k_max=3).query("k==3")
        e = boot(d.d.to_numpy(), d.w.to_numpy(), d.bloque); F.append(dict(prueba=f"{kn} vecinos, caliper {cal}", k=3, n=len(d), ha_quemadas=d.w.sum(), ATT=e[0], IC_inf=e[1], IC_sup=e[2]))
    for k in (-8, -6, -5, -4, -3): simple("Tendencia previa", p, DEG, k)
    pe = pares_de(df, ["Bosque"], VIEJAS, "estricta"); simple("Regla estricta de controles", pe, DEG, 3)
    # placebo espacial (igual que robustez.py): no quemados a <1 km de una quema vs. no quemados a >5 km
    ff, nq = df.fire_first.to_numpy(), df.fire_count.to_numpy() == 0; dq, _ = cKDTree(KM[~nq]).query(KM); enc = np.flatnonzero(np.isin(ff, list(VIEJAS)) & ~nq); dc, j = cKDTree(KM[enc]).query(KM)
    d = df.copy(); d["fire_first"], d["fire_count"] = -1, 1; z = nq & (dc < 1); d.loc[z, "fire_first"] = ff[enc][j[z]]; d.loc[nq & (dq > 5), "fire_count"] = 0
    pp = fc.panel_apilado(d, cohortes=VIEJAS, grupos=["Bosque"], verbose=False)[0]
    for k in (1, 3):
        yt, yc = desenlace(pp, DEG, [k]); e = boot(yt - yc, np.ones(len(pp)), b[pp.i_trat]); F.append(dict(prueba="Placebo espacial", k=k, n=len(pp), ATT=e[0], IC_inf=e[1], IC_sup=e[2], tasa_quemados=yt.mean(), tasa_controles=yc.mean()))
    F = pd.DataFrame(F); F["ha"] = F.ATT * F.ha_quemadas; F["ha_inf"] = F.IC_inf * F.ha_quemadas; F["ha_sup"] = F.IC_sup * F.ha_quemadas
    F.to_csv(f"{RES}{MODO}_degradacion.csv", index=False); print(F.round(4).to_string(), flush=True)
    # balance ponderado por superficie, solo bosque
    d = df.copy(); H = []
    for g_, q in p.groupby("cohorte"):
        d["n_cambios_pre"] = fc.n_cambios(L, g_ - 8, g_ - 2); X = d[fc.COVARIABLES].to_numpy(float); H.append((W[q.i_trat], X[q.i_trat], X[q.i_ctrl]))
    w = np.concatenate([h[0] for h in H]); T, C = (np.vstack([h[i] for h in H]) for i in (1, 2)); mt, mc = np.average(T, axis=0, weights=w), np.average(C, axis=0, weights=w)
    sd = np.sqrt((np.average((T - mt) ** 2, axis=0, weights=w) + np.average((C - mc) ** 2, axis=0, weights=w)) / 2); H = pd.DataFrame(dict(covariable=fc.COVARIABLES, SMD_ponderado=(mt - mc) / sd))
    H.to_csv(f"{RES}{MODO}_balance_bosque.csv", index=False); print(H.round(3).to_string(), flush=True)
    u = p.i_ctrl.value_counts(); print("controles distintos", len(u), "de", len(p), "| uso máximo", u.max(), "| n efectivo", round(len(p) ** 2 / (u ** 2).sum()))


# ---- pruebas adicionales: sesgo residual, bosque estable, focos regionales y orden de prioridad
def ajuste_sesgo():
    """Emparejamiento con corrección de sesgo (Abadie e Imbens): resta la parte de d_i que explican las diferencias de covariables dentro del par."""
    F = []; b = df.bloque.to_numpy()
    for nom, (gr, coh, cl, ks, regla) in P.items():
        p = pares_de(df, gr, coh, regla); D, V = [], []
        for (g, _), q in p.groupby(["cohorte", "grupo"]):
            d = df.assign(n_cambios_pre=fc.n_cambios(L, g - 8, g - 2)); X = d[fc.COVARIABLES].to_numpy(float); yt, yc = desenlace(q, cl, ks); w = W[q.i_trat]
            m, s = X[q.i_ctrl].mean(0), X[q.i_ctrl].std(0); s = np.where(s > 0, s, 1); T, C = (X[q.i_trat] - m) / s, (X[q.i_ctrl] - m) / s; r = np.sqrt(w)[:, None]
            A = np.c_[np.ones(len(C)), C, pd.get_dummies(df.region.to_numpy()[q.i_ctrl], drop_first=True).to_numpy(float)]; be = np.linalg.lstsq(A * r, yc * r[:, 0], rcond=None)[0][1:C.shape[1] + 1]
            D.append(yt - yc - (T - C) @ be); V.append(q)
        q = pd.concat(V); d = np.concatenate(D); e = boot(d, W[q.i_trat], b[q.i_trat]); yt, yc = desenlace(p, cl, ks); o = boot(yt - yc, W[p.i_trat], b[p.i_trat])
        F.append(dict(resultado=nom, ATT_base=o[0], ATT_corregido=e[0], IC_inf=e[1], IC_sup=e[2]))
    F = pd.DataFrame(F); F.to_csv(f"{RES}{MODO}_ajuste_sesgo.csv", index=False); print(F.round(4).to_string(), flush=True)


def bosque_estable():
    """Re-empareja usando solo píxeles que el mapa ve como bosque durante los n años previos (menos ruido de clase y menos confusión con plantaciones)."""
    F = []; b = df.bloque.to_numpy(); BOS = list(fc.GRUPOS["Bosque"]); SIL = list(fc.GRUPOS["Silvicultura"])
    nombres = [n for n, v in P.items() if v[0] == ["Bosque"] and "Infra" not in n]
    for nom in nombres:
        _, coh, cl, ks, regla = P[nom]
        for et in ("bosque 2 años previos (informe)", "bosque 5 años previos", "bosque 10 años previos", "nunca silvicultura antes del incendio"):
            Q = []
            for g in coh:
                a = np.isin(L[:, :g - Y0], BOS); m = {"b": a[:, -2:].all(1), "bosque 5": a[:, -5:].all(1), "bosque 10": a[:, -10:].all(1), "nunca": ~np.isin(L[:, :g - Y0], SIL).any(1)}
                k_ = "bosque 10" if "10" in et else "bosque 5" if " 5 " in et else "nunca" if et.startswith("nunca") else "b"
                d = df.copy(); d.loc[~m[k_], ["fire_first", "fire_count"]] = [-1, 1]; Q.append(fc.panel_apilado(d, cohortes=[g], grupos=["Bosque"], regla_control=regla, verbose=False)[0])
            p = pd.concat([q for q in Q if len(q)]); yt, yc = desenlace(p, cl, ks); w = W[p.i_trat]; e = boot(yt - yc, w, b[p.i_trat])
            F.append(dict(resultado=nom, exigencia=et, n=len(p), ha_quemadas=w.sum(), ATT=e[0], IC_inf=e[1], IC_sup=e[2], ha=e[0] * w.sum(), ha_inf=e[1] * w.sum(), ha_sup=e[2] * w.sum(), tasa_quemados=np.average(yt, weights=w), tasa_controles=np.average(yc, weights=w)))
    F = pd.DataFrame(F); F.to_csv(f"{RES}{MODO}_bosque_estable.csv", index=False); print(F.round(4).to_string(), flush=True)


def focos_recientes():
    """Bosque nativo -> uso antrópico por región en las cohortes 2022-2023, con corrección por comparaciones múltiples."""
    p = pares_de(df, ["Bosque"], NUEVAS, "conservadora"); yt, yc = desenlace(p, ANT, [1]); b = df.bloque.to_numpy(); F = []
    for r, q in p.assign(d=yt - yc, region=df.region.to_numpy()[p.i_trat]).groupby("region"):
        if len(q) >= 200: e = boot(q.d.to_numpy(), W[q.i_trat], b[q.i_trat]); F.append(dict(region=r, n=len(q), ATT=e[0], IC_inf=e[1], IC_sup=e[2], EE=e[3], bloques=e[4]))
    F = pd.DataFrame(F); F["p"] = np.where(F.EE > 0, 2 * norm.sf(np.abs(F.ATT / F.EE.where(F.EE > 0, 1))), 1.0); F = F.sort_values("p").reset_index(drop=True); m = len(F); i = np.arange(1, m + 1)
    F["p_BH"] = np.minimum.accumulate((F.p * m / i)[::-1])[::-1].clip(upper=1); F["p_Holm"] = np.maximum.accumulate(F.p * (m - i + 1)).clip(upper=1)
    F.to_csv(f"{RES}{MODO}_focos_recientes.csv", index=False); print(F.round(4).to_string(), flush=True)


def destinos_region():
    """Bosque nativo quemado: clase en el mapa a 3 y 7 años por región. Sirve para ver si la 'recuperación' es bosque nativo o plantación."""
    p = pares_de(df, ["Bosque"], VIEJAS, "conservadora"); b = df.bloque.to_numpy(); reg = df.region.to_numpy(); F = []
    cl = {"bosque": fc.GRUPOS["Bosque"], "matorral, pastizal o estepa": DEG, "silvicultura": {9}, "uso antrópico": ANT}
    for k, c in ((3, 2021), (7, 2017)):
        q0 = p[p.cohorte <= c]
        for r in ["Todas", *sorted(set(reg[q0.i_trat]))]:
            q = q0 if r == "Todas" else q0[reg[q0.i_trat] == r]; w = W[q.i_trat]; g = q.cohorte.to_numpy(); it, ic = q.i_trat.to_numpy(), q.i_ctrl.to_numpy()
            for n, s in cl.items():
                yt, yc = (np.isin(L[i, g + k - Y0], list(s)).astype(float) for i in (it, ic)); e = boot(yt - yc, w, b[it])
                F.append(dict(k=k, region=r, clase=n, n=len(q), quemados=np.average(yt, weights=w), controles=np.average(yc, weights=w), dif=e[0], IC_inf=e[1], IC_sup=e[2]))
    F = pd.DataFrame(F); F.to_csv(f"{RES}{MODO}_destinos_region.csv", index=False); print(F.round(3).to_string(), flush=True)


def prioridad():
    """Estabilidad del orden regional a siete años: frecuencia con que cada región queda entre las tres con más daño, y valor sin cada cohorte."""
    p = pares_de(df, ["Bosque"], VIEJAS, "conservadora"); p = p[p.cohorte <= 2017]; yt, yc = desenlace(p, DEG, [7]); reg = df.region.to_numpy(); R = sorted(set(reg[p.i_trat])); b = df.bloque.to_numpy(); r = np.random.default_rng(9); F = []
    V = pd.read_csv("datos/col2/verdor_landsat.csv"); S = pd.read_csv("datos/col2/pares_verdor.csv"); S = S[S.cohorte <= 2017].reset_index(drop=True); A = V[V.nbr > -1].pivot(index="id", columns="anio", values="nbr").reindex(columns=range(2005, 2031)); pos = pd.Series(range(len(A)), A.index); M = A.to_numpy()
    f = lambda i, k: M[pos.reindex(i).to_numpy(), (S.cohorte + k - 2005).to_numpy()]; dn = -(f(S.i_trat, 7) - np.mean([f(S.i_trat, k) for k in (-3, -2, -1)], axis=0) - f(S.i_ctrl, 7) + np.mean([f(S.i_ctrl, k) for k in (-3, -2, -1)], axis=0))
    for fuente, q, d, w in (("mapa", p, yt - yc, W[p.i_trat]), ("NBR", S, dn, S.w_region.to_numpy())):
        rr, bb, c = reg[q.i_trat], b[q.i_trat], q.cohorte.to_numpy(); Z = []
        for x in R:
            m = rr == x; j = pd.factorize(bb[m])[0]; s, n = np.bincount(j, (d * w)[m]), np.bincount(j, w[m]); t = r.integers(0, len(s), (4000, len(s))); Z.append(s[t].sum(1) / n[t].sum(1))
        top = (np.argsort(np.argsort(-np.array(Z), axis=0), axis=0) < 3).mean(1)
        for x, t in zip(R, top):
            m = rr == x; fila = dict(fuente=fuente, region=x, efecto=np.average(d[m], weights=w[m]), frecuencia_entre_las_tres=t, n=int(m.sum()), pct_ha_cohorte_2017=100 * w[m & (c == 2017)].sum() / w[m].sum())
            for g in range(2014, 2018): fila[f"sin_{g}"] = np.average(d[m & (c != g)], weights=w[m & (c != g)]) if (m & (c != g)).sum() >= 50 else np.nan
            F.append(fila)
    F = pd.DataFrame(F); F.to_csv(f"{RES}{MODO}_prioridad.csv", index=False); print(F.round(3).to_string(), flush=True)


def landsat():
    V = pd.read_csv("datos/col2/verdor_landsat.csv"); S = pd.read_csv("datos/col2/pares_verdor.csv"); F = []
    A = V[V.nbr > -1].pivot(index="id", columns="anio", values="nbr").reindex(columns=range(2005, 2031)); pos = pd.Series(range(len(A)), A.index); M = A.to_numpy()
    f = lambda i, k: M[pos.reindex(i).to_numpy(), (S.cohorte + k - 2005).to_numpy()]
    base = lambda i: np.nanmean([f(i, k) for k in (-3, -2, -1)], axis=0); bt, bc = base(S.i_trat), base(S.i_ctrl); una = df.fire_count.to_numpy()[S.i_trat] == 1
    for k, c in ((1, 2021), (3, 2021), (7, 2017)):
        d = (f(S.i_trat, k) - bt - f(S.i_ctrl, k) + bc); ok = np.isfinite(d) & (S.cohorte <= c).to_numpy()
        def add(nom, m, b=df.bloque.to_numpy()): F.append(dict(prueba=nom, k=k, n=int(m.sum()), **dict(zip(["efecto_NBR", "IC_inf", "IC_sup"], boot(d[m], S.w_region.to_numpy()[m], b[S.i_trat[m]])[:3]))))
        add("Base", ok); add("Quemados una sola vez", ok & una)
        for km in (5, 10, 20, 50): add(f"Bloques de {km} km", ok, bloques(km))
        for g in range(2014, c + 1): add(f"Sin cohorte {g}", ok & (S.cohorte != g).to_numpy())
    F = pd.DataFrame(F); F.to_csv(f"{RES}landsat_pruebas.csv", index=False); print(F.round(3).to_string())


if __name__ == "__main__":
    ETAPAS = {"sensibilidad": sensibilidad, "sin_cohorte": sin_cohorte, "controles_lejanos": controles_lejanos, "ajuste_sesgo": ajuste_sesgo, "bosque_estable": bosque_estable,
              "focos_recientes": focos_recientes, **({"degradacion": degradacion, "multiples": multiples, "prioridad": prioridad, "destinos_region": destinos_region} if MODO == "col2" else {}), "inferencia": inferencia}
    if MODO == "landsat": landsat()
    else:
        for e in sys.argv[3].split(",") if len(sys.argv) > 3 else ETAPAS: ETAPAS[e]()
