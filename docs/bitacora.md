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

---

## v0.4.0 — Ablación evolutiva, reparto del presupuesto y sensibilidad (4 de diciembre de 2026)

### Cambios

1. **Variante multiarranque** (`Parametros.metodo = "multiarranque"`, o `--metodos multiarranque` en `correr_experimento.py`). No usa población ni cruce: cada iteración parte de un tour aleatorio y aplica un episodio de búsqueda local, con el mismo selector, los mismos vecindarios y el mismo presupuesto. Es la ablación del componente evolutivo.
2. **Reinicio parcial de la población** (`reinicio_tras`, `fraccion_reinicio`). Queda implementado pero **desactivado por defecto**; ver el diagnóstico más abajo.
3. **Probabilidad de búsqueda local por hijo: de 1,0 a 0,5** (nuevo valor por defecto, igual para todos los selectores).
4. **Script `sensibilidad.py`:** varía un parámetro a la vez alrededor de la configuración base de un selector.
5. `analizar.py` distingue las variantes de multiarranque (`multiarranque-<selector>`), y el CSV incluye la columna `metodo`.
6. `Parametros.v030()` y `--version v0.3.0` reproducen v0.3.0. Se verificó en una prueba automática.

### Diagnóstico: pocos hijos por corrida

Con 200 000 evaluaciones y búsqueda local en todos los hijos, el memético generaba solo 761 hijos en gdb8 y 236 en val10D. Con una población de 30, eso equivale a muy pocas generaciones de evolución. Con 1 000 000 de evaluaciones, val10D bajaba de 5,3 % a 2,3 %, así que el algoritmo estaba limitado por cómo se reparte el presupuesto.

- **Reinicio parcial:** en 6 instancias difíciles (2 semillas), con umbrales de 100, 300 y 1 000 hijos sin mejora, casi no se activó y no cambió el gap (2,92–2,98 %, frente a 2,92 % sin reinicio). Se dejó desactivado.
- **Reparto del presupuesto** (6 instancias difíciles: gdb8, gdb9, gdb13, val4A, val10D, egl-s1-A; 3 semillas; Q-learning ep):

| Configuración | Gap medio |
|---|---|
| p_bl 0,5; 4 pasos; población 30 | **2,22 %** |
| p_bl 1,0; 4 pasos; población 15 | 2,26 % |
| p_bl 0,7; 4 pasos; población 20 | 2,37 % |
| p_bl 0,5; 4 pasos; población 15 | 2,40 % |
| p_bl 0,3; 4 pasos; población 30 | 2,63 % |
| p_bl 1,0; 4 pasos; población 30 (v0.3.0) | 2,78 % |
| p_bl 1,0; 2 pasos; población 30 | 2,81 % |
| p_bl 0,3; 2 pasos; población 30 | 3,10 % |

Se eligió p_bl = 0,5. **Advertencia:** la calibración se hizo sobre 6 instancias que también forman parte de la evaluación, con un solo selector. Puede haber un sesgo optimista leve en esas instancias. El parámetro se aplica igual a todos los selectores, así que no favorece a ninguno en la ablación.

### Resultados (protocolo habitual: 3 semillas; 200 000 evaluaciones en benchmarks y 100 000 en campos)

**Algoritmo base**

| Conjunto | v0.3.0 | v0.4.0 |
|---|---|---|
| gdb, gap medio (5 selectores) | 0,62 % | **0,51 %** |
| val/egl, gap medio | 2,23 % | **1,81 %** |
| Óptimo alcanzado en gdb | 19 de 23 | 19 de 23 |

Gap medio por instancia en val/egl: val1A 0,00 %; egl-e1-A 0,30 %; val4A 0,87 %; egl-s1-A 2,88 %; val10D 5,02 %.

**Selectores**

| Conjunto | Fijo | Aleatorio | Ruleta | Q-learning | Q-learning ep | Friedman |
|---|---|---|---|---|---|---|
| gdb, gap medio | **0,49 %** | 0,49 % | 0,54 % | 0,55 % | 0,51 % | p = 0,80 |
| val/egl, gap medio | 1,99 % | 1,71 % | 1,84 % | 2,02 % | **1,51 %** | p = 0,46 |
| Campos, ranking (energía improductiva) | 3,14 | 2,68 | 2,69 | 4,00 | **2,49** | p = 6·10⁻⁵ |

En los campos, Q-learning ep obtiene otra vez el mejor ranking. Supera con significancia al Q-learning original (p de Holm = 0,006), pero ya no al selector fijo (p de Holm = 0,34). En gdb y val/egl no hay diferencias significativas entre selectores.

**Ablación del componente evolutivo (memético frente a multiarranque, mismo selector)**

Comparaciones planificadas: dos por conjunto, una por selector, con corrección de Holm sobre esas dos.

| Conjunto | Selector | Memético | Multiarranque | Instancias donde gana el memético | p (Holm) |
|---|---|---|---|---|---|
| gdb (gap) | Fijo | 0,49 % | 0,95 % | 6 de 23 (16 empates) | 0,063 |
| gdb (gap) | Q-learning ep | 0,51 % | 0,86 % | 7 de 23 (15 empates) | 0,050 |
| val/egl (gap) | Fijo | 1,99 % | 6,44 % | 4 de 5 (1 empate) | 0,25 |
| val/egl (gap) | Q-learning ep | 1,51 % | 5,56 % | 4 de 5 (1 empate) | 0,25 |
| Campos (Wh improductivos) | Fijo | 19,57 | 20,24 | 35 de 36 (1 empate) | < 10⁻⁶ |
| Campos (Wh improductivos) | Q-learning ep | 19,49 | 19,84 | 35 de 36 (1 empate) | < 10⁻⁶ |

**El memético nunca pierde frente al multiarranque.** En las instancias grandes la diferencia es amplia: en val/egl, el multiarranque triplica el gap. En los campos gana en 35 de 36 instancias, con significancia. En gdb muchas instancias empatan porque ambos llegan al óptimo, y la significancia queda en el límite (p de Holm = 0,05–0,06). Con 5 instancias, val/egl no puede alcanzar significancia con Wilcoxon: el mínimo posible es p = 0,0625. Conclusión: **el componente evolutivo aporta por sí mismo**, sobre todo a medida que crece el tamaño de la instancia. Su uso como metaheurística anfitriona queda justificado.

### Sensibilidad de Q-learning ep

Instancias no usadas en la calibración y con margen de mejora: gdb20, gdb22, gdb23 y egl-e1-A. Se usaron 3 semillas y se varió un parámetro a la vez alrededor de la base (α 0,1; γ 0,5; ε 0,3; Q inicial 0,05; 4 pasos). Datos: `v0.4.0_sensibilidad.csv`.

| Configuración | Gap medio |
|---|---|
| **Base** | **0,74 %** |
| Q inicial 0,0 | 0,80 % |
| Q inicial 0,2 | 0,91 % |
| α 0,02 | 0,91 % |
| α 0,3 | 0,95 % |
| ε 0,1 / γ 0,9 / ε 0,6 | 1,02 % |
| 2 pasos | 1,09 % |
| γ 0,0 | 1,15 % |
| 8 pasos | 1,26 % |

La configuración base es la mejor de las probadas. Lo que más empeora el desempeño es cambiar el número de pasos por episodio y eliminar el descuento (γ = 0, que convierte al agente en un bandido sin visión de secuencia). Esto último apoya el diseño por episodio. Sin embargo, la medición tiene poca resolución: en estas instancias casi todas las configuraciones terminan en los mismos pocos óptimos locales, y por eso ε 0,1 y γ 0,9 dan exactamente los mismos costos. Para afirmar la sensibilidad se necesitan más semillas e instancias.

### Pendientes para v0.5.0

1. **E2 formal en Colab:** 30 semillas, gdb, val y egl completos, 5 selectores y multiarranque con fijo y Q-learning ep.
2. Calibrar p_bl en instancias distintas de las de evaluación (por ejemplo, un subconjunto de egl no usado), para eliminar el sesgo de calibración.
3. Sensibilidad con más semillas (al menos 10) y más instancias.
4. Ventanas de luz diarias en los campos.

---

## Resultados en Colab con v0.4.0 y corrección v0.4.1 (7 de diciembre de 2026)

### Archivos recibidos y validez

| Archivo original | Contenido | Validez | Nombre en `docs/linea_base/` |
|---|---|---|---|
| `e2_gdb_ablacion.csv` | gdb, memético y multiarranque con fijo y Q-learning ep, 30 semillas, presupuesto 200 000; 2 760 corridas, todas `version_codigo` 0.4.0 | **Válido** | `v0.4.0_colab_e2_gdb_ablacion_30s.csv` |
| `e3_campos.csv` | Campos, 5 selectores, 10 semillas, presupuesto 100 000; v0.4.0 | **Válido, incompleto:** 1 737 de 1 800 corridas (falta `campo_c6_i0.3_vy_s1` y `campo_c6_i0.3_vy_s0` está a medias) | `v0.4.0_colab_e3_campos_10s_parcial.csv` |
| `e2_gdb.csv` | gdb, 5 selectores, 30 semillas, presupuesto 200 000 | **Inválido:** mezcla tres versiones | `INVALIDO_colab_e2_gdb_mezcla_versiones.csv` |

**Por qué `e2_gdb.csv` es inválido.** El archivo ya existía en Drive con la prueba de v0.1.0 (2 semillas, presupuesto 10 000). La corrida se lanzó con `--reanudar` sobre ese mismo nombre en distintos momentos, así que contiene:

- 184 filas de v0.1.0 con presupuesto 10 000 (semillas 0 y 1);
- un tramo generado con v0.3.0. Se identificó reproduciendo filas: por ejemplo, gdb9, fijo, semilla 3 da 315 con v0.3.0 y 311 con v0.4.0, y el archivo dice 315;
- un tramo final, desde la fila 2 676, generado con v0.4.0.

Además, al reanudar se conservaron las columnas del archivo original, que no registraban la versión, así que la mezcla no era visible. La falla es de diseño de `--reanudar` y se corrige en v0.4.1.

### Corrección v0.4.1

- `--reanudar` solo continúa un archivo generado con la **misma versión del código, la misma configuración y el mismo presupuesto**. En otro caso se detiene con un mensaje, y también rechaza archivos anteriores a v0.4.1.
- Nueva columna `presupuesto` en cada fila.
- En el notebook, los nombres de salida incluyen la versión (`e2_gdb_v0.4.1.csv`), así que actualizar el código crea un archivo nuevo en vez de mezclar.
- La versión 0.4.1 no cambia el algoritmo: sus resultados son idénticos a los de v0.4.0.

### Resultado 1: ablación del componente evolutivo con 30 semillas (gdb)

| Selector | Memético | Multiarranque | Instancias (gana / empata / pierde) | p (Wilcoxon, Holm) | A12 |
|---|---|---|---|---|---|
| Fijo | 0,52 % | 0,96 % | 12 / 11 / 0 | **0,004** | 0,55 |
| Q-learning ep | 0,57 % | 0,93 % | 10 / 12 / 1 | **0,004** | 0,54 |

**Con 30 semillas se confirma que el componente evolutivo aporta**, con significancia en gdb. En las instancias donde no hay diferencia, ambos llegan al óptimo. El tamaño del efecto calculado sobre todas las corridas es pequeño, porque la mitad de las instancias empata. Tiempo en Colab: 11,4 s por corrida en promedio.

### Resultado 2: fijo frente a Q-learning ep con 30 semillas (gdb, memético)

| | Fijo | Q-learning ep |
|---|---|---|
| Gap medio | **0,52 %** | 0,57 % |
| Instancias donde es mejor | 11 | 1 (11 empates) |

Wilcoxon da p = 0,006: **en gdb, el selector fijo es significativamente mejor que Q-learning ep**, aunque la diferencia es de 0,05 puntos y el efecto es despreciable (A12 = 0,52). Esto corrige la impresión de las corridas con 3 semillas, donde Q-learning ep aparecía primero en el ranking de algunos conjuntos.

### Resultado 3: campos con 10 semillas (34 instancias completas)

| | Q-learning ep | Aleatorio | Ruleta | Fijo | Q-learning |
|---|---|---|---|---|---|
| Ranking promedio | **2,27** | 2,44 | 2,88 | 3,12 | 4,29 |
| Reducción de energía improductiva frente al zigzag | **20,6 %** | 20,6 % | 20,5 % | 20,4 % | 20,0 % |

Friedman da p = 3·10⁻⁸. Q-learning ep supera con significancia al Q-learning original (p de Holm = 0,0002). Frente al selector fijo (p de Holm = 0,08) y a la ruleta (0,08) no alcanza la significancia después de corregir. Todos los efectos son despreciables (A12 entre 0,49 y 0,51).

### Lectura conjunta para H1

1. El componente evolutivo sí aporta: es un resultado robusto, con 30 semillas.
2. Un Q-learning mal diseñado empeora a la metaheurística (`qlearning` es último en todos los conjuntos). Un diseño adecuado (`qlearning_ep`) la iguala o la mejora levemente en los campos, pero **no supera a un selector fijo bien diseñado** en los benchmarks clásicos. Las diferencias entre selectores razonables son del orden de décimas de punto y con efecto despreciable.
3. Hipótesis de trabajo: con cuatro vecindarios que se complementan y una política de no repetición, el espacio de decisiones es tan pequeño que una rotación fija ya es casi óptima. El aprendizaje por refuerzo debería aportar más donde las decisiones importan más: más vecindarios o vecindarios con costos muy distintos, o decisiones sobre parámetros además de operadores.

### Pendiente inmediato en Colab (con v0.4.1)

1. **E2 de gdb con 5 selectores.** La ablación ya cubre fijo y Q-learning ep con v0.4.0; faltan aleatorio, ruleta y qlearning. Lo más simple y limpio es correr los 5 selectores en un archivo nuevo (el notebook ya genera `e2_gdb_v0.4.1.csv`). Son unas 3 450 corridas: aproximadamente 5–6 horas en Colab, que se pueden hacer en varias sesiones con `--reanudar`.
2. **Completar los campos.** Al volver a ejecutar la celda 8 se crea `e3_campos_v0.4.1.csv`; el archivo parcial de v0.4.0 se conserva como referencia.


## 2026-12-07 — E2 en gdb con los 5 selectores (Colab, v0.4.1)

Archivo: `docs/linea_base/e2_gdb_v0.4.1.csv`. 3 450 corridas: 23 instancias × 5 selectores × 30 semillas, presupuesto 200 000, todas con `carpmh` 0.4.1 y configuración `actual`. Sin duplicados ni valores faltantes.

**Reproducibilidad.** Las 1 380 corridas de `fijo` y `qlearning_ep` coinciden exactamente (costo y vuelos) con las de la ablación de v0.4.0 (`v0.4.0_colab_e2_gdb_ablacion_30s.csv`). El código es determinista por semilla y v0.4.1 no cambió el algoritmo.

### Resultados

| Selector | Gap medio | Corridas en la BKS | Ranking (Friedman) | s / corrida |
|---|---|---|---|---|
| Fijo | **0,52 %** | **67,5 %** | **2,13** | 11,8 |
| Q-learning ep | 0,57 % | 64,9 % | 2,94 | 11,3 |
| Aleatorio | 0,58 % | 64,6 % | 3,02 | 11,8 |
| Ruleta | 0,58 % | 65,8 % | 3,26 | 11,7 |
| Q-learning | 0,61 % | 63,5 % | 3,65 | 11,6 |

- Friedman: p = 9,2·10⁻⁵.
- Wilcoxon + Holm: fijo es mejor que Q-learning (p = 0,022), ruleta (p = 0,030) y Q-learning ep (p = 0,048); frente a aleatorio, p = 0,25. Ningún otro par es significativo.
- Todos los efectos son despreciables (A12 entre 0,48 y 0,53).
- 11 o 12 de las 23 instancias empatan (todos llegan a la BKS). Frente a fijo, Q-learning ep gana en 1 instancia y pierde en 11; aleatorio gana en 2 y pierde en 9; ruleta y Q-learning no ganan en ninguna.
- 20 de las 23 instancias alcanzan la BKS en al menos una corrida.
- Uso de operadores: los selectores que aprenden prefieren `reubicar` (33–39 %) y usan poco `dos_opt` (12–18 %); fijo y aleatorio reparten 25 % a cada uno.

### Lectura para H1

En gdb no hay evidencia a favor de H1: elegir el operador con aprendizaje no reduce la brecha frente a una rotación fija, y el Q-learning original es el peor. Confirma con los 5 selectores lo observado con fijo y Q-learning ep. Las diferencias son de centésimas de punto y con efecto despreciable. La hipótesis de trabajo sigue siendo que, con cuatro vecindarios complementarios e instancias pequeñas, el espacio de decisión es demasiado reducido para que aprender aporte.

### Siguiente paso

1. E2 en instancias más grandes para contrastar H2: `egl` (24 instancias, hasta 190 tareas) con los 5 selectores y 30 semillas, unas 3 600 corridas. Después `val` (34 instancias).
2. Completar los campos con v0.4.1 (celda 8).
3. Notebook: el nombre del CSV se deriva del conjunto de instancias, para no mezclar gdb con egl o val en un mismo archivo (ver CHANGELOG).
