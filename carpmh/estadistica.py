"""Pruebas estadísticas para comparar variantes (Derrac et al., 2011).

* Friedman sobre el desempeño medio por instancia, con ranking promedio.
* Comparaciones pareadas con Wilcoxon de rangos con signo y corrección de Holm.
* Tamaño del efecto A12 de Vargha y Delaney (2000) sobre las corridas.
"""

from __future__ import annotations

from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats


def vargha_delaney_a12(x, y) -> float:
    """P(X < Y) + 0,5 P(X = Y). Con costos a minimizar, A12 > 0,5 favorece a X."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    menor = (x[:, None] < y[None, :]).sum()
    igual = (x[:, None] == y[None, :]).sum()
    return float((menor + 0.5 * igual) / (len(x) * len(y)))


def magnitud_a12(a: float) -> str:
    d = abs(a - 0.5)
    return "despreciable" if d < 0.06 else "pequeño" if d < 0.14 else "mediano" if d < 0.21 else "grande"


def holm(pvalores: list[float]) -> list[float]:
    """Valores p ajustados por Holm (paso a paso descendente)."""
    m = len(pvalores)
    orden = np.argsort(pvalores)
    ajust = np.empty(m)
    acum = 0.0
    for k, i in enumerate(orden):
        acum = max(acum, (m - k) * pvalores[i])
        ajust[i] = min(1.0, acum)
    return ajust.tolist()


def comparar(df: pd.DataFrame, metrica: str = "gap", grupo: str = "selector", bloque: str = "instancia") -> dict:
    """Compara variantes sobre instancias. ``df`` tiene una fila por corrida."""
    tabla = df.groupby([bloque, grupo])[metrica].mean().unstack(grupo).dropna()
    variantes = list(tabla.columns)
    salida: dict = {"n_instancias": len(tabla), "variantes": variantes}
    rangos = tabla.rank(axis=1, method="average").mean()
    salida["ranking_promedio"] = rangos.sort_values().to_dict()
    if len(variantes) >= 3 and len(tabla) >= 2:
        f = stats.friedmanchisquare(*[tabla[v] for v in variantes])
        salida["friedman"] = {"estadistico": float(f.statistic), "p": float(f.pvalue)}
    pares, pv = [], []
    for a, b in combinations(variantes, 2):
        dif = tabla[a] - tabla[b]
        p = float(stats.wilcoxon(tabla[a], tabla[b]).pvalue) if (dif != 0).any() else 1.0
        pares.append((a, b))
        pv.append(p)
    ajust = holm(pv) if pv else []
    filas = []
    for (a, b), p, pa in zip(pares, pv, ajust):
        a12 = vargha_delaney_a12(df.loc[df[grupo] == a, metrica], df.loc[df[grupo] == b, metrica])
        filas.append({"A": a, "B": b, "p_wilcoxon": p, "p_holm": pa, "A12": a12, "efecto": magnitud_a12(a12)})
    salida["pares"] = pd.DataFrame(filas)
    return salida
