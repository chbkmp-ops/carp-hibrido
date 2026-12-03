"""Operadores de búsqueda local sobre el tour gigante.

Cada operador explora una muestra de movimientos de su vecindario, evalúa
cada candidato con ``split`` y devuelve el mejor si mejora el costo actual.
Todos consumen el mismo recurso (evaluaciones), lo que permite comparar
estrategias de selección con igual presupuesto computacional.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable

from .solucion import Evaluador


@dataclass
class Resultado:
    tour: list[int]
    costo: float
    mejoro: bool


def _mejor_de(ev: Evaluador, tour, costo, candidatos) -> Resultado:
    mejor_t, mejor_c = tour, costo
    for t in candidatos:
        c = ev.costo(t)
        if c < mejor_c - 1e-9:
            mejor_t, mejor_c = t, c
    return Resultado(mejor_t, mejor_c, mejor_c < costo - 1e-9)


def inversion(ev, tour, costo, rng: random.Random, muestras: int) -> Resultado:
    """Invierte el sentido de servicio de una tarea."""
    n = len(tour)
    cand = []
    for k in rng.sample(range(n), min(muestras, n)):
        t = tour.copy()
        t[k] ^= 1
        cand.append(t)
    return _mejor_de(ev, tour, costo, cand)


def insercion(ev, tour, costo, rng: random.Random, muestras: int) -> Resultado:
    """Mueve una tarea a otra posición, en cualquiera de sus dos sentidos."""
    n = len(tour)
    cand = []
    for _ in range(muestras):
        i, j = rng.randrange(n), rng.randrange(n)
        if i == j:
            continue
        t = tour.copy()
        a = t.pop(i)
        t.insert(j, a if rng.random() < 0.5 else a ^ 1)
        cand.append(t)
    return _mejor_de(ev, tour, costo, cand)


def intercambio(ev, tour, costo, rng: random.Random, muestras: int) -> Resultado:
    """Intercambia las posiciones de dos tareas."""
    n = len(tour)
    cand = []
    for _ in range(muestras):
        i, j = rng.sample(range(n), 2)
        t = tour.copy()
        t[i], t[j] = t[j], t[i]
        cand.append(t)
    return _mejor_de(ev, tour, costo, cand)


def dos_opt(ev, tour, costo, rng: random.Random, muestras: int) -> Resultado:
    """Invierte un segmento del tour, cambiando el sentido de cada tarea."""
    n = len(tour)
    cand = []
    for _ in range(muestras):
        i, j = sorted(rng.sample(range(n), 2))
        t = tour[:i] + [a ^ 1 for a in reversed(tour[i : j + 1])] + tour[j + 1 :]
        cand.append(t)
    return _mejor_de(ev, tour, costo, cand)


def or_opt(ev, tour, costo, rng: random.Random, muestras: int) -> Resultado:
    """Mueve un bloque de 2 o 3 tareas consecutivas a otra posición."""
    n = len(tour)
    cand = []
    for _ in range(muestras):
        k = rng.choice((2, 3))
        if n <= k + 1:
            break
        i = rng.randrange(n - k + 1)
        bloque = tour[i : i + k]
        resto = tour[:i] + tour[i + k :]
        j = rng.randrange(len(resto) + 1)
        if j == i:
            continue
        cand.append(resto[:j] + bloque + resto[j:])
    return _mejor_de(ev, tour, costo, cand)


Operador = Callable[..., Resultado]

OPERADORES: dict[str, Operador] = {
    "inversion": inversion,
    "insercion": insercion,
    "intercambio": intercambio,
    "dos_opt": dos_opt,
    "or_opt": or_opt,
}
