"""Generador paramétrico de huertos en hilera como instancias CARP.

Modelo
------
* Un cuartel tiene ``n_hileras`` hileras de árboles paralelas al eje y,
  separadas por ``ancho_pasillo`` metros. Los pasillos (entre hileras y a
  ambos costados) son las tareas: recorrer un pasillo inspecciona las caras
  de las dos hileras que lo bordean.
* Los extremos de cada pasillo son vértices. Los traslados (deadheading) se
  hacen en línea recta entre cualquier par de vértices, a mayor altura, o
  solo por las cabeceras si ``solo_cabeceras=True``.
* El costo de cada arco es su energía en Wh, calculada con el modelo de
  potencia de multirrotor de Zeng, Xu y Zhang (2019) a partir de la velocidad
  relativa al aire. Con viento, cada sentido cuesta distinto (arcos
  asimétricos).
* La restricción de cada vuelo es su energía total, incluidos los traslados:
  ``costo_max_ruta`` = energía útil de la batería.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, asdict
from pathlib import Path

from .instancia import Instancia, desde_aristas


@dataclass
class ModeloZeng:
    """Parámetros del modelo de potencia de Zeng et al. (2019), en SI."""

    P0: float = 79.86      # potencia de perfil de pala en vuelo estacionario [W]
    Pi: float = 88.63      # potencia inducida en vuelo estacionario [W]
    U_tip: float = 120.0   # velocidad de la punta de pala [m/s]
    v0: float = 4.03       # velocidad inducida media en estacionario [m/s]
    d0: float = 0.6        # razón de arrastre del fuselaje
    rho: float = 1.225     # densidad del aire [kg/m3]
    s: float = 0.05        # solidez del rotor
    A: float = 0.503       # área del disco del rotor [m2]

    def potencia(self, V: float) -> float:
        """Potencia [W] a velocidad relativa al aire V [m/s]."""
        perfil = self.P0 * (1 + 3 * V**2 / self.U_tip**2)
        inducida = self.Pi * math.sqrt(math.sqrt(1 + V**4 / (4 * self.v0**4)) - V**2 / (2 * self.v0**2))
        parasita = 0.5 * self.d0 * self.rho * self.s * self.A * V**3
        return perfil + inducida + parasita

    def energia_wh(self, p, q, v_suelo: float, viento: tuple[float, float]) -> float:
        """Energía [Wh] para volar de p a q a velocidad respecto del suelo v_suelo."""
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L == 0:
            return 0.0
        ux, uy = dx / L, dy / L
        vax, vay = v_suelo * ux - viento[0], v_suelo * uy - viento[1]
        V_aire = math.hypot(vax, vay)
        return self.potencia(V_aire) * (L / v_suelo) / 3600.0


@dataclass
class ConfigHuerto:
    n_hileras: int = 10
    largo: float = 100.0            # largo nominal de hilera [m]
    ancho_pasillo: float = 4.0      # distancia entre hileras [m]
    irregularidad: float = 0.0      # 0 = rectangular; 0.3 = largos ±30 %
    base: tuple[float, float] = (-10.0, -10.0)
    viento: tuple[float, float] = (0.0, 0.0)  # velocidad del viento [m/s]
    v_captura: float = 1.0          # velocidad sobre los pasillos [m/s]
    v_traslado: float = 8.0         # velocidad de traslado [m/s]
    bateria_wh: float = 77.0        # energía nominal de la batería [Wh]
    reserva: float = 0.3            # fracción reservada por seguridad
    solo_cabeceras: bool = False
    semilla: int = 0


def generar(cfg: ConfigHuerto, modelo: ModeloZeng | None = None, nombre: str | None = None) -> Instancia:
    modelo = modelo or ModeloZeng()
    rng = random.Random(cfg.semilla)
    n_pas = cfg.n_hileras + 1
    coords = [cfg.base]  # vértice 0 = base
    pasillos = []
    for k in range(n_pas):
        x = k * cfg.ancho_pasillo
        f = 1 + cfg.irregularidad * (2 * rng.random() - 1)
        y0 = cfg.irregularidad * cfg.largo * 0.1 * rng.random()
        y1 = y0 + cfg.largo * f
        a = len(coords)
        coords += [(x, y0), (x, y1)]
        pasillos.append((a, a + 1))

    def e(u, v, vel):
        return modelo.energia_wh(coords[u], coords[v], vel, cfg.viento)

    aristas = []
    for u, v in pasillos:  # tareas, a velocidad de captura
        aristas.append((u, v, e(u, v, cfg.v_captura), e(v, u, cfg.v_captura), 1))
    n = len(coords)
    if cfg.solo_cabeceras:
        pares = [(0, pasillos[0][0])]
        for k in range(n_pas - 1):
            pares += [(pasillos[k][0], pasillos[k + 1][0]), (pasillos[k][1], pasillos[k + 1][1])]
    else:
        pares = [(u, v) for u in range(n) for v in range(u + 1, n)]
    for u, v in pares:  # traslados
        aristas.append((u, v, e(u, v, cfg.v_traslado), e(v, u, cfg.v_traslado), 0))

    nombre = nombre or f"huerto_h{cfg.n_hileras}_l{int(cfg.largo)}_i{cfg.irregularidad}_s{cfg.semilla}"
    inst = desde_aristas(
        nombre,
        n,
        aristas,
        capacidad=float("inf"),
        deposito=0,
        costo_max_ruta=cfg.bateria_wh * (1 - cfg.reserva),
        meta={"coords": coords, "pasillos": pasillos, "config": asdict(cfg)},
    )
    inst.meta["aristas"] = aristas
    return inst


def guardar_json(inst: Instancia, ruta: str | Path) -> None:
    datos = {
        "nombre": inst.nombre,
        "n_vertices": inst.n_vertices,
        "deposito": inst.deposito,
        "capacidad": None if math.isinf(inst.capacidad) else inst.capacidad,
        "costo_max_ruta": inst.costo_max_ruta,
        "aristas": inst.meta["aristas"],
        "meta": {k: v for k, v in inst.meta.items() if k != "aristas"},
    }
    Path(ruta).write_text(json.dumps(datos, indent=1))


def leer_json(ruta: str | Path) -> Instancia:
    d = json.loads(Path(ruta).read_text())
    inst = desde_aristas(
        d["nombre"],
        d["n_vertices"],
        [tuple(a) for a in d["aristas"]],
        capacidad=float("inf") if d["capacidad"] is None else d["capacidad"],
        deposito=d["deposito"],
        costo_max_ruta=d["costo_max_ruta"],
        meta=d["meta"],
    )
    inst.meta["aristas"] = d["aristas"]
    return inst


def zigzag(inst: Instancia) -> list[int]:
    """Tour de referencia agrícola: pasillos en orden, sentido alternado."""
    return [2 * t + (t % 2) for t in range(inst.n_tareas)]
