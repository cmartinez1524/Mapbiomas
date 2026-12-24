"""Calcula la precisión de las conversiones de bosque nativo quemado a partir de la validación visual.

Uso:  python validacion_visual/calcular_precision.py [archivo de respuestas]
Sin argumento busca validacion_visual/respuestas_validacion.csv (lo que descarga revisar_puntos.html) y, si no existe,
muestra_validacion.xlsx. Escribe validacion_visual/resultado_validacion.csv. Si no hay respuestas, avisa y no calcula nada.

Qué entrega
  precisión       de lo que el mapa da como convertido tres años después, qué parte lo es en la imagen
  omisión         de lo que el mapa da como no convertido, qué parte sí se convirtió
  bosque previo   qué parte tenía de verdad bosque nativo antes del incendio
  tasa corregida  proporción de bosque quemado convertido a los tres años, corregida por ambos errores

La muestra se sorteó por grupo y región con un mínimo de cinco puntos, así que no es proporcional. Por eso se informan dos
cifras: la simple (intervalo de Wilson) y la ponderada por la superficie de cada estrato (estratos.csv; intervalo de
Wilson con el tamaño efectivo de la muestra). Los puntos «dudoso» quedan fuera de la estimación central, y aparte se muestra
cuánto cambiaría si todos fueran «no» o todos «si».
"""
import os, sys
import numpy as np, pandas as pd

D = os.path.dirname(os.path.abspath(__file__)); B, CONV = "bosque_antes (si/no/dudoso)", "conversion_real (si/no/dudoso)"


def leer(ruta=None):
    ruta = ruta or next((r for r in (f"{D}/respuestas_validacion.csv", f"{D}/muestra_validacion.xlsx") if os.path.exists(r)), None)
    r = pd.read_excel(ruta, dtype=str) if ruta.endswith("xlsx") else pd.read_csv(ruta, encoding="utf-8-sig", dtype=str)
    norm = lambda s: s.fillna("").str.strip().str.lower().str.replace("í", "i")
    r = r[["id", B, CONV]].assign(**{B: norm(r[B]), CONV: norm(r[CONV])})
    k = pd.read_csv(f"{D}/clave_muestra.csv")[["id", "tipo", "region"]].merge(r, on="id", how="left").fillna("")
    malos = [(i, v) for c in (B, CONV) for i, v in zip(k.id, k[c]) if v not in ("", "si", "no", "dudoso")]
    if malos: sys.exit(f"Respuestas que no son si, no o dudoso: {malos[:5]}")
    return k.merge(pd.read_csv(f"{D}/estratos.csv"), on=["tipo", "region"])


def wilson(x, n, z=1.96):
    if n == 0: return np.nan, np.nan
    p = x / n; c = (p + z * z / (2 * n)) / (1 + z * z / n); h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n); return c - h, c + h


def ponderada(d, col):
    """Proporción ponderada por las hectáreas de cada región, con intervalo de Wilson sobre el tamaño efectivo de la muestra."""
    if not len(d): return np.nan, np.nan, np.nan
    g = d.assign(y=d[col] == "si").groupby("region").agg(m=("y", "size"), p=("y", "mean"), ha=("ha", "first")); w = g.ha / g.ha.sum()
    p, n = (w * g.p).sum(), 1 / (w ** 2 / g.m).sum(); return (p, *wilson(p * n, n))


def calcular(k):
    F = []; R = {}
    def fila(nom, d, col):
        s = d[d[col].isin(["si", "no"])]; x, n, du = (s[col] == "si").sum(), len(s), (d[col] == "dudoso").sum(); lo, hi = wilson(x, n); p, a, b = ponderada(s, col)
        F.append(dict(medida=nom, puntos=n, si=x, dudosos=du, simple=x / n if n else np.nan, wilson_inf=lo, wilson_sup=hi, ponderada=p, pond_inf=a, pond_sup=b,
                      si_todos_los_dudosos_no=x / (n + du) if n + du else np.nan, si_todos_los_dudosos_si=(x + du) / (n + du) if n + du else np.nan))
        return p, a, b
    c, o = k[k.tipo == "convertido"], k[k.tipo == "no convertido"]
    R["P"] = fila("precisión de las conversiones", c, CONV); R["O"] = fila("omisión (no convertidos que sí se convirtieron)", o, CONV)
    fila("bosque nativo antes, en los convertidos", c, B); fila("bosque nativo antes, en los no convertidos", o, B)
    e = pd.read_csv(f"{D}/estratos.csv"); w = e[e.tipo == "convertido"].ha.sum() / e.ha.sum(); v = [w, 1 - w]; x = np.array([R["P"], R["O"]])
    p = v @ x[:, 0]; a, b = (np.sqrt(((v * (x[:, 0] - x[:, i])) ** 2).sum()) for i in (1, 2))      # combina ambos intervalos (método de Newcombe)
    F.append(dict(medida="tasa de conversión a tres años según el mapa", ponderada=w)); F.append(dict(medida="tasa de conversión a tres años corregida", ponderada=p, pond_inf=p - a, pond_sup=p + b))
    return pd.DataFrame(F)


if __name__ == "__main__":
    k = leer(sys.argv[1] if len(sys.argv) > 1 else None); hechos = (k[CONV] != "").sum()
    print(f"{hechos} de {len(k)} puntos con respuesta")
    if hechos == 0: sys.exit("La validación no se ha hecho todavía: no hay nada que calcular.")
    if hechos < len(k): print("Aviso: resultado PARCIAL. El orden de los puntos es aleatorio, así que sirve como adelanto, pero el intervalo será más ancho.")
    T = calcular(k); T.to_csv(f"{D}/resultado_validacion.csv", index=False)
    pct = lambda v: "      –" if pd.isna(v) else f"{100 * v:6.1f}%"
    for r in T.itertuples():
        print(f"\n{r.medida}")
        if pd.notna(r.puntos): print(f"  simple     {pct(r.simple)}  (IC 95 %: {pct(r.wilson_inf)} a {pct(r.wilson_sup)}; {int(r.si)} de {int(r.puntos)}, más {int(r.dudosos)} dudosos → entre {pct(r.si_todos_los_dudosos_no)} y {pct(r.si_todos_los_dudosos_si)})")
        print(f"  ponderada  {pct(r.ponderada)}" + (f"  (IC 95 %: {pct(r.pond_inf)} a {pct(r.pond_sup)})" if pd.notna(r.pond_inf) else ""))
    print("\nLa tasa corregida vale para los bosques quemados. Los controles no se validaron, así que no corrige por sí sola el efecto del fuego.")
