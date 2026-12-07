# carp-hibrido

Base de código para probar metaheurísticas híbridas con aprendizaje por refuerzo en el **Capacitated Arc Routing Problem (CARP)**. Corresponde a la capa global del proyecto de tesis (OE1, OE2 y experimentos E1–E3).

## Instalación

```bash
cd carp-hibrido
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"      # numpy, scipy, pandas y pytest
pip install matplotlib       # opcional, para las figuras de huertos
pytest -q                    # 19 pruebas
```

## Colab

Abre `notebooks/carp_colab.ipynb` en Colab (*Archivo → Abrir cuaderno → GitHub*, busca `chbkmp-ops/carp-hibrido`). El notebook clona el repositorio, instala, corre las pruebas y guarda los CSV en `MyDrive/carp-hibrido/resultados`. Con `--reanudar`, si la sesión se corta, retoma sin repetir corridas. Basta un entorno con CPU.

## Cómo saber qué versión tengo

- **En el Mac o en Colab, dentro de la carpeta:** `git describe --tags`. Muestra la última etiqueta, por ejemplo `v0.3.1`. Si muestra algo como `v0.3.1-2-gabc1234`, hay 2 commits posteriores a esa versión.
- **Desde Python:** `import carpmh; print(carpmh.__version__)`.
- **En los resultados:** cada fila del CSV trae `version_codigo` (versión del código) y `configuracion` (si se usó la configuración actual o la de una versión anterior). Los CSV generados antes de v0.3.1 no tienen estas columnas; su versión está en el nombre del archivo (`docs/linea_base/`).
- **En GitHub:** pestaña *Tags* del repositorio.

## Estructura

```
carpmh/
  instancia.py    Instancia CARP, lector .dat, caminos mínimos (Floyd-Warshall)
  solucion.py     Tour gigante + split (Ulusoy), con sentido óptimo por vuelo; verificación
  busqueda_rutas.py  Búsqueda local por rutas con evaluación incremental (v0.2.0)
  operadores.py   Búsqueda local sobre el tour gigante (modo v0.1.0)
  selectores.py   Selección de operadores: fijo, aleatorio, ruleta, Q-learning, Q-learning ep
  memetico.py     Algoritmo memético (Lacomme et al., 2004) con selector intercambiable
  huerto.py       Huertos y campos con varios cuarteles, modelo energético de Zeng (2019), métricas
  estadistica.py  Friedman, Wilcoxon + Holm, A12 de Vargha-Delaney
scripts/
  correr_experimento.py   Corre métodos x selectores x instancias x semillas -> CSV
  sensibilidad.py         Sensibilidad de los parámetros de un selector (uno a la vez)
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
    --semillas 30 --presupuesto 200000 --salida resultados/e2_gdb.csv --procesos 4
python scripts/analizar.py resultados/e2_gdb.csv

# Campos con varios cuarteles (E3)
python scripts/generar_huertos.py --salida datos/campos
python scripts/correr_experimento.py --instancias "datos/campos/*.json" --presupuesto 100000 \
    --salida resultados/e3_campos.csv --procesos 4
python scripts/analizar.py resultados/e3_campos.csv --metrica energia_improductiva
python scripts/comparar_huerto.py --cuarteles 4 --viento 0 4 --irregularidad 0.3

# Ablación del componente evolutivo (memético frente a multiarranque)
python scripts/correr_experimento.py --instancias "datos/instancias/gdb*.dat" --metodos memetico multiarranque \
    --selectores fijo qlearning_ep --semillas 30 --salida resultados/ablacion_gdb.csv --procesos 4

# Sensibilidad de los parámetros de qlearning_ep
python scripts/sensibilidad.py --instancias datos/instancias/gdb20.dat datos/instancias/egl-e1-A.dat \
    --semillas 10 --salida resultados/sensibilidad.csv --procesos 4

# Reproducir versiones anteriores
python scripts/correr_experimento.py --instancias "datos/instancias/gdb*.dat" --version v0.1.0 \
    --presupuesto 50000 --semillas 3 --salida resultados/v010_gdb.csv
python scripts/correr_experimento.py --instancias "datos/instancias/gdb*.dat" --version v0.2.0 \
    --presupuesto 200000 --semillas 3 --salida resultados/v020_gdb.csv
python scripts/correr_experimento.py --instancias "datos/instancias/gdb*.dat" --version v0.3.0 \
    --presupuesto 200000 --semillas 3 --salida resultados/v030_gdb.csv
```

## Decisiones de diseño

- **Codificación.** Cada tarea `t` tiene dos arcos: `2t` (u→v) y `2t+1` (v→u). Una solución es un tour gigante de arcos; `split` lo divide de forma óptima en vuelos. Por defecto, `split` también elige el mejor sentido de cada tarea dentro de cada vuelo (`orientacion_optima=True`). Con `False`, el sentido viene del tour y conviene agregar el operador `inversion`.
- **Restricciones.** `capacidad` limita la demanda por vuelo (benchmarks clásicos). `costo_max_ruta` limita el costo total de cada vuelo, incluidos los traslados: es la batería en los huertos.
- **Costos asimétricos.** En los huertos, el costo de cada arco es su energía en Wh, según la velocidad relativa al aire. Con viento, cada sentido cuesta distinto.
- **Igual presupuesto.** Todas las variantes se detienen con el mismo trabajo computacional, medido en evaluaciones equivalentes de `split`: cada `split` cuenta n unidades y cada movimiento de búsqueda local evaluado, 1.
- **Selector y recompensa.** En cada episodio de búsqueda local, el selector elige un vecindario por paso, que se aplica hasta su óptimo local, y recibe `r = (C_antes − C_después) / C_antes`. El estado de `qlearning` tiene 18 valores: fase del presupuesto (3) × tendencia de mejora reciente (3) × diversidad de la población (2). El de `qlearning_ep` tiene 30: fase (3) × último vecindario del episodio (5) × si mejoró (2). Desde v0.3.0 no se repite el vecindario recién aplicado, con cualquier selector.
- **Verificación.** Cada corrida verifica la factibilidad y recalcula el costo de forma independiente (`verificar`).

## Estado actual (v0.4.1)

Con 200 000 evaluaciones, el gap medio frente a la BKS es de 0,5 % en gdb (óptimo en 19 de 23 instancias) y de 1,8 % en una muestra de val y egl. En campos con varios cuarteles, el memético reduce cerca del 20 % de la energía improductiva respecto del zigzag. Con 30 semillas en gdb, el memético supera con significancia a un multiarranque con la misma búsqueda local: el componente evolutivo aporta. Entre selectores, `qlearning_ep` es el mejor en los campos, pero en gdb un selector fijo es levemente mejor (diferencia despreciable). El E2 completo con los 5 selectores está pendiente. Detalles en `docs/bitacora.md`.

## Bitácora

Las decisiones de diseño, los resultados de cada versión y los cambios planificados están en [`docs/bitacora.md`](docs/bitacora.md); el resumen de versiones, en [`CHANGELOG.md`](CHANGELOG.md). Las referencias del algoritmo, con notas sobre dónde se usa cada una en el código, están en [`docs/referencias.bib`](docs/referencias.bib).

## Créditos de datos

Las instancias provienen de [CARPData.jl](https://github.com/rafaelmartinelli/CARPData.jl) (R. Martinelli, licencia MIT; ver `datos/instancias/LICENSE_CARPData`). Formato: vértices, aristas, `u v costo demanda` por arista, vehículos, capacidad, cota inferior y cota superior (BKS). El depósito es el vértice 0.
