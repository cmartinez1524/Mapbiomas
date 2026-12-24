"""Contrasta cada cifra del informe, README.md y HALLAZGOS.md con la tabla de la que sale.

Uso:  python verificar_cifras.py      (necesita python-docx)
Cada comprobación recalcula el valor desde su CSV, lo escribe con el formato del texto y busca esa frase en los documentos.
Si el valor del CSV cambiara, la frase dejaría de calzar y la comprobación fallaría. Con el argumento "resto" lista lo que queda
sin comprobar: años, códigos de clase, parámetros del método, numeración y datos de fuentes externas.
Escribe resultados_auditoria/verificacion_cifras.csv.
"""
import glob, json, re, sys
import docx, numpy as np, pandas as pd
from docx.table import Table
from docx.text.paragraph import Paragraph
import fuegocausal as fc

INFORME = "informe/Informe_Premio_MapBiomas_Fuego_CambioUso.docx"
c = lambda ruta, **k: pd.read_csv(ruta + ".csv", **k)
C1, C2, C3, A = "resultados/", "resultados_col2/", "resultados_col3/", "resultados_auditoria/"


def norma(t):
    t = t.replace("\u00a0", " ").replace("−", "-").replace("**", "").replace("`", ""); t = re.sub(r"\s*–\s*", "–", t); return re.sub(r"\s+", " ", t)


def leer_docx(ruta):
    d = docx.Document(ruta); o = []
    for e in d.element.body.iterchildren():
        if e.tag.endswith("}p"): o.append(Paragraph(e, d).text)
        elif e.tag.endswith("}tbl"): o += [" | ".join(x.text for x in r.cells) for r in Table(e, d).rows]
    return "\n".join(norma(x) for x in o if x.strip())


DOC = {"Informe": leer_docx(INFORME)}
for f in ("README.md", "HALLAZGOS.md"): DOC[f] = "\n".join(norma(x) for x in open(f, encoding="utf-8").read().split("\n"))
RESTO = dict(DOC); FILAS = []


def n(v, d=1, s=False):
    """Número con formato chileno: coma decimal, punto de miles y signo opcional."""
    v = float(v); t = f"{abs(v):,.{d}f}".replace(",", "#").replace(".", ",").replace("#", "."); cero = not re.search("[1-9]", t); return ("" if cero else "-" if v < 0 else "+" if s else "") + t


pp = lambda v, d=1: n(100 * v, d, True); p_ = lambda v, d=1: n(100 * v, d); ha = lambda v: n(round(v, -2), 0); ic = lambda r, d=1, a="IC_inf", b="IC_sup", k=100: f"{n(k * r[a], d)}–{n(k * r[b], d)}"


def F(plantilla, valores, fuente):
    """Registra una comprobación: la plantilla con sus valores calculados debe aparecer tal cual en algún documento."""
    valores = valores if isinstance(valores, (list, tuple)) else [valores]; frase = norma(plantilla.format(*valores)); donde = []
    patron = r"(?<![\d,.])" + re.escape(frase) + r"(?!\d|[.,]\d)" if frase[0].isdigit() else re.escape(frase) + (r"(?!\d|[.,]\d)" if frase[-1].isdigit() else "")
    for k in DOC:
        m = len(re.findall(patron, DOC[k]))
        if m: donde.append(f"{k} ({m})" if m > 1 else k); RESTO[k] = re.sub(patron, " ■ ", RESTO[k])
    FILAS.append(dict(cifra=frase, donde=", ".join(donde) or "NO APARECE", fuente=fuente, coincide="sí" if donde else "NO"))


# ================= datos y muestra
g2 = dict(pd=pd, np=np, fc=fc)
exec(open("prep_col2.py").read(), g2); d2 = g2["df"]; q2 = d2.fire_count > 0
F("{} píxeles", n(len(d2), 0), "datos/col2 (filas de la muestra)"); F("{} quemados y {} controles", [n(q2.sum(), 0), n((~q2).sum(), 0)], "datos/col2")
d1 = c("datos/muestra_mapbiomas_col1", usecols=["fire_count"]); q1 = d1.fire_count > 0
F("{} píxeles", n(len(d1), 0), "datos/muestra_mapbiomas_col1.csv"); F("{} quemados y {} controles", [n(q1.sum(), 0), n((~q1).sum(), 0)], "datos/muestra_mapbiomas_col1.csv")
F("{} ventanas", json.load(open("datos/extraccion_meta.json"))["ventanas_ok"], "datos/extraccion_meta.json")
d3 = pd.concat([pd.read_csv(f, usecols=lambda x: x in ("fire_first", "fire_count")) for f in sorted(glob.glob("datos/col3/col3_muestra_*.csv"))]); q3 = d3.fire_count > 0
F("{} píxeles", n(len(d3), 0), "datos/col3 (filas de la muestra)"); F("({} quemados entre 2014 y 2024 y {} controles)", [n(q3.sum(), 0), n((~q3).sum(), 0)], "datos/col3")
R2, R1 = (c(x + "resumen_att").set_index("Estimador") for x in (C2, C1)); E2, E1 = c(C2 + "event_study_principal"), c(C1 + "event_study_principal"); T2, T1 = c(C2 + "event_study_todos"), c(C1 + "event_study_todos")
H = c(C2 + "hectareas_degradadas"); H3, H7 = H[H.horizonte == "k=3"].set_index("region"), H[H.horizonte.str.startswith("k=7")].set_index("region"); t3, t7 = H3.loc["Total"], H7.loc["Total"]
B2, B1 = c(C2 + "balance"), c(C1 + "balance")
S = c(A + "col2_sin_cohorte"); s = lambda r, x="ninguna", t=S: t[(t.resultado == r) & (t.cohorte_excluida.astype(str) == str(x))].iloc[0]
D3, D7, ANTI, ANTS, BV, BN, INF = "Degradación del bosque, k=3", "Degradación del bosque, k=7", "Uso antrópico, promedio, cota inferior", "Uso antrópico, promedio, cota superior", "Uso antrópico, bosque 2014-2021", "Uso antrópico, bosque 2022-2023, k=1", "Infraestructura, promedio"
sup2 = s(ANTI).ha_quemadas; n2 = int(s(ANTI).n)
F("Se emparejaron {} de los", n(n2, 0), "resultados_auditoria/col2_sin_cohorte.csv"); F("representan {} ha", n(sup2, 0), "col2_sin_cohorte.csv"); F("{} ha (Col. 2)", n(sup2, 0), "col2_sin_cohorte.csv"); F("{} (cohortes 2014–2021), {} ha", [n(n2, 0), n(sup2, 0)], "col2_sin_cohorte.csv"); F("~{} ha", ha(sup2 // 1000 * 1000 + 1000 * (sup2 % 1000 >= 500)), "col2_sin_cohorte.csv"); F("más de {} píxeles quemados", n(n2 // 1000 * 1000, 0), "col2_sin_cohorte.csv")
F("diferencias estandarizadas de hasta {}", n(B2.Antes.max(), 2), C2 + "balance.csv"); F("(máximo {}; Figura 1)", n(B2["Después"].max(), 3), C2 + "balance.csv"); F("(máximo {}; antes, hasta {})", [n(B2["Después"].max(), 3), n(B2.Antes.max(), 2)], C2 + "balance.csv")
F("un balance máximo después del emparejamiento de {} ({} antes)", [n(B1["Después"].max(), 3), n(B1.Antes.max(), 2)], C1 + "balance.csv")
L_ = c(A + "col2_controles_lejanos"); l = lambda r, km: L_[(L_.resultado == r) & (L_.km_minimo == km)].iloc[0]
F("queda una diferencia de {} en la distancia a agricultura (cohortes 2014–2021) y de {} en la distancia a plantaciones", [n(l(D3, 0).SMD_max, 2), n(l(BN, 0).SMD_max, 2)], "col2_controles_lejanos.csv"); F("llegan a {} (2014–2021) y {} (2022–2023)", [n(l(D3, 0).SMD_max, 2), n(l(BN, 0).SMD_max, 2)], "col2_controles_lejanos.csv")

# ================= degradación
deg = T2[T2.resultado.str.startswith("Degradación")].set_index("k").ATT; deg1 = T1[T1.resultado.str.startswith("Degradación")].set_index("k").ATT
G = c(A + "col2_degradacion"); g = lambda p, k: G[(G.prueba == p) & (G.k == k)].iloc[0]; INFD = "Definición del informe: matorral, pastizal o estepa"
ci3 = f"{ha(t3.ha_inf)}–{ha(t3.ha_sup)}"; hf = C2 + "hectareas_degradadas.csv"; r1000 = lambda v: n(round(v, -3), 0)
F("sube {} al año siguiente, {} a los dos años y {} a los tres", [pp(deg[k]) + " pp" for k in (1, 2, 3)], C2 + "event_study_todos.csv")
F("{} ha degradadas (IC 95 %: {}) de las {} ha de bosque nativo quemadas", [ha(t3.ha), ci3, ha(t3.ha_quemadas)], hf); F("{} pp, {} ha ({}) de {} ha quemadas", [pp(deg[3]), ha(t3.ha), ci3, ha(t3.ha_quemadas)], hf)
F("{} ha (IC 95 %: {}) de las {} ha de bosque nativo quemadas entre", [r1000(t3.ha), ci3, r1000(t3.ha_quemadas)], hf); F("{} ha de bosque nativo (IC 95 %: {}; {} pp)", [r1000(t3.ha), ci3, n(t3.efecto_pp, 0, True)], hf); F("{} ha ({}) en los incendios de 2014–2021", [r1000(t3.ha), ci3], hf)
F("unas {} ha en los incendios de 2014–2021", r1000(t3.ha), hf); F("unas {} ha degradadas a los tres años", r1000(t3.ha), hf); F("tiene {} puntos porcentuales más", n(t3.efecto_pp, 0), hf); F("{} pp más de probabilidad", n(t3.efecto_pp, 0, True), hf); F("{} pp a los tres años", n(t3.efecto_pp, 0, True), hf); F("{} pp a matorral o pastizal a los tres años", n(t3.efecto_pp, 0, True), hf)
q = g(INFD, 3); F("el {} % del bosque quemado y el {} % de sus controles", [p_(q.tasa_quemados), p_(q.tasa_controles)], "col2_degradacion.csv")
q = g("Tres años seguidos (k=1 a 3)", 3); F("el efecto es de {} pp ({} ha)", [pp(q.ATT), ha(q.ha)], "col2_degradacion.csv"); minimo = q.ATT
F("un {} % de los controles, que no se quemaron, aparece como silvicultura", p_(g("Pasa a silvicultura", 3).tasa_controles, 0), "col2_degradacion.csv")
BE = c(A + "col2_bosque_estable"); be = lambda r, e: BE[(BE.resultado == r) & BE.exigencia.str.contains(e)].iloc[0]; q = be(D3, "nunca"); nv = [pp(q.ATT), ha(q.ha_quemadas), r1000(q.ha), f"{ha(q.ha_inf)}–{ha(q.ha_sup)}"]
F("sube a {} pp, pero la base baja a {} ha: son {} ha ({})", nv, "col2_bosque_estable.csv"); F("{} pp, {} ha ({}) de {} ha", [nv[0], nv[2], nv[3], nv[1]], "col2_bosque_estable.csv")
for t in ("como plantación, son {} ha", "o {} ha si se cuenta solo el bosque"): F(t, nv[2], "col2_bosque_estable.csv")
a, b = g("Placebo espacial", 1), g("Placebo espacial", 3); F("da {} pp al año siguiente ({}) y {} pp a los tres años ({})", [pp(a.ATT), ic(a), pp(b.ATT), ic(b)], "col2_degradacion.csv"); F("unos {} puntos menor", p_(b.ATT, 0), "col2_degradacion.csv"); F("hasta unos {} pp", p_(b.ATT, 0), "col2_degradacion.csv")
F("(2014–2017; {} ha) el efecto es de {} pp, unas {} ha ({})", [ha(t7.ha_quemadas), n(t7.efecto_pp, 1, True), r1000(t7.ha), f"{ha(t7.ha_inf)}–{ha(t7.ha_sup)}"], hf); F("{} pp, {} ha ({}). El tamaño", [n(t7.efecto_pp, 1, True), r1000(t7.ha), f"{ha(t7.ha_inf)}–{ha(t7.ha_sup)}"], hf)
F("el {} % de esa superficie se quemó en 2017", p_(1 - s(D7, 2017).ha_quemadas / s(D7).ha_quemadas, 0), "col2_sin_cohorte.csv"); x15, x17 = s(D7, 2015), s(D7, 2017); fs = "col2_sin_cohorte.csv"
F("Sin 2017 el efecto a siete años es de {} pp y sin 2015 baja a {} pp", [pp(x17.ATT), pp(x15.ATT)], fs); F("{} pp sin 2017 y {} pp sin 2015", [pp(x17.ATT), pp(x15.ATT)], fs); F("Sin los incendios de 2015 el efecto es de {} pp y sin los de 2017, de {} pp", [pp(x15.ATT), pp(x17.ATT)], fs)
r7 = [p_(x15.ATT, 0), p_(x17.ATT, 0)]; m7 = n(t7.efecto_pp, 0, True)
for t in ("{} pp, pero esa cifra va de {} a {} pp", "{} pp, con un rango de {} a {} según", "{} pp en promedio y va de {} a {} pp"): F(t, [m7, *r7], fs)
F("La Araucanía depende de los incendios de 2015 (sin ellos, el efecto a siete años baja de {} a {} pp)", [n(H7.loc["Araucanía"].efecto_pp), p_(c(A + "col2_prioridad").query("fuente=='mapa' and region=='Araucanía'").sin_2015.iloc[0])], "col2_prioridad.csv")
q = c(A + "col2_prioridad").query("region in ['Araucanía','Ñuble']").frecuencia_entre_las_tres.min(); F("en más del {} % de los sorteos", 85 if q > .85 else 100 * q, "col2_prioridad.csv")
F("a los siete el efecto es de solo {} pp", n(H7.loc["Maule"].efecto_pp, 1, True), hf); assert 1 / 3 - .02 < H3.loc["Maule"].ha / t3.ha < 1 / 3 + .02 and all(28 < H7.loc[r].efecto_pp < 32 for r in ("Araucanía", "Ñuble"))
todos = [minimo, *S[(S.resultado == D3)].ATT, *L_[L_.resultado == D3].ATT, *BE[BE.resultado == D3].ATT, *G[(G.k == 3) & ~G.prueba.str.contains("Placebo|previa|silvicultura|Solo pastizal")].ATT, c(A + "col2_ajuste_sesgo").set_index("resultado").loc[D3].ATT_corregido]
F("(entre {} y {} puntos", [p_(min(todos), 0), p_(max(todos), 0)], "mínimo y máximo de todas las pruebas de la auditoría"); F("ninguna prueba lo baja de {} pp", p_(min(todos), 0), "mínimo de todas las pruebas de la auditoría")
Q = c(A + "col2_destinos_region"); q7 = lambda r, cl: Q[(Q.k == 7) & (Q.region == r) & (Q.clase == cl)].iloc[0]; fd = "col2_destinos_region.csv"
rec = c(C2 + "verdor_recuperacion"); nb = rec[rec.indice == "nbr"].set_index("grupo"); nd = rec[rec.indice == "ndvi"].set_index("grupo")
for r in ["Araucanía", "Ñuble", "Biobío", "Valparaíso", "O'Higgins", "Metropolitana", "Maule"]:
    a, b, m, v = H3.loc[r], H7.loc[r], q7(r, "bosque"), nb.loc[r]; bos = f"{p_(m.quemados, 0)} % / {p_(m.controles, 0)} %"; ns = " (n. s.)" if v.IC_sup > 0 else ""
    F(r + " | {} ({}–{}) | {} ({}–{}) | {} | {} % ({}–{})", [ha(a.ha), ha(a.ha_inf), ha(a.ha_sup), n(b.efecto_pp, 1, True), n(b.pp_inf), n(b.pp_sup), bos, n(v.caida_restante_pct, 0), n(v.resto_inf, 0), n(v.resto_sup, 0)], "hectareas_degradadas.csv, col2_destinos_region.csv, verdor_recuperacion.csv")
    F("| " + r + " | {} | {} | {} | {} %" + ns, [ha(a.ha), n(b.efecto_pp, 1, True), bos, n(v.caida_restante_pct, 0)], "las mismas tres tablas")
a, b = q7("Maule", "bosque"), q7("Maule", "silvicultura"); F("solo el {} % del bosque quemado vuelve a figurar como bosque y un {} % aparece como plantación ({} % y {} % en los controles)", [p_(x, 0) for x in (a.quemados, b.quemados, a.controles, b.controles)], fd)
for t in ("un {} % de lo quemado figura después como plantación", "un {} % de lo quemado figura como plantación", "Verificar: {} % figura como plantación"): F(t, p_(b.quemados, 0), fd)
assert p_(q7("Biobío", "silvicultura").quemados, 0) == "40"
x = [q7("Todas", "silvicultura")[k] + q7("Todas", "uso antrópico")[k] for k in ("quemados", "controles")]
F("el {} % de lo quemado figura como plantación o uso antrópico, una cifra del mismo tipo que las que se citan en el debate, pero en los controles sin quemar es el {} %", [p_(v) for v in x], fd); F("un {} % del bosque quemado figura como plantación o uso antrópico, pero también un {} % del que no se quemó", [p_(v, 0) for v in x], fd); F("el {} % del bosque quemado figura como plantación o uso antrópico, y el {} % del no quemado también", [p_(v, 0) for v in x], fd)

# ================= Landsat
V = c(C2 + "verdor_efectos"); v = lambda i, gr, k: V[(V.indice == i) & (V.grupo == gr) & (V.k == k)].iloc[0]; fv = C2 + "verdor_efectos.csv"; n1 = v("nbr", "todas", 1)
F("la mayor diferencia previa es de {}", n(V[(V.grupo == "todas") & (V.k < 0)].efecto.min(), 3), fv); F("cae {} (IC 95 %: {}) y el NDVI, {}. A los tres años las caídas siguen en {} y {}", [n(n1.efecto, 2), ic(n1, 2, k=1), n(v("ndvi", "todas", 1).efecto, 2), n(v("nbr", "todas", 3).efecto, 2), n(v("ndvi", "todas", 3).efecto, 2)], fv)
F("El NBR cae".lower().replace("el nbr", "el NBR") + " {} ({}) al año siguiente y {} a los tres", [n(n1.efecto, 2), ic(n1, 2, k=1), n(v("nbr", "todas", 3).efecto, 2)], fv); nt, dt = nb.loc["total"], nd.loc["total"]
F("un {} % de la caída inicial del NBR ({}–{} %) y un {} % de la del NDVI ({}–{} %)", [n(x, 0) for x in (nt.caida_restante_pct, nt.resto_inf, nt.resto_sup, dt.caida_restante_pct, dt.resto_inf, dt.resto_sup)], C2 + "verdor_recuperacion.csv"); F("un {} % de la caída inicial ({}–{} %)", [n(x, 0) for x in (nt.caida_restante_pct, nt.resto_inf, nt.resto_sup)], C2 + "verdor_recuperacion.csv"); F("un {} % de la caída inicial", n(nt.caida_restante_pct, 0), C2 + "verdor_recuperacion.csv")
F("más lento ({} a los siete años) que los quemados que siguen figurando como bosque ({})", [n(v("nbr", "degradado (Col. 2)", 7).efecto, 2), n(v("nbr", "sigue bosque (Col. 2)", 7).efecto, 2)], fv)
pc = lambda r: f"{n(nb.loc[r].caida_restante_pct, 0)} %; {n(nb.loc[r].resto_inf, 0)}–{n(nb.loc[r].resto_sup, 0)} %"; F("La Araucanía ({}) y Ñuble ({}) y un {} % en O'Higgins ({}–{} %)", [pc("Araucanía"), pc("Ñuble"), n(nb.loc["O'Higgins"].caida_restante_pct, 0), n(nb.loc["O'Higgins"].resto_inf, 0), n(nb.loc["O'Higgins"].resto_sup, 0)], C2 + "verdor_recuperacion.csv"); F("el NDVI conserva una diferencia pequeña ({})", n(nd.loc["Metropolitana"].efecto_k7, 2), C2 + "verdor_recuperacion.csv")
W = c(A + "landsat_pruebas").query("k==7").set_index("prueba"); F("El efecto total a siete años, de {}, es de {} sin los incendios de 2017 y de {} sin los de 2015", [n(W.loc[x].efecto_NBR, 3) for x in ("Base", "Sin cohorte 2017", "Sin cohorte 2015")], "landsat_pruebas.csv")
PV = c("datos/col2/pares_verdor"); F("{} de los pares ya emparejados", n(len(PV), 0), "datos/col2/pares_verdor.csv"); F("Landsat, {} pares", n(len(PV), 0), "datos/col2/pares_verdor.csv"); F("{} píxeles distintos", n(len(set(PV.i_trat) | set(PV.i_ctrl)), 0), "datos/col2/pares_verdor.csv")

# ================= uso antrópico, promedio
co = lambda e, k: E2[(E2.regla == e) & (E2.k == k)].iloc[0]; fe = C2 + "event_study_principal.csv"; pre = E2[(E2.regla == "conservadora") & (E2.k < -2)].ATT
F("(entre {} y {} pp)", [pp(pre.min(), 2), pp(pre.max(), 2)], fe); F("sube {} pp (IC 95 %: {})", [pp(co("conservadora", 0).ATT, 2), ic(co("conservadora", 0), 2)], fe); F("({} pp en k = 2 y {} pp en k = 5)", [pp(co("conservadora", k).ATT, 2) for k in (2, 5)], fe); assert all(abs(co("estricta", k).ATT - .01) < .0015 for k in (4, 5)); F("hasta cerca de {} pp hacia el cuarto y quinto año", "+1", fe)
F("Media {} pp", pp(E2[(E2.regla == "conservadora") & E2.k.between(-6, -3)].ATT.mean(), 2), fe); F("(media {} pp en k = -6 a -3)", pp(E2[(E2.regla == "conservadora") & E2.k.between(-6, -3)].ATT.mean(), 2), fe)
RC, RE = "Emparejado, regla conservadora", "Emparejado, regla estricta"; IN2, IN1 = (x[~x.index.str.startswith("Emparejado")].ATT.iloc[0] for x in (R2, R1)); fr = "resumen_att.csv (Col. 2 y Col. 1)"
iq = lambda r: ic(r, 2, "IC 95% inf", "IC 95% sup"); lo2, up2, lo1, up1 = R2.loc[RC], R2.loc[RE], R1.loc[RC], R1.loc[RE]; sup1 = 606729
F("(cota inferior) | {} ({}) | {} ({})", [pp(lo2.ATT, 2), iq(lo2), pp(lo1.ATT, 2), iq(lo1)], fr); F("(cota superior) | {} ({}) | {} ({})", [pp(up2.ATT, 2), iq(up2), pp(up1.ATT, 2), iq(up1)], fr); F("Uso antrópico, cota inferior | {} ({}) | {} ({})", [pp(lo2.ATT, 2), iq(lo2), pp(lo1.ATT, 2), iq(lo1)], fr); F("Uso antrópico, cota superior | {} ({}) | {} ({})", [pp(up2.ATT, 2), iq(up2), pp(up1.ATT, 2), iq(up1)], fr)
F("mismo grupo | {} | {}", [pp(IN2, 2), pp(IN1, 2)], fr); F("Comparación ingenua | {} | {}", [pp(IN2, 2), pp(IN1, 2)], fr); F("exagera el efecto ({} pp, por sobre ambas cotas)", p_(IN1, 2), fr); F("exagera con la Col. 1 ({} pp", p_(IN1, 2), fr); F("dentro de las cotas ({} pp)", pp(IN2, 2), fr); F("dentro de las cotas ({})", pp(IN2, 2), fr)
HA = [n(lo2.ATT * sup2, 0), n(up2.ATT * sup2, 0)]; H1 = [n(lo1.ATT * sup1, 0), n(up1.ATT * sup1, 0)]
F("(cota inferior–superior) | {}–{} ha | {}–{} ha", [*HA, *H1], "resumen_att.csv por la superficie emparejada"); F("Hectáreas atribuibles | {} a +{} ha | {} a {} ha", [*HA, *H1], "resumen_att.csv por la superficie emparejada"); h2 = [ha(lo2.ATT * sup2), ha(up2.ATT * sup2)]
F("({} a +{} ha en las cohortes 2014–2021)", h2, "resumen_att.csv por la superficie emparejada"); F("entre {} y +{} ha", h2, "resumen_att.csv por la superficie emparejada"); cot = [pp(lo2.ATT, 2), pp(up2.ATT, 2)]
for t in ("entre {} y {} pp", "entre {} y {} de cada 100"): F(t, cot, fr)
F("(cotas {} a {} pp)", cot, fr)
r2, r1 = c(C2 + "robustez_resumenes").set_index("ventana"), c(C1 + "robustez_resumenes").set_index("ventana"); x, y = r2.loc["k=1-5"], r1.loc["k=1-5"]; F("la cota inferior es {} pp ({})", [pp(x.ATT, 2), ic(x, 2)], C2 + "robustez_resumenes.csv"); F("(cohortes 2014–2019) | {} pp ({})", [pp(x.ATT, 2), ic(x, 2)], C2 + "robustez_resumenes.csv"); F("k = 1–5 | {} ({}) | {} ({})", [pp(x.ATT, 2), ic(x, 2), pp(y.ATT, 2), ic(y, 2)], "robustez_resumenes.csv")
AJ = c(A + "col2_ajuste_sesgo").set_index("resultado"); aj = lambda r: AJ.loc[r]; x, y = aj(ANTI), s(ANTI, 2017); F("({} pp; {}) y al excluir la cohorte 2017 ({} pp; {})", [pp(x.ATT_corregido, 2), ic(x, 2), pp(y.ATT, 2), ic(y, 2)], "col2_ajuste_sesgo.csv, col2_sin_cohorte.csv")

# ================= destinos
kk = lambda T, r, k: T[T.resultado.str.startswith(r) & (T.k == k)].ATT.iloc[0]; ft = C2 + "event_study_todos.csv"
F("nulo o levemente negativo (≤ {} pp)", p_(T2[T2.resultado.str.startswith("Infraestructura")].ATT.abs().max(), 1), ft); F("sin efecto relevante (≤ {} pp)", p_(T2[T2.resultado.str.startswith("Pastura")].ATT.abs().max(), 1), ft)
SE = c(A + "col2_sensibilidad").set_index("resultado"); S3 = c(A + "col3_sensibilidad").set_index("resultado"); assert SE.loc[INF].riesgo_quemados == 0; F("ningún píxel quemado y un {} % de los controles", p_(SE.loc[INF].riesgo_controles, 2), "col2_sensibilidad.csv")
F("({} pp el año del incendio)", pp(kk(T2, "Agricultura", 0), 2), ft); F("cae {} pp a los dos años y {} pp a los tres", [p_(-kk(T2, "Silvicultura", k)) for k in (2, 3)], ft)

# ================= bosque nativo a uso antrópico
G2, G1 = c(C2 + "heterogeneidad_grupo").set_index("grupo"), c(C1 + "heterogeneidad_grupo").set_index("grupo"); b2, b1 = G2.loc["Bosque"], G1.loc["Bosque"]; fg = "heterogeneidad_grupo.csv"; P2 = c(C2 + "robustez_persistente"); pb = P2[(P2.desde_k == 2) & (P2.grupo == "Bosque")].iloc[0]
F("{} pp (IC 95 %: {}) de probabilidad de pasar", [pp(b2.ATT, 2), ic(b2, 2)], fg); F("Desde bosque nativo | {} ({}) | {} ({})", [pp(b2.ATT, 2), ic(b2, 2), pp(b1.ATT, 2), ic(b1, 2)], fg)
F("el efecto es {} pp ({}; Figura 7)", [pp(pb.ATT_persistente, 2), ic(pb, 2)], C2 + "robustez_persistente.csv"); F("desde k = 2) | {} pp ({})", [pp(pb.ATT_persistente, 2), ic(pb, 2)], C2 + "robustez_persistente.csv")
si, ma, pa = G2.loc["Silvicultura"], G2.loc["Matorral"], G2.loc["Pastizal/estepa"]; s1, m1 = G1.loc["Silvicultura"], G1.loc["Matorral"]
F("sin efecto ({} pp)", pp(si.ATT, 2), fg); F("desaparece ({} pp)", pp(si.ATT, 2), fg); F("Matorral: {} pp ({})", [pp(ma.ATT, 2), ic(ma, 2)], fg); F("Pastizal y estepa: {} pp", pp(pa.ATT), fg); F("Desde plantación | {} (n. s.) | {} ({})", [pp(si.ATT, 2), pp(s1.ATT, 2), ic(s1, 2)], fg); F("ver placebo) | {} ({}) | {} (n. s.)", [pp(ma.ATT, 2), ic(ma, 2), pp(m1.ATT, 2)], fg)
Z2, Z1 = c(C2 + "heterogeneidad_region").set_index("region"), c(C1 + "heterogeneidad_region").set_index("region"); fz = "heterogeneidad_region.csv"
F("Valparaíso ({} pp) y La Araucanía ({} pp) son positivos pero no", [pp(Z2.loc[r].ATT, 2) for r in ("Valparaíso", "Araucanía")], fz); F("Región Metropolitana ({} pp) y O'Higgins ({} pp)", [pp(Z2.loc[r].ATT, 2) for r in ("Metropolitana", "O'Higgins")], fz)
M = c(A + "col2_multiples"); m = lambda f, g_: M[(M.familia == f) & (M.grupo == g_)].iloc[0]; FA = "antrópico por región y cobertura (n>=800)"; K2 = c(C2 + "robustez_region_grupo").set_index("rg"); K1 = c(C1 + "robustez_region_grupo").set_index("rg"); fk = "robustez_region_grupo.csv, col2_multiples.csv"
NOM = {"Bosque": "bosque nativo", "Silvicultura": "plantación", "Matorral": "matorral"}
for r, o in [("Valparaíso", "Bosque"), ("Araucanía", "Bosque"), ("O'Higgins", "Bosque"), ("Maule", "Bosque"), ("Araucanía", "Silvicultura"), ("Metropolitana", "Bosque"), ("Biobío", "Bosque"), ("Metropolitana", "Matorral"), ("O'Higgins", "Matorral")]:
    x, h = K2.loc[f"{r} | {o}"], m(FA, f"{r} | {o}").p_Holm; F(f"{r} · {NOM[o]} | " + "{} | {} | {} | {}", [pp(x.ATT), ic(x, 2 if r == "Biobío" else 1), "< 0,001" if h < .001 else n(h, 2), n(x.n_trat, 0)], fk)
u = [K2.loc[f"{r} | Bosque"] for r in ("Valparaíso", "Araucanía", "O'Higgins")]; F("Valparaíso ({} pp), La Araucanía ({} pp) y O'Higgins ({} pp)", [pp(x.ATT) for x in u], fk)
hh = [n(m(FA, f"{r} | Bosque").p_Holm, 2) for r in ("Valparaíso", "Araucanía", "O'Higgins")]; mf = int(m(FA, "Valparaíso | Bosque").m); F("se probaron {} combinaciones y, con Holm, sus valores p son {}, {} y {}; con Benjamini-Hochberg solo Valparaíso queda en el límite ({})", [mf, *hh, n(m(FA, "Valparaíso | Bosque").p_BH, 3)], "col2_multiples.csv"); F("las {} combinaciones probadas, de las que", mf, "col2_multiples.csv"); F("las {} combinaciones probadas (p de Holm de {} y {})", [mf, *hh[:2]], "col2_multiples.csv")
for r in ("Valparaíso", "Araucanía"):
    x, y = K2.loc[f"{r} | Bosque"], K1.loc[f"{r} | Bosque"]; F(f"{r} · bosque nativo | " + "{} ({}) | {} ({})", [pp(x.ATT), ic(x), pp(y.ATT), ic(y)], "robustez_region_grupo.csv")
F("La Araucanía ({} y {} pp) y Valparaíso ({} y {} pp)", [pp(K.loc[f"{r} | Bosque"].ATT) for r in ("Araucanía", "Valparaíso") for K in (K1, K2)], "robustez_region_grupo.csv")

# ================= solidez (Tabla 5) y pruebas del promedio (Tabla 6)
I = c(A + "col2_inferencia"); I = I[I.metodo == "con re-emparejamiento"].set_index(["resultado", "bloque_km"]); RS = [(D3, 1), (D7, 1), (BV, 2), (BN, 1), (ANTI, 2)]; est = lambda r, d, a="ATT": f"{p_(r[a], d)} ({ic(r, d)})"; g_ = "—"
F("Especificación del informe | " + " | ".join(["{}"] * 5), [est(s(r), d) for r, d in RS], fs)
for km in (5, 10, 20, 50): F(f"bloques de {km} km | " + " | ".join(["{}"] * 5), [ic(I.loc[(r, km)], d) for r, d in RS], "col2_inferencia.csv")
F("Sin la cohorte 2017 | {} | {} | {} | — | {}", [est(s(r, 2017), d) for r, d in RS if r != BN], fs); ran = lambda r, d: (lambda t: f"{p_(t.min(), d)} a {p_(t.max(), d)}")(S[(S.resultado == r) & (S.cohorte_excluida != "ninguna")].ATT); F("Rango al quitar cada cohorte | " + " | ".join(["{}"] * 5), [ran(r, d) for r, d in RS], fs)
for km, t in ((1, "Controles a más de 1 km de una quema"), (2, "Controles a más de 2 km"), (5, "Controles a más de 5 km")): F(t + " | " + " | ".join(["{}"] * 5), [est(l(r, km), d) for r, d in RS], "col2_controles_lejanos.csv")
F("Corrección de sesgo residual | " + " | ".join(["{}"] * 5), [est(aj(r), d, "ATT_corregido") for r, d in RS], "col2_ajuste_sesgo.csv"); F("Bosque en los 10 años previos | {} | {} | {} | {} | —", [est(be(r, "10 años"), d) for r, d in RS[:4]], "col2_bosque_estable.csv")
F("Γ de Rosenbaum que anula el resultado | {} | {} | {} | {}", [n(SE.loc[r].Gamma_critico) for r, _ in RS[:4]], "col2_sensibilidad.csv"); F("E-value (del límite del IC) | {} ({}) | {} ({}) | {} ({}) | {} ({})", [n(SE.loc[r][k]) for r, _ in RS[:4] for k in ("E_value", "E_value_IC")], "col2_sensibilidad.csv")
x = I.loc[(D3, 50)]; F("{} pp con bloques de 50 km, es decir, entre {} y {} ha", [ic(x), ha(x.IC_inf * t3.ha_quemadas), ha(x.IC_sup * t3.ha_quemadas)], "col2_inferencia.csv"); F("re-emparejamiento, {} pp", ic(x), "col2_inferencia.csv")
F("multiplicar por unas {} las chances", n(SE.loc[D3].Gamma_critico, 0), "col2_sensibilidad.csv")
for t in ("multiplicara por {} las chances",): F(t, n(SE.loc[BV].Gamma_critico), "col2_sensibilidad.csv")
F("sin la cohorte 2021 el efecto baja a {} pp", pp(s(BV, 2021).ATT, 2), fs); F("un factor de {} con la Colección 2 y de {} con la 3", [n(SE.loc[BN].Gamma_critico), n(S3.loc[BN].Gamma_critico)], "col2_sensibilidad.csv, col3_sensibilidad.csv")
from scipy.spatial import cKDTree
KM = np.c_[d2.lon * 111.32 * np.cos(np.deg2rad(d2.lat.mean())), d2.lat * 110.57]; ds = cKDTree(KM[q2]).query(KM[~q2])[0]; F("Entre {} y {} % de los controles está a menos de 1 a 5 km", [n(100 * (ds < k).mean(), 0) for k in (1, 5)], "datos/col2 (coordenadas)"); F("(de {} a {} pp la cota inferior con 5 km)", [pp(s(ANTI).ATT, 2), pp(l(ANTI, 5).ATT, 2)], "col2_controles_lejanos.csv")
SS = c(C2 + "robustez_sensibilidad"); fss = C2 + "robustez_sensibilidad.csv"
for (k, cal), t in {(1, .2): "1 vecino, caliper 0,2 (especificación base)", (3, .2): "3 vecinos, caliper 0,2", (5, .1): "5 vecinos, caliper 0,1", (1, .05): "1 vecino, caliper 0,05"}.items(): x = SS[(SS.k_vecinos == k) & (SS.caliper_sd == cal)].iloc[0]; F(t + " | {} pp ({})", [pp(x.ATT, 2), ic(x, 2)], fss)
F("({} a {} pp)", [pp(SS.ATT.max(), 2), pp(SS.ATT.min(), 2)], fss)
O2, O1 = c(C2 + "robustez_placebo").set_index("grupo"), c(C1 + "robustez_placebo").set_index("grupo"); fo = "robustez_placebo.csv"; o = lambda O, g: (pp(O.loc[g].ATT_placebo, 2), ic(O.loc[g], 2))
F("todas las coberturas ({} píxeles) | {} pp ({})", [n(O2.loc["Todos"].n_pseudo_tratados, 0), *o(O2, "Todos")], fo)
for g__, t in (("Bosque", "bosque nativo"), ("Matorral", "matorral"), ("Silvicultura", "plantación")): F(f"Placebo espacial · {t} | " + "{} pp ({})", o(O2, g__), fo)
F("es nulo ({} pp): los bosques", o(O2, "Bosque")[0], fo); F("el efecto de {} pp se deba", pp(b2.ATT, 2), fg); F("el placebo ({} pp) es tan negativo como el efecto estimado ({} pp)", [o(O2, "Matorral")[0], pp(ma.ATT, 2)], fo); F("con el promedio ({} pp)", o(O2, "Todos")[0], fo)
F("nulo en el promedio ({} pp; {}) y en el bosque nativo ({} pp; {}), y positivo en las plantaciones ({} pp)", [*o(O1, "Todos"), *o(O1, "Bosque"), o(O1, "Silvicultura")[0]], fo)
F("es nulo ({} pp; {})", o(O2, "Bosque"), fo); F("En matorral es {} pp ({}), igual que el efecto estimado ({})", [*o(O2, "Matorral"), pp(ma.ATT, 2)], fo); F("En el promedio, {} pp. Con la Col. 1: promedio {} (n. s.), bosque {} (n. s.), plantación {}", [o(O2, "Todos")[0], *[o(O1, k)[0] for k in ("Todos", "Bosque", "Silvicultura")]], fo)

# ================= cohortes 2022-2023
N = c(C2 + "robustez_cohortes_recientes"); fN = C2 + "robustez_cohortes_recientes.csv"; nn = lambda co_, k, g=None: N[(N.cohorte.astype(str) == str(co_)) & (N.k == k) & (N.grupo.isna() if g is None else N.grupo == g)].iloc[0]
for t, a in {"2022 · k = 1": (2022, 1), "2022 · k = 2": (2022, 2), "2023 · k = 1": (2023, 1), "2022–2023 · bosque nativo · k = 1": ("2022-2023", 1, "Bosque"), "2022–2023 · plantación · k = 1": ("2022-2023", 1, "Silvicultura"), "2022–2023 · matorral · k = 1": ("2022-2023", 1, "Matorral")}.items(): x = nn(*a); F(t + " | {} | {} | {}", [pp(x.ATT), ic(x), n(x.n, 0)], fN)
nb_ = nn("2022-2023", 1, "Bosque"); b64 = pp(nb_.ATT); F("({} pp, frente a {} pp en las cohortes censuradas)", [b64, pp(b2.ATT)], fN + ", " + fg); F("{} pp (2022) y {} pp (2023); desde bosque nativo {} pp ({}), plantación {}, matorral {} (n. s.)", [pp(nn(2022, 1).ATT), pp(nn(2023, 1).ATT), b64, ic(nb_), pp(nn("2022-2023", 1, "Silvicultura").ATT), pp(nn("2022-2023", 1, "Matorral").ATT)], fN)
FR, FR3 = c(A + "col2_focos_recientes").set_index("region"), c(A + "col3_focos_recientes").set_index("region"); F("{} pp en La Araucanía, {} en Ñuble y {} en Biobío, y los tres resisten la corrección por comparaciones múltiples (p de Holm de {} o menos)", [*[pp(FR.loc[r].ATT) for r in ("Araucanía", "Ñuble", "Biobío")], n(FR.p_Holm.max(), 3)], "col2_focos_recientes.csv")

# ================= Colección 1 y replicación
F("masiva del bosque nativo ({} y {} pp a los dos años; {} y {} pp a los siete)", [pp(deg1[2]), pp(deg[2]), pp(deg1[7]), pp(deg[7])], "event_study_todos.csv (Col. 1 y 2)"); ES2, ES1 = (T[T.resultado.str.startswith("Degradación") & (T.k == 2)].iloc[0] for T in (T2, T1)); F("(k = 2) | {} ({}) | {} ({})", [pp(ES2.ATT), ic(ES2), pp(ES1.ATT), ic(ES1)], "event_study_todos.csv (Col. 1 y 2)"); F("(k = 7) | {} | {}", [pp(deg[7]), pp(deg1[7])], "event_study_todos.csv (Col. 1 y 2)")
F("({} pp con la Colección 1 y {} pp con la 2, con intervalos", [pp(b1.ATT), pp(b2.ATT)], fg); F("de la Colección 1 ({} a {} pp), que proviene sobre todo de las plantaciones ({} pp) y de La Araucanía ({} pp, con {} pp en plantaciones", [pp(lo1.ATT), pp(up1.ATT), pp(s1.ATT), pp(Z1.loc["Araucanía"].ATT), pp(K1.loc["Araucanía | Silvicultura"].ATT)], "resumen_att, heterogeneidad_*, robustez_region_grupo (Col. 1)"); F("es positivo ({} a {} pp)", [pp(lo1.ATT), pp(up1.ATT)], fr)
DK1, DK2 = (c(x + "robustez_destino_k4", index_col=0).proporcion for x in (C1, C2)); F("la mitad ({} %)", p_(DK1["Silvicultura"], 0), C1 + "robustez_destino_k4.csv"); F("el {} % de esos píxeles vuelve", p_(DK1["Silvicultura"], 0), C1 + "robustez_destino_k4.csv"); F("el {} % de esos píxeles sigue", p_(DK2["Agricultura"], 0), C2 + "robustez_destino_k4.csv"); F("el {} % sigue en agricultura", p_(DK2["Agricultura"], 0), C2 + "robustez_destino_k4.csv")
F("Región de La Araucanía | {} (n. s.) | {} ({})", [pp(Z2.loc["Araucanía"].ATT, 2), pp(Z1.loc["Araucanía"].ATT), ic(Z1.loc["Araucanía"])], fz); F("Región del Biobío | {} (n. s.) | {} ({})", [pp(Z2.loc["Biobío"].ATT, 2), pp(Z1.loc["Biobío"].ATT), ic(Z1.loc["Biobío"])], fz); F("({} pp en Col. 1, n. s. en Col. 2)", pp(Z1.loc["Araucanía"].ATT), fz)
c1 = lambda k: E1[(E1.regla == "conservadora") & (E1.k == k)].ATT.iloc[0]; n1_ = int(E1.n_trat.max()); F("se emparejaron {} de los", n(n1_, 0), C1 + "event_study_principal.csv"); F("| {} (cohortes 2014–2021), {} ha", [n(n1_, 0), n(sup1, 0)], C1 + "event_study_principal.csv"); F("{} pp el año del incendio, {} pp al año siguiente y {} pp a los dos años", [pp(c1(k), 2) for k in (0, 1, 2)], C1 + "event_study_principal.csv")
F("fue {} pp (IC 95 %: {}) con la regla conservadora y {} pp ({}) con la estricta", [pp(lo1.ATT, 2), iq(lo1), pp(up1.ATT, 2), iq(up1)], fr); y = r1.loc["k=1-5"]; F("(cohortes 2014–2017), {} pp ({})", [pp(y.ATT, 2), ic(y, 2)], C1 + "robustez_resumenes.csv"); F("bosque nativo {} pp ({}), plantaciones {} pp ({})", [pp(b1.ATT, 2), ic(b1, 2), pp(s1.ATT, 2), ic(s1, 2)], fg); F("La Araucanía {} pp y Biobío {} pp", [pp(Z1.loc[r].ATT) for r in ("Araucanía", "Biobío")], fz)
X1 = c(C1 + "robustez_sensibilidad"); F("da entre {} y {} pp", [pp(X1.ATT.min(), 2), pp(X1.ATT.max(), 2)], C1 + "robustez_sensibilidad.csv"); P1 = c(C1 + "robustez_persistente"); x = P1[(P1.desde_k == 1) & (P1.grupo == "Todos")].iloc[0]; F("desde k = 1) es {} pp ({})", [pp(x.ATT_persistente, 2), ic(x, 2)], C1 + "robustez_persistente.csv")

# ================= Colección 3 (bosque_solidez ya está en puntos porcentuales)
Y = c(C3 + "bosque_solidez").set_index("analisis"); fy = C3 + "bosque_solidez.csv"; Y1 = lambda a, d=2: f"{n(Y.loc[a].ATT, d, True)} ({ic(Y.loc[a], d, k=1)})"; COM = c(C3 + "comparacion_col2_col3"); cm = lambda an, gr, de: COM[(COM.base == "todos los pares") & (COM.analisis == an) & (COM.grupo == gr) & (COM.desenlace == de)].iloc[0]
a3, a2, e3, e2, n3, n2_, k2, pl = "Col3, regla conservadora", "Col2 mismos píxeles, regla conservadora", "Col3, regla estricta", "Col2 mismos píxeles, regla estricta", "Col3, cohortes (2022, 2023), k=1", "Col2 mismos píxeles, cohortes (2022, 2023), k=1", "Col3, cohortes (2022, 2023), k=2", "Placebo espacial Col3, cohortes 2022-2023, k=1"
for t in ("k = 1–3 (cota inferior)", "k = 1–3, cota inferior"): F(t + " | {} | {}", [Y1(a2), Y1(a3)], fy)
for t in ("k = 1–3 (cota superior)", "k = 1–3, cota superior"): F(t + " | {} | {}", [Y1(e2), Y1(e3)], fy)
for t in ("k = 1 (sin censura)", "2022–2023, k = 1"): F(t + " | {} | {}", [Y1(n2_), Y1(n3)], fy)
F("Placebo espacial, 2022–2023, k = 1 | — | {}", Y1(pl), fy); x, y = cm("degradación", "Bosque", "Col2"), cm("degradación", "Bosque", "Col3"); fc3 = C3 + "comparacion_col2_col3.csv"; F("Degradación, 2014–2021, k = 1–3 | {} ({}) | {} ({})", [pp(x.ATT), ic(x), pp(y.ATT), ic(y)], fc3); F("Degradación 2014–2021, k = 1–3 | {} ({}) | {} (no", [pp(x.ATT), ic(x), pp(y.ATT)], fc3)
nt3 = [n(Y.loc[a3].n, 0), n(Y.loc[n3].n, 0)]; F("{} tratados emparejados (2014–2021) y {} (2022–2023)", nt3, fy); F("según la Colección 2 | Colección 2 | {} ({}) | {} ({}) | {} / {}", [pp(b2.ATT, 2), ic(b2, 2), b64, ic(nb_), n(b2.n_trat, 0), n(nb_.n, 0)], fg + ", " + fN)
F("según la Colección 3 | Colección 2 | {} | {} | {} / {}", [Y1(a2), Y1(n2_, 1), *nt3], fy); F("según la Colección 3 | Colección 3 | {} | {} | {} / {}", [Y1(a3), Y1(n3, 1), *nt3], fy)
F("{} en lugar de {} pp en 2022–2023 y {} en lugar de {} pp en 2014–2021", [n(Y.loc[n2_].ATT, 1, True), b64, n(Y.loc[a2].ATT, 2, True), pp(b2.ATT, 2)], fy); F("({} y {}) difieren de las principales ({} y {})", [n(Y.loc[a2].ATT, 2, True), n(Y.loc[n2_].ATT, 2, True), pp(b2.ATT, 2), b64], fy)
SAL = open(C3 + "diagnostico_salida.txt").read(); F("solo el {} % de esos píxeles", p_(float(re.search(r"en g-1 ([\d.]+)", SAL).group(1)), 0), C3 + "diagnostico_salida.txt"); F("un desbalance de hasta {} desviaciones", n(float(re.search(r"'log_dist_agr': ([\d.]+)", SAL).group(1)), 2), C3 + "diagnostico_salida.txt")
R3 = c(C3 + "resumen_att").set_index("Estimador"); F("(cotas {} y {} pp)", [pp(R3.loc[RC].ATT, 2), pp(R3.loc[RE].ATT, 2)], C3 + "resumen_att.csv"); F("({} pp al año siguiente y {} pp a los dos años)", [n(Y.loc[n3].ATT, 1, True), n(Y.loc[k2].ATT, 1, True)], fy)
F("La Araucanía ({} pp), Ñuble ({} pp) y Biobío ({} pp), también con la corrección por comparaciones múltiples (p de Holm de {}, {} y {})", [*[pp(FR3.loc[r].ATT) for r in ("Araucanía", "Ñuble", "Biobío")], *[n(FR3.loc[r].p_Holm, 3) for r in ("Araucanía", "Ñuble", "Biobío")]], "col3_focos_recientes.csv"); F("La Araucanía sí en 2022–2023 ({} pp)", pp(FR3.loc["Araucanía"].ATT), "col3_focos_recientes.csv")
F("el efecto en el bosque nativo baja a {} pp", n(Y.loc[a3].ATT, 2, True), fy); BR = c(C3 + "bosque_region"); x = BR[(BR.region == "Valparaíso") & (BR.desenlace == "Col3")].iloc[0]; F("desaparece ({} pp; {})", [pp(x.ATT, 2), ic(x, 2)], C3 + "bosque_region.csv")
AC = c(C3 + "acuerdo_conversion_bosque_k3", index_col=0); tot, si_ = int(AC.iloc[1].sum()), int(AC.iloc[1, 1]); F("De los {} píxeles quemados que ambas colecciones", tot, C3 + "acuerdo_conversion_bosque_k3.csv"); F("la Colección 3 confirma {}", si_, C3 + "acuerdo_conversion_bosque_k3.csv"); F("De {} conversiones de la Colección 2", tot, C3 + "acuerdo_conversion_bosque_k3.csv")
FI = open(C3 + "prueba_filtro_salida.txt").read(); z = lambda t: float(re.search(re.escape(t) + r": k1-3 (-?[\d.]+)", FI).group(1)); F("cae de {} a {} pp, mientras que el efecto sobre el uso antrópico no cambia ({} pp)", [n(z("Original | bosque -> degradación")), n(z("Filtro, mismos pares | bosque -> degradación")), n(z("Filtro, mismos pares | bosque -> antrópico"), 2)], C3 + "prueba_filtro_salida.txt")
F("cultivo perenne: {} pp en k = 1–3 y {} pp en k = 4–6", [pp(x, 2) for x in c(C3 + "destino_agricola_bosque").query("analisis=='Cultivo perenne'").ATT], C3 + "destino_agricola_bosque.csv"); x = c(C3 + "incendio_2024").query("desenlace=='antrópico' and zona.str.startswith('Viña') and k==1").iloc[0]; assert x.ATT == 0; F("entre {} píxeles quemados", n(x.n_trat, 0), C3 + "incendio_2024.csv")
# Dynamic World
W_ = c(C3 + "dynamicworld_grupos"); w = lambda t, k: np.average(W_[W_.tipo == t][k], weights=W_[W_.tipo == t].n); wn = lambda t: int(W_[W_.tipo == t].n.sum()); X = c(C3 + "dynamicworld_contraste").query("periodo=='Todos' and medida=='d_cultivo_constr'").set_index("grupo"); fw = C3 + "dynamicworld_*.csv"
for t, nom in (("ambas", "Convertido en ambas colecciones"), ("solo_col2", "Convertido solo en la Colección 2")): F(nom + " ({}) | {} | {} | {} ({}) | {} %", [wn(t), n(w(t, "d_arboles"), 1, True), n(w(t, "d_cultivo_constr"), 1, True), n(X.loc[t].dif, 1, True), ic(X.loc[t], 1, k=1), n(w(t, "sigue_arbol"), 0)], fw)
F("No convertido en ninguna ({}) | {} | {} | referencia | {} %", [wn("ninguna"), n(w("ninguna", "d_arboles"), 1, True), n(w("ninguna", "d_cultivo_constr"), 1, True), n(w("ninguna", "sigue_arbol"), 0)], fw); F("se revisaron {} píxeles", int(W_.n.sum()), fw); F("Dynamic World ({} píxeles)", int(W_.n.sum()), fw); F("Se omiten los {} píxeles", wn("solo_col3"), fw); F("solo un {} a {} % de los convertidos", [n(w("solo_col2", "arbol_a_uso"), 0), n(w("ambas", "arbol_a_uso"), 0)], fw)
F("es de {} pp donde ambas colecciones ven conversión y de {} pp donde solo la ve la Colección 2. Hay señal real, pero parcial: el {} % y el {} %", [n(X.loc["ambas"].dif, 1, True), n(X.loc["solo_col2"].dif, 1, True), n(w("ambas", "sigue_arbol"), 0), n(w("solo_col2", "sigue_arbol"), 0)], fw)

# ================= otras cifras del texto
I3 = c(A + "col3_inferencia"); x = I3[(I3.resultado == BN) & (I3.bloque_km == 50) & (I3.metodo == "con re-emparejamiento")].iloc[0]; F("con bloques de 50 km, el efecto al año siguiente queda entre {} y {} pp", [p_(x.IC_inf), p_(x.IC_sup)], "col3_inferencia.csv")
L3, B3 = c(A + "col3_controles_lejanos"), c(A + "col3_ajuste_sesgo"); t = [*L3[L3.resultado == BV].ATT, B3[B3.resultado == BV].ATT_corregido.iloc[0]]; F("varía entre {} y {} pp", [pp(min(t), 2), pp(max(t), 2)], "col3_controles_lejanos.csv, col3_ajuste_sesgo.csv")
for nb_f, col in (("02b_analisis_causal_col2.ipynb", 2), ("02_analisis_causal.ipynb", 1)):
    em, el = re.search(r"Tratados emparejados: ([\d,]+) de ([\d,]+)", open(nb_f).read()).groups(); em, el = (int(z_.replace(",", "")) for z_ in (em, el))
    F("{} píxeles quemados elegibles ({} %)" if col == 2 else "de los {} píxeles quemados elegibles", [n(el, 0), n(100 * em / el, 2)][:col], nb_f)
F("{} ha representadas", n(sup1, 0), "02_analisis_causal.ipynb"); assert "606,729" in open("02_analisis_causal.ipynb").read() or "606729" in open("02_analisis_causal.ipynb").read()
np_ = [float(z_) for z_ in re.search(r"nbr nivel previo quemados/controles ([\d.]+) ([\d.]+)", open(C2 + "verdor_salida.txt").read()).groups()]; assert n(np_[0], 2) == n(np_[1], 2); F("(NBR de {} en ambos)", n(np_[0], 2), C2 + "verdor_salida.txt")
CE, HD = c(C2 + "degradacion_celdas"), c(C2 + "hectareas_degradadas"); F("({} % del total)", n(100 * CE.ha.sum() / HD[(HD.horizonte == "k=3") & (HD.region == "Total")].ha.iloc[0], 0), C2 + "degradacion_celdas.csv")
# ================= frases de síntesis
c18 = n(Y.loc[n3].ATT, 1, True); c01 = n(Y.loc[a3].ATT, 1, True); b9, b14 = pp(b2.ATT), pp(b1.ATT); fx = "robustez_cohortes_recientes, bosque_solidez, heterogeneidad_grupo"
F("se convierte entre {} y {} puntos más al año siguiente", [c18[1:], b64[1:]], fx); F("es de {} pp con la Colección 2 y de {} pp con la 3; en los de 2014–2021 es de {} pp con la Colección 2, {} pp con la 1", [b64, c18, b9, b14], fx); F("{} pp con la Colección 2 y {} pp con la 3", [b64, c18], fx); F("{} pp con la Colección 2 y {} pp con la 1", [b9, b14], fx); F("no lo confirma ({} pp, no significativo)", c01, fx)
F("varía entre {} y {} pp", [c18, b64], fx); F("entre {} y {} pp el primer año", [c18, b64], fx); F("{} a {} pp con dos colecciones", [b9, b14], fx); F("la señal es frágil ({} pp", b9, fx); F("{} pp (n. s.), y el de las cohortes sin censura 2022–2023 se mantiene positivo ({} pp; {} pp con la Colección 2 en los mismos píxeles). Esa cifra difiere de los {} pp", [c01, c18, n(Y.loc[n2_].ATT, 1, True), b64], fx); F("({} / {} pp con las Colecciones 2 y 1)", [b9, b14], fx)
# simulación y muestra de validación
Rs = c("validacion_simulada/resultados/resumen_att").set_index("Estimador").ATT; ve, lo_, up_ = Rs[Rs.index.str.startswith("Verdadero")].iloc[0], Rs[RC], Rs[RE]; na = Rs[Rs.index.str.startswith("Ingenuo")].iloc[0]; fq = "validacion_simulada/resultados/resumen_att.csv"
F("({} frente a {} pp)", [p_(up_), p_(ve)], fq); F("fue {} pp. El estimador emparejado lo acotó entre {} y {} pp, mientras el contraste ingenuo marcó {} pp", [p_(x) for x in (ve, lo_, up_, na)], fq); Rl = c("validacion_simulada/resultados/resumen_att_k1a5").set_index("Estimador").ATT; F("Con k = 1–5 ocurre lo mismo: {} pp verdaderos, cotas de {} y {} pp, y {} pp el ingenuo", [p_(Rl[Rl.index.str.startswith("Verdadero")].iloc[0]), p_(Rl[RC]), p_(Rl[RE]), p_(Rl[Rl.index.str.startswith("Ingenuo")].iloc[0])], "validacion_simulada/resultados/resumen_att_k1a5.csv"); F("el efecto verdadero ({} %) queda dentro de las cotas ({} %–{} %), mientras el contraste ingenuo marca {} %", [p_(x) for x in (ve, lo_, up_, na)], fq)
VM = c("validacion_visual/clave_muestra"); cv = VM[VM.tipo == "convertido"]; an = {"Agricultura", "Pastura", "Infraestructura"}; fm = "validacion_visual/clave_muestra.csv"
F("De los {} píxeles de la muestra", len(cv), fm); F("{} siguen en uso antrópico en 2024 y {} vuelven a aparecer como bosque nativo", [cv.clase_2024.isin(an).sum(), cv.clase_2024.str.startswith("Bosque").sum()], fm); F("muestra aleatoria de {} píxeles", len(VM), fm); F("sorteó {} píxeles de bosque nativo quemado: {} que el mapa da como convertidos a uso antrópico tres años después y {} que no", [len(VM), len(cv), len(VM) - len(cv)], fm)

if __name__ == "__main__":
    T = pd.DataFrame(FILAS); T.to_csv(A + "verificacion_cifras.csv", index=False)
    mal = T[T.coincide == "NO"]; print(f"{len(T)} comprobaciones | coinciden {(T.coincide == 'sí').sum()} | no calzan o no aparecen {len(mal)}")
    for r in mal.itertuples(): print("  NO:", r.cifra, "|", r.fuente)
    if "resto" in sys.argv:
        for k, t in RESTO.items():
            for lin in t.split("\n"):
                if re.search(r"\d", lin): print(f"[{k}]", re.sub(r"\s+", " ", lin))
