"""Sensibilidad de los parámetros de un selector, variando uno a la vez.

Parte de una configuración base y cambia un parámetro por vez (diseño OAT,
one-at-a-time). Guarda una fila por corrida en un CSV.

    python scripts/sensibilidad.py --instancias datos/instancias/gdb8.dat datos/instancias/val4A.dat \
        --semillas 3 --salida resultados/sensibilidad.csv --procesos 4
"""

import argparse
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from carpmh import Parametros, __version__, leer_dat, resolver  # noqa: E402

BASE_SELECTOR = {"alfa": 0.1, "gamma": 0.5, "epsilon": 0.3, "q_inicial": 0.05}
BASE_PARAMS = {"pasos_bl": 4}
VARIACIONES = {
    "alfa": [0.02, 0.3],
    "gamma": [0.0, 0.9],
    "epsilon": [0.1, 0.6],
    "q_inicial": [0.0, 0.2],
    "pasos_bl": [2, 8],
}


def configuraciones():
    yield "base", {}, {}
    for nombre, valores in VARIACIONES.items():
        for v in valores:
            if nombre in BASE_PARAMS:
                yield f"{nombre}={v}", {}, {nombre: v}
            else:
                yield f"{nombre}={v}", {nombre: v}, {}


def correr(args):
    ruta, etiqueta, kw_sel, kw_par, semilla, presupuesto, selector = args
    inst = leer_dat(ruta)
    params = Parametros(presupuesto=presupuesto, **{**BASE_PARAMS, **kw_par})
    res = resolver(inst, selector, semilla, params, **{**BASE_SELECTOR, **kw_sel})
    bks = inst.mejor_conocida
    return {
        "version_codigo": __version__,
        "instancia": inst.nombre,
        "configuracion": etiqueta,
        "semilla": semilla,
        "costo": res.mejor.costo,
        "gap": round(100 * (res.mejor.costo - bks) / bks, 4),
        "segundos": round(res.segundos, 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instancias", nargs="+", required=True)
    ap.add_argument("--selector", default="qlearning_ep")
    ap.add_argument("--semillas", type=int, default=3)
    ap.add_argument("--presupuesto", type=int, default=200_000)
    ap.add_argument("--salida", default="resultados/sensibilidad.csv")
    ap.add_argument("--procesos", type=int, default=1)
    a = ap.parse_args()
    tareas = [(r, e, ks, kp, s, a.presupuesto, a.selector)
              for r in a.instancias for e, ks, kp in configuraciones() for s in range(a.semillas)]
    print(f"carpmh {__version__}: {len(tareas)} corridas")
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    with open(a.salida, "w", newline="") as f, ProcessPoolExecutor(a.procesos) as ex:
        w = None
        for i, fila in enumerate(ex.map(correr, tareas), 1):
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(fila))
                w.writeheader()
            w.writerow(fila)
            f.flush()
            if i % 20 == 0 or i == len(tareas):
                print(f"  {i}/{len(tareas)}")
    import pandas as pd

    df = pd.read_csv(a.salida)
    t = df.groupby("configuracion").gap.agg(["mean", "std"]).sort_values("mean")
    print("\nGap medio por configuración (base = alfa 0,1; gamma 0,5; epsilon 0,3; q_inicial 0,05; pasos 4):")
    print(t.round(3).to_string())


if __name__ == "__main__":
    main()
