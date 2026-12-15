# Guion P3 — Validación (3:00), demo (5:00), conclusiones y trabajo futuro (2:00)

Diapositivas 15–20 del deck y el vídeo de la demo. Lo que se lee está en las líneas que empiezan por `>`.
A ~130 palabras por minuto. Las cifras están escritas como se dicen. La narración del vídeo está en
`guion_demo.md`, sección B.

---

## 15 · Recall is lost in segment 2 — 1:00 · de 20:00 a 21:00

> Empezamos por la detección. A la izquierda, el recall por tipo de fallo y tramo. En el tramo uno detectamos diecinueve de veinte fallos graves. En el tramo dos, siete de veinte. ¿Por qué? Allí el fallo sube el c v h real solo doce o catorce centésimas, y la línea diecinueve ya oscila dieciocho centésimas sin ningún fallo: la señal se pierde en el ruido. Al lado, el retraso: diecinueve de veintiséis alertas llegan a los cuarenta y cinco minutos, tres bandas, el precio de tan pocas falsas alarmas.
>
> A la derecha, la comparación: con la misma tasa de falsas alarmas, EWMA más CUSUM detecta veintiséis fallos y Shewhart quince. Y para llegar al ochenta por ciento habría que aceptar cuatro falsas alarmas por línea y semana, cuatro veces el objetivo. No movemos el punto de operación: se fijó antes de validar.

**Pasa cuando:** digas «antes de validar».

---

## 16 · The hold cuts waiting at stops in 16 of 16 — 1:00 · de 21:00 a 22:00

> La acción. K nueve se cumple: en los dieciséis escenarios, retener reduce la espera en parada entre un seis coma seis y un veinticinco coma ocho por ciento, siempre con el intervalo por encima de cero. Y supera a la regla de respaldo, que acierta el mismo punto en once de dieciséis.
>
> Pero mirad las barras naranjas. En cada escenario la retención ahorra entre diez y treinta y nueve minutos-pasajero de espera en parada, y añade entre ochenta y dos y doscientos cincuenta y uno a bordo: de dos veces y media a diecisiete veces más. El ranking ordena solo por la espera en parada, así que, tal como está, no ahorra tiempo de pasajero. Además, parte del efecto es genérico: la misma retención mejora un corredor sin fallo. Lo declaramos, y es el primer trabajo futuro.

**Pasa cuando:** digas «el primer trabajo futuro».

---

## 17 · The passenger interval keeps its promise on average — 0:45 · de 22:00 a 22:45

> El pasajero y la nube. El intervalo del noventa por ciento cubre el ochenta y nueve coma nueve por ciento de las llegadas, dentro de la tolerancia. Es quince segundos más estrecho que un intervalo único, y responde en quince milisegundos. Con Kafka caído dos minutos, no se pierde ninguno de los seis mil quinientos noventa y siete mensajes.
>
> La figura enseña el límite: la garantía es media, no por celda. Once de sesenta celdas se salen, diez de la línea ciento setenta, la que tiene menos datos.

**Pasa cuando:** digas «menos datos».

---

## 18 · Demo — 0:15 · de 22:45 a 23:00

> Ahora la demo. Es un vídeo, y os lo narro. Mirad siempre primero el reloj de arriba a la izquierda: a sesenta veces, cada banda pasa en quince segundos.

**Pasa cuando:** digas «quince segundos». Arranca el vídeo (clic en la diapositiva o en el reproductor).

### Vídeo de la demo — 5:00 · de 23:00 a 28:00

Narración en `guion_demo.md`, sección B. Al terminar el vídeo, vuelve al deck y pasa a la 19.

---

## 19 · The loop closes and is measured — 1:15 · de 28:00 a 29:15

> Conclusiones, objetivo por objetivo, con las mismas cifras del documento.
>
> Registrar: se cumple. Todo llega al registro y las llegadas están a menos de catorce coma cinco segundos, salvo las nunca cumplidas, por el límite de dos autobuses de la fuente. Medir: se cumple, el indicador está a nueve milésimas de la verdad. Explicar y anticipar: se queda en diseño. Proponer: la detección no llega a sus objetivos, sesenta y cinco por ciento y cuarenta y cinco minutos, con muy pocas falsas alarmas; el ranking llega en medio segundo y cada decisión se verifica; pero la retención, ordenada como está, cuesta más tiempo a bordo del que ahorra. Informar: se cumple; la ocupación y las alternativas se quedan en diseño.
>
> Catorce de diecisiete. El sistema mide bien, avisa poco y casi nunca en falso, y cierra el lazo de punta a punta. Y los tres que no se cumplen son límites medidos de la señal y de la fuente, no escondidos.

**Pasa cuando:** digas «no escondidos».

---

## 20 · Next: rank by total passenger time — 0:45 · de 29:15 a 30:00

> El trabajo futuro sale directamente de esto. Primero, ordenar por el tiempo total del pasajero: espera más retraso a bordo; con eso, en los dieciséis escenarios la retención quedaría por debajo de no hacer nada. Segundo, una señal mejor: una regla sobre el hueco entre autobuses y bandas más cortas. Tercero, validar el simulador con operación real. Y solo después, avanzar hacia el control automático por pasos: primero recomendar, como hoy; luego aplicar retenciones pequeñas con veto del operador; y al final actuar solo, dentro de límites que fije el operador.
>
> Gracias. ¿Preguntas?

**Fin:** pasa a la diapositiva 21 («Thank you. Questions?»).

---

## Recuento

Palabras contadas solo en las líneas que se leen (`>`). Ritmo: 130 palabras por minuto.

| Diapositiva | Palabras | Tiempo a 130 ppm | Objetivo | Diferencia |
|---|---:|---:|---:|---:|
| 15 · Recall is lost in segment 2 | 143 | 1:06 | 1:00 (130 pal.) | +0:06 |
| 16 · The hold cuts waiting at stops in 16 of 16 | 137 | 1:03 | 1:00 (130 pal.) | +0:03 |
| 17 · The passenger interval keeps its promise on average | 88 | 0:41 | 0:45 (98 pal.) | −0:04 |
| 18 · Demo | 29 | 0:13 | 0:15 (32 pal.) | −0:02 |
| 19 · The loop closes and is measured | 161 | 1:14 | 1:15 (162 pal.) | −0:01 |
| 20 · Next: rank by total passenger time | 93 | 0:43 | 0:45 (98 pal.) | −0:02 |
| **Total** | **651** | **5:00** | **5:00 (650 pal.)** | **+0:00** |

Más el vídeo de la demo: 5:00, con 556 palabras de narración (`guion_demo.md`, sección B). Total de P3: 5:00 hablado + 5:00 de vídeo = 10:00.
