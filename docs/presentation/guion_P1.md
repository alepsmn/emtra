# Guion P1 — Introducción, motivación y objetivos, estado del arte y ODS (10:00)

Diapositivas 1–7 del deck. Lo que se lee está en las líneas que empiezan por `>`; el resto son indicaciones.
A ~130 palabras por minuto. Las cifras están escritas como se dicen.

---

## 01 · Title — 0:30 · de 0:00 a 0:30

> Buenas. Somos el grupo G2 y presentamos EMTRA, un sistema para controlar la fiabilidad de las líneas de autobús de la EMT. En el hito anterior os enseñamos la mitad que mide y detecta. Hoy traemos el lazo completo: medir, detectar, proponer una acción, verificar si ha funcionado e informar al pasajero. Y traemos sus números, también los que no salen.

**Pasa cuando:** digas «los que no salen».

---

## 02 · A bus line can fail its passengers in two ways — 1:30 · de 0:30 a 2:00

> Un autobús puede fallar al pasajero de dos maneras.
>
> La primera es un fallo de servicio: los autobuses no siguen el plan. Van tarde o adelantados, o llegan dos juntos y después hay un hueco largo. La EMT publica su horario y una estimación de llegada en cada parada, pero no publica ningún indicador de lo regular o lo puntual que es cada línea.
>
> La segunda es un fallo de información: la estimación que ve el pasajero no coincide con la realidad. El pasajero ve una sola hora de llegada, sin ninguna pista de cuánto fiarse de ella, y nadie mide cómo de precisas son esas estimaciones.
>
> ¿Por qué importa? Porque la información en tiempo real ahorra unos dos minutos de espera en parada, según la literatura que citamos. Pero solo si el autobús llega cuando dice. Hoy el centro de control no tiene un indicador que le diga cuánto se ha alejado una línea de un nivel aceptable, no tiene una herramienta que compare respuestas, y no comprueba si la respuesta funcionó. Medir la fiabilidad, por tanto, no es el fin: el fin es gestionarla. Fijar un rango por línea, reaccionar en minutos cuando algo falla y comprobar después que la reacción sirvió.

**Pasa cuando:** digas «si la respuesta funcionó».

---

## 03 · EMTRA joins five established steps into one control loop — 1:45 · de 2:00 a 3:45

> EMTRA es un sistema de apoyo a la decisión, y su idea es un lazo de control de cinco pasos.
>
> Mide la fiabilidad de cada línea, por tramo y por banda de quince minutos, frente a un rango de referencia. Detecta cuándo una línea sale de ese rango: dos detectores estadísticos, EWMA y CUSUM, abren una alerta. Ordena las acciones posibles, en el prototipo retener un autobús o no hacer nada, simulando cada una frente a no hacer nada; y el operador decide, el sistema nunca toca los autobuses. Verifica si la línea ha vuelto a su rango después de la decisión. Y al pasajero le informa con un intervalo: en lugar de «cinco minutos», «de tres a siete minutos, nueve de cada diez veces».
>
> Ninguna de estas técnicas es nueva. Lo nuevo es juntarlas en un solo lazo.
>
> Abajo veis el alcance. Construido y validado: el registro, el indicador, la detección, el ranking de la retención, la decisión con su verificación, el intervalo del pasajero y la capa de nube. Solo diseñado: el conteo de pasajeros a bordo, la atribución de causas, los eventos planificados y las alternativas para el pasajero. Todo el prototipo corre sobre un corredor sintético, porque solo un simulador guarda la verdad con la que comparar cada medida. La fuente de datos está detrás de una interfaz: en una implantación real, el simulador se cambia por la API de la EMT o por su sistema de localización de flota.

**Pasa cuando:** digas «comparar cada medida».

---

## 04 · Five objectives form a chain around one controlled variable — 1:45 · de 3:45 a 5:30

> El objetivo general es ayudar al operador a mantener cada línea cerca de un nivel de referencia. Lo partimos en cinco objetivos que forman una cadena.
>
> O uno, registrar: lo que estaba planificado, lo que se anunció y lo que pasó de verdad. O dos, medir: la fiabilidad por tramo y banda, y la precisión de las estimaciones. O tres, explicar y anticipar: causas y eventos planificados; este se queda en diseño. O cuatro, proponer: detectar, ordenar acciones y verificar la recuperación. Y O cinco, informar: un intervalo de llegada con una confianza declarada.
>
> La variable que controlamos depende del tipo de línea. En las de alta frecuencia, un autobús cada diez minutos o menos, el pasajero llega sin mirar el horario y le importa la regularidad: medimos el coeficiente de variación de los intervalos, c v h. En las de baja frecuencia le importa la puntualidad: medimos OTP, la proporción de salidas a tiempo.
>
> La referencia es el nivel de servicio B del manual TCQSM: c v h de cero coma treinta como mucho, y OTP de al menos el noventa por ciento. Y es importante: es un parámetro que fija el operador, no un resultado que nosotros tengamos que alcanzar. Cuánto se aleja hoy cada línea de ese nivel no se sabe; medirlo es la primera tarea del sistema.

**Pasa cuando:** digas «tengamos que alcanzar».

---

## 05 · Nothing new is needed — 1:30 · de 5:30 a 7:00

> El estado del arte empieza por las tecnologías habilitadoras. EMTRA no necesita hardware ni estándares nuevos: todo es maduro y abierto. Lo interesante es que cada tecnología trae un límite, y ese límite decide el diseño.
>
> Los datos abiertos de la EMT dan horario y estimaciones por parada sin instalar sensores, pero no dan posiciones de los autobuses y enseñan como mucho dos por línea. Por eso deducimos las llegadas. MQTT es ligero y aguanta enlaces móviles inestables, pero no guarda historial; por eso detrás va Kafka, que da un registro ordenado y reproducible, pero es demasiado pesado para un autobús; y por eso entre los dos hay un puente con buzón de salida. TimescaleDB consulta rápido por banda, pero solo lo reciente. SimPy permite evaluar una acción antes de aplicarla, pero tiene que responder en minutos, así que el modelo es un corredor pequeño. Y el histórico va a un lago local con DuckDB y dbt, con la misma estructura que GCS y BigQuery: volver a la nube real es cambiar un adaptador y una ruta. Grafana lee directamente del fog, así que el operador sigue viendo el estado aunque caiga la nube. Y todo se levanta con Docker Compose, igual en un portátil que en un servidor.

**Pasa cuando:** digas «GCS y BigQuery».

---

## 06 · Existing work covers each piece; nobody connects them — 1:30 · de 7:00 a 8:30

> ¿Y qué hay hecho? Mucho, pero por piezas.
>
> La investigación en predicción de llegadas propone predictores nuevos, pero cada estudio mide la precisión de una forma y pocos evalúan predictores ya desplegados. EMTRA no construye otro predictor: mide el de la EMT, por horizonte. El metro de Boston, la MBTA, publica la precisión de sus predicciones, pero solo mide: no hay acción ni intervalo para el pasajero; EMTRA añade el intervalo. Los indicadores de regularidad existen, pero se calculan después, por periodos; aquí cada banda de quince minutos alimenta detectores en tiempo real. Y la investigación en control, como la retención, se evalúa en modelos analíticos o en una sola línea; aquí se simula sobre tres líneas que comparten paradas, y la consulta del pasajero avisa cuando su tramo está fuera de rango. Lo que no cubrimos, como enlazar la acción con la previsión de eventos, queda como trabajo futuro, y lo decimos en la misma tabla.
>
> Para cada función comparamos las opciones de la literatura y elegimos la establecida; el detalle está en el anexo F. La conclusión es la de la diapositiva: la novedad es la integración, no una técnica concreta.

**Pasa cuando:** digas «no una técnica concreta».

---

## 07 · EMTRA contributes to five SDG targets — 1:30 · de 8:30 a 10:00

> Por último, los Objetivos de Desarrollo Sostenible. Concretamos cinco metas, y somos honestos con dos de ellas.
>
> La once punto dos, transporte sostenible: un servicio que no se puede predecir se evita aunque pasen muchos autobuses. Medir y recuperar la fiabilidad hace del autobús una alternativa real al coche. La once punto seis, impacto ambiental de las ciudades: es indirecta. Más fiabilidad puede llevar gente del coche al autobús, pero no medimos emisiones. La nueve punto uno, infraestructura fiable: añadimos una capa de control a los autobuses que ya existen, con estándares abiertos que cualquier operador puede reutilizar. La dieciséis punto seis, instituciones transparentes: es una medida independiente de un servicio público, con datos que la administración publica pero no analiza. Y la dieciséis punto diez, acceso a la información: el pasajero recibe la incertidumbre de la estimación, no solo una hora, así que la información que recibe es más honesta. Ninguna de estas contribuciones está medida: son el destino del sistema, no un resultado del prototipo.
>
> Hasta aquí el qué y el porqué. Ahora [P2] os cuenta cómo lo medimos, qué riesgos corrimos y cómo está construido.

**Relevo a P2:** «Ahora [P2] os cuenta cómo lo medimos, qué riesgos corrimos y cómo está construido.» P2 se acerca durante la frase; pasa la diapositiva P2.

---

## Recuento

Palabras contadas solo en las líneas que se leen (`>`). Ritmo: 130 palabras por minuto.

| Diapositiva | Palabras | Tiempo a 130 ppm | Objetivo | Diferencia |
|---|---:|---:|---:|---:|
| 01 · Title | 61 | 0:28 | 0:30 (65 pal.) | −0:02 |
| 02 · A bus line can fail its passengers in two ways | 204 | 1:34 | 1:30 (195 pal.) | +0:04 |
| 03 · EMTRA joins five established steps into one control loop | 244 | 1:53 | 1:45 (228 pal.) | +0:08 |
| 04 · Five objectives form a chain around one controlled variable | 221 | 1:42 | 1:45 (228 pal.) | −0:03 |
| 05 · Nothing new is needed | 209 | 1:36 | 1:30 (195 pal.) | +0:06 |
| 06 · Existing work covers each piece; nobody connects them | 193 | 1:29 | 1:30 (195 pal.) | −0:01 |
| 07 · EMTRA contributes to five SDG targets | 188 | 1:27 | 1:30 (195 pal.) | −0:03 |
| **Total** | **1320** | **10:09** | **10:00 (1300 pal.)** | **+0:09** |
