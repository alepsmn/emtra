# Guion de la demo — 5:00 de vídeo narrado en directo por P3

El vídeo no lleva voz ni letras grandes: lleva subtítulos en inglés (`demo_en.srt`) y P3 lo narra en
directo. Este fichero es a la vez el plan de grabación (A) y lo que dice P3 (B).

**Lo que pasa en la demo** (semilla 32, mundo de 07:00 a 10:30 a 60×; todas las horas son de Madrid):

| Hora simulada | Hecho | Fuente |
|---|---|---|
| 07:00 | Arranca el mundo | `config/demo/final.yaml` (`start`, `speed: 60`, `demo_hours: 3.5`) |
| 08:00 | Fallo: una salida de la línea 19 sale con un intervalo entero de retraso (dispatch delay, severidad alta) | `config/demo/faults_final.yaml`; Table 50 del documento |
| 08:45 | Se abre la alerta «action required», línea 19, sentido 0, tramo 1 (EWMA) | `data/lake` (emtra.alerts.v1, `opened_at` 07:45Z) |
| 08:47 | Petición con el estado del corredor (`as_of` 08:47:30); llega el ranking y, en modo manual, el mundo se para | `data/lake` (emtra.rec_requests.v1); `sim/world.py` (pausa) |
| 08:48 | El operador acepta el rango 1: retener la línea 19 en S04 | `runs/demo-final/results.json` (`decided_at` 07:48Z, `choice` 1) |
| 08:48 → | Retención aplicada en S04 a cinco pasos de autobús | `results.json` (`holds`: 5) |
| 09:00 | Primera de dos bandas seguidas dentro del rango: «recovered», 720 s después de la decisión | `results.json` (`recovered_at` 08:00Z, `recovery_time_s` 720) |
| 09:30 | Se cierra la alerta (segunda banda dentro) | `data/lake` (emtra.alerts.v1, `closed_at` 08:30Z) |
| 10:30 | Termina el mundo | `final.yaml` |

Pasajero, S04 y línea 19 (`results.json`): antes del fallo, sondeo de las 07:00:30, intervalo 239–386 s,
sin aviso, que la página muestra como «Llega entre 07:04 y 07:07 · en 3–7 min · 9 de cada 10 veces»;
durante la alerta, sondeo de las 08:47:30, intervalo 7–99 s, que la página muestra como «Llega entre
08:47 y 08:50 · en 0–2 min · 9 de cada 10 veces», con la franja «Fiabilidad baja en este tramo»
(redondeo de `services/passenger_info/static/passenger.js`). Así se ven las dos tomas:
`capturas/pasajero_0700.png` y `capturas/pasajero_0847.png`.

**La decisión puede salir a las 08:47:30 o a las 08:48:00.** Depende de en qué sondeo se pare el mundo
(`PASSENGER-UI-REPORT.md`). Con 08:48:00 la recuperación son 720 s, doce minutos, como está escrito abajo.
Con 08:47:30 son 750 s. Mira `decided_at` y `recovery_time_s` en `runs/demo-final/manual/results.json` después de
grabar; si salen 08:47:30 y 750, cambia «ocho cuarenta y ocho» por «ocho cuarenta y siete y medio» y «doce
minutos» por «doce minutos y medio» en la tabla B, y lo mismo en los subtítulos 14 y 16.

Ranking que ve el operador (`docs/design/figures/h5_dashboard.png`, panel «Recomendación»): 1 · hold
en S04, A 177 pax·min, D 0,181 (0,129 a 0,236); 2 · hold en S08, A 197, D 0,089 (0,060 a 0,116);
3 · no_action, A 216. Recuperación simulada: 28 min en las tres (1 650 s, el suelo de banda). El
retraso a bordo de cada candidata **no está en ninguna fuente**: se lee en la página del operador al
grabar y se escribe en los huecos ⟦…⟧ de la tabla B y del `.srt`.

---

## A. Plan de grabación

### Antes de grabar (sin grabar)

1. Ningún agente ni proceso de EMTRA corriendo. `make down` desde la raíz del repo.
2. OBS: lienzo y salida a 1920×1080, 30 fps, `.mkv` (después Archivo → Remux a `.mp4`). Fuente: captura
   de pantalla completa. Notificaciones del sistema desactivadas. Ratón quieto mientras se habla de un panel.
3. Navegador, una ventana con tres pestañas, a pantalla completa (F11):
   - **Pestaña 1, Grafana:**
     `http://localhost:3000/d/emtra-operator?orgId=1&kiosk&from=1794808800000&to=1794821400000&var-alert=7b89be67-52e9-564a-9e68-62dedf68b729`
     (rango 07:00–10:30; `var-alert` es el identificador determinista de la alerta de la semilla 32,
     el mismo que imprime el script).
   - **Pestaña 2, operador:** `http://127.0.0.1:8000/ui/alerts/7b89be67-52e9-564a-9e68-62dedf68b729`
   - **Pestaña 3, pasajero:** `http://127.0.0.1:8001/`. No la enseñes entre las dos tomas: el plano
     también se pone rojo de 07:17 a 07:32, antes del fallo, por la banda de arranque.
   Darán error hasta que el stack esté arriba: es normal.
4. Un terminal visible con el repositorio y un cronómetro del móvil a la vista.

### Grabación: una sola toma

El reloj de pared **W** cuenta desde que el terminal imprime `Dashboard: …` y `Decision: …`; justo
después arranca el mundo. A 60×, W = 1 s es 1 min simulado: **hora simulada = 07:00 + W** (hasta la pausa).

| W (pared) | Hora simulada | Ventana | Qué se hace |
|---|---|---|---|
| — | — | Terminal | OBS graba. Lanza `DEMO_MANUAL=1 make demo-final`. Levanta el compose desde cero, carga referencia y calibración (1–2 min). |
| 0 s | 07:00 | Terminal | Aparecen `Dashboard:` y `Decision:`. Arranca el cronómetro. |
| 0–5 s | 07:00–07:05 | Pestaña 3, pasajero | En cuanto salga `Decision:`, F5 y **clic en S04** en el plano. Si pone «esperando el primer sondeo», vuelve a pinchar S04: cada clic actualiza. Cuando la tarjeta de la línea 19 tenga hora, ratón quieto **3 s**. La página se actualiza sola cada 5 s (5 min simulados): pasa a Grafana antes de que cambie. |
| 5–8 s | 07:05–07:08 | Pestaña 1, Grafana | Recarga (F5). Ratón fuera. Esta imagen vacía es la del recorrido de paneles (se congela al montar). |
| 8–55 s | 07:08–07:55 | Grafana | No toques nada. |
| 55 s | 07:55 | Grafana | Pasa el ratón por «Estado de la red» y pulsa `v` (vista de un panel). |
| 75 s | 08:15 | Grafana | `Esc`; ratón sobre «Indicador en el tiempo», `v`. |
| 105 s | 08:45 | Grafana | `Esc`; ratón sobre «Alertas abiertas», `v`. Aparece la fila de la línea 19. |
| ~108 s | 08:47 | Grafana | El mundo se para (el reloj se queda en 08:47). `Esc`; ratón sobre «Recomendación de la alerta seleccionada», `v`. Si sale vacía, F5 una vez. |
| pausa | 08:47 | Pestaña 2, operador | F5. Deja la tabla 20 s sin mover el ratón; luego desplaza a la derecha hasta «Retraso a bordo», «Pros» y «Contras» y deja 10 s. **Apunta el retraso a bordo de las tres filas.** |
| pausa | 08:47 | Pestaña 3, pasajero | **No recargues ni elijas nada**: S04 sigue elegida y la página se pone al día sola. Espera a que el reloj marque 08:47 o 08:48 y el tramo 1 esté en rojo (5 s como mucho; si no, clic en S04). Deja la toma **6 s**: 3 con el ratón junto al tramo 1 y 3 junto al aviso de la línea 19. |
| pausa | 08:47 → 08:48 | Pestaña 2, operador | Pulsa **Aplicar** en la fila 1. Sale `201 …` y los botones se desactivan. El mundo sigue. La pausa entera debe quedar por debajo de 300 s (si no, el mundo sigue solo y la decisión ya no cuenta como manual). |
| +0–5 s | 08:48–08:53 | Pestaña 1, Grafana | `Esc` si estaba en vista de panel; ratón sobre «Línea temporal», `v`: decisión 08:48, hold. |
| +5–45 s | 08:53–09:33 | Grafana | `Esc`; «Indicador en el tiempo», `v`: el c<sub>vh</sub> vuelve a la franja. |
| +45 s en adelante | ~09:35–10:00 | Grafana | `Esc`; «Línea temporal», `v`. Espera a que aparezca «recovered · 09:00 · 12». En la pasada manual de prueba la verificación llegó 64 s de pared después de la decisión. Deja 10 s. |
| fin | 10:30 | Terminal | `Esc`, Alt+Tab al terminal y espera las comprobaciones finales sin error. Para OBS. |

### Montaje (de ~8 min de bruto a 5:00)

| Tramo del vídeo | Duración | Material | Edición |
|---|---:|---|---|
| 0:00–0:15 | 0:15 | Terminal, del comando a `Dashboard:` | Acelerado ×8 |
| 0:15–1:50 | 1:35 | Grafana a las 07:05 | **Imagen congelada**; zoom (Clipchamp) a un panel cada vez, en el orden de la tabla B |
| 1:50–2:10 | 0:20 | Estado de la red, 07:55–08:15 | Tiempo real |
| 2:10–2:40 | 0:30 | Indicador en el tiempo, 08:15–08:45 | Tiempo real |
| 2:40–2:55 | 0:15 | Alertas abiertas, 08:45–08:47 | Tiempo real |
| 2:55–3:40 | 0:45 | Recomendación (Grafana) y página del operador, 08:47 | Corta lo que sobre de la pausa |
| 3:40–3:55 | 0:15 | Operador: clic en Aplicar | Tiempo real |
| 3:55–4:15 | 0:20 | Línea temporal y después Indicador, 08:48–09:30 | Acelerado ×2 |
| 4:15–4:35 | 0:20 | Línea temporal con «recovered» | Corta la espera |
| 4:35–5:00 | 0:25 | Pasajero: toma de las 07:0x (11 s) y toma de la pausa (14 s) | Congela cada toma. En la segunda, zoom al plano y luego a la tarjeta de la 19 |

Subtítulos: importa `demo_en.srt` y ajusta los tiempos al montaje final. Fundido de 0,3 s entre tramos.
Lleva el `.mp4` en un USB además de en la nube: el mapa necesita internet, el vídeo no.

---

## B. Narración en directo (P3)

Un panel cada vez. P3 dice la hora simulada en voz alta cada vez que cambia de tramo.

| Vídeo | Hora simulada | En pantalla (panel que mirar) | Lo que dice P3 |
|---|---|---|---|
| 0:00 | — | Terminal | Un solo comando levanta todo desde cero: broker, bases de datos, Kafka, Grafana y los siete servicios, y el mundo simulado arranca a las siete de la mañana. |
| 0:15 | 07:05 | Grafana entera, congelada; zoom a **Hora simulada** | Primero, el reloj. Son las siete y cinco, hora simulada de Madrid. Todo lo demás se lee contra él: a sesenta veces, cada banda de quince minutos pasa en quince segundos. |
| 0:35 | 07:05 | Zoom a **Alertas activas · Ternas fuera de rango · Servicios sanos** | Arriba, tres contadores: alertas abiertas, cero; combinaciones de línea, sentido y tramo fuera de rango en la última banda, cero; y servicios vivos, siete de siete. |
| 0:55 | 07:05 | Zoom a **Estado de la red** | Esta es la tabla principal: una fila por línea y tramo, una columna por banda, y en cada celda el nivel de servicio, de la A a la F. Verde es dentro del rango; amarillo, aviso; naranja y rojo, fuera. Todavía está vacía: no se ha cerrado ninguna banda. |
| 1:20 | 07:05 | Zoom a **Indicador en el tiempo** | Aquí, el c v h de cada línea y tramo a lo largo de la mañana, sobre las franjas de los niveles de servicio. Las líneas verticales marcan cuándo se abre y se cierra cada alerta. |
| 1:35 | 07:05 | Zoom a **Recomendación · Decisión · Línea temporal** | Y abajo, lo nuevo de este hito: el ranking de la alerta, el enlace a la página de decisión y la línea temporal alerta, recomendación, decisión, recuperación. |
| 1:50 | 07:55 → 08:15 | **Estado de la red** | Son las ocho. Una salida de la línea diecinueve sale con un intervalo entero de retraso. El sistema no lo sabe: tiene que encontrarlo en los datos. Y a las ocho todavía no se ve nada. |
| 2:10 | 08:15 → 08:45 | **Indicador en el tiempo** | Ocho y cuarto, ocho y media. El hueco viaja por el tramo uno, los autobuses se agrupan y el c v h de la diecinueve sale de la franja. EWMA y CUSUM van acumulando evidencia. |
| 2:40 | 08:45 | **Alertas abiertas** | Ocho cuarenta y cinco: se abre la alerta. Línea diecinueve, tramo uno, acción requerida. Tres bandas después del fallo, como en la validación. |
| 2:55 | 08:47 | **Recomendación** (Grafana) | Ocho cuarenta y siete. En menos de un segundo la nube devuelve el ranking, y en este modo el mundo se para para que el operador pueda leerlo. Retener en S cero cuatro: A baja de doscientos dieciséis a ciento setenta y siete, D de cero coma dieciocho. Retener en S cero ocho: cero coma cero nueve. Y no hacer nada. |
| 3:20 | 08:47 (parado) | Página del operador, columnas Recuperación, Retraso a bordo, Contras | En la página del operador, la recuperación simulada es veintiocho minutos en las tres: es el suelo de banda, no una diferencia. Y aquí está la contra: retener en S cero cuatro añade ⟦X⟧ minutos-pasajero de retraso a bordo. El ranking no lo descuenta; lo enseña para que decida el operador. |
| 3:40 | 08:47 → 08:48 | Página del operador, botón Aplicar | El operador acepta la primera. La decisión queda registrada una sola vez, con la hora del fog: ocho cuarenta y ocho. El mundo sigue. |
| 3:55 | 08:48 → 09:30 | **Línea temporal**, después **Indicador en el tiempo** | El mundo aplica la retención en S cero cuatro, a cinco autobuses. Nueve en punto, nueve y cuarto: el indicador vuelve a la franja. |
| 4:15 | ~09:35 | **Línea temporal** | Y la nube lo verifica con datos observados: recuperada, con fecha de las nueve en punto, doce minutos después de la decisión. Doce minutos es justo lo que faltaba hasta el siguiente límite de banda: es el suelo de la medida. |
| 4:35 | 07:00 y 08:47 | Página del pasajero, S04, línea 19 | El pasajero pincha su parada, S cero cuatro. Antes del fallo, la diecinueve llega entre las siete y cuatro y las siete y siete, nueve de cada diez veces. Durante la alerta, el plano se pone rojo. Próximo autobús: de cero a dos minutos, con un aviso de fiabilidad baja en este tramo. El intervalo y el aviso salen del fog, sin la nube. |
| 5:00 | — | Fin del vídeo | (Vuelve al deck, diapositiva 19.) |

El reloj de la imagen congelada de Grafana (0:15) puede marcar de 07:05 a 07:08. Di la hora que se vea,
y corrígela en el subtítulo 3.

El intervalo de la primera toma del pasajero depende del sondeo que salga. Di el que se vea en el vídeo
y corrígelo en el subtítulo 17:

| Reloj de la página | Se lee | Minutos |
|---|---|---|
| **07:00:30** | **07:04 y 07:07** | 3–7 |
| 07:01:00 | 07:03 y 07:07 | 2–6 |
| 07:01:30 | 07:04 y 07:07 | 2–5 |
| 07:02:00 | 07:04 y 07:06 | 2–4 |
| 07:02:30 | 07:04 y 07:06 | 1–4 |
| 07:03:00 | 07:03 y 07:06 | 0–3 |
| 07:03:30 | 07:03 y 07:06 | 0–2 |
| 07:04:00 | 07:04 y 07:06 | 0–2 |
| 07:04:30 en adelante | ya es el autobús siguiente (07:11 y 07:16): repite la toma | 7–11 |

En la pausa, «de cero a dos minutos» vale para los dos sondeos posibles, 08:47:30 y 08:48:00.

---

## C. Qué cubre la narración

| Contenido pedido | Dónde |
|---|---|
| Dashboard vacío, panel a panel | 0:15–1:50: seis tramos de 15–25 s. Con 5 min no caben los 13 paneles a 20–30 s cada uno: se agrupan los tres contadores y los tres paneles de abajo, y se omiten Mapa, OTP y Salud |
| El fallo | 1:50, 08:00 |
| La alerta | 2:40, 08:45 |
| El ranking con su D, sus contras y el retraso a bordo | 2:55–3:40, 08:47 |
| La decisión del operador | 3:40, 08:48 |
| El hold aplicado | 3:55, 08:48–09:30 |
| La recuperación | 4:15, recovered 09:00, 720 s |
| El intervalo que ve el pasajero | 4:35, antes y durante |
| Hora simulada en voz alta, un panel cada vez (H4) | Cada fila de la tabla B dice la hora y nombra un panel |

## D. Subtítulos

`docs/presentation/demo_en.srt`: en inglés, con los tiempos del montaje de arriba. Se ajustan después
de grabar. Los huecos ⟦X⟧ se rellenan con el retraso a bordo que muestre la página.

## Recuento

| Bloque | Palabras | Tiempo de vídeo |
|---|---:|---:|
| Narración de P3 (15 tramos) | 556 | 5:00 (≈ 111 palabras por minuto, con pausas para mirar) |
