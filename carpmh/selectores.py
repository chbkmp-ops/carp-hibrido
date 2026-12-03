"""Estrategias de selección de operadores.

Son las variantes de la ablación (experimento E2): la misma metaheurística
con selección fija, aleatoria, por ruleta adaptativa o por Q-learning.
Todas comparten la interfaz ``elegir(estado)`` / ``actualizar(...)``.

El estado lo construye el algoritmo memético a partir de la telemetría de la
búsqueda (ver ``memetico.Telemetria``): fase del presupuesto (3 niveles),
tendencia reciente de mejora (3 niveles) y diversidad de la población
(2 niveles), es decir, 18 estados discretos.
"""

from __future__ import annotations

import random


class Selector:
    nombre = "base"

    def __init__(self, n_ops: int, rng: random.Random):
        self.n_ops = n_ops
        self.rng = rng
        self.usos = [0] * n_ops

    def elegir(self, estado: int) -> int:
        raise NotImplementedError

    def actualizar(self, estado: int, op: int, recompensa: float, siguiente: int) -> None:
        pass

    def _registrar(self, op: int) -> int:
        self.usos[op] += 1
        return op


class Fijo(Selector):
    """Aplica los operadores en un orden fijo y cíclico."""

    nombre = "fijo"

    def __init__(self, n_ops, rng):
        super().__init__(n_ops, rng)
        self._k = 0

    def elegir(self, estado):
        op = self._k % self.n_ops
        self._k += 1
        return self._registrar(op)


class Aleatorio(Selector):
    """Elige un operador uniformemente al azar."""

    nombre = "aleatorio"

    def elegir(self, estado):
        return self._registrar(self.rng.randrange(self.n_ops))


class Ruleta(Selector):
    """Ruleta adaptativa (probability matching) sin noción de estado.

    Mantiene una calidad estimada por operador y elige con probabilidad
    proporcional a ella, con una probabilidad mínima ``p_min`` para no
    descartar ningún operador.
    """

    nombre = "ruleta"

    def __init__(self, n_ops, rng, alfa: float = 0.3, p_min: float = 0.05):
        super().__init__(n_ops, rng)
        self.alfa = alfa
        self.p_min = p_min
        self.calidad = [1.0] * n_ops

    def elegir(self, estado):
        total = sum(self.calidad)
        k = self.n_ops
        probs = [self.p_min + (1 - k * self.p_min) * q / total for q in self.calidad]
        return self._registrar(self.rng.choices(range(k), weights=probs)[0])

    def actualizar(self, estado, op, recompensa, siguiente):
        # Escala la recompensa para que sea comparable con la calidad inicial
        r = 1.0 + 100.0 * recompensa
        self.calidad[op] += self.alfa * (r - self.calidad[op])
        self.calidad[op] = max(self.calidad[op], 1e-6)


class QLearning(Selector):
    """Q-learning tabular con política epsilon-greedy.

    Q(s,a) <- Q(s,a) + alfa [ r + gamma max_a' Q(s',a') - Q(s,a) ]
    """

    nombre = "qlearning"

    def __init__(
        self,
        n_ops,
        rng,
        n_estados: int = 18,
        alfa: float = 0.1,
        gamma: float = 0.9,
        epsilon: float = 0.1,
    ):
        super().__init__(n_ops, rng)
        self.alfa, self.gamma, self.epsilon = alfa, gamma, epsilon
        self.Q = [[0.0] * n_ops for _ in range(n_estados)]

    def elegir(self, estado):
        if self.rng.random() < self.epsilon:
            return self._registrar(self.rng.randrange(self.n_ops))
        fila = self.Q[estado]
        m = max(fila)
        mejores = [a for a, q in enumerate(fila) if q == m]
        return self._registrar(self.rng.choice(mejores))

    def actualizar(self, estado, op, recompensa, siguiente):
        objetivo = recompensa + self.gamma * max(self.Q[siguiente])
        self.Q[estado][op] += self.alfa * (objetivo - self.Q[estado][op])


SELECTORES = {c.nombre: c for c in (Fijo, Aleatorio, Ruleta, QLearning)}
