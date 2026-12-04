"""Estrategias de selección de operadores.

Son las variantes de la ablación (experimento E2): la misma metaheurística
con selección fija, aleatoria, por ruleta adaptativa o por Q-learning.
Todas comparten la interfaz ``elegir(estado, permitidas)`` / ``actualizar(...)``.

``permitidas`` es la lista de operadores elegibles en ese paso. A partir de
v0.3.0 el memético excluye el vecindario que acaba de llegar a su óptimo local
(aplicarlo de nuevo no puede mejorar). Con ``permitidas=None`` todos son
elegibles y el comportamiento es idéntico al de v0.2.0.

Cada selector declara qué estado usa (``tipo_estado``):

* ``"global"`` (18 estados): fase del presupuesto (3) × tendencia de la
  recompensa reciente (3) × diversidad de la población (2). Es el de v0.1.0
  y v0.2.0.
* ``"episodio"`` (30 estados): fase del presupuesto (3) × último vecindario
  aplicado en el episodio (4 + ninguno) × si ese vecindario mejoró (2). Lo usa
  ``qlearning_ep`` (v0.3.0) para distinguir el mérito de un vecindario del
  efecto de su posición dentro del episodio.
"""

from __future__ import annotations

import random


class Selector:
    nombre = "base"
    tipo_estado = "global"

    def __init__(self, n_ops: int, rng: random.Random):
        self.n_ops = n_ops
        self.rng = rng
        self.usos = [0] * n_ops

    def elegir(self, estado: int, permitidas: list[int] | None = None) -> int:
        raise NotImplementedError

    def actualizar(self, estado: int, op: int, recompensa: float, siguiente: int) -> None:
        pass

    def progreso(self, fraccion: float) -> None:
        """Fracción del presupuesto consumida (0 a 1); la usan los que la necesitan."""

    def _registrar(self, op: int) -> int:
        self.usos[op] += 1
        return op


class Fijo(Selector):
    """Aplica los operadores en un orden fijo y cíclico (como un VND)."""

    nombre = "fijo"

    def __init__(self, n_ops, rng):
        super().__init__(n_ops, rng)
        self._k = 0

    def elegir(self, estado, permitidas=None):
        op = self._k % self.n_ops
        self._k += 1
        if permitidas is not None:
            while op not in permitidas:
                op = self._k % self.n_ops
                self._k += 1
        return self._registrar(op)


class Aleatorio(Selector):
    """Elige un operador uniformemente al azar."""

    nombre = "aleatorio"

    def elegir(self, estado, permitidas=None):
        if permitidas is None:
            return self._registrar(self.rng.randrange(self.n_ops))
        return self._registrar(self.rng.choice(permitidas))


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

    def elegir(self, estado, permitidas=None):
        total = sum(self.calidad)
        k = self.n_ops
        probs = [self.p_min + (1 - k * self.p_min) * q / total for q in self.calidad]
        if permitidas is None:
            return self._registrar(self.rng.choices(range(k), weights=probs)[0])
        return self._registrar(self.rng.choices(permitidas, weights=[probs[a] for a in permitidas])[0])

    def actualizar(self, estado, op, recompensa, siguiente):
        # Escala la recompensa para que sea comparable con la calidad inicial
        r = 1.0 + 100.0 * recompensa
        self.calidad[op] += self.alfa * (r - self.calidad[op])
        self.calidad[op] = max(self.calidad[op], 1e-6)


class QLearning(Selector):
    """Q-learning tabular con política epsilon-greedy (diseño de v0.1.0/v0.2.0).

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
        q_inicial: float = 0.0,
    ):
        super().__init__(n_ops, rng)
        self.alfa, self.gamma, self.epsilon = alfa, gamma, epsilon
        self.Q = [[q_inicial] * n_ops for _ in range(n_estados)]

    def elegir(self, estado, permitidas=None):
        if permitidas is None:
            if self.rng.random() < self.epsilon:
                return self._registrar(self.rng.randrange(self.n_ops))
            fila = self.Q[estado]
            m = max(fila)
            mejores = [a for a, q in enumerate(fila) if q == m]
            return self._registrar(self.rng.choice(mejores))
        if self.rng.random() < self.epsilon:
            return self._registrar(self.rng.choice(permitidas))
        fila = self.Q[estado]
        m = max(fila[a] for a in permitidas)
        mejores = [a for a in permitidas if fila[a] == m]
        return self._registrar(self.rng.choice(mejores))

    def actualizar(self, estado, op, recompensa, siguiente):
        objetivo = recompensa + self.gamma * max(self.Q[siguiente])
        self.Q[estado][op] += self.alfa * (objetivo - self.Q[estado][op])


class QLearningEpisodio(QLearning):
    """Q-learning rediseñado en v0.3.0.

    Diferencias con ``QLearning``:

    1. Estado de episodio (30 estados): fase × último vecindario × si mejoró.
       Así el agente puede aprender secuencias ("después de reubicar, conviene
       cruzar colas") en vez de premiar al vecindario que suele ir primero.
    2. Exploración decreciente: epsilon baja linealmente de ``epsilon`` a
       ``epsilon_min`` a lo largo del presupuesto.
    3. Valores Q iniciales optimistas, para que pruebe todos los vecindarios
       en cada estado antes de explotar.
    """

    nombre = "qlearning_ep"
    tipo_estado = "episodio"

    def __init__(
        self,
        n_ops,
        rng,
        alfa: float = 0.1,
        gamma: float = 0.5,
        epsilon: float = 0.3,
        epsilon_min: float = 0.02,
        q_inicial: float = 0.05,
    ):
        super().__init__(n_ops, rng, n_estados=3 * (n_ops + 1) * 2, alfa=alfa, gamma=gamma,
                         epsilon=epsilon, q_inicial=q_inicial)
        self.epsilon0 = epsilon
        self.epsilon_min = epsilon_min

    def progreso(self, fraccion):
        self.epsilon = max(self.epsilon_min, self.epsilon0 * (1 - fraccion))


SELECTORES = {c.nombre: c for c in (Fijo, Aleatorio, Ruleta, QLearning, QLearningEpisodio)}
