# Preguntas probables del tribunal — H5

Cada respuesta, en 2–4 frases, para decirla tal cual. Entre corchetes, la fuente de la cifra.
**Responde** indica quién la contesta; si esa persona duda, la completa quien presentó el bloque.
Las nueve primeras son las nuevas de H5; el resto parte de las preguntas del guion de H4, actualizadas.

Fuentes abreviadas: **doc** = `docs/design/EMTRA_H5.docx` (sección); **h5** = `experiments/reports/h5.md`;
**rt** = `experiments/reports/recall_tradeoff.md`; **f12** = `experiments/reports/f12.md`;
**f4** = `experiments/reports/f4.md`; **13c** = `docs/plan/reports/WP-13b-REPORT.md`, sección WP13c;
**12** = `docs/plan/reports/WP-12-REPORT.md`.

---

## Nuevas de H5

### 1. Si la retención añade más retraso a bordo del que ahorra, ¿para qué sirve? — Responde P3
En las dieciséis evaluaciones de E3, la retención de rango uno ahorra entre 10 y 39 minutos-pasajero de
espera en parada y añade entre 82 y 251 a bordo, de 2,5 a 17 veces más [13c §2.2; doc 7.5]. El ranking
ordena solo por la espera en parada, y el retraso a bordo se enseña como contra sin entrar en el orden.
Lo declaramos en 7.5 y es el primer trabajo futuro: ordenar por el tiempo total del pasajero; con eso,
la retención quedaría por debajo de no hacer nada en los dieciséis escenarios [doc 9.3]. Lo que sí
queda validado es el lazo: detectar, simular, decidir, aplicar y verificar.

### 2. ¿Por qué la «recuperación 28 min» es igual en todas las candidatas? — Responde P3
Porque es el suelo de banda, no una diferencia entre acciones. La recuperación solo puede caer en un
límite de banda y empieza a contar en la primera banda completa tras la decisión; en ese estado las tres
candidatas tienen la misma media, 1 650 s [doc 7.5]. En la demo la decisión es a las 08:48 y la
recuperación se fecha a las 09:00: 720 s, exactamente lo que faltaba hasta el siguiente límite de
banda [`runs/demo-final/results.json`].

### 3. ¿Por qué la semilla 32? ¿No la habéis elegido para que salga bien? — Responde P3
Es una elección de presentación, hecha con criterios fijados antes de buscar y declarada: la primera
semilla del 1 al 99 con la alerta emparejada en la que el rango uno se recupera al menos una banda
antes que no hacer nada [`docs/DEVIATIONS.md` fila 46; 12]. La 32 recupera a las 09:00 con la
retención y a las 09:15 sin ella. La demo ilustra el lazo; la validación es E3, con dieciséis
escenarios sobre semillas 3200–3239 [h5].

### 4. K9 da 16 de 16. ¿No es demasiado bueno? — Responde P3
Sí, y medimos por qué. Parte del efecto es regularización genérica: la misma retención da D entre
0,19 y 0,25 en las mismas semillas sin fallo, casi lo mismo que con él (0,17 a 0,26) [doc 7.5]. Además
el evaluador usa el mismo modelo que genera el mundo, así que D es optimista, y dos estados de avería
se cuentan dos veces: sobre los catorce estados distintos es 14 de 14 [h5, Wilson 0,785–1].

### 5. K3, K5 y K6 no se cumplen. ¿Por qué, y qué cambiaría? — Responde P2 (P3 completa con la figura)
- **K3, 73 % de falsas «nunca cumplidas» frente al 1 %** [h5]: la fuente enseña dos autobuses por línea;
  tras un bloqueo, los que esperan detrás se ocultan unos a otros (lista llena en 196 de 201 casos)
  [doc 7.5]. No afecta al indicador ni a las alertas, que usan llegadas. Cambiaría con posiciones del
  AVL del operador.
- **K5, recall 0,65 frente a 0,80** [h5]: el tramo 1 se detecta 19 de 20 veces; el tramo 2, 7 de 20,
  porque allí el fallo mueve el c_vh 0,12–0,14 y la dispersión natural es 0,18 [doc 7.5]. La curva de
  recall frente a falsas alarmas lo cuantifica: con ARL0 = 1 000 se detectan 29 de 40 con 0,75 falsas
  alarmas por línea y semana; para llegar a 0,85 hace falta ARL0 = 200, con 4,08, cuatro veces el
  objetivo [rt]. No cambiamos el punto de operación, ARL0 = 2 000: se fijó antes de validar. Cambiaría
  con una señal mejor: una regla sobre el hueco entre autobuses.
- **K6, 45 min frente a 30** [h5]: 19 de las 26 alertas llegan a las tres bandas [doc 7.5]; la primera
  banda aún es medio normal y EWMA necesita dos o tres bandas malas. Cambiaría con bandas más cortas
  en líneas de alta frecuencia; un umbral más bajo da 30 min a ARL0 = 200, con las falsas alarmas de
  antes [rt].

### 6. 11 de 60 celdas de F12 quedan fuera de 0,88–0,92. ¿Entonces el intervalo no está calibrado? — Responde P3
K13 mide la cobertura marginal, que es la que garantiza la predicción conformal: 89,93 %, dentro de
la tolerancia [h5; doc 7.5]. Por celda varía de 0,868 a 0,926, y diez de las once celdas fuera son de
la línea 170, la de menos predicciones; además los sondeos seguidos de un mismo autobús tienen errores
correlados, así que una celda tiene menos errores independientes de los que parece [doc 7.5; f12]. Por
día, la cobertura fue de 89,38 % a 90,59 %.

### 7. En el impacto sobre los objetivos, ¿qué es medido y qué es estimado? — Responde P1
Medido es lo que sale de los experimentos: por ejemplo, 0,17 falsas alarmas por línea y semana o los
10–39 frente a 82–251 minutos-pasajero de la retención [doc 7.6, Table 9]. Estimado es una fórmula,
como el tiempo del operador en falsas alarmas, T = 0,17 · L · t_d por semana. Los parámetros externos
sin fuente citada, como el número de líneas o el valor del tiempo, se quedan como símbolos: poner un
número inventado haría pasar una suposición por un resultado [doc E.6, Table H5-20; 13c].

### 8. ¿Cuánto cuesta el proyecto? — Responde P2
401,5 horas en total, 2,47 personas-mes, con el convenio de 1 PM = 37,5 h × 4,33 semanas ≈ 162,5 h
[doc 8.4, Table 12]. A 3 200 € por PM, que es un supuesto declarado (sueldo bruto de un data engineer
junior en Madrid más la Seguridad Social de la empresa), el personal son 7 906 €; sin viajes, y con un
25 % de indirectos, el total es unos 9 883 € [doc 8.4, Table 13; 13c].

### 9. ¿Habéis usado IA? — Responde P1
Sí, y está declarado en el Anexo G.4. El código del prototipo lo escribieron agentes de IA, paquete a
paquete, a partir de especificaciones y tests de aceptación que fijamos antes; el diseño, los criterios
y los umbrales son del equipo, y revisamos cada paquete antes de integrarlo. También la usamos para
revisar el inglés y el formato del documento, escribir tests unitarios y scripts de figuras, y
diagnosticar fallos de integración. Los resultados salen de ejecutar el código, no de la IA.

---

## De H4, actualizadas

### 10. ¿Por qué datos sintéticos y no reales? — Responde P1
Para validar hay que comparar con la verdad, y la API de EMT no la da: publica estimaciones, no la hora
real de llegada ni posiciones [doc 5.11]. El simulador sí la guarda. La fuente está detrás de una
interfaz: conectar la API real o el AVL del operador es cambiar un adaptador (D10).

### 11. Si el corredor no es real, ¿de qué sirven los resultados? — Responde P1
Sirven para saber cuánto se equivoca el sistema, que es justo lo que no se puede medir con datos
reales. Los parámetros son plausibles y están puestos a mano: unos 400 m entre paradas, unos 13 km/h y
frecuencias de 6, 7,5 y 20 minutos [doc 6.3]. No afirmamos que una línea concreta de EMT se comporte
así: validar el simulador con operación real es trabajo futuro, y es el riesgo R9 [doc 8.3, 9.3].

### 12. Si generáis vosotros los datos, ¿no están buscadas las métricas? — Responde P2
No. El simulador produce dos cosas separadas: lo que publicaría la API, que es lo único que ve el
sistema, y la verdad, que solo usan los experimentos para puntuar. La prueba es que tres KPIs no se
cumplen y la retención sale con coste neto. Lo que sí concedemos es validez externa: el mundo sigue
nuestro modelo, y el evaluador usa ese mismo modelo [doc 7.5].

### 13. ¿Por qué no bajáis el umbral para detectar más y antes? — Responde P2
Porque se fijó antes de validar, y ajustarlo mirando E2 sería ajustar a los datos con los que medimos
[doc 7.4]. Lo hemos medido de forma descriptiva: con ARL0 = 1 000 se ganan tres fallos y las falsas
alarmas suben de 0,17 a 0,75 por línea y semana; con ARL0 = 200 se llega a 0,85 pero con 4,08 [rt].
Más rapidez a cambio de más falsas alarmas es una decisión del operador, y cada falsa alarma sería una
retención inútil.

### 14. ¿Cómo se detecta una alerta? ¿Es un clasificador? — Responde P2
No hay clasificador ni aprendizaje con ejemplos de fallo. Es control estadístico de procesos: cada
quince minutos se calcula el indicador por línea y tramo, se resta lo normal de esa celda, y EWMA y
CUSUM acumulan las desviaciones; si superan su límite, se abre la alerta [doc 6.4]. Usamos recall
porque cualquier decisión sí/no contrastada con la verdad se evalúa así.

### 15. ¿Cómo calibrasteis el sistema? — Responde P2
El simulador no se calibró: sus parámetros están a mano. El sistema sí, solo con días sin fallo y
semillas separadas por uso: 1000–1019 para lo normal de cada celda y los límites, con una falsa señal
cada 2 000 bandas; 2000–2019 para la calibración del intervalo del pasajero; desde la 3000, solo
medir [doc 6.3, 6.5.4]. Nunca se usó un fallo para calibrar.

### 16. ¿Cuántas falsas alarmas hubo? — Responde P2
Dos en los veinte días sin fallo: 0,17 por línea, sentido y semana, una cada seis semanas, frente a un
objetivo de una como máximo [h5, K7]. Las alertas de «acción requerida» en días sin fallo son 0,003 por
hora de servicio [h5, K17].

### 17. ¿Quién arregla la línea en la demo? ¿La retención o el fin del fallo? — Responde P3
En H4 nadie: el fallo terminaba y la alerta se cerraba sola. En H5 el operador acepta la retención y la
nube verifica la recuperación con bandas observadas. Lo que no podemos decir con una sola ejecución es
cuánto se debe a la retención: por eso, con la misma semilla, la comparamos con no hacer nada, que se
recupera una banda más tarde, a las 09:15 [12], y la evidencia general está en E3.

### 18. ¿Para qué MQTT y Kafka? ¿No basta uno? — Responde P2
MQTT es ligero y sirve para el autobús, pero no guarda historial. Kafka guarda un registro ordenado y
reproducible, pero es demasiado pesado para un autobús. El puente con buzón de salida los une: guarda
antes de confirmar, así que con Kafka caído dos minutos no se perdió ninguno de los 6 597 mensajes
[h5, K16].

### 19. ¿Y si se cae la nube? — Responde P2
El fog sigue: en E5, con Kafka caído, FogStore pasó de 15 a 55 bandas registradas, el Ingestor guardó
las 15 437 estimaciones y el Monitor emitió la regla de respaldo en lugar del ranking simulado [h5; doc
7.4]. Al volver Kafka, el buzón se vació sin pérdidas ni duplicados. El caso no cubierto es que caiga el
propio puente más de unos 20 s a 50 mensajes por segundo [doc 6.5.1].

### 20. K11 es una sola decisión. ¿Eso valida algo? — Responde P3
Valida que el camino funciona de punta a punta con la nube caída, no una tasa: el intervalo es de 0,21
a 1, ancho por construcción [h5; doc 7.5]. E5 tiene un solo corte y una sola decisión elegible; la
tasa de verificación con muchos cortes no está establecida, y lo decimos así.

### 21. K1 al 100 %, ¿no es trivial? — Responde P2
En batch lo es por construcción, y así lo declaramos en H4. En H5 se midió también de punta a punta con
todo el stack y Kafka caído: 15 437 de 15 437 estimaciones registradas [h5, K1 en E5].

### 22. ¿Cómo sabéis que lo validado en batch es lo que corre en la demo? — Responde P2
Es el mismo código: núcleo puro más adaptador fino. Un test de aceptación ejecuta el servicio en vivo y
en batch sobre la misma ejecución y exige el mismo resultado [doc 6.3]. E3 evalúa con el mismo
evaluador que usa el ActionPlanner en vivo [doc 6.5].

### 23. ¿Por qué el ranking es tan rápido? ¿Escala? — Responde P2
Porque el problema es pequeño: como mucho tres candidatas, treinta réplicas cada una, cuatro procesos
ya arrancados y un solo corredor: 0,48 s en el percentil 95, frente a 120 s [h5, K10; doc 7.5]. Cómo
crece con más puntos de control, líneas o acciones no está medido, y el valor describe esta máquina.

### 24. ¿Por qué solo retener? ¿Y los cortes de línea o los refuerzos? — Responde P1
Están diseñados pero no construidos, por un motivo concreto: necesitan autobuses de reserva y
pasajeros que se bajan a esperar, y el simulador no los modela. La retención no necesita nada de eso,
así que fue la que construimos [doc 9.3].

### 25. ¿Por qué la ocupación no lleva intervalo? — Responde P1
Porque la carga vendría del conteo a bordo (F2), que está diseñado pero no construido, así que no hay
conteos con los que calibrar una confianza [doc 2.2]. Aplicar la misma predicción conformal a la carga,
calibrada con conteos manuales, es trabajo futuro [doc 9.3].

### 26. ¿Cómo comparáis vuestra precisión con otros sistemas? — Responde P3
Con las tolerancias publicadas de la MBTA: en la línea 19, entre el 94,7 % y el 97,9 % de las
estimaciones de 0–3 minutos caen dentro de su ventana [doc 7.4; f4]. Con Kuala Lumpur, que publica MAE
de 21 y 56 s, nosotros damos de 20 a 65 s según el horizonte, pero la mezcla de horizontes no es la
misma y no es una comparación homogénea, y lo decimos.

### 27. ¿Por qué bandas de 15 minutos? — Responde P2
Es la práctica del TCQSM y equilibra muestras frente a rapidez: con menos tiempo hay muy pocos
intervalos por banda; ya juntando las paradas del tramo pedimos al menos seis [doc 6.4]. Bandas más
cortas en líneas de alta frecuencia son el trabajo futuro para bajar el retraso de detección.

### 28. En la página del pasajero salen en rojo los dos tramos. ¿No era solo el tramo 1? — Responde P3
La única alerta abierta es la del tramo 1. El plano pinta otra cosa: el estado de la última banda cerrada
de cada tramo, y en la de las 08:30 la línea 19 también estaba fuera de rango en el tramo 2, con un c_vh
de 0,49. Una banda fuera de rango no abre por sí sola una alerta: la abren los detectores, que acumulan
evidencia [`docs/plan/reports/PASSENGER-UI-REPORT.md`, decisión 1; doc 6.4].
