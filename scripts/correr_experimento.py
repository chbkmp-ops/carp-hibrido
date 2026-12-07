"""Corre la comparación de selectores sobre un conjunto de instancias.

Ejemplo (experimento E2 reducido):
    python scripts/correr_experimento.py --instancias "datos/instancias/gdb*.dat" \
        --selectores fijo aleatorio ruleta qlearning --semillas 30 \
        --presupuesto 200000 --salida resultados/e2_gdb.csv --procesos 4
"""

import argparse
import csv
import glob
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from carpmh import Parametros, __version__, leer_dat, resolver, verificar  # noqa: E402
from carpmh.huerto import leer_json, metricas  # noqa: E402


def cargar(ruta: str):
    return leer_json(ruta) if ruta.endswith(".json") else leer_dat(ruta)


def una_corrida(args):
    ruta, selector, semilla, presupuesto, modo, metodo = args
    inst = cargar(ruta)
    if modo == "v0.1.0":
        params = Parametros.v010(presupuesto=presupuesto)
    elif modo == "v0.2.0":
        params = Parametros.v020(presupuesto=presupuesto)
    elif modo == "v0.3.0":
        params = Parametros.v030(presupuesto=presupuesto)
    else:
        params = Parametros(presupuesto=presupuesto)
    params.metodo = metodo
    res = resolver(inst, selector, semilla, params)
    verificar(inst, res.mejor)
    bks = inst.mejor_conocida
    gap = 100 * (res.mejor.costo - bks) / bks if bks else None
    extra = {}
    if "coords" in inst.meta:
        m = metricas(inst, res.mejor)
        extra = {k: round(v, 4) for k, v in m.items() if k not in ("energia_total", "vuelos")}
    return {
        "version_codigo": __version__,
        "configuracion": modo,
        "instancia": inst.nombre,
        "metodo": metodo,
        "presupuesto": presupuesto,
        "selector": selector,
        "semilla": semilla,
        "costo": round(res.mejor.costo, 6),
        "bks": bks,
        "gap": None if gap is None else round(gap, 4),
        "vuelos": len(res.mejor.rutas),
        "evaluaciones": res.n_eval,
        "segundos": round(res.segundos, 3),
        **extra,
        "usos": json.dumps(res.usos),
        "historia": json.dumps(res.historia),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instancias", required=True, help="patrón glob (.dat o .json)")
    ap.add_argument("--selectores", nargs="+", default=["fijo", "aleatorio", "ruleta", "qlearning", "qlearning_ep"])
    ap.add_argument("--semillas", type=int, default=30)
    ap.add_argument("--presupuesto", type=int, default=200_000)
    ap.add_argument("--metodos", nargs="+", default=["memetico"], choices=["memetico", "multiarranque"],
                    help="multiarranque: ablación sin población ni cruce (v0.4.0)")
    ap.add_argument("--version", default="actual", choices=["actual", "v0.3.0", "v0.2.0", "v0.1.0"],
                    help="configuración del algoritmo: la actual o la de una versión anterior, para reproducirla")
    ap.add_argument("--modo-bl", default=None, choices=["rutas", "tour"],
                    help="(compatibilidad) --modo-bl tour equivale a --version v0.1.0")
    ap.add_argument("--salida", default="resultados/experimento.csv")
    ap.add_argument("--procesos", type=int, default=1)
    ap.add_argument("--reanudar", action="store_true",
                    help="no repite corridas ya guardadas en --salida y agrega las nuevas al final")
    a = ap.parse_args()

    rutas = sorted(glob.glob(a.instancias))
    if not rutas:
        sys.exit(f"No hay instancias para {a.instancias}")
    version = "v0.1.0" if a.modo_bl == "tour" else a.version
    tareas = [(r, s, k, a.presupuesto, version, m) for r in rutas for m in a.metodos
              for s in a.selectores for k in range(a.semillas)]
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    print(f"carpmh {__version__} (configuración: {version})")
    print(f"{len(rutas)} instancias x {len(a.metodos)} métodos x {len(a.selectores)} selectores x "
          f"{a.semillas} semillas = {len(tareas)} corridas")

    hechas = set()
    columnas_previas = None
    existe = Path(a.salida).exists() and Path(a.salida).stat().st_size > 0
    if a.reanudar and existe:
        with open(a.salida, newline="") as f:
            lector = csv.DictReader(f)
            columnas_previas = lector.fieldnames
            filas = list(lector)
        # Solo se reanuda un archivo generado con la misma versión del código,
        # la misma configuración y el mismo presupuesto (v0.4.1). Así no se
        # mezclan corridas de versiones distintas en un mismo experimento.
        requeridas = {"version_codigo", "configuracion", "presupuesto"}
        if not requeridas <= set(columnas_previas or []):
            sys.exit(f"No se puede reanudar {a.salida}: fue generado por una versión anterior a 0.4.1 "
                     "(no registra versión ni presupuesto). Use otro nombre de --salida.")
        previas = {(r["version_codigo"], r["configuracion"], int(float(r["presupuesto"]))) for r in filas}
        actual = (__version__, version, a.presupuesto)
        if previas != {actual}:
            sys.exit(f"No se puede reanudar {a.salida}: contiene corridas con (versión, configuración, presupuesto) = "
                     f"{sorted(previas)} y ahora se pide {actual}. Use otro nombre de --salida.")
        hechas = {(r["instancia"], r["selector"], int(r["semilla"]), r.get("metodo", "memetico")) for r in filas}
        tareas = [t for t in tareas if (Path(t[0]).stem, t[1], t[2], t[5]) not in hechas]
        print(f"Reanudando: {len(hechas)} corridas ya guardadas, faltan {len(tareas)}")
    if not tareas:
        print("Nada que correr.")
        return

    modo = "a" if (a.reanudar and existe) else "w"
    with open(a.salida, modo, newline="") as f:
        w = None
        with ProcessPoolExecutor(a.procesos) as ex:
            for i, fila in enumerate(ex.map(una_corrida, tareas, chunksize=1), 1):
                if w is None:
                    # Al reanudar un CSV existente se respetan sus columnas
                    # (uno anterior a v0.3.1 no tiene version_codigo ni configuracion)
                    w = csv.DictWriter(f, fieldnames=columnas_previas or list(fila), extrasaction="ignore")
                    if modo == "w":
                        w.writeheader()
                w.writerow(fila)
                f.flush()
                if i % 10 == 0 or i == len(tareas):
                    print(f"  {i}/{len(tareas)}  {fila['instancia']} {fila['selector']} costo={fila['costo']}")
    print(f"Resultados en {a.salida}")


if __name__ == "__main__":
    main()
