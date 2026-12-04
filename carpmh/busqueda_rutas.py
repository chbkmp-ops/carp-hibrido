"""Búsqueda local sobre rutas con evaluación incremental (delta).

A diferencia de los operadores sobre el tour gigante (``operadores.py``),
que reevalúan todo con ``split``, aquí cada movimiento calcula solo el cambio
de costo de las rutas afectadas, con costo O(1) por movimiento entre rutas.
Cada operador hace un descenso de primera mejora sobre su vecindario, en orden
aleatorio, hasta que no encuentra mejoras.

Vecindarios (todos prueban ambos sentidos de las tareas que mueven):

* ``reubicar``      mover una tarea a otra posición, en la misma ruta o en otra
* ``intercambiar``  intercambiar dos tareas de rutas distintas o de la misma
* ``dos_opt``       invertir un segmento dentro de una ruta
* ``cruce_colas``   intercambiar las colas de dos rutas (2-opt*)

El trabajo se cuenta en el ``Evaluador``: cada movimiento evaluado suma 1 y
cada ``split`` suma n (número de tareas). Así el presupuesto se expresa en
evaluaciones equivalentes de ``split`` para todas las variantes.
"""

from __future__ import annotations

import random

from .solucion import Evaluador

EPS = 1e-9


class Rutas:
    """Conjunto de rutas con costos, cargas y prefijos para evaluar deltas."""

    def __init__(self, ev: Evaluador, rutas: list[list[int]]):
        self.ev = ev
        self.d = ev._d
        self.ini, self.fin, self.cs, self.dem = ev._ini, ev._fin, ev._cs, ev._dem
        self.dep = ev.inst.deposito
        self.Q = ev.inst.capacidad
        self.L = ev.inst.costo_max_ruta
        self.r = [list(x) for x in rutas if x]
        self.costo_r: list[float] = []
        self.carga_r: list[float] = []
        self.pre: list[list[float]] = []
        self.suf: list[list[float]] = []
        self.pcarga: list[list[float]] = []
        self.E: list[list[int]] = []  # E[k][i]: vértice antes de la posición i
        self.S: list[list[int]] = []  # S[k][i]: vértice de inicio de la posición i (depósito al final)
        for k in range(len(self.r)):
            self._recalcular(k)

    # -- costos -------------------------------------------------------------
    def costo_ruta(self, ruta: list[int]) -> float:
        d, ini, fin, cs = self.d, self.ini, self.fin, self.cs
        pos, c = self.dep, 0.0
        for a in ruta:
            c += d[pos][ini[a]] + cs[a]
            pos = fin[a]
        return c + d[pos][self.dep]

    def _recalcular(self, k: int) -> None:
        d, ini, fin, cs, dem = self.d, self.ini, self.fin, self.cs, self.dem
        ruta = self.r[k]
        m = len(ruta)
        # pre[i]: costo desde el depósito sirviendo ruta[0..i-1] (termina en fin[ruta[i-1]])
        pre = [0.0] * (m + 1)
        pos = self.dep
        for i, a in enumerate(ruta):
            pre[i + 1] = pre[i] + d[pos][ini[a]] + cs[a]
            pos = fin[a]
        # suf[i]: costo de servir ruta[i..m-1] partiendo en ini[ruta[i]] y volver al depósito
        suf = [0.0] * (m + 1)
        nxt = self.dep
        for i in range(m - 1, -1, -1):
            a = ruta[i]
            suf[i] = cs[a] + d[fin[a]][nxt] + suf[i + 1]
            nxt = ini[a]
        pc = [0.0] * (m + 1)
        for i, a in enumerate(ruta):
            pc[i + 1] = pc[i] + dem[a >> 1]
        total = pre[m] + d[fin[ruta[-1]]][self.dep] if m else 0.0
        E = [self.dep] + [fin[a] for a in ruta]
        S = [ini[a] for a in ruta] + [self.dep]
        if k < len(self.costo_r):
            self.costo_r[k], self.carga_r[k] = total, pc[m]
            self.pre[k], self.suf[k], self.pcarga[k] = pre, suf, pc
            self.E[k], self.S[k] = E, S
        else:
            self.costo_r.append(total)
            self.carga_r.append(pc[m])
            self.pre.append(pre)
            self.suf.append(suf)
            self.pcarga.append(pc)
            self.E.append(E)
            self.S.append(S)

    def _limpiar(self) -> None:
        vivas = [k for k, x in enumerate(self.r) if x]
        if len(vivas) != len(self.r):
            for nombre in ("r", "costo_r", "carga_r", "pre", "suf", "pcarga", "E", "S"):
                lst = getattr(self, nombre)
                setattr(self, nombre, [lst[k] for k in vivas])

    @property
    def costo(self) -> float:
        return sum(self.costo_r)

    def tour(self) -> list[int]:
        return [a for x in self.r for a in x]

    # -- utilidades -----------------------------------------------------------
    def _fin_de(self, k: int, i: int) -> int:
        """Vértice donde está el UAV antes de la posición i de la ruta k."""
        return self.E[k][i]

    def _ini_de(self, k: int, i: int) -> int:
        """Vértice al que va el UAV después de la posición i-1 de la ruta k."""
        return self.S[k][i]

    def _cuenta(self, n: int = 1) -> None:
        self.ev.trabajo += n

    def _factible(self, carga: float, costo: float) -> bool:
        return carga <= self.Q + EPS and costo <= self.L + EPS

    # -- vecindarios ----------------------------------------------------------
    def reubicar(self, rng: random.Random) -> bool:
        d, ini, fin, cs, dem = self.d, self.ini, self.fin, self.cs, self.dem
        orden = [(k, i) for k in range(len(self.r)) for i in range(len(self.r[k]))]
        rng.shuffle(orden)
        for k1, i in orden:
            if i >= len(self.r[k1]):
                continue
            a = self.r[k1][i]
            x, y = self._fin_de(k1, i), self._ini_de(k1, i + 1)
            quitar = d[x][y] - d[x][ini[a]] - cs[a] - d[fin[a]][y]
            q = dem[a >> 1]
            destinos = list(range(len(self.r)))
            rng.shuffle(destinos)
            for k2 in destinos:
                m2 = len(self.r[k2])
                if k2 == k1:
                    ruta = self.r[k1][:i] + self.r[k1][i + 1 :]
                    for j in range(len(ruta) + 1):
                        if j == i:
                            continue
                        for b in (a, a ^ 1):
                            self._cuenta()
                            nueva = ruta[:j] + [b] + ruta[j:]
                            c = self.costo_ruta(nueva)
                            if c < self.costo_r[k1] - EPS and c <= self.L + EPS:
                                self.r[k1] = nueva
                                self._recalcular(k1)
                                return True
                    continue
                if self.carga_r[k2] + q > self.Q + EPS:
                    continue
                E2, S2 = self.E[k2], self.S[k2]
                holgura = self.L - self.costo_r[k2] + EPS
                ab = (a, a ^ 1)
                self._cuenta(2 * (m2 + 1))
                for j in range(m2 + 1):
                    u, v = E2[j], S2[j]
                    duv = d[u][v]
                    du = d[u]
                    for b in ab:
                        poner = du[ini[b]] + cs[b] + d[fin[b]][v] - duv
                        if quitar + poner < -EPS and poner <= holgura:
                            self.r[k2].insert(j, b)
                            del self.r[k1][i]
                            self._recalcular(k2)
                            if self.r[k1]:
                                self._recalcular(k1)
                            self._limpiar()
                            return True
        return False

    def intercambiar(self, rng: random.Random) -> bool:
        d, ini, fin, cs, dem = self.d, self.ini, self.fin, self.cs, self.dem
        pos = [(k, i) for k in range(len(self.r)) for i in range(len(self.r[k]))]
        rng.shuffle(pos)
        for p, (k1, i) in enumerate(pos):
            a = self.r[k1][i]
            for k2, j in pos[p + 1 :]:
                bb = self.r[k2][j]
                if k1 == k2:
                    if abs(i - j) < 1:
                        continue
                    for a2 in (a, a ^ 1):
                        for b2 in (bb, bb ^ 1):
                            self._cuenta()
                            nueva = list(self.r[k1])
                            nueva[i], nueva[j] = b2, a2
                            c = self.costo_ruta(nueva)
                            if c < self.costo_r[k1] - EPS and c <= self.L + EPS:
                                self.r[k1] = nueva
                                self._recalcular(k1)
                                return True
                    continue
                dq = dem[bb >> 1] - dem[a >> 1]
                if self.carga_r[k1] + dq > self.Q + EPS or self.carga_r[k2] - dq > self.Q + EPS:
                    continue
                x1, y1 = self._fin_de(k1, i), self._ini_de(k1, i + 1)
                x2, y2 = self._fin_de(k2, j), self._ini_de(k2, j + 1)
                sale1 = d[x1][ini[a]] + cs[a] + d[fin[a]][y1]
                sale2 = d[x2][ini[bb]] + cs[bb] + d[fin[bb]][y2]
                self._cuenta(4)
                for b2 in (bb, bb ^ 1):
                    entra1 = d[x1][ini[b2]] + cs[b2] + d[fin[b2]][y1]
                    for a2 in (a, a ^ 1):
                        entra2 = d[x2][ini[a2]] + cs[a2] + d[fin[a2]][y2]
                        delta = entra1 - sale1 + entra2 - sale2
                        if (
                            delta < -EPS
                            and self.costo_r[k1] + entra1 - sale1 <= self.L + EPS
                            and self.costo_r[k2] + entra2 - sale2 <= self.L + EPS
                        ):
                            self.r[k1][i], self.r[k2][j] = b2, a2
                            self._recalcular(k1)
                            self._recalcular(k2)
                            return True
        return False

    def dos_opt(self, rng: random.Random) -> bool:
        ks = list(range(len(self.r)))
        rng.shuffle(ks)
        for k in ks:
            ruta = self.r[k]
            m = len(ruta)
            pares = [(i, j) for i in range(m) for j in range(i + 1, m)]
            rng.shuffle(pares)
            for i, j in pares:
                self._cuenta()
                nueva = ruta[:i] + [a ^ 1 for a in reversed(ruta[i : j + 1])] + ruta[j + 1 :]
                c = self.costo_ruta(nueva)
                if c < self.costo_r[k] - EPS and c <= self.L + EPS:
                    self.r[k] = nueva
                    self._recalcular(k)
                    return True
        return False

    def cruce_colas(self, rng: random.Random) -> bool:
        """2-opt*: rutas A+B y C+D pasan a ser A+D y C+B."""
        d, ini, fin = self.d, self.ini, self.fin
        n = len(self.r)
        pares = [(k1, k2) for k1 in range(n) for k2 in range(k1 + 1, n)]
        rng.shuffle(pares)
        for k1, k2 in pares:
            r1, r2 = self.r[k1], self.r[k2]
            pre1, suf1, pc1 = self.pre[k1], self.suf[k1], self.pcarga[k1]
            pre2, suf2, pc2 = self.pre[k2], self.suf[k2], self.pcarga[k2]
            m1, m2 = len(r1), len(r2)
            E1, S1, E2, S2 = self.E[k1], self.S[k1], self.E[k2], self.S[k2]
            actual = self.costo_r[k1] + self.costo_r[k2] - EPS
            self._cuenta((m1 + 1) * (m2 + 1))
            for i in range(m1 + 1):
                e1, s1 = E1[i], S1[i]
                d_e1 = d[e1]
                p1, f1 = pre1[i], suf1[i]
                for j in range(m2 + 1):
                    if (i == 0 and j == 0) or (i == m1 and j == m2):
                        continue
                    e2 = E2[j]
                    # Nueva ruta 1: prefijo de r1 hasta i + cola de r2 desde j
                    # (con S[k][m] = depósito y suf[k][m] = 0 cubre las colas vacías)
                    c1 = p1 + d_e1[S2[j]] + suf2[j]
                    c2 = pre2[j] + d[e2][s1] + f1
                    if c1 + c2 < actual:
                        q1 = pc1[i] + (pc2[-1] - pc2[j])
                        q2 = pc2[j] + (pc1[-1] - pc1[i])
                        if self._factible(q1, c1) and self._factible(q2, c2):
                            n1 = r1[:i] + r2[j:]
                            n2 = r2[:j] + r1[i:]
                            self.r[k1], self.r[k2] = n1, n2
                            if n1:
                                self._recalcular(k1)
                            if n2:
                                self._recalcular(k2)
                            self._limpiar()
                            return True
        return False


def descenso(rutas: Rutas, vecindario: str, rng: random.Random, max_iter: int = 10_000) -> int:
    """Aplica un vecindario hasta el óptimo local. Devuelve el número de mejoras."""
    f = getattr(rutas, vecindario)
    k = 0
    while k < max_iter and f(rng):
        k += 1
    return k


VECINDARIOS = ("reubicar", "intercambiar", "dos_opt", "cruce_colas")
