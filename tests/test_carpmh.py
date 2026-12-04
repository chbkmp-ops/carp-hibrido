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


@pytest.mark.parametrize("nombre", ["gdb8.dat", "val1A.dat"])
def test_busqueda_rutas_consistente(nombre):
    from carpmh.busqueda_rutas import VECINDARIOS, Rutas, descenso
    from carpmh.memetico import tour_aleatorio
    from carpmh.solucion import Solucion, costo_rutas

    inst = leer_dat(DATOS / nombre)
    ev = Evaluador(inst)
    rng = random.Random(3)
    sol = ev.decodificar(tour_aleatorio(inst, rng))
    R = Rutas(ev, sol.rutas)
    antes = R.costo
    for v in VECINDARIOS * 2:
        descenso(R, v, rng)
        # el costo incremental coincide con el recalculado desde cero
        assert R.costo == pytest.approx(costo_rutas(inst, R.r))
    assert R.costo <= antes
    verificar(inst, Solucion(R.tour(), R.costo, R.r))


def test_huerto_con_bateria_rutas():
    inst = generar(ConfigHuerto(n_hileras=12, largo=200, viento=(2.0, 3.0), bateria_wh=40))
    res = resolver(inst, "qlearning", 0, Parametros(presupuesto=2000))
    verificar(inst, res.mejor)


def test_campo_y_metricas():
    from carpmh.huerto import ConfigCampo, generar_campo, metricas, zigzag_campo

    inst = generar_campo(ConfigCampo(n_cuarteles=3, hileras=(4, 6), largo=(60, 90), viento=(3.0, 0.0)))
    assert len(set(inst.meta["cuartel"])) == 3
    ref = Evaluador(inst, orientacion_optima=False).decodificar(zigzag_campo(inst))
    verificar(inst, ref)
    res = resolver(inst, "ruleta", 0, Parametros(presupuesto=3000))
    verificar(inst, res.mejor)
    m = metricas(inst, res.mejor)
    assert m["energia_improductiva"] >= -1e-9
    assert m["tiempo_mision_s"] >= m["tiempo_vuelo_s"] > 0


def test_v010_reproducible():
    inst = leer_dat(DATOS / "gdb1.dat")
    r1 = resolver(inst, "qlearning", 5, Parametros.v010(presupuesto=2000))
    r2 = resolver(inst, "qlearning", 5, Parametros.v010(presupuesto=2000))
    assert r1.mejor.costo == r2.mejor.costo and r1.historia == r2.historia


def test_v020_reproducible():
    import pandas as pd

    df = pd.read_csv(Path(__file__).resolve().parents[1] / "docs/linea_base/v0.2.0_gdb_50k.csv")
    fila = df[(df.instancia == "gdb8") & (df.selector == "qlearning") & (df.semilla == 1)].iloc[0]
    inst = leer_dat(DATOS / "gdb8.dat")
    res = resolver(inst, "qlearning", 1, Parametros.v020(presupuesto=50000))
    assert res.mejor.costo == fila.costo


def test_qlearning_episodio_no_repite():
    inst = leer_dat(DATOS / "gdb1.dat")
    res = resolver(inst, "qlearning_ep", 0, Parametros(presupuesto=5000))
    verificar(inst, res.mejor)
    assert all(u > 0 for u in res.usos.values())


def test_v030_reproducible():
    import pandas as pd

    df = pd.read_csv(Path(__file__).resolve().parents[1] / "docs/linea_base/v0.3.0_gdb_200k.csv")
    fila = df[(df.instancia == "gdb8") & (df.selector == "qlearning_ep") & (df.semilla == 1)].iloc[0]
    res = resolver(leer_dat(DATOS / "gdb8.dat"), "qlearning_ep", 1, Parametros.v030(presupuesto=200000))
    assert res.mejor.costo == fila.costo


@pytest.mark.parametrize("metodo", ["multiarranque", "memetico"])
def test_metodos_y_reinicio(metodo):
    inst = leer_dat(DATOS / "gdb8.dat")
    res = resolver(inst, "fijo", 0, Parametros(presupuesto=20000, metodo=metodo, reinicio_tras=20))
    verificar(inst, res.mejor)
    assert res.extra["metodo"] == metodo
