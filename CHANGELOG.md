# Cambios

Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/). El detalle de diseño y los resultados de cada versión están en `docs/bitacora.md`.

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
