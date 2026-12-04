"""Algoritmo memético para CARP con selección de operadores intercambiable.

Esquema basado en Lacomme, Prins y Ramdane-Chérif (2004): población de tours
gigantes sin duplicados de costo, cruce OX, evaluación por ``split`` y
búsqueda local aplicada con probabilidad ``p_bl``. La diferencia es que la
búsqueda local es un episodio de decisiones: en cada paso un *selector*
(fijo, aleatorio, ruleta o Q-learning) elige qué operador aplicar, y recibe
como recompensa la mejora relativa del costo, r = (C_antes - C_despues) / C_antes.

La parada es por presupuesto de evaluaciones de ``split``, igual para todas
las variantes, para que la comparación sea justa.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

from .instancia import Instancia
from .busqueda_rutas import VECINDARIOS, Rutas, descenso
from .operadores import OPERADORES
from .selectores import SELECTORES, Selector
from .solucion import Evaluador, Solucion


@dataclass
class Parametros:
    tam_poblacion: int = 30
    p_bl: float = 0.5            # probabilidad de búsqueda local por hijo
    pasos_bl: int = 4            # decisiones del selector por episodio de búsqueda local
    muestras: int = 10           # movimientos evaluados por aplicación de operador (modo tour)
    presupuesto: int = 200_000   # evaluaciones equivalentes de split
    torneo: int = 2
    ventana_tendencia: int = 10
    # "rutas": búsqueda local por rutas con evaluación incremental (v0.2.0).
    # "tour": operadores muestreados sobre el tour gigante (v0.1.0).
    modo_bl: str = "rutas"
    # Con orientacion_optima, split decide los sentidos y la inversión no aporta;
    # sin ella, conviene agregar "inversion" a la lista de operadores.
    orientacion_optima: bool = True
    # v0.3.0: no repetir el vecindario que acaba de llegar a su óptimo local
    evitar_repetir: bool = True
    # v0.4.0: "memetico" o "multiarranque" (ablación sin población ni cruce)
    metodo: str = "memetico"
    # v0.4.0: reinicio parcial tras este número de hijos sin mejorar la mejor
    # solución (0 lo desactiva); se reemplaza esta fracción de la población
    reinicio_tras: int = 0
    fraccion_reinicio: float = 0.7
    operadores: tuple[str, ...] | None = None  # None: los del modo elegido

    def lista_operadores(self) -> tuple[str, ...]:
        if self.operadores is not None:
            return self.operadores
        if self.modo_bl == "rutas":
            return VECINDARIOS
        return ("insercion", "intercambio", "dos_opt", "or_opt")

    @classmethod
    def v010(cls, **kw) -> "Parametros":
        """Configuración de la línea base v0.1.0, para reproducirla."""
        return cls(modo_bl="tour", p_bl=0.5, pasos_bl=8, muestras=10, evitar_repetir=False, reinicio_tras=0, **kw)

    @classmethod
    def v020(cls, **kw) -> "Parametros":
        """Configuración de v0.2.0, para reproducirla."""
        return cls(modo_bl="rutas", p_bl=1.0, pasos_bl=4, evitar_repetir=False, reinicio_tras=0, **kw)

    @classmethod
    def v030(cls, **kw) -> "Parametros":
        """Configuración de v0.3.0, para reproducirla."""
        return cls(modo_bl="rutas", p_bl=1.0, pasos_bl=4, evitar_repetir=True, reinicio_tras=0, **kw)


@dataclass
class Resultado:
    mejor: Solucion
    historia: list[tuple[int, float]]  # (evaluaciones, mejor costo) en cada mejora
    usos: dict[str, int]
    n_eval: int
    segundos: float
    selector: str
    semilla: int
    extra: dict = field(default_factory=dict)


class Telemetria:
    """Construye el estado discreto del selector a partir de la búsqueda."""

    def __init__(self, ventana: int):
        self.ventana = ventana
        self.recompensas: list[float] = []

    def registrar(self, r: float) -> None:
        self.recompensas.append(r)
        if len(self.recompensas) > self.ventana:
            self.recompensas.pop(0)

    def estado(self, n_eval: int, presupuesto: int, costos_pob: list[float]) -> int:
        fase = min(2, int(3 * n_eval / presupuesto))
        if self.recompensas:
            media = sum(self.recompensas) / len(self.recompensas)
            tendencia = 2 if media > 1e-3 else (1 if media > 0 else 0)
        else:
            tendencia = 1
        diversidad = 1 if len(set(round(c, 6) for c in costos_pob)) >= 0.5 * len(costos_pob) else 0
        return fase * 6 + tendencia * 2 + diversidad

    @staticmethod
    def estado_episodio(n_eval: float, presupuesto: int, n_ops: int, ultimo: int, mejoro: int) -> int:
        """Estado de v0.3.0: fase (3) × último vecindario (n_ops + ninguno) × si mejoró (2)."""
        fase = min(2, int(3 * n_eval / presupuesto))
        return (fase * (n_ops + 1) + (ultimo + 1)) * 2 + mejoro


def tour_vecino_mas_cercano(inst: Instancia, rng: random.Random) -> list[int]:
    """Tour gigante goloso: siempre la tarea no servida más cercana."""
    d = inst.dist
    pendientes = set(range(inst.n_tareas))
    pos = inst.deposito
    tour = []
    while pendientes:
        mejor, mejor_d = None, float("inf")
        for t in pendientes:
            for a in (2 * t, 2 * t + 1):
                dd = d[pos, inst.inicio[a]] + 1e-9 * rng.random()
                if dd < mejor_d:
                    mejor, mejor_d = a, dd
        tour.append(mejor)
        pendientes.discard(mejor >> 1)
        pos = inst.fin[mejor]
    return tour


def tour_aleatorio(inst: Instancia, rng: random.Random) -> list[int]:
    tareas = list(range(inst.n_tareas))
    rng.shuffle(tareas)
    return [2 * t + rng.randrange(2) for t in tareas]


def cruce_ox(p1: list[int], p2: list[int], rng: random.Random) -> list[int]:
    """Cruce de orden (OX) sobre tareas; los sentidos vienen de cada padre."""
    n = len(p1)
    i, j = sorted(rng.sample(range(n), 2))
    hijo = [None] * n
    hijo[i : j + 1] = p1[i : j + 1]
    usadas = {a >> 1 for a in p1[i : j + 1]}
    resto = [a for a in p2[j + 1 :] + p2[: j + 1] if (a >> 1) not in usadas]
    k = 0
    for pos in list(range(j + 1, n)) + list(range(0, i)):
        hijo[pos] = resto[k]
        k += 1
    return hijo


def resolver(
    inst: Instancia,
    selector: str | Selector = "qlearning",
    semilla: int = 0,
    params: Parametros | None = None,
    **kw_selector,
) -> Resultado:
    p = params or Parametros()
    rng = random.Random(semilla)
    ev = Evaluador(inst, p.orientacion_optima)
    nombres_ops = p.lista_operadores()
    if p.modo_bl == "rutas":
        ops = list(nombres_ops)
    else:
        ops = [OPERADORES[o] for o in nombres_ops]
    if isinstance(selector, str):
        sel = SELECTORES[selector](len(ops), rng, **kw_selector)
    else:
        sel = selector
    tele = Telemetria(p.ventana_tendencia)
    t0 = time.perf_counter()

    # --- Población inicial sin costos duplicados
    pob: list[tuple[float, list[int]]] = []
    costos_vistos: set[float] = set()
    intentos = 0
    while len(pob) < p.tam_poblacion and intentos < 50 * p.tam_poblacion:
        intentos += 1
        t = tour_vecino_mas_cercano(inst, rng) if not pob else tour_aleatorio(inst, rng)
        c = ev.costo(t)
        if round(c, 6) not in costos_vistos:
            costos_vistos.add(round(c, 6))
            pob.append((c, t))
    pob.sort(key=lambda x: x[0])
    historia = [(round(ev.n_eval), pob[0][0])]

    def torneo() -> list[int]:
        return min(rng.sample(pob, p.torneo), key=lambda x: x[0])[1]

    def episodio(hijo: list[int], c: float, costos: list[float]) -> tuple[list[int], float]:
        """Episodio de búsqueda local: el selector elige un vecindario por paso."""
        ultimo, mejoro = -1, 0

        def estado_actual() -> int:
            if getattr(sel, "tipo_estado", "global") == "episodio":
                return tele.estado_episodio(ev.n_eval, p.presupuesto, len(ops), ultimo, mejoro)
            return tele.estado(ev.n_eval, p.presupuesto, costos)

        s = estado_actual()
        if p.modo_bl == "rutas":
            R = Rutas(ev, ev.decodificar(hijo).rutas)
        for _ in range(p.pasos_bl):
            if ev.n_eval >= p.presupuesto:
                break
            sel.progreso(min(1.0, ev.n_eval / p.presupuesto))
            permitidas = None
            if p.evitar_repetir and ultimo >= 0:
                permitidas = [k for k in range(len(ops)) if k != ultimo]
            op = sel.elegir(s, permitidas)
            if p.modo_bl == "rutas":
                antes = R.costo
                descenso(R, ops[op], rng)
                despues = R.costo
                r = (antes - despues) / antes if antes > 0 else 0.0
            else:
                res = ops[op](ev, hijo, c, rng, p.muestras)
                r = (c - res.costo) / c if c > 0 else 0.0
                hijo, c = res.tour, res.costo
            tele.registrar(r)
            ultimo, mejoro = op, int(r > 0)
            s2 = estado_actual()
            sel.actualizar(s, op, r, s2)
            s = s2
        if p.modo_bl == "rutas":
            # El split del tour concatenado es al menos tan bueno como las rutas
            hijo = R.tour()
            c = min(R.costo, ev.costo(hijo))
        return hijo, c

    reinicios = 0

    if p.metodo == "multiarranque":
        # --- Ablación del componente evolutivo: sin población ni cruce.
        # Cada iteración parte de un tour aleatorio y aplica un episodio de
        # búsqueda local con el mismo selector y los mismos vecindarios.
        # La "población" solo se usa como memoria de los últimos costos, para
        # que el estado de los selectores tenga la misma forma.
        recientes = [x[0] for x in pob]
        while ev.n_eval < p.presupuesto:
            t = tour_aleatorio(inst, rng)
            c = ev.costo(t)
            t, c = episodio(t, c, recientes)
            recientes = recientes[1:] + [c]
            if c < pob[0][0] - 1e-9:
                pob[0] = (c, t)
                historia.append((round(ev.n_eval), c))
    else:
        # --- Ciclo generacional (estado estacionario)
        sin_mejora = 0
        while ev.n_eval < p.presupuesto:
            hijo = cruce_ox(torneo(), torneo(), rng)
            c = ev.costo(hijo)

            if rng.random() < p.p_bl:
                hijo, c = episodio(hijo, c, [x[0] for x in pob])

            # Reemplazo: el hijo sustituye a un individuo de la peor mitad si es mejor
            sin_mejora += 1
            if round(c, 6) not in costos_vistos:
                k = rng.randrange(len(pob) // 2, len(pob))
                if c < pob[k][0]:
                    costos_vistos.discard(round(pob[k][0], 6))
                    costos_vistos.add(round(c, 6))
                    pob[k] = (c, hijo)
                    pob.sort(key=lambda x: x[0])
                    if c < historia[-1][1] - 1e-9:
                        historia.append((round(ev.n_eval), c))
                        sin_mejora = 0

            # Reinicio parcial (v0.4.0): tras ``reinicio_tras`` hijos sin mejorar la
            # mejor solución, se conserva la élite y el resto se reemplaza por
            # tours aleatorios nuevos (solo evaluados con split).
            if p.reinicio_tras and sin_mejora >= p.reinicio_tras and ev.n_eval < p.presupuesto:
                elite = max(1, round(len(pob) * (1 - p.fraccion_reinicio)))
                nuevos = pob[:elite]
                costos_vistos = {round(x[0], 6) for x in nuevos}
                intentos = 0
                while len(nuevos) < len(pob) and intentos < 50 * len(pob):
                    intentos += 1
                    t = tour_aleatorio(inst, rng)
                    c = ev.costo(t)
                    if round(c, 6) not in costos_vistos:
                        costos_vistos.add(round(c, 6))
                        nuevos.append((c, t))
                pob = sorted(nuevos, key=lambda x: x[0])
                sin_mejora = 0
                reinicios += 1

    mejor = ev.decodificar(pob[0][1])
    return Resultado(
        mejor=mejor,
        historia=historia,
        usos={o: u for o, u in zip(nombres_ops, sel.usos)},
        n_eval=round(ev.n_eval),
        segundos=time.perf_counter() - t0,
        selector=getattr(sel, "nombre", str(selector)),
        semilla=semilla,
        extra={"metodo": p.metodo, "reinicios": reinicios},
    )
