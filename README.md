# carp-hibrido

Base de código para probar metaheurísticas híbridas con aprendizaje por refuerzo en el **Capacitated Arc Routing Problem (CARP)**. Corresponde a la capa global del proyecto de tesis (OE1, OE2 y experimentos E1–E3).

## Instalación

```bash
cd carp-hibrido
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"      # numpy, scipy, pandas y pytest
pip install matplotlib       # opcional, para las figuras de huertos
pytest -q                    # 9 pruebas
```

## Colab

Abre `notebooks/carp_colab.ipynb` en Colab (*Archivo → Abrir cuaderno → GitHub*, busca `chbkmp-ops/carp-hibrido`). El notebook clona el repositorio, instala, corre las pruebas y guarda los CSV en `MyDrive/carp-hibrido/resultados`. Con `--reanudar`, si la sesión se corta, retoma sin repetir corridas. Basta un entorno con CPU.

## Estructura

```
carpmh/
  instancia.py    Instancia CARP, lector .dat, caminos mínimos (Floyd-Warshall)
  solucion.py     Tour gigante + split (Ulusoy), con sentido óptimo por vuelo; verificación
  operadores.py   Búsqueda local: inserción, intercambio, 2-opt, or-opt, inversión
  selectores.py   Selección de operadores: fijo, aleatorio, ruleta, Q-learning
  memetico.py     Algoritmo memético (Lacomme et al., 2004) con selector intercambiable
  huerto.py       Generador de huertos en hilera con modelo energético de Zeng (2019)
  estadistica.py  Friedman, Wilcoxon + Holm, A12 de Vargha-Delaney
scripts/
  correr_experimento.py   Corre selectores x instancias x semillas -> CSV
  analizar.py             Resumen y pruebas estadísticas de un CSV
  generar_huertos.py      Benchmark de huertos (JSON)
  comparar_huerto.py      Zigzag frente al memético en un huerto, con figuras
notebooks/carp_colab.ipynb  Flujo completo en Colab, con resultados en Drive
datos/instancias/         gdb (23), val (34) y egl (34) con sus cotas
tests/
```

## Uso rápido

```bash
# Una instancia
python -c "from carpmh import *; i=leer_dat('datos/instancias/gdb1.dat'); r=resolver(i,'qlearning',0); print(r.mejor.costo, i.mejor_conocida)"

# Ablación de selectores (E2), 30 semillas, igual presupuesto
python scripts/correr_experimento.py --instancias "datos/instancias/gdb*.dat" \
    --semillas 30 --presupuesto 50000 --salida resultados/e2_gdb.csv --procesos 4
python scripts/analizar.py resultados/e2_gdb.csv

# Huertos (E3)
python scripts/generar_huertos.py --salida datos/huertos
python scripts/correr_experimento.py --instancias "datos/huertos/*.json" \
    --salida resultados/e3_huertos.csv --procesos 4
python scripts/analizar.py resultados/e3_huertos.csv --metrica costo
python scripts/comparar_huerto.py --hileras 20 --largo 150 --viento 0 4 --irregularidad 0.3
```

## Decisiones de diseño

- **Codificación.** Cada tarea `t` tiene dos arcos: `2t` (u→v) y `2t+1` (v→u). Una solución es un tour gigante de arcos; `split` lo divide de forma óptima en vuelos. Por defecto, `split` también elige el mejor sentido de cada tarea dentro de cada vuelo (`orientacion_optima=True`). Con `False`, el sentido viene del tour y conviene agregar el operador `inversion`.
- **Restricciones.** `capacidad` limita la demanda por vuelo (benchmarks clásicos). `costo_max_ruta` limita el costo total de cada vuelo, incluidos los traslados: es la batería en los huertos.
- **Costos asimétricos.** En los huertos, el costo de cada arco es su energía en Wh, según la velocidad relativa al aire. Con viento, cada sentido cuesta distinto.
- **Igual presupuesto.** Todas las variantes se detienen al mismo número de evaluaciones de `split`. Así se compara la selección de operadores sin ventaja de tiempo.
- **Selector y recompensa.** En cada episodio de búsqueda local, el selector elige un operador por paso y recibe `r = (C_antes − C_después) / C_antes`. El estado de Q-learning tiene 18 valores: fase del presupuesto (3) × tendencia de mejora reciente (3) × diversidad de la población (2).
- **Verificación.** Cada corrida verifica la factibilidad y recalcula el costo de forma independiente (`verificar`).

## Estado actual

Es una base funcional, todavía no competitiva con el estado del arte. En la línea base v0.1.0 (50 000 evaluaciones, 3 semillas), el gap medio frente a la BKS es de 2,5 % en gdb y de 8 % en una muestra de val y egl. Los detalles están en `docs/bitacora.md`. Para validar E1, los siguientes pasos son:

1. Búsqueda local por rutas con evaluación incremental (delta), en vez de reevaluar el tour completo con `split`. Es la mayor ganancia esperada.
2. Acelerar `split` (numba) para aumentar el presupuesto efectivo.
3. Reinicios parciales cuando la población pierde diversidad.

En los huertos, la energía de captura domina el costo y el zigzag ya es casi óptimo con pocos vuelos. Las diferencias deberían aparecer con más pasillos, viento, huertos irregulares y restricciones de batería más ajustadas: eso es lo que debe explorar E3.

## Bitácora

Las decisiones de diseño, los resultados de cada versión y los cambios planificados están en [`docs/bitacora.md`](docs/bitacora.md); el resumen de versiones, en [`CHANGELOG.md`](CHANGELOG.md).

## Créditos de datos

Las instancias provienen de [CARPData.jl](https://github.com/rafaelmartinelli/CARPData.jl) (R. Martinelli, licencia MIT; ver `datos/instancias/LICENSE_CARPData`). Formato: vértices, aristas, `u v costo demanda` por arista, vehículos, capacidad, cota inferior y cota superior (BKS). El depósito es el vértice 0.
