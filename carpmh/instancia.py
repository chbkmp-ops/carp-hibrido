"""Representación de una instancia CARP y lector del formato de benchmarks.

Convención de tareas y arcos
----------------------------
Cada arista requerida ``t`` (tarea) genera dos arcos de servicio, uno por
sentido: el arco ``2*t`` recorre la tarea de ``u`` a ``v`` y el arco
``2*t + 1`` de ``v`` a ``u``. Una solución elige, para cada tarea, uno de sus
dos arcos. Esta convención permite costos asimétricos (por ejemplo, con
viento), aunque en los benchmarks clásicos ambos sentidos cuestan lo mismo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Instancia:
    nombre: str
    n_vertices: int
    deposito: int
    capacidad: float
    # Datos por arco de servicio (longitud 2 * n_tareas)
    inicio: list[int]            # vértice donde empieza el arco
    fin: list[int]               # vértice donde termina el arco
    costo_servicio: list[float]  # costo de recorrer el arco sirviéndolo
    # Datos por tarea (longitud n_tareas)
    demanda: list[float]
    # Matriz de costos mínimos de traslado (deadheading) entre vértices
    dist: np.ndarray
    # Límite opcional al costo total de cada vuelo (energía de batería)
    costo_max_ruta: float = float("inf")
    n_vehiculos: int | None = None
    cota_inferior: float | None = None
    mejor_conocida: float | None = None  # BKS (cota superior publicada)
    meta: dict = field(default_factory=dict)

    @property
    def n_tareas(self) -> int:
        return len(self.demanda)

    @staticmethod
    def tarea_de(arco: int) -> int:
        return arco // 2

    @staticmethod
    def inverso(arco: int) -> int:
        return arco ^ 1


def floyd_warshall(costos: np.ndarray) -> np.ndarray:
    """Caminos mínimos entre todos los pares de vértices (grafo dirigido)."""
    d = costos.astype(float).copy()
    n = d.shape[0]
    np.fill_diagonal(d, 0.0)
    for k in range(n):
        d = np.minimum(d, d[:, k : k + 1] + d[k : k + 1, :])
    return d


def desde_aristas(
    nombre: str,
    n_vertices: int,
    aristas: list[tuple[int, int, float, float, float]],
    capacidad: float,
    deposito: int = 0,
    costo_max_ruta: float = float("inf"),
    **extra,
) -> Instancia:
    """Construye una instancia desde una lista de aristas.

    Cada arista es ``(u, v, costo_uv, costo_vu, demanda)``. Las aristas con
    demanda > 0 son tareas; todas pueden usarse para trasladarse.
    """
    costos = np.full((n_vertices, n_vertices), np.inf)
    inicio, fin, cserv, demanda = [], [], [], []
    for u, v, c_uv, c_vu, q in aristas:
        costos[u, v] = min(costos[u, v], c_uv)
        costos[v, u] = min(costos[v, u], c_vu)
        if q > 0:
            inicio += [u, v]
            fin += [v, u]
            cserv += [c_uv, c_vu]
            demanda.append(q)
    return Instancia(
        nombre=nombre,
        n_vertices=n_vertices,
        deposito=deposito,
        capacidad=capacidad,
        inicio=inicio,
        fin=fin,
        costo_servicio=cserv,
        demanda=demanda,
        dist=floyd_warshall(costos),
        costo_max_ruta=costo_max_ruta,
        **extra,
    )


def leer_dat(ruta: str | Path) -> Instancia:
    """Lee el formato de CARPData (R. Martinelli, licencia MIT).

    Formato: n_vertices, n_aristas, luego por arista ``u v costo demanda``
    (vértices desde 0), y al final n_vehiculos, capacidad, cota inferior y
    cota superior (mejor solución conocida). El depósito es el vértice 0.
    El costo de una solución incluye el costo de servicio de las tareas,
    como en la literatura.
    """
    ruta = Path(ruta)
    vals = [int(x) for x in ruta.read_text().split()]
    n, m = vals[0], vals[1]
    i = 2
    aristas = []
    for _ in range(m):
        u, v, c, q = vals[i : i + 4]
        aristas.append((u, v, c, c, q))
        i += 4
    n_veh, cap, lb, ub = vals[i : i + 4]
    return desde_aristas(
        ruta.stem,
        n,
        aristas,
        capacidad=cap,
        n_vehiculos=n_veh,
        cota_inferior=lb,
        mejor_conocida=ub,
    )
