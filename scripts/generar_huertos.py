"""Genera un conjunto de instancias de huerto (benchmark de huertos).

    python scripts/generar_huertos.py --salida datos/huertos
"""

import argparse
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from carpmh.huerto import ConfigHuerto, generar, guardar_json  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="datos/huertos")
    ap.add_argument("--semillas", type=int, default=2)
    a = ap.parse_args()
    out = Path(a.salida)
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for hileras, largo, irr, viento, s in itertools.product(
        [10, 20, 40], [100.0, 200.0], [0.0, 0.3], [(0.0, 0.0), (0.0, 4.0)], range(a.semillas)
    ):
        cfg = ConfigHuerto(n_hileras=hileras, largo=largo, irregularidad=irr, viento=viento, semilla=s)
        tag = "v" if viento != (0.0, 0.0) else "c"
        nombre = f"huerto_h{hileras}_l{int(largo)}_i{irr}_{tag}_s{s}"
        guardar_json(generar(cfg, nombre=nombre), out / f"{nombre}.json")
        n += 1
    print(f"{n} instancias en {out}")


if __name__ == "__main__":
    main()
