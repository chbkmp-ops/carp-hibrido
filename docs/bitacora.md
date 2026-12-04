# Bitácora de desarrollo

Registro de versiones del código, con sus decisiones de diseño y los resultados medidos. Cada versión deja sus datos crudos en `docs/linea_base/` para poder comparar antes y después de cada cambio.

---

## v0.1.0 — Línea base (3 de diciembre de 2026)

### Qué contiene

| Componente | Implementación |
|---|---|
| Instancias | gdb (23), val (34), egl (34) desde CARPData.jl, con cotas inferior y superior (BKS) |
| Representación | Tour gigante de arcos; cada tarea `t` tiene arcos `2t` (u→v) y `2t+1` (v→u) |
| Evaluación | `split` de Ulusoy con sentido óptimo de cada tarea dentro de cada vuelo (programación dinámica de dos estados) |
| Restricciones | Capacidad de demanda por vuelo; límite opcional de costo por vuelo (batería) |
| Metaheurística | Memético de estado estacionario (Lacomme et al., 2004): población sin costos duplicados, torneo binario, cruce OX, reemplazo en la peor mitad |
| Búsqueda local | Episodio de 8 decisiones por hijo, con probabilidad 0,5. Cada decisión aplica un operador que evalúa 10 movimientos al azar y acepta el mejor si mejora |
| Operadores | Inserción, intercambio, 2-opt y or-opt sobre el tour gigante (inversión disponible si se desactiva el sentido óptimo) |
| Selectores | Fijo (cíclico), aleatorio, ruleta adaptativa (probability matching, p_min = 0,05), Q-learning (α = 0,1, γ = 0,9, ε = 0,1) |
| Estado de Q-learning | 18 estados: fase del presupuesto (3) × tendencia de la recompensa en las últimas 10 decisiones (3) × diversidad de costos en la población (2) |
| Recompensa | r = (C_antes − C_después) / C_antes |
| Parada | Presupuesto de evaluaciones de `split`, igual para todas las variantes |
| Huertos | Generador con modelo energético de Zeng et al. (2019), viento (arcos asimétricos) y batería útil como límite por vuelo |
| Estadística | Friedman, Wilcoxon con corrección de Holm, A12 de Vargha y Delaney |

### Protocolo de la medición

- Presupuesto: 50 000 evaluaciones; población 30; parámetros por defecto de `Parametros`.
- Semillas 0, 1 y 2 por combinación de instancia y selector.
- Conjuntos: las 23 instancias gdb, y una muestra de val y egl: val1A, val4A, val10D, egl-e1-A y egl-s1-A.
- Entorno: espacio de trabajo en la nube, 2 vCPU x86_64, Python 3.13, 2 procesos en paralelo.
- Datos crudos: `docs/linea_base/v0.1.0_gdb.csv` (276 corridas) y `docs/linea_base/v0.1.0_val_egl.csv` (60 corridas).

### Resultados

**Calidad frente a la mejor solución conocida (gap medio, %)**

| Conjunto | Fijo | Aleatorio | Ruleta | Q-learning |
|---|---|---|---|---|
| gdb (23 instancias) | 2,59 | 2,54 | 2,37 | 2,49 |
| val/egl (5 instancias) | 8,08 | 7,84 | 7,73 | 8,01 |

- En gdb, el óptimo conocido se alcanzó en al menos una corrida en 13 de 23 instancias. Las peores fueron gdb9 (12,8 % de gap medio), gdb8 (7,0 %) y gdb11 (6,3 %).
- En val/egl, el gap medio por instancia va de 4,4 % a 14,3 %. La peor es val10D (13–14 %, 97 tareas).

**Comparación de selectores en gdb.** No hay diferencias significativas: Friedman da p = 0,85, y todas las comparaciones pareadas tienen p de Holm = 1,0 y efecto A12 despreciable. Es lo esperable con 3 semillas y un algoritmo base que todavía no explota bien la búsqueda local.

**Tiempo por corrida (50 000 evaluaciones)**

| Instancia | Tareas | Segundos |
|---|---|---|
| gdb (promedio) | 11–55 | 3,5 |
| egl-e1-A | 51 | 9,9 |
| val1A | 39 | 12,0 |
| egl-s1-A | 75 | 15,7 |
| val10D | 97 | 20,1 |
| val4A | 69 | 28,0 |

**Colab (versión gratuita, 2 núcleos).** Corrida de prueba con el notebook: instancias gdb, 4 selectores, 2 semillas y presupuesto 10 000, es decir 184 corridas, en unos 5 minutos (≈ 1,6 s por corrida con 2 procesos). La proyección para un experimento completo de gdb, con 30 semillas y presupuesto 50 000 (2 760 corridas), es de unas 6 horas; val y egl superan las 12 horas cada uno.

### Corridas en Colab (versión gratuita, 2 núcleos)

**E2 reducido en gdb** (`v0.1.0_colab_e2_gdb.csv`): 23 instancias × 4 selectores × 2 semillas, presupuesto 10 000, es decir 184 corridas en unos 6 minutos.

| | Fijo | Aleatorio | Ruleta | Q-learning |
|---|---|---|---|---|
| Gap medio (%) | 5,61 | 5,64 | 5,42 | 5,03 |
| Ranking promedio | 2,78 | 2,54 | 2,57 | 2,11 |

Q-learning obtiene el mejor ranking, pero la diferencia no es significativa: Friedman da p = 0,29, todas las comparaciones tienen p de Holm ≥ 0,59 y el efecto A12 es pequeño o despreciable. Con un presupuesto 5 veces menor, el gap medio sube de 2,5 % a 5,4 %, y el óptimo se alcanza solo en 5 de 23 instancias.

**E3 en el benchmark de huertos** (`v0.1.0_colab_e3_huertos.csv`): 48 instancias (10, 20 y 40 hileras; largo 100 y 200 m; regulares e irregulares; sin viento y con 4 m/s) × 4 selectores × 10 semillas, presupuesto 20 000. Son 1 920 corridas en unas 2 horas.

- **Selectores:** no se distinguen. Friedman da p = 0,12, A12 ≈ 0,50 en todos los pares, y la mayor diferencia entre los costos medios de dos selectores es de 0,075 %.
- **Frente al zigzag:** el memético ahorra en promedio solo 0,52 % de energía (entre 0 y 1,34 % según la instancia) y usa casi los mismos vuelos (3,7 frente a 3,9). El ahorro es mayor con viento (0,70 % frente a 0,34 %) y en huertos irregulares (0,85 % frente a 0,20 %).
- **Interpretación:** con el modelo actual, la energía de recorrer los pasillos a velocidad de captura domina el costo, porque es obligatoria e igual para cualquier ruta. Lo que la planificación puede optimizar, los traslados y el reparto en vuelos, es una fracción pequeña. Así el zigzag queda casi óptimo y el benchmark no discrimina entre métodos.

**Energía improductiva.** Al descomponer la energía de esas 48 instancias, la parte obligatoria (recorrer cada pasillo en su sentido más barato) representa en promedio el 95,5 % del total. Solo el 4,5 % depende de la ruta: traslados, regresos a la base y penalización por sentido contra el viento. Sobre esa parte, el memético reduce en promedio 11,5 % respecto del zigzag (mediana 10,1 %, máximo 40,0 %). Medida sobre la energía total, la mejora se diluye y queda en 0,5 %.

### Limitaciones identificadas

1. **Calidad insuficiente para el experimento E1.** El gap de 2–14 % está lejos del estado del arte, que llega al óptimo en casi todo gdb y a menos de 1 % en val y egl. Mientras sea así, las comparaciones de selectores (E2) no son concluyentes.
2. **Evaluación costosa.** Cada movimiento de búsqueda local reevalúa el tour completo con `split`, de costo O(n²) en el peor caso. Por eso el presupuesto efectivo de búsqueda es bajo.
3. **Búsqueda local muestreada y no exhaustiva.** Diez movimientos al azar por operador no garantizan llegar a un óptimo local.
4. **Rendimiento en Python puro.** Sin compilación, los experimentos completos no caben en una sesión de Colab.
5. **Benchmark de huertos poco discriminante.** Con todos los pasillos obligatorios y traslados baratos, el zigzag es casi óptimo (ahorro medio de 0,52 %). Hay que revisar el diseño de las instancias: inspección de un subconjunto de pasillos (por ejemplo, hileras con alerta), varias bases o puntos de despegue, baterías más ajustadas, traslados solo por cabeceras y vientos más fuertes.

### Cambios planificados para v0.2.0

1. Búsqueda local por rutas con evaluación incremental (delta): mover, intercambiar e invertir tareas dentro de cada vuelo y entre vuelos, calculando solo el cambio de costo.
2. Compilación de `split` con numba.
3. Reinicio parcial de la población cuando pierde diversidad.
4. Rediseño del benchmark de huertos para que discrimine entre métodos (limitación 5).

Criterio de éxito: con el mismo protocolo, reducir el gap en gdb por debajo de 1 % y en la muestra val/egl por debajo de 3 %, sin aumentar el tiempo por corrida.

---

## Supuestos de modelado acordados (3 de diciembre de 2026)

Sin datos de terreno todavía, se fijan estos supuestos de trabajo, que se revisarán cuando haya información de los huertos:

1. **Cobertura completa.** Todos los pasillos de cada cuartel deben recorrerse.
2. **Punto de partida fijo en una esquina** del huerto. No hay despegue móvil por ahora.
3. **Objetivo operativo:** cubrir la mayor cantidad de cuarteles por día, idealmente al menos los de un tipo de fruta.
4. **Visibilidad.** Las horas de luz solar adecuada para la captura limitan el tiempo útil de vuelo de cada día. Esto se modelará más adelante como ventanas de tiempo diarias.
5. **Métricas.** Además de la energía total, se reporta la energía improductiva (total menos la energía obligatoria de los pasillos), el número de vuelos y el tiempo de misión.

Parámetros pendientes de terreno: distancia de la base a cada cuartel, tiempo de cambio de batería, duración de las ventanas de luz útil y velocidad e intensidad típicas del viento.

Consecuencia para el modelo: el problema pasa de un cuartel aislado a un huerto con varios cuarteles. En un nivel se decide qué cuarteles cubrir en cada día (selección limitada por el tiempo útil); en el otro, la ruta completa dentro de cada cuartel (CARP con cobertura total). Esta estructura encaja con la arquitectura jerárquica del proyecto.
