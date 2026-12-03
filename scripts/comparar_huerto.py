"""Compara el patrón zigzag con el memético en un huerto generado.

    python scripts/comparar_huerto.py --hileras 20 --largo 150 --viento 0 4 --selector qlearning
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from carpmh import Evaluador, Parametros, resolver, verificar  # noqa: E402
from carpmh.huerto import ConfigHuerto, generar, zigzag  # noqa: E402


def dibujar(inst, sol, titulo, ruta_png):
    import matplotlib.pyplot as plt

    xy = inst.meta["coords"]
    fig, ax = plt.subplots(figsize=(7, 6))
    for k in range(len(inst.meta["pasillos"]) - 1):  # hileras de árboles entre pasillos
        (a, b), (c, _) = inst.meta["pasillos"][k], inst.meta["pasillos"][k + 1]
        x = (xy[a][0] + xy[c][0]) / 2
        ax.plot([x, x], [xy[a][1], xy[b][1]], color="#4F9A6B", lw=4, alpha=0.35)
    colores = plt.cm.tab10.colors
    for i, r in enumerate(sol.rutas):
        pos = inst.deposito
        for a in r:
            u, v = inst.inicio[a], inst.fin[a]
            ax.plot([xy[pos][0], xy[u][0]], [xy[pos][1], xy[u][1]], ls=":", color=colores[i % 10], lw=1)
            ax.annotate("", xy=xy[v], xytext=xy[u], arrowprops=dict(arrowstyle="->", color=colores[i % 10], lw=1.6))
            pos = v
        ax.plot([xy[pos][0], xy[0][0]], [xy[pos][1], xy[0][1]], ls=":", color=colores[i % 10], lw=1)
    ax.plot(*xy[0], "ks", ms=9)
    ax.set_title(titulo)
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    fig.tight_layout()
    fig.savefig(ruta_png, dpi=150)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hileras", type=int, default=20)
    ap.add_argument("--largo", type=float, default=150.0)
    ap.add_argument("--irregularidad", type=float, default=0.0)
    ap.add_argument("--viento", type=float, nargs=2, default=[0.0, 0.0])
    ap.add_argument("--selector", default="qlearning")
    ap.add_argument("--presupuesto", type=int, default=20_000)
    ap.add_argument("--semilla", type=int, default=0)
    ap.add_argument("--png", default="resultados")
    a = ap.parse_args()

    cfg = ConfigHuerto(n_hileras=a.hileras, largo=a.largo, irregularidad=a.irregularidad,
                       viento=tuple(a.viento), semilla=a.semilla)
    inst = generar(cfg)
    print(f"{inst.nombre}: {inst.n_tareas} pasillos, batería útil {inst.costo_max_ruta:.1f} Wh")

    ref = Evaluador(inst, orientacion_optima=False).decodificar(zigzag(inst))
    verificar(inst, ref)
    res = resolver(inst, a.selector, a.semilla, Parametros(presupuesto=a.presupuesto))
    verificar(inst, res.mejor)

    print(f"  zigzag     : {ref.costo:8.2f} Wh en {len(ref.rutas)} vuelos")
    print(f"  {a.selector:11s}: {res.mejor.costo:8.2f} Wh en {len(res.mejor.rutas)} vuelos "
          f"({100 * (ref.costo - res.mejor.costo) / ref.costo:.1f} % menos energía, {res.segundos:.1f} s)")
    try:
        Path(a.png).mkdir(parents=True, exist_ok=True)
        dibujar(inst, ref, f"Zigzag: {ref.costo:.1f} Wh, {len(ref.rutas)} vuelos", f"{a.png}/{inst.nombre}_zigzag.png")
        dibujar(inst, res.mejor, f"Memético ({a.selector}): {res.mejor.costo:.1f} Wh, {len(res.mejor.rutas)} vuelos",
                f"{a.png}/{inst.nombre}_{a.selector}.png")
        print(f"  figuras en {a.png}/")
    except ImportError:
        print("  (instale matplotlib para generar las figuras)")


if __name__ == "__main__":
    main()
