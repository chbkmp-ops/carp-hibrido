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

---

## v0.2.0 — Búsqueda local por rutas y campos con varios cuarteles (3 de diciembre de 2026)

### Cambios

| Componente | v0.1.0 | v0.2.0 |
|---|---|---|
| Búsqueda local | Operadores muestreados sobre el tour gigante; cada movimiento reevalúa con `split` | Descenso de primera mejora sobre las rutas, con evaluación incremental (delta) (`busqueda_rutas.py`) |
| Vecindarios | Inserción, intercambio, 2-opt y or-opt sobre el tour | Reubicar, intercambiar, 2-opt dentro de una ruta y cruce de colas entre rutas (2-opt*); todos prueban ambos sentidos |
| Medición del presupuesto | Llamadas a `split` | Evaluaciones equivalentes de `split`: cada `split` cuenta n unidades y cada movimiento evaluado, 1 |
| Parámetros por defecto | p_bl 0,5; 8 pasos; presupuesto 50 000 | p_bl 1,0; 4 pasos (cada paso es un descenso completo); presupuesto 200 000 |
| Benchmark agrícola | Un cuartel por instancia | Campos de 2, 4 y 6 cuarteles separados por caminos, con base fija en una esquina (`generar_campo`) |
| Métricas | Energía total | Energía total, obligatoria e improductiva; vuelos; tiempo de vuelo y de misión, con cambio de batería de 180 s (`metricas`) |

**Decisión sobre numba.** El perfil de una corrida en val10D muestra que `split` consume menos del 3 % del tiempo; el resto está en los bucles de la búsqueda local. Compilar `split` no daría ganancia, así que se descartó. En su lugar se optimizaron los bucles de `busqueda_rutas.py`: vértices precalculados por ruta y conteo de trabajo por lotes, con un 25–30 % menos de tiempo y las mismas soluciones.

**Reproducibilidad de v0.1.0.** `Parametros.v010()`, o `--modo-bl tour` en `correr_experimento.py`, reproduce exactamente la configuración anterior. Se verificó contra el CSV de la línea base: mismos costos con las mismas semillas.

### Protocolo

El mismo de v0.1.0: 4 selectores, semillas 0–2, las 23 instancias gdb y la muestra val1A, val4A, val10D, egl-e1-A y egl-s1-A, en la misma máquina con 2 procesos. Se midió con 50 000 evaluaciones (igual presupuesto que v0.1.0) y con 200 000 (nuevo valor por defecto). Datos crudos: `v0.2.0_gdb_50k.csv`, `v0.2.0_gdb_200k.csv`, `v0.2.0_val_egl_50k.csv` y `v0.2.0_val_egl_200k.csv`.

### Resultados en benchmarks CARP

| Versión | Presupuesto | Gap medio gdb | Óptimo alcanzado en gdb | Gap medio val/egl | Segundos por corrida (gdb / val-egl) |
|---|---|---|---|---|---|
| v0.1.0 | 50 000 | 2,50 % | 13 de 23 | 7,91 % | 3,5 / 17,2 |
| v0.2.0 | 50 000 | 1,08 % | 17 de 23 | 5,04 % | 0,5 / 1,4 |
| v0.2.0 | 200 000 | **0,64 %** | 17 de 23 | **2,44 %** | 2,0 / 5,7 |

Gap medio por instancia en val/egl con 200 000: val1A 0,00 %; egl-e1-A 1,00 %; val4A 1,58 %; egl-s1-A 3,70 %; val10D 5,94 %. Los mejores valores fueron 0,0 %, 0,0 %, 0,5 %, 1,2 % y 3,6 %, respectivamente.

**Criterio de éxito definido en v0.1.0:** gap menor a 1 % en gdb y a 3 % en val/egl, sin aumentar el tiempo. Se cumple con 200 000 evaluaciones (0,64 % y 2,44 %), y además cada corrida es entre 1,7 y 3 veces más rápida que en v0.1.0. Con 50 000 se queda cerca (1,08 % y 5,04 %), pero entre 7 y 12 veces más rápida.

### Comparación de selectores: Q-learning queda último

| Conjunto | Fijo | Aleatorio | Ruleta | Q-learning | Friedman |
|---|---|---|---|---|---|
| gdb, 50 000 (ranking) | 2,09 | 2,41 | 2,46 | 3,04 | p = 0,004 |
| gdb, 200 000 (ranking) | 2,37 | 2,26 | 2,26 | 3,11 | p = 0,001 |
| gdb, 200 000 (gap medio) | 0,56 % | 0,57 % | 0,60 % | 0,84 % | |
| val/egl, 200 000 (gap medio) | 2,35 % | 1,98 % | 2,36 % | 3,09 % | p = 0,10 |

Con la búsqueda local por rutas, las diferencias entre selectores pasan a ser significativas, y **Q-learning es el peor**. El uso de operadores explica por qué. En gdb con 200 000, Q-learning eligió *reubicar* el 62 % de las veces, *intercambiar* el 22 %, *cruce de colas* el 12 % y *2-opt* el 4 %. La ruleta repartió 35/27/22/16 % y el selector fijo, 25 % cada uno.

Interpretación (hipótesis a verificar en v0.3.0):

1. **Asignación de crédito sesgada.** El primer descenso de cada episodio parte de una solución sin optimizar y casi siempre logra una gran mejora; los siguientes parten de un óptimo local y mejoran poco. El agente aprende que el operador que suele ir primero, *reubicar*, es el mejor, cuando su mérito se debe en gran parte a la posición.
2. **Explotación excesiva.** Con ε = 0,1, el agente casi no prueba los demás vecindarios. En cambio, la combinación de vecindarios distintos es justamente lo que hace fuerte a un descenso de vecindario variable, y el selector fijo la aplica de forma sistemática.
3. **Estado poco informativo.** El estado (fase, tendencia y diversidad) no incluye qué vecindarios ya se aplicaron en el episodio. El agente no puede aprender que, después de *reubicar*, conviene otro operador.

Esto no refuta la hipótesis H1, pero muestra que el diseño ingenuo de Q-learning no basta: el MDP debe considerar la secuencia de vecindarios dentro del episodio.

### Resultados en campos con varios cuarteles

36 campos de 2, 4 y 6 cuarteles; regulares e irregulares; sin viento, con viento de 4 m/s a lo largo de las hileras (vy) y con viento de 6 m/s transversal (vx). Se usaron 4 selectores, 3 semillas y presupuesto 100 000 (1,7 s por corrida). Datos: `v0.2.0_campos.csv`, y el zigzag de referencia en `v0.2.0_campos_zigzag.csv`.

| Reducción frente al zigzag (media de selectores y semillas) | Media | Mínimo | Máximo |
|---|---|---|---|
| Energía improductiva | 20,0 % | 0,0 % | 36,7 % |
| Energía total | 1,2 % | 0,0 % | 2,5 % |
| Tiempo de misión | 2,2 % | 0,0 % | 4,7 % |
| Vuelos (diferencia absoluta) | 0,65 | −0,42 | 2,0 |

- La energía improductiva representa entre el 2 % y el 11 % del total con el zigzag (media de 5,9 %), frente a un 4,5 % en los cuarteles aislados de v0.1.0.
- La reducción crece con el número de cuarteles: 11 % con 2, 26 % con 4 y 23 % con 6. También es mayor con viento transversal (25 %) que sin viento (20 %) o con viento longitudinal (14 %).
- Entre selectores (métrica: energía improductiva), Friedman da p = 2·10⁻¹⁰, con ranking fijo 1,96, ruleta 2,06, aleatorio 2,28 y Q-learning 3,71. Es el mismo patrón que en los benchmarks.

Con varios cuarteles, el benchmark agrícola sí distingue entre métodos, y la medición sobre la energía improductiva hace visible el aporte de la planificación.

### Tiempo estimado en Colab (v0.2.0)

Con presupuesto 200 000, un experimento completo de gdb con 30 semillas (2 760 corridas) toma del orden de 45 a 60 minutos con 2 núcleos, frente a unas 6 horas con v0.1.0 a 50 000.

### Pendientes para v0.3.0

1. **Rediseñar el MDP de Q-learning:** incluir en el estado qué vecindarios se aplicaron en el episodio o el último operador usado; recompensar la mejora relativa al costo de entrada del episodio; usar ε decreciente; o redefinir la acción como el orden de los vecindarios. La comparación de referencia es el selector fijo, que funciona como un descenso de vecindario variable.
2. Mejorar las instancias más difíciles (val10D y egl-s1-A): reinicios parciales o una perturbación cuando la población pierde diversidad.
3. Ventanas de luz diarias en los campos: elegir qué cuarteles cubrir cada día.

---

## v0.3.0 — Rediseño del MDP de Q-learning (3 de diciembre de 2026)

### Cambios

1. **Nuevo selector `qlearning_ep`**, en `selectores.py`. Se conserva `qlearning` para poder reproducir las versiones anteriores.
   - **Estado de episodio (30 estados):** fase del presupuesto (3) × último vecindario aplicado en el episodio (4 + ninguno) × si ese vecindario mejoró (2). Así el agente separa el mérito de un vecindario del efecto de su posición en el episodio.
   - **Exploración decreciente:** ε baja linealmente de 0,3 a 0,02 a lo largo del presupuesto.
   - **Valores Q iniciales optimistas (0,05):** obligan a probar todos los vecindarios en cada estado antes de explotar.
   - **Factor de descuento γ = 0,5:** el episodio es corto (4 decisiones), así que pesa menos el futuro lejano.
2. **No repetir el vecindario recién aplicado** (`evitar_repetir`, activo por defecto). Después de un descenso, el vecindario usado está en su óptimo local, y aplicarlo otra vez no puede mejorar. Se aplica a **todos** los selectores por igual, para mantener la ablación justa. Los selectores reciben la lista de operadores permitidos en `elegir(estado, permitidas)`.
3. **Reproducibilidad.** `Parametros.v020()`, o `--version v0.2.0`, reproduce v0.2.0. Se verificó en una prueba automática contra el CSV de esa versión. `--version v0.1.0` reproduce la línea base original.

### Protocolo

El mismo que en v0.2.0: semillas 0–2, presupuesto 200 000 en gdb y en la muestra val/egl, y 100 000 en los 36 campos. Ahora con 5 selectores. Datos: `v0.3.0_gdb_200k.csv`, `v0.3.0_val_egl_200k.csv` y `v0.3.0_campos.csv`.

### Resultados

**gdb (23 instancias)**

| | Fijo | Aleatorio | Ruleta | Q-learning | Q-learning ep |
|---|---|---|---|---|---|
| Gap medio | 0,56 % | 0,70 % | 0,67 % | 0,64 % | **0,56 %** |
| Ranking promedio | 2,98 | 3,26 | 3,07 | 3,00 | **2,70** |

Friedman p = 0,47, sin diferencias significativas. El óptimo conocido se alcanza en 19 de 23 instancias (17 en v0.2.0).

**Muestra val/egl (5 instancias)**

| | Fijo | Aleatorio | Ruleta | Q-learning | Q-learning ep |
|---|---|---|---|---|---|
| Gap medio | 2,35 % | 2,26 % | 2,21 % | 2,19 % | **2,11 %** |
| Ranking promedio | 2,60 | 3,30 | 3,50 | 3,10 | **2,50** |

Friedman p = 0,68 (solo 5 instancias). Gap medio global de 2,23 %, frente a 2,44 % en v0.2.0.

**Campos con varios cuarteles (36 instancias, métrica: energía improductiva)**

| | Fijo | Aleatorio | Ruleta | Q-learning | Q-learning ep |
|---|---|---|---|---|---|
| Ranking promedio | 3,28 | 2,51 | 2,83 | 3,89 | **2,49** |
| Reducción frente al zigzag | 20,3 % | 20,5 % | 20,5 % | 20,0 % | **20,7 %** |

Friedman p = 1·10⁻⁴. Q-learning ep supera con significancia al selector fijo (p de Holm = 0,04) y al Q-learning original (p de Holm = 0,0006), pero no al aleatorio ni a la ruleta. El tamaño del efecto A12 es despreciable en todos los pares (0,49–0,50): las diferencias son consistentes entre instancias, pero pequeñas en magnitud.

**Uso de vecindarios en gdb.** Q-learning original: reubicar 40 %, intercambiar 28 %, cruce de colas 21 %, 2-opt 12 % (en v0.2.0 eran 62/22/12/4 %). Q-learning ep: 35/29/22/13 %.

### Interpretación

1. **El problema de v0.2.0 era sobre todo la repetición.** Solo con prohibir repetir el vecindario recién aplicado, el Q-learning original pasa de 0,84 % a 0,64 % de gap en gdb y deja de ser significativamente peor. Volver a aplicar un vecindario que ya está en su óptimo local gastaba una decisión sin posibilidad de mejora, y el agente original lo hacía a menudo.
2. **El estado de episodio sí ayuda, aunque poco.** Q-learning ep obtiene el mejor ranking en los tres conjuntos, y en los campos la diferencia es significativa frente al selector fijo y al Q-learning original. El efecto es pequeño en magnitud (unas décimas de punto porcentual de energía improductiva).
3. **Con 3 semillas no se puede concluir sobre H1.** Las diferencias entre selectores son del mismo orden que la variabilidad entre semillas. El experimento E2 formal requiere 30 semillas y el conjunto completo de benchmarks.

### Pendientes para v0.4.0

1. Correr E2 formal: 30 semillas, gdb, val y egl completos, con los 5 selectores. Con v0.3.0 son unas 2 760 corridas en gdb (menos de 1 hora en Colab) y unas 4 000 en cada uno de val y egl.
2. Estudio de sensibilidad de Q-learning ep (α, γ, ε, valor inicial de Q y número de pasos por episodio), para separar el efecto del diseño del efecto de los parámetros.
3. Mejorar las instancias más difíciles (val10D: 5,4 %; egl-s1-A: 3,7 %) con reinicios o perturbación de la población.
4. Ventanas de luz diarias en los campos.
5. **Ablación del componente evolutivo.** Agregar una variante sin cruce ni población: búsqueda local con reinicios desde soluciones aleatorias (multiarranque), con los mismos vecindarios, selectores y presupuesto. Sirve para responder si la metaheurística aporta por sí misma o si el desempeño se debe solo a la búsqueda local. Si el memético completo supera al multiarranque con significancia, queda justificado el uso de la metaheurística anfitriona; si no, hay que reconsiderar su papel en la arquitectura.
