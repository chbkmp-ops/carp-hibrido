import random
from pathlib import Path

import pytest

from carpmh import Evaluador, Parametros, leer_dat, resolver, verificar
from carpmh.estadistica import holm, vargha_delaney_a12
from carpmh.huerto import ConfigHuerto, generar, leer_json, guardar_json, zigzag
from carpmh.instancia import desde_aristas
from carpmh.memetico import cruce_ox

DATOS = Path(__file__).resolve().parents[1] / "datos" / "instancias"


def test_lector_gdb1():
    inst = leer_dat(DATOS / "gdb1.dat")
    assert inst.n_vertices == 12 and inst.n_tareas == 22
    assert inst.capacidad == 5 and inst.mejor_conocida == 316


def test_split_a_mano():
    # Triángulo 0-1-2 con dos tareas; capacidad 1 obliga a dos vuelos
    inst = desde_aristas("t", 3, [(0, 1, 2, 2, 1), (1, 2, 3, 3, 1), (0, 2, 10, 10, 0)], capacidad=1)
    ev = Evaluador(inst)
    sol = ev.decodificar([0, 2])  # 0->1 y luego 1->2
    # vuelo 1: 0->1 (2) +1->0 (2) = 4 ; vuelo 2: 0->1 (2) + 1->2 (3) + 2->1->0 (5) = 10
    assert sol.costo == pytest.approx(14)
    assert len(sol.rutas) == 2
    verificar(inst, sol)


def test_cruce_ox_es_permutacion():
    rng = random.Random(1)
    p1 = [2 * t for t in range(10)]
    p2 = [2 * t + 1 for t in reversed(range(10))]
    h = cruce_ox(p1, p2, rng)
    assert sorted(a >> 1 for a in h) == list(range(10))


@pytest.mark.parametrize("sel", ["fijo", "aleatorio", "ruleta", "qlearning"])
def test_memetico_factible(sel):
    inst = leer_dat(DATOS / "gdb1.dat")
    res = resolver(inst, sel, semilla=0, params=Parametros(presupuesto=3000))
    verificar(inst, res.mejor)
    assert res.mejor.costo >= inst.cota_inferior


def test_huerto_y_viento(tmp_path):
    inst = generar(ConfigHuerto(n_hileras=6, viento=(0.0, 4.0)))
    a = 0  # primer pasillo, sentido +y (con viento a favor)
    assert inst.costo_servicio[a] != inst.costo_servicio[a ^ 1]
    guardar_json(inst, tmp_path / "h.json")
    inst2 = leer_json(tmp_path / "h.json")
    ev = Evaluador(inst2)
    sol = ev.decodificar(zigzag(inst2))
    verificar(inst2, sol)


def test_estadistica():
    assert vargha_delaney_a12([1, 2, 3], [4, 5, 6]) == 1.0
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
