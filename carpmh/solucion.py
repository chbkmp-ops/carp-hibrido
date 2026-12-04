"""Evaluación de soluciones: tour gigante + partición óptima (split).

Una solución se codifica como un *tour gigante*: una permutación de arcos de
servicio, uno por tarea, sin viajes al depósito. El procedimiento ``split``
(Ulusoy, 1985) lo divide de forma óptima en vuelos factibles, respetando el
orden y los sentidos elegidos. Es la evaluación estándar de los algoritmos
meméticos para CARP (Lacomme, Prins y Ramdane-Chérif, 2004).
"""

from __future__ import annotations

from dataclasses import dataclass

from .instancia import Instancia

INF = float("inf")


@dataclass
class Solucion:
    tour: list[int]
    costo: float
    rutas: list[list[int]]


class Evaluador:
    """Evalúa tours y cuenta las evaluaciones (presupuesto computacional)."""

    def __init__(self, inst: Instancia, orientacion_optima: bool = True):
        self.inst = inst
        # Trabajo computacional acumulado: cada split suma n (número de tareas)
        # y cada movimiento de búsqueda local por rutas suma 1. ``n_eval`` lo
        # expresa en evaluaciones equivalentes de split.
        self.trabajo = 0
        # Si es True, split elige el mejor sentido de cada tarea dentro de cada
        # vuelo (programación dinámica con dos estados por tarea) y el sentido
        # codificado en el tour se ignora.
        self.orientacion_optima = orientacion_optima
        # Copias como listas de Python: más rápido que indexar numpy en bucles
        self._d = inst.dist.tolist()
        self._ini = inst.inicio
        self._fin = inst.fin
        self._cs = inst.costo_servicio
        self._dem = inst.demanda

    @property
    def n_eval(self) -> float:
        return self.trabajo / max(1, self.inst.n_tareas)

    def split(self, tour: list[int]) -> tuple[float, list[int]]:
        """Devuelve (costo, predecesores) de la partición óptima del tour."""
        if self.orientacion_optima:
            return self._split_orientado(tour)
        self.trabajo += len(tour)
        inst = self.inst
        d, ini, fin, cs, dem = self._d, self._ini, self._fin, self._cs, self._dem
        dep = inst.deposito
        Q = inst.capacidad
        L = inst.costo_max_ruta
        n = len(tour)
        V = [0.0] + [INF] * n
        P = [0] * (n + 1)
        for i in range(n):
            if V[i] == INF:
                continue
            carga = 0.0
            costo = 0.0
            prev_fin = dep
            for j in range(i, n):
                a = tour[j]
                carga += dem[a >> 1]
                if carga > Q:
                    break
                costo += d[prev_fin][ini[a]] + cs[a]
                total = costo + d[fin[a]][dep]
                if total > L:
                    break
                prev_fin = fin[a]
                if V[i] + total < V[j + 1]:
                    V[j + 1] = V[i] + total
                    P[j + 1] = i
        return V[n], P

    def _split_orientado(self, tour: list[int]) -> tuple[float, list[int]]:
        """Split con sentido óptimo de cada tarea dentro de cada vuelo."""
        self.trabajo += len(tour)
        inst = self.inst
        d, ini, fin, cs, dem = self._d, self._ini, self._fin, self._cs, self._dem
        dep = inst.deposito
        Q = inst.capacidad
        L = inst.costo_max_ruta
        n = len(tour)
        V = [0.0] + [INF] * n
        P = [0] * (n + 1)
        for i in range(n):
            if V[i] == INF:
                continue
            carga = 0.0
            t = tour[i] >> 1
            a0, a1 = 2 * t, 2 * t + 1
            f0 = d[dep][ini[a0]] + cs[a0]
            f1 = d[dep][ini[a1]] + cs[a1]
            for j in range(i, n):
                t = tour[j] >> 1
                carga += dem[t]
                if carga > Q:
                    break
                a0, a1 = 2 * t, 2 * t + 1
                if j > i:
                    p0, p1 = 2 * (tour[j - 1] >> 1), 2 * (tour[j - 1] >> 1) + 1
                    e0, e1 = fin[p0], fin[p1]
                    n0 = min(f0 + d[e0][ini[a0]], f1 + d[e1][ini[a0]]) + cs[a0]
                    n1 = min(f0 + d[e0][ini[a1]], f1 + d[e1][ini[a1]]) + cs[a1]
                    f0, f1 = n0, n1
                total = min(f0 + d[fin[a0]][dep], f1 + d[fin[a1]][dep])
                if total > L:
                    break
                if V[i] + total < V[j + 1]:
                    V[j + 1] = V[i] + total
                    P[j + 1] = i
        return V[n], P

    def orientar(self, ruta: list[int]) -> list[int]:
        """Sentidos óptimos de las tareas de un vuelo, en el orden dado."""
        d, ini, fin, cs = self._d, self._ini, self._fin, self._cs
        dep = self.inst.deposito
        f = []  # f[k][o] = (costo, sentido previo)
        for k, a in enumerate(ruta):
            t = a >> 1
            fila = []
            for o in (0, 1):
                b = 2 * t + o
                if k == 0:
                    fila.append((d[dep][ini[b]] + cs[b], -1))
                else:
                    tp = ruta[k - 1] >> 1
                    c = [f[k - 1][op][0] + d[fin[2 * tp + op]][ini[b]] for op in (0, 1)]
                    op = 0 if c[0] <= c[1] else 1
                    fila.append((c[op] + cs[b], op))
            f.append(fila)
        t = ruta[-1] >> 1
        cierre = [f[-1][o][0] + d[fin[2 * t + o]][dep] for o in (0, 1)]
        o = 0 if cierre[0] <= cierre[1] else 1
        sentidos = []
        for k in range(len(ruta) - 1, -1, -1):
            sentidos.append(o)
            o = f[k][o][1]
        sentidos.reverse()
        return [2 * (a >> 1) + o for a, o in zip(ruta, sentidos)]

    def costo(self, tour: list[int]) -> float:
        return self.split(tour)[0]

    def decodificar(self, tour: list[int]) -> Solucion:
        c, P = self.split(tour)
        rutas = []
        j = len(tour)
        while j > 0:
            i = P[j]
            rutas.append(tour[i:j])
            j = i
        rutas.reverse()
        if self.orientacion_optima:
            rutas = [self.orientar(r) for r in rutas]
            tour = [a for r in rutas for a in r]
        return Solucion(tour=list(tour), costo=c, rutas=rutas)


def costo_rutas(inst: Instancia, rutas: list[list[int]]) -> float:
    """Costo de un conjunto de rutas, calculado de forma independiente."""
    d = inst.dist
    dep = inst.deposito
    total = 0.0
    for r in rutas:
        pos = dep
        for a in r:
            total += d[pos, inst.inicio[a]] + inst.costo_servicio[a]
            pos = inst.fin[a]
        total += d[pos, dep]
    return float(total)


def verificar(inst: Instancia, sol: Solucion, tol: float = 1e-6) -> None:
    """Lanza AssertionError si la solución no es factible o su costo no cuadra."""
    tareas = [a >> 1 for r in sol.rutas for a in r]
    assert sorted(tareas) == list(range(inst.n_tareas)), "cada tarea debe servirse una vez"
    for r in sol.rutas:
        carga = sum(inst.demanda[a >> 1] for a in r)
        assert carga <= inst.capacidad + tol, "capacidad excedida"
        assert costo_rutas(inst, [r]) <= inst.costo_max_ruta + tol, "límite de ruta excedido"
    assert abs(costo_rutas(inst, sol.rutas) - sol.costo) <= tol, "costo inconsistente"
