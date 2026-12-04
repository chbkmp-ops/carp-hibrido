"""Resume un CSV de resultados y aplica las pruebas estadísticas.

    python scripts/analizar.py resultados/e2_gdb.csv --metrica gap
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from carpmh.estadistica import comparar  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--metrica", default="gap", help="gap (benchmarks) o costo (huertos)")
    a = ap.parse_args()
    df = pd.read_csv(a.csv)
    # Variante = selector, o "multiarranque-<selector>" en la ablación evolutiva
    if "metodo" in df.columns:
        df["selector"] = [s if m == "memetico" else f"{m}-{s}" for m, s in zip(df["metodo"], df["selector"])]

    resumen = df.groupby(["instancia", "selector"])[a.metrica].agg(["mean", "std", "min"]).unstack("selector")
    pd.set_option("display.width", 200)
    print(f"\n== {a.metrica} por instancia (media, desviación, mínimo) ==")
    print(resumen.round(3).to_string())

    r = comparar(df, metrica=a.metrica)
    print(f"\n== Ranking promedio ({r['n_instancias']} instancias; menor es mejor) ==")
    for v, rk in r["ranking_promedio"].items():
        print(f"  {v:12s} {rk:.3f}")
    if "friedman" in r:
        print(f"\nFriedman: estadístico = {r['friedman']['estadistico']:.3f}, p = {r['friedman']['p']:.4g}")
    print("\n== Comparaciones pareadas (Wilcoxon + Holm; A12 > 0,5 favorece a A) ==")
    print(r["pares"].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
