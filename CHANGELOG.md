# Cambios

Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/). El detalle de diseño y los resultados de cada versión están en `docs/bitacora.md`.

## [Sin publicar]

### Cambiado
- Notebook, celda 5: se elige `CONJUNTO` (`gdb`, `val` o `egl`) y de ahí salen el patrón de instancias y el nombre del CSV (`e2_<conjunto>_v<versión>.csv`). Antes el nombre decía `e2_gdb` aunque se cambiaran las instancias, y `--reanudar` habría agregado otro conjunto al mismo archivo. Sin cambios en `carpmh`.

### Resultados (Colab, v0.4.1)
- E2 en gdb con los 5 selectores y 30 semillas (3 450 corridas): fijo 0,52 %, Q-learning ep 0,57 %, aleatorio 0,58 %, ruleta 0,58 %, Q-learning 0,61 %. Friedman p = 9·10⁻⁵; fijo supera con significancia a Q-learning, ruleta y Q-learning ep (Holm), con efectos despreciables. Resultados idénticos a los de v0.4.0 en las corridas comunes.

## [0.4.1] — 2026-12-07

### Corregido
- `--reanudar` mezclaba corridas de distintas versiones o presupuestos en un mismo CSV. Ahora solo reanuda archivos con la misma versión del código, configuración y presupuesto, y rechaza los anteriores a v0.4.1.

### Agregado
- Columna `presupuesto` en los CSV.
- El notebook incluye la versión en el nombre de los archivos de salida.

### Resultados (Colab, v0.4.0)
- Ablación con 30 semillas en gdb: el memético supera al multiarranque con significancia (p de Holm = 0,004).
- Con 30 semillas en gdb, el selector fijo es levemente mejor que Q-learning ep (0,52 % frente a 0,57 %, p = 0,006, efecto despreciable).

## [0.4.0] — 2026-12-04

### Agregado
- Variante multiarranque (`metodo="multiarranque"`, `--metodos`): ablación del componente evolutivo.
- Reinicio parcial de la población (`reinicio_tras`, `fraccion_reinicio`), desactivado por defecto.
- `scripts/sensibilidad.py`: análisis de sensibilidad variando un parámetro a la vez.
- Columna `metodo` en los CSV; `analizar.py` separa las variantes de multiarranque.
- `Parametros.v030()` y `--version v0.3.0`. Pruebas de reproducibilidad de v0.3.0 y de los métodos (19 en total).

### Cambiado
- Probabilidad de búsqueda local por hijo: de 1,0 a 0,5.

### Resultados
- gdb: gap medio de 0,62 % a 0,51 %; val/egl: de 2,23 % a 1,81 %.
- El memético nunca pierde frente al multiarranque, y gana en 35 de 36 campos con significancia: el componente evolutivo aporta.

## [0.3.1] — 2026-12-04

### Agregado
- `carpmh.__version__` con la versión del código.
- `correr_experimento.py` muestra la versión al iniciar y agrega a cada fila del CSV las columnas `version_codigo` y `configuracion` (actual, v0.2.0 o v0.1.0).
- El notebook de Colab muestra la versión y la etiqueta de git después de instalar.

## [0.3.0] — 2026-12-03

### Agregado
- Selector `qlearning_ep`: estado de episodio (fase × último vecindario × si mejoró), ε decreciente y valores Q iniciales optimistas.
- Opción `evitar_repetir` (activa por defecto): no se repite el vecindario recién aplicado. Vale para todos los selectores.
- `Parametros.v020()` y `--version {actual, v0.2.0, v0.1.0}` en `correr_experimento.py`.
- Pruebas de reproducibilidad de v0.2.0 y del nuevo selector (16 en total).

### Resultados
- Q-learning ep obtiene el mejor ranking en gdb, val/egl y campos. En los campos supera significativamente al selector fijo y al Q-learning original, aunque con efecto pequeño. Evitar la repetición corrige la mayor parte del mal desempeño del Q-learning original en v0.2.0.

## [0.2.0] — 2026-12-03

### Agregado
- Búsqueda local por rutas con evaluación incremental: reubicar, intercambiar, 2-opt y cruce de colas (`busqueda_rutas.py`).
- Generador de campos con varios cuarteles y base fija en una esquina (`generar_campo`).
- Métricas físicas desagregadas: energía obligatoria e improductiva, vuelos, tiempo de vuelo y de misión (`metricas`).
- `Parametros.v010()` y `--modo-bl tour` para reproducir la línea base v0.1.0.
- Pruebas de consistencia de la evaluación incremental, de campos y de reproducibilidad (14 en total).

### Cambiado
- Modo de búsqueda local por defecto: `rutas`. Parámetros por defecto: p_bl 1,0, 4 pasos y presupuesto 200 000.
- El presupuesto se mide en evaluaciones equivalentes de `split`.
- `generar_huertos.py` genera campos por defecto (`--tipo cuarteles` para el benchmark anterior).
- El notebook de Colab usa los campos y el nuevo presupuesto.

### Resultados
- gdb: gap medio de 2,50 % a 0,64 %; muestra val/egl: de 7,91 % a 2,44 %, con corridas más rápidas. Q-learning queda significativamente peor que los demás selectores (ver bitácora).

## [0.1.0] — 2026-12-03

### Agregado
- Lector de instancias CARP (gdb, val, egl) con cotas publicadas.
- Evaluación por tour gigante y `split` con sentido óptimo por vuelo.
- Algoritmo memético con selección de operadores intercambiable: fijo, aleatorio, ruleta y Q-learning.
- Operadores de búsqueda local: inserción, intercambio, 2-opt, or-opt e inversión.
- Generador de huertos en hilera con modelo energético de Zeng et al. (2019) y viento.
- Scripts de experimento (con `--reanudar`), análisis estadístico y comparación en huertos.
- Notebook de Colab con resultados en Google Drive.
- Línea base medida en `docs/linea_base/`.
