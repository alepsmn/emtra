# WP-09 — REPORT

Rama `wp-09-decisions-recovery` (desde `main`, con WP8 marcado). Sin merge ni push.

## Hecho
- **Primer commit** (`ad631e9`): tests de aceptación en rojo, sección **9.5 Añadidos de revisión** en el spec (los 5 puntos tal como se decidieron) y **fila 37** de DEVIATIONS (modo pausa).
- **OperatorAPI** (`services/operator_api/`). `core.py` puro: regla de "última recomendación", una decisión por alerta, `make_decision` (acción y `params` copiados del candidato; `no_action` y `{}` si `declined`). `app.py`: FastAPI con almacén, publicador y reloj de evento inyectados; `GET /alerts/{id}/recommendation`, `POST /decisions` (201 / 404 / 409 / 422), `GET /ui/alerts/{id}` (HTML de plantilla en el servidor, un botón por candidato y "Rechazar", `fetch` sin framework). `__main__.py`: lee FogStore, publica `fog/decisions/{alert_id}` a QoS 1 esperando el PUBACK, latido `operator_api`. Sin autenticación. Puerto en `config/operator_api.yaml` (8000). `make up` la arranca y `make down` la para (`scripts/demo_v1.sh cloud|stop`).
- **Verificación** (`services/action_planner/recovery.py`, `RecoveryTracker` puro, tiempo de evento): sigue el estado de la terna de la alerta tras `decided_at` hasta 2 bandas `inside` seguidas o el horizonte (`recovery_horizon_s: 5400` en `config/action_planner.yaml`). Emite `emtra.recovery` con `correlation_id = alert_id`. Va dentro del proceso del ActionPlanner, que ahora consume también `emtra.decisions.v1` y `emtra.status.v1` y produce `emtra.recoveries.v1`.
- **Mundo** (`sim/world.py`): `WorldControl`. Los callbacks MQTT (`fog/decisions`, `fog/recoveries`, `fog/recommendations`) solo encolan; un proceso SimPy aplica la cola cada `control_step_s` (1 s simulado). Hold instalado en la línea y el punto de control del candidato desde `decided_at`, retirado al llegar el `recovery`; `declined` no instala nada; duplicados ignorados. Suscriptor con sesión limpia (un mundo nuevo no recibe decisiones de mundos anteriores). `config/world.yaml`.
- **Modo pausa de demo** (9.5 punto 5): hecho, cabe en `WorldControl.run` (≈ 10 líneas) más su config. Ver "Temporizadores".
- **Monitor**: persiste `decisions` y `recoveries` (de `fog/decisions/#` y `fog/recoveries/#`), deduplicando por `msg_id` y con `ON CONFLICT DO NOTHING`.
- **Grafana** (`emtra-operator`): variable `alert` (alertas `action_required`, la más reciente primero) y 3 paneles: ranking de la última recomendación de la alerta (candidatos, A, D e IC, recuperación simulada, marca respaldo/simulada), enlace a `/ui/alerts/${alert}`, y línea temporal desde `v_alert_timeline`. Capturas en `docs/plan/reports/wp09/` (`dashboard.png`, `ui_alert.png`).
- **Tests**: los 6 del spec + el del punto 1 (`test_decision_only_on_latest_recommendation`) en `test_wp09.py`; 6 extra en `test_extra.py` (hold aplicado solo entre `decided_at` y el `recovery` y solo en la línea/parada elegidas; `declined` y duplicados; pausa que reanuda por decisión sin salto de tiempo; pausa que reanuda por `pause_max_wall_s`; sin pausa por defecto; config por defecto).
- **Contratos**: INTERFACES §5 y `topics.yaml` listan al World como consumidor de `fog/recoveries` y (solo pausa) `fog/recommendations` — **fila 38** de DEVIATIONS. RUNBOOK: fila de `make accept WP=09` y dos de diagnóstico.

## No hecho / en rojo (con motivo)
**Nada en rojo** en la ejecución final (ver "Cómo reproducir").

Cosas a saber:
1. **Primer intento de `test_closed_loop` en rojo por el puente, no por WP9.** Con Kafka recién arrancado (en frío), el puente murió a los 68 s: `Failed to acquire idempotence PID ... Coordinator load in progress`, luego `FATAL ... OUT_OF_ORDER_SEQUENCE_NUMBER / INVALID_PRODUCER_EPOCH` y excepción no capturada en `Sender.step`. Sin puente no llegó ningún estado al tracker (15 mensajes en `emtra.status.v1`). Con Kafka ya caliente no se repitió. Es un defecto del puente de WP7 (no se recupera de un error fatal del productor idempotente); no lo he tocado. Lo dejo propuesto como tarea aparte.
2. **El modo pausa solo está probado con tests unitarios** (entorno en tiempo real a 100×, sin MQTT). No lo he ejercitado en un mundo vivo con el stack: ningún test ni demo de este WP lo activa. Lo usará la demo final (WP12).
3. **No hay script de demo nuevo.** "La alerta de la demo" de este REPORT es la de `test_closed_loop`, cuyo escenario es el de la demo final de WP12 (semilla 42, `dispatch_delay` alto de la 19 a las 08:00). `make demo-final` sigue siendo de WP12.
4. **El Monitor sigue pidiendo recomendaciones después de la decisión** (regla de WP8: nueva petición si `distance_to_range` cambia > 0,05). En la demo la alerta tuvo 2 recomendaciones: la de las 08:15, decidida, y otra de las 08:30. Consecuencias: el panel de ranking y la página muestran la de las 08:30 (rank 1 = S04), no la decidida (rank 1 = S08); `v_alert_timeline` une `decisions` por `alert_id` y repite la decisión en las dos filas. No es un error de la regla del punto 1 (la página muestra siempre la última, y está bloqueada porque ya hay decisión), pero confunde al leer. Opciones: (a) el Monitor deja de pedir cuando la alerta tiene decisión; (b) el panel muestra la decidida si existe. No hecho: cambia comportamiento de WP8 / la vista; lo decidís vosotros.
5. **El estado del tracker vive en memoria.** Si el ActionPlanner se reinicia entre una decisión y su recuperación, esa verificación se pierde (los offsets ya están confirmados). Igual que el resto de servicios con estado en memoria (el Monitor cierra sus alertas al reiniciar).
6. **`test_wp05.py` modificado** (test de aceptación de WP5): fijaba el dashboard exacto (5 paneles, 2 variables) y WP9 exige paneles nuevos en el mismo dashboard. Ahora exige que los 5 paneles de H4 vayan primero, en su orden, y las variables `line`, `segment` primero; aplica las mismas comprobaciones de consulta a todos los paneles con consulta (el de enlace es de texto, sin consulta) y sustituye `${alert}` al ejecutarlas. No se ha relajado ningún umbral. **`dashboard-v2` toca el mismo JSON y el mismo test**: el merge de las dos ramas tendrá conflictos en los dos ficheros.
7. `docs/design/h5_sections.md` no lo he tocado (hueco de WP9 sin rellenar).

## Supuestos y decisiones tomadas
Decisiones de revisión aplicadas (9.5, no reabiertas): 1–5 tal cual. Mías, a revisar:
- **"Última recomendación"** = mayor `event_time`; a igual `event_time` (misma petición) la simulada va después del respaldo. Es el orden de llegada en todos los casos salvo una carrera (el respaldo se publica justo cuando la simulada ya está en la cola del Monitor), y en esa carrera da la simulada, que es la buena. Sin columna nueva en FogStore. El panel de Grafana usa el mismo orden.
- **409 robusto ante dos POST seguidos**: el Monitor escribe `decisions` de forma asíncrona, así que la API comprueba, bajo un cerrojo, su propio conjunto de alertas decididas además de FogStore.
- **`decided_at`** (tiempo de evento) = última marca de agua que ha visto la OperatorAPI en `fog/watermark`, nunca anterior al `event_time` de la recomendación. La marca de agua va ≈ 30–90 s simulados por detrás del mundo; el mundo instala el hold en `max(decided_at, paso actual)`, o sea en el paso siguiente.
- **`decision_id`** = `uuid5` del `recommendation_id` (determinista, una decisión por recomendación).
- **Choice inválido** (rank inexistente) → 422 (el spec no lo dice).
- **Recuperación**: bandas de la terna con inicio ≥ `decided_at` y fin ≤ `decided_at` + horizonte. `recovered_at` = inicio de la primera de las 2 bandas `inside` seguidas — la misma definición que el evaluador de WP8 usa para `recovery_time_mean_s`, para que observado y simulado se comparen. Se emite al cerrarse la segunda. `insufficient_data` o `warning` rompen la racha. **No recuperada**: se emite al llegar una banda de la terna que termina después del horizonte; su `event_time` es el fin del horizonte. Si el mundo acaba antes, no se emite nada (por eso el mundo del test llega a las 10:15).
- **`peak_deviation`** = máxima distancia al rango (positiva = fuera) de las bandas consideradas; 0 si ninguna tiene valor (el contrato no admite `None`). En la demo sale negativa (−0,047): tras la decisión la terna ya no volvió a salir del rango.
- **`damping_sim_*` de un `declined`** = D del candidato `no_action` de esa recomendación (0, IC [0; 0]); `None` si era respaldo. El tracker conoce las recomendaciones simuladas porque las produce el mismo proceso; los respaldos nunca llegan a la nube.
- **Orden entre topics de Kafka**: no hay garantía entre `emtra.status.v1` y `emtra.decisions.v1`; el tracker guarda los estados por terna y los reproduce cuando llega la decisión (probado en `test_recovery_tracker_recovered`).
- **El mundo lleva siempre `WorldControl` como política**: sin decisiones devuelve 0 s de hold, igual que `NoAction`. Añade un evento de SimPy por segundo simulado que no toca el estado; el orden relativo de los demás eventos no cambia. Comprobado con `test_live_equals_batch` de WP4 en `make it`.
- **Dependencias nuevas**: ninguna (`fastapi`, `uvicorn`, `httpx` ya estaban en `pyproject.toml`).

### Temporizadores de reloj de pared frente a la pausa (9.5 punto 5)
La pausa bloquea solo el hilo de SimPy del mundo (`threading.Event.wait`); los hilos de red de paho siguen vivos. Al reanudar, `env.sync()`.

| Temporizador | Dónde | ¿Le afecta la pausa? |
|---|---|---|
| Presupuesto de la recomendación (`FallbackTimer`, 120 s / speed) | Monitor | No. La pausa empieza cuando llega una recomendación: para esa petición el temporizador ya está cancelado (simulada) o ya ha disparado (respaldo). Otras peticiones pendientes de la misma banda las responde el ActionPlanner, que no se pausa. No puede nacer una petición nueva durante la pausa: la marca de agua está congelada. |
| Presupuesto del cálculo (`budget_s − budget_margin_s`) | ActionPlanner | No: tiempo de cómputo de la nube, que no se pausa. |
| Latidos de salud (10 s) | todos los servicios | No: hilo propio de cada servicio; el mundo no tiene latido. "Hace (s)" en Grafana sigue < 15 s. `snapshots_per_min` del Ingestor (total / tiempo desde que arrancó) baja durante la pausa; es informativo, sin umbral. |
| `health_max_age_s` (30 s) y `settle_stable_s` (5 s) | `scripts/demo_v1_check.py` | No: se evalúan después de que el mundo termina. Un script de demo que use la pausa no debe medir el "asentamiento" durante ella. |
| `rotate_max_s` (30 s) | cloud_sink | No: solo cierra la parte NDJSON en curso. |
| `cycle_s` (0,1 s) | puente | No: bucle de sondeo, sin plazo. |
| Keepalive MQTT, sesión de los consumidores Kafka | todos | No: hilos de red y bucles de sondeo propios siguen corriendo. |
| `publish_timeout_s` (10 s) | OperatorAPI | No: plazo de un PUBACK, independiente del mundo. |
| `grace_s`, `stale_stop_s`, `allowed_lateness_s`, horizonte de recuperación | Ingestor, Monitor, tracker | No: tiempo de evento; la pausa no lo hace avanzar. |
| `RealtimeEnvironment` del mundo | mundo | Sí, por diseño: sin `env.sync()` correría sin dormir hasta recuperar el tiempo pausado. Corregido con `env.sync()` (tests `test_pause_*`). |
| Plazos de los tests (`hours·3600/speed + 30 s`) | `tests/acceptance/wp08`, `wp09` | Sí, si se activara la pausa. Ningún test la activa; la demo de WP12 debe sumar `pause_max_wall_s` a su plazo. |

Ninguno dispara un respaldo ni marca un servicio como caído por culpa de la pausa.

## Cómo reproducir (un comando) y cuánto tarda
`make accept WP=09` (13 tests; necesita Docker). Partes ejecutadas por separado en la versión final: los 12 sin Docker en 4 s y `test_closed_loop` en 3 min 28 s (el mundo corre 06:00–10:15 a 60×); también dentro de `make it`.

Ejecuciones finales:
```
make lint test   -> ruff y mypy sin errores; 108 passed, 26 deselected (59 s)
make it          -> 19 passed, 7 failed (27 min 30 s)
```
**Los 7 rojos de `make it` no son de WP9** (todos los de WP4 vivo = batch, WP8 y WP9 pasan):
`test_demo_v1_end_to_end`, `test_demo_v1_repeatable`, `test_panel_queries_run` (WP5) y `test_heartbeat_reports_outbox_depth`, `test_outbox_survives_kafka_outage`, `test_bridge_restart_no_loss`, `test_cloud_to_fog_retained` (WP7). Causa: durante la ejecución había un `services.bridge` y un `services.cloud_sink` lanzados desde **otra copia del repo** (`/home/alex/emtra/emtra-dash`, vivos desde el 22-nov) contra el mismo Mosquitto y el mismo Kafka. `stop_procs` solo para los procesos cuyo directorio es este repo, así que siguieron vivos. Ese puente usa el client id MQTT `bridge`, el mismo que el puente de la demo v1 y el de los tests de WP7: el broker los expulsa por turnos (sus logs muestran `bridge ready` cada 2 s) y el outbox no se vacía; en la demo v1 el puente además murió con el error fatal de Kafka del punto 1 y la única comprobación que falla es "bridge online". Los tests de WP8 y WP9 usan client ids propios (`bridge-wp08`, `bridge-wp09`) y pasan. Probablemente también fue el desencadenante del primer rojo de `test_closed_loop` (punto 1), aunque no lo he demostrado. **Pendiente: parar esos dos procesos y repetir los 7** (no los he parado: no son de esta sesión).

## Resultados medidos (tablas/figuras que sirven al documento)

### Alerta de la demo: línea temporal (`v_alert_timeline`)
Escenario de la demo final (WP12): semilla 42, `dispatch_delay` alto de la línea 19 a las 08:00, mundo a 60×. Alerta `action_required` de la línea 19, tramo 1. Decisión: rank 1 de la recomendación de las 08:15, hold en S08. Horas de Madrid, tiempo de evento. Fuente: `runs/wp09/closed_loop.json` (ejecución verde final).

| Evento | Hora (evento) | Desde la alerta | Desde la decisión |
|---|---|---|---|
| Alerta `action_required` (`opened_at`) | 08:15:00 | 0 | — |
| Recomendación simulada (`recommended_at`; 30 réplicas) | 08:15:00 | 0 min | — |
| Decisión (`decided_at`; hold en S08, α = 0,6, máx. 120 s) | 08:18:00 | 3 min | 0 |
| Recuperación (`recovered_at`, estado `recovered`) | 08:30:00 | 15 min | 12 min (`recovery_time_s` = 720) |

La recomendación lleva el `event_time` de la petición, que es el fin de la banda que dispara la alerta (igual que `opened_at`); por eso sale 0. `v_alert_timeline` devuelve 2 filas para la alerta (recomendaciones de las 08:15 y 08:30), ambas con la decisión y la recuperación (ver "No hecho" 4).

| Medida | Valor |
|---|---|
| D simulada del candidato elegido (`damping_sim_mean`) | 0,139 |
| `peak_deviation` observado tras la decisión | −0,047 (la terna no volvió a salir del rango) |
| Buses retenidos en S08 (`truth_arrivals`, `hold_s > 0`) | 6, 407 s en total, de 08:20:17 a 09:01:38 |
| Retirada del hold | al llegar el `recovery` (≈ 09:02:30 simulado, cierre de la banda 08:45); último hold 09:01:38 |
| Reloj de pared: recomendación en FogStore → decisión aceptada (test) | 0,11 s |
| Reloj de pared: recomendación en FogStore → `recovery` en FogStore | 44,7 s (≈ 45 min simulados a 60×) |

Lectura honesta: la terna estaba ya `inside` en la primera banda completa tras la decisión (08:30), y la alerta se cerró a las 08:45. El `dispatch_delay` es transitorio y en esta semilla el tramo 1 vuelve solo; la recuperación observada no se puede atribuir al hold. El caso sin acción no es observable en el mismo mundo (H3 §2.2): para eso está D simulada.

### Capturas
`docs/plan/reports/wp09/dashboard.png` (paneles nuevos abajo, alerta de la demo seleccionada) y `docs/plan/reports/wp09/ui_alert.png` (página de decisión con la última recomendación, botones desactivados porque la alerta ya tiene decisión). Tomadas con Chrome sin cabeza sobre FogStore tras `test_closed_loop`, con los servicios ya parados (por eso "Hace (s)" en Salud está en rojo y queda abierta la alerta del tramo 2).

## Filas añadidas a DEVIATIONS.md
- 37: modo pausa solo para la demo (`pause_on_recommendation`, por defecto `false`; reanuda con la decisión o tras `pause_max_wall_s`; `env.sync()` al reanudar).
- 38: el mundo consume también `fog/recoveries` (retira el hold) y, solo para la pausa, `fog/recommendations`; aplica los mensajes por una cola leída por un proceso de la simulación. INTERFACES §5 y `topics.yaml` actualizados.
