# Guion P2 — KPIs, riesgos, arquitectura y diseño (10:00)

Diapositivas 8–14 del deck. Lo que se lee está en las líneas que empiezan por `>`; el resto son indicaciones.
A ~130 palabras por minuto. Las cifras están escritas como se dicen.

---

## 08 · 17 KPIs follow the chain — 1:10 · de 10:00 a 11:10

> Gracias. Para saber si algo funciona hay que decidir antes qué preguntas se le hacen. Nuestros diecisiete KPIs siguen la cadena del sistema, y cada eslabón hace una pregunta.
>
> Dato: ¿lo que vemos es correcto? Que llegue todo al registro, que la llegada que deducimos sea exacta y que el indicador coincida con la verdad. Alerta: ¿avisa cuando debe, y solo cuando debe? Cuánto detecta, cuánto tarda, cuántas falsas alarmas y cuánta carga le pone al operador. Acción: ¿actuar mejora el servicio frente a no hacer nada, llega a tiempo y se verifica? Y pasajero y nube: ¿el intervalo dice la verdad y no se pierde ningún mensaje?
>
> El orden importa: un eslabón solo vale si el anterior se cumple. Todo se mide en batch, contra la verdad del simulador, con semillas que no se usaron para calibrar nada. Y los objetivos se fijaron antes de medir: cuando uno no se cumple, se explica, no se baja.

**Pasa cuando:** digas «no se baja».

---

## 09 · 14 of 17 KPIs meet their target — 1:30 · de 11:10 a 12:40

> Este es el resultado de los diecisiete en una sola figura, y os explico cómo leerla, porque en el hito anterior nos lo pedisteis.
>
> Cada valor está dividido por su objetivo, en escala logarítmica. La línea vertical es el uno: el objetivo. A la derecha, cumple; a la izquierda, no. La barra es el intervalo de confianza del noventa y cinco por ciento: un punto a la derecha con una barra que cruza la línea es un cumplimiento débil, como K once, que es una sola decisión verificada.
>
> Catorce de diecisiete cumplen. Los tres que no, en rojo a la izquierda, son K tres, K cinco y K seis. K tres: de las estimaciones que el sistema da por nunca cumplidas, el setenta y tres por ciento sí llegaron, frente a un objetivo del uno por ciento. K cinco: detectamos el sesenta y cinco por ciento de los fallos objetivo, frente al ochenta. Y K seis: la alerta llega con una mediana de cuarenta y cinco minutos, frente a treinta. Los tres están medidos con su causa, y ninguno se ha maquillado. [P3] os contará en la validación por qué, con figuras.

**Pasa cuando:** digas «con figuras».

---

## 10 · 15 risks scored pessimistically — 1:25 · de 12:40 a 14:05

> La gestión de riesgos. Identificamos quince riesgos en cuatro categorías: gestión, tecnológicos, financieros y administrativos, y uso de los resultados. Probabilidad e impacto van de uno a tres, y la puntuación es su producto.
>
> La valoración es pesimista a propósito: un riesgo entra si puede pasar a esta escala. Y de los quince, diez pasaron, al menos en parte.
>
> Los dos más altos, con un nueve, son precisamente los dos límites que vais a ver en la validación. R siete: que el diseño no alcance los objetivos de los KPIs. Pasó, con K tres, K cinco y K seis; la mitigación fue fijar los objetivos antes y medir la causa, nunca bajar el objetivo. R nueve: que el simulador no represente la operación real, así que la mejora medida es optimista. Pasó como limitación declarada. R cinco, fallo de la mensajería entre fog y nube: pasó de verdad, el productor de Kafka del puente tuvo un error fatal y lo corregimos el veinticuatro de noviembre, con un test de regresión. El riesgo computacional, que la simulación no cupiera en su presupuesto de tiempo, no pasó: tarda menos de medio segundo.

**Pasa cuando:** digas «menos de medio segundo».

---

## 11 · Edge–fog–cloud — 1:30 · de 14:05 a 15:35

> La arquitectura tiene tres niveles, y cada función está donde su tiempo de respuesta lo exige.
>
> En el edge, el autobús, iría el conteo de pasajeros con cámara: el vídeo no sale nunca del vehículo, solo los conteos. Esa parte se queda en diseño.
>
> En el fog, el servidor del operador, está todo lo que tiene que responder dentro de una banda. El Ingestor deduce las llegadas; el ReliabilityMonitor calcula el indicador, ejecuta los detectores y abre alertas; FogStore, que es TimescaleDB, lo guarda; Grafana se lo enseña al operador; y PassengerInfo responde al pasajero. Todo habla por MQTT. Y el fog no depende de la nube: si la nube cae, el operador sigue viendo el estado y recibiendo alertas.
>
> En la nube, que en el prototipo corre en local, está lo que puede tardar más o necesita histórico: Kafka como registro, el ActionPlanner, que simula las acciones y verifica la recuperación, y el lago con dbt.
>
> En el diagrama, cada color es un subsistema, y los círculos son las interfaces entre ellos. Un último detalle: la fuente de datos está detrás de una interfaz, así que cambiar el simulador por la API real no toca el resto del sistema.

**Pasa cuando:** digas «el resto del sistema».

---

## 12 · From a list of estimates to an alert — 1:45 · de 15:35 a 17:20

> Nos pedisteis las tripas del diseño. Empezamos por el fog: de una lista de estimaciones a una alerta, en cuatro pasos con un solo dueño cada uno.
>
> Uno: la fuente nunca dice «ha llegado»; simplemente deja de listar el autobús. Fijamos la llegada en el punto medio entre las dos consultas. Como se consulta cada treinta segundos, el error es como mucho de quince segundos.
>
> Dos: ¿cuándo se cierra una banda? Si esperáramos a la siguiente llegada, una banda sin llegadas no se cerraría nunca, y un tramo bloqueado sería invisible. Una marca de agua cierra la banda ciento cincuenta segundos después de su final.
>
> Tres: una parada ve unos dos intervalos por banda, demasiado pocos; juntamos los de todas las paradas del tramo y pedimos al menos seis.
>
> Cuatro: EWMA y CUSUM sobre la desviación respecto a lo normal de esa línea, tramo y hora. Los límites no salen de tablas, porque los residuos son asimétricos: los calibramos por remuestreo, para una falsa señal cada dos mil bandas.
>
> Una alerta por línea, sentido y tramo, que se actualiza mientras está abierta y se cierra tras dos bandas seguidas dentro del rango. Y todo esto es un núcleo puro: el mismo código corre en vivo en la demo y en batch en la validación, y un test exige que den lo mismo.

**Pasa cuando:** digas «que den lo mismo».

---

## 13 · One alert, one thread across the fog–cloud boundary — 1:10 · de 17:20 a 18:30

> Este diagrama de secuencia lo genera el código a partir del contrato de mensajes, así que es lo que corre de verdad. El lazo cruza la frontera entre fog y nube dos veces.
>
> Arriba, la alerta llega a «acción requerida» y el fog manda una petición con el estado del corredor. Tiene que llevarlo, porque la nube no lee la base del fog. En medio, la nube ordena las candidatas y devuelve el ranking. Abajo, el operador decide en el fog, el mundo aplica la retención, y la nube verifica la recuperación con las bandas que el fog le sigue mandando.
>
> Tres reglas lo hacen robusto. El puente guarda cada mensaje en su buzón de salida antes de confirmarlo, así que con Kafka caído no se pierde nada. Todos los mensajes de una alerta llevan su identificador como clave. Y cada mensaje tiene un identificador derivado de su contenido, así que un duplicado se descarta solo.

**Pasa cuando:** digas «se descarta solo».

---

## 14 · An action is judged against doing nothing — 1:30 · de 18:30 a 20:00

> Y el corazón de la segunda entrega: cómo se ordena una acción. Se compara siempre con no hacer nada, con los mismos números aleatorios.
>
> Desde el estado actual, simulamos retener el autobús en hasta dos puntos de control, y no hacer nada. Treinta réplicas por candidata, y la réplica número r usa la misma semilla en todas. Así, la diferencia entre dos candidatas es el efecto de la acción, no del ruido.
>
> Medimos A: el exceso de espera en parada de los pasajeros que llegan en la hora siguiente, de todas las líneas. Y la amortiguación D es uno menos el cociente de medias, con su intervalo. Ojo: el retraso que la retención añade a bordo se enseña como contra, pero no entra en el orden. Volveremos a eso.
>
> A la derecha, el ranking que veréis en la demo: retener en S cero cuatro, D de cero coma dieciocho; en S cero ocho, cero coma cero nueve; y no hacer nada. Tarda cero coma cuarenta y ocho segundos frente a un presupuesto de ciento veinte. Si no llega a tiempo, el fog aplica su propia regla de retención, marcada como respaldo.
>
> Y para ver si todo esto funciona, os dejo con [P3].

**Relevo a P3:** «Y para ver si todo esto funciona, os dejo con [P3].» P3 pasa a la diapositiva 15.

---

## Recuento

Palabras contadas solo en las líneas que se leen (`>`). Ritmo: 130 palabras por minuto.

| Diapositiva | Palabras | Tiempo a 130 ppm | Objetivo | Diferencia |
|---|---:|---:|---:|---:|
| 08 · 17 KPIs follow the chain | 157 | 1:12 | 1:10 (152 pal.) | +0:02 |
| 09 · 14 of 17 KPIs meet their target | 192 | 1:29 | 1:30 (195 pal.) | −0:01 |
| 10 · 15 risks scored pessimistically | 190 | 1:28 | 1:25 (184 pal.) | +0:03 |
| 11 · Edge–fog–cloud | 200 | 1:32 | 1:30 (195 pal.) | +0:02 |
| 12 · From a list of estimates to an alert | 222 | 1:42 | 1:45 (228 pal.) | −0:03 |
| 13 · One alert, one thread across the fog–cloud boundary | 156 | 1:12 | 1:10 (152 pal.) | +0:02 |
| 14 · An action is judged against doing nothing | 202 | 1:33 | 1:30 (195 pal.) | +0:03 |
| **Total** | **1319** | **10:09** | **10:00 (1300 pal.)** | **+0:09** |
