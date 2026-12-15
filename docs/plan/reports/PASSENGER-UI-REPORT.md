# PASSENGER-UI — REPORT

Cambio acotado de la página de pasajero (F12) para la demo de H5. No es un WP del plan. Rama
`passenger-ui`, desde `main` (3e6f904). Sin merge ni push.

## Hecho

- `GET /board` y `GET /network`, aditivos. `/arrival` y `/stops` no cambian. Los modelos están en
  `contracts/passenger.py`, la lógica en funciones puras de `services/passenger_info/core.py` y las
  consultas en el adaptador. `/arrival` y `/board` comparten la misma consulta SQL y el mismo
  `PassengerState.arrival`.
- Página nueva: `index.html`, `static/passenger.css` y `static/passenger.js`, servidos por FastAPI. Sin
  CDN, npm ni build. Plano SVG con los dos tramos coloreados y etiquetados, parada por clic o teclado,
  una tarjeta por línea con dos autobuses como mucho, refresco cada 5 s, columna única por debajo de
  700 px y modo oscuro.
- INTERFACES §11 y fila 47 de DEVIATIONS, en el mismo commit que los contratos.
- 9 tests unitarios en `tests/unit/test_passenger_board.py`.
- Capturas a 1920×1080: `docs/presentation/capturas/pasajero_0700.png` y `pasajero_0847.png`.

**Diseño de Mariano:** del PR (8e4b021) se tomaron la paleta verde, las tarjetas y el modo oscuro; ni
su backend, ni Leaflet, ni su código JS.

## No hecho / en rojo (con motivo)

- Nada en rojo. `make it` completo no se ha ejecutado; sí `make accept WP=11`, que incluye su test de
  integración.
- `pasajero_0847.png` marca **08:48:00**, no 08:47:30: en esa ejecución la pausa cayó un sondeo más
  tarde (ver «Resultados medidos»).

## Supuestos y decisiones tomadas

1. **«Alerta» en el plano es `outside` en la última banda, no una alerta abierta.** Es lo que pide el
   encargo, pero en la demo no coincide siempre con Grafana:
   - A las 08:47 salen en rojo **los dos tramos**. La línea 19 también está fuera de rango en el
     tramo 2 (c_vh 0,49 en la banda de las 08:30), aunque la única alerta abierta es la del tramo 1.
   - El tramo 1 también está en rojo de ~07:17 a ~07:32, antes del fallo, por la banda de arranque, y
     el 2 sigue en rojo hasta después de las 09:15. Conviene enseñar la página solo en los dos
     momentos del guion.
2. **A las 07:00 el tramo sale «Sin datos», en gris**, porque no se ha cerrado ninguna banda. No se
   puede decir «tramo normal» en esa toma.
3. **Horas de reloj con el mismo redondeo hacia fuera que los minutos**: `floor` en el extremo inferior
   y `ceil` en el superior, al minuto. Nunca enseña una ventana más estrecha que el intervalo.
4. **Autobuses que ya no están en los sondeos.** El último sondeo de una pareja sobrevive a su autobús,
   y `/arrival` lo sigue devolviendo. La página no lo muestra si tiene 60 s o más respecto a `as_of`:
   pone «Sin estimación de llegada ahora mismo». Sin esto, en la primera pasada C1 anunciaba a las
   08:47:30 un autobús «entre 08:46 y 08:48». `/board` sí lo devuelve, igual que `/arrival`. En la
   pausa, las líneas 170 y C1 salen así en S04.
5. `headway_s` es la separación entre los `sched_arrival` anterior y posterior a `as_of`. A las 07:00 la
   línea 19 dice «cada 10 min», el último hueco de la franja de antes de las 7; después, «cada 6 min».
6. `as_of` es nulo antes del primer sondeo; la página dice «esperando el primer sondeo».
7. Con τ > 15 min no se dibuja la marca: se escribe «estimación puntual: 22 min →» en el extremo.
8. El navegador ralentiza los temporizadores de las pestañas ocultas. La página se refresca al volver a
   mostrarse. Este aviso (`visibilitychange`) no se ha probado con un cambio real de pestaña.

## Cómo reproducir (un comando) y cuánto tarda

`DEMO_MANUAL=1 make demo-final`, unos 6 min, y `http://127.0.0.1:8001/`. Tests: `make lint test` (~2 min)
y `make accept WP=11` (~40 s).

## Resultados medidos

- `make lint test`: 161 pasan. `make accept WP=11`: 10 pasan. Tras el último ajuste (decisión 4, solo
  JS) se repitieron `make lint`, los 9 unitarios y la demo.
- Dos ejecuciones de `DEMO_MANUAL=1 make demo-final`, semilla 32, ambas con salida 0, `recovered` a las
  09:00 y 5 retenciones. La decisión la envió un script a `/decisions`, no un clic en la página.
- Las capturas se hicieron con Chrome en modo headless y un clic de ratón en S04, sin errores de consola.

S04 · línea 19, página frente a `results.json`:

| Momento | `results.json` (las dos ejecuciones) | Página, ejecución 1 | Página, ejecución 2 (capturas) |
|---|---|---|---|
| Antes | sondeo 07:00:30, 239–386 s, sin aviso | 07:00:30 · 07:04 y 07:07 · 3–7 min: coincide | igual: coincide |
| Pausa | sondeo 08:47:30, 7–99 s, con aviso | 08:47:30 · 08:47 y 08:50 · 0–2 min: coincide | 08:48:00 · 08:48 y 08:50 · 0–2 min: es el sondeo siguiente |
| Tramo 1 en la pausa | — | Alerta | Alerta |

`results.json` guarda el primer sondeo con aviso. La pausa llega cuando la nube responde: en la
ejecución 1 fue en ese mismo sondeo y en la 2, 30 s simulados después. En las dos, el primer autobús de
`/board` es igual campo a campo a `/arrival`. Por lo mismo, `decided_at` fue 08:47:30 y 08:48:00, y
`recovery_time_s`, 750 y 720 s. Si la toma buena sale con 750, «doce minutos» pasa a «doce minutos y
medio».

## Filas añadidas a DEVIATIONS.md

47: endpoints aditivos para la página y plano esquemático en vez de mapa.

---

## Pasos para `guion_demo.md`

### Tabla de grabación: sustituyen a las filas del pasajero

La fila de 0–3 s pasa a 0–5 s, así que Grafana (F5 e imagen vacía) pasa a 5–8 s, 07:05–07:08.

| W (pared) | Hora simulada | Ventana | Qué se hace |
|---|---|---|---|
| 0–5 s | 07:00–07:05 | Pestaña 3, pasajero | En cuanto salga `Decision:`, F5 y **clic en S04** en el plano. Si pone «esperando el primer sondeo», vuelve a pinchar S04: cada clic actualiza. Cuando la tarjeta de la línea 19 tenga hora, ratón quieto **3 s**. La página se actualiza sola cada 5 s (5 min simulados): pasa a Grafana antes de que cambie. |
| pausa | 08:47 | Pestaña 3, pasajero | **No recargues ni elijas nada**: S04 sigue elegida y la página se pone al día sola. Espera a que el reloj marque 08:47 o 08:48 y el tramo 1 esté en rojo (5 s como mucho; si no, clic en S04). Deja la toma **6 s**: 3 con el ratón junto al tramo 1 y 3 junto al aviso de la línea 19. |

En la preparación, pestaña 3: `http://127.0.0.1:8001/`. No la enseñes entre las dos tomas: el plano
también se pone rojo de 07:17 a 07:32, antes del fallo.

### Montaje

| Tramo del vídeo | Duración | Material | Edición |
|---|---:|---|---|
| 4:35–5:00 | 0:25 | Pasajero: toma de las 07:0x (11 s) y toma de la pausa (14 s) | Congela cada toma. En la segunda, zoom al plano y luego a la tarjeta de la 19 |

### Narración, 4:35

| Vídeo | Hora simulada | En pantalla | Lo que dice Juan |
|---|---|---|---|
| 4:35 | 07:00 y 08:47 | Página del pasajero, S04, línea 19 | El pasajero pincha su parada, S cero cuatro. Antes del fallo, la diecinueve llega entre las siete y cuatro y las siete y siete, nueve de cada diez veces. Durante la alerta, el plano se pone rojo. Próximo autobús: de cero a dos minutos, con un aviso de fiabilidad baja en este tramo. El intervalo y el aviso salen del fog, sin la nube. |

El intervalo de la primera toma depende del sondeo que salga. Di el que se vea en el vídeo:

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

En la pausa, «de cero a dos minutos» vale para los dos sondeos posibles: 08:47:30 (08:47 y 08:50) y
08:48:00 (08:48 y 08:50).

Si preguntan por el tramo 2 en rojo: la línea 19 también está fuera de rango ahí; el plano pinta el
estado de la última banda, y la alerta con acción requerida es la del tramo 1.

El subtítulo de `demo_en.srt` para 4:35 hay que ajustarlo a esta narración.
