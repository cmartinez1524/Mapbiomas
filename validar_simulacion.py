"""Rehace la validación con el paisaje simulado (Anexo A del informe): corre el notebook 02 en modo "simulado"
con el promedio principal (k = 1-3) y con el horizonte largo (k = 1-5), y guarda todo en validacion_simulada/."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent; SALE = AQUI / "validacion_simulada"
for fin in (5, 3):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t); nb = json.loads((AQUI / "02_analisis_causal.ipynb").read_text(encoding="utf-8"))
        for c in nb["cells"]:
            s = "".join(c["source"])
            if c["cell_type"] == "code" and 'FUENTE = "real"' in s:
                c["source"] = s.replace('FUENTE = "real"', 'FUENTE = "simulado"', 1).replace("VENTANA_POST = (1, 3)", f"VENTANA_POST = (1, {fin})")
        (t / "sim.ipynb").write_text(json.dumps(nb), encoding="utf-8")
        for f in ("fuegocausal.py", "simular.py"): shutil.copy(AQUI / f, t)
        subprocess.run([sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "sim.ipynb", "--output", "salida.ipynb"], cwd=t, check=True)
        if fin == 5: shutil.copy(t / "resultados/resumen_att.csv", SALE / "resultados/resumen_att_k1a5.csv")
        else:
            for d in ("resultados", "figuras"): shutil.copytree(t / d, SALE / d, dirs_exist_ok=True)
