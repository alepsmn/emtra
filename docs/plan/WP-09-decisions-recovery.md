# WP9 — Decisión del operador y verificación de la recuperación (F11)

**Hito:** H5 · **Depende de:** WP8

## 9.1 OperatorAPI (`services/operator_api/`, FastAPI, fog)
- `GET /alerts/{alert_id}/recommendation` → última recomendación (FogStore).
- `POST /decisions` `{alert_id, recommendation_id, choice: int | "declined", operator_id}` → 404 si la recomendación no existe, 409 si ya tiene decisión → publica `fog/decisions/{alert_id}` con `action` y `params` copiados del candidato elegido (`no_action` si `declined`).
- `GET /ui/alerts/{alert_id}` → página HTML mínima (plantilla del servidor, sin framework) con la tabla de candidatos y un botón por candidato más "rechazar".
- Sin autenticación (limitación declarada).

## 9.2 El mundo aplica la decisión (`sim/world.py`)
Suscrito a `fog/decisions/#`. Si `action == "hold"`: instala `HoldPolicy(**params)` en esa línea desde `decided_at`. La política se retira cuando llega el `recovery` de esa alerta.

## 9.3 Verificación (`services/action_planner/recovery.py`)
- Al recibir `emtra.decisions.v1`: seguir `emtra.status.v1` de la terna hasta 2 bandas seguidas `inside` o hasta el horizonte (default 90 min de tiempo de evento).
- Emitir `emtra.recovery`: `recovery_time_s` desde `decided_at`; `peak_deviation` observado; `damping_sim_mean/ci95` = el D del candidato elegido en la recomendación (`None` si era respaldo). El caso sin acción no es observable: se declara así (sección 2.2 del H3).
- Una decisión `declined` también genera `recovery`: es el caso "no acción" observado.
- Núcleo puro (`RecoveryTracker`) que recibe decisiones y estados.

## 9.4 Monitor y dashboard
- El Monitor persiste `decisions` (de `fog/decisions`) y `recoveries` (de `fog/recoveries`).
- Paneles nuevos en `emtra-operator`: ranking de la recomendación de la alerta seleccionada (candidatos, D e IC, marca `fallback`), enlace a `/ui/alerts/{alert_id}`, y línea temporal alerta → recomendación → decisión → recuperación (`v_alert_timeline`).

## 9.5 Añadidos de revisión
Decididos en revisión antes de empezar el WP; vinculantes como el resto del spec.

1. **A qué recomendación se refiere la decisión.** Una alerta puede tener varias recomendaciones: el respaldo y luego la real, o una nueva petición si cambia `distance_to_range`.
   - `POST /decisions` solo se acepta si `recommendation_id` es la **última** recomendación de la alerta y la alerta **no tiene ya una decisión**. En cualquier otro caso, 409.
   - `GET /ui/alerts/{id}` muestra siempre la última.
   - Test de aceptación: llega el respaldo, después la recomendación real; una decisión sobre el respaldo da 409 y una sobre la real se acepta (`test_decision_only_on_latest_recommendation`). Este caso no se ejercitó en WP8.
2. **El mundo aplica la decisión sin carreras.**
   - El callback MQTT de `fog/decisions` no toca el estado del simulador. Mete la decisión en una cola, y un proceso SimPy la aplica en el siguiente paso, con `decided_at` como hora de instalación.
   - El hold se instala solo en la línea y el punto de control del candidato elegido.
   - Se retira al llegar el `recovery` de esa alerta.
   - Una decisión `declined` no instala nada.
3. **El puente descarta en silencio los mensajes repetidos.** El outbox no se purga y los `msg_id` son deterministas. Si se repite un mundo con la misma semilla sin borrar `data/bridge`, `data/lake` y el volumen de Kafka, el puente descarta todo sin avisar.
   - `test_closed_loop` y cualquier test que pase por el puente usan un outbox y un lake temporales, con el patrón de `tests/acceptance/wp07/helpers.py`, y un estado de Kafka limpio.
   - Un script de demo, si se añade, limpia igual que `scripts/demo_v1.sh`.
4. **El horizonte y el tiempo de recuperación van en tiempo de evento**, nunca en reloj de pared (regla dura 2).
5. **Modo pausa solo para la demo** (`pause_on_recommendation`, por defecto `false`, en la config del mundo). Sirve para que, a 60×, el operador tenga tiempo de hacer clic en la demo grabada. En operación no aplica: lo que rige es el respaldo.
   - **Cuándo pausa:** al llegar a `fog/recommendations/{alert_id}` la primera recomendación de una alerta.
   - **Cuándo reanuda:** al llegar `fog/decisions/{alert_id}`, o pasado `pause_max_wall_s` (por defecto 300).
   - **Retomar el ritmo:** el mundo usa `simpy.rt.RealtimeEnvironment(strict=False)`. Al reanudar, llama a `env.sync()`; si no, el mundo corre sin dormir hasta recuperar el tiempo pausado. Un test unitario comprueba que, tras una pausa, el tiempo simulado no salta.
   - **Temporizadores que cuentan reloj de pared:** revisarlos todos (el presupuesto de la recomendación en el Monitor, los latidos de salud y cualquier otro) y escribir en el REPORT, uno por uno, si la pausa les afecta. Ninguno debe disparar un respaldo ni marcar un servicio como caído por culpa de la pausa.
   - **Si se complica, no se hace.** Si no sale con un cambio pequeño en `sim/world.py` y su test, se deja sin hacer y se explica en el REPORT. No bloquea el WP.
6. **Recomendaciones después de la decisión** (añadido en la revisión de WP9; cambia el comportamiento de WP8, DEVIATIONS 39).
   - El Monitor no publica peticiones de recomendación para una alerta que ya tiene decisión, también `declined`. La regla de `rerequest_distance_delta` de WP8 aplica solo a alertas sin decisión. Test unitario.
   - `v_alert_timeline` une `decisions` por `recommendation_id`, no por `alert_id`: la decisión aparece solo en la fila de la recomendación decidida. `recoveries` se une por `decision_id`.
   - `GET /ui/alerts/{id}` y el panel de ranking muestran la recomendación decidida si la alerta tiene decisión; si no, la última (corrige el punto 1 para alertas decididas). Cubre la carrera de una petición que ya estaba en vuelo al decidir. Test de aceptación en `test_extra.py`.

Fuera de alcance: autenticación, acciones distintas del hold, frameworks de frontend.

## Aceptación (`tests/acceptance/wp09/`)
```python
def test_decision_requires_existing_recommendation():   # 404
def test_one_decision_per_recommendation():             # segunda -> 409
def test_recovery_tracker_recovered():                  # outside, outside, inside, inside -> recovered; tiempo y pico exactos
def test_recovery_tracker_horizon():                    # nunca vuelve -> not_recovered_within_horizon
def test_declined_is_recorded_as_no_action():
def test_decision_only_on_latest_recommendation():  # 9.5, punto 1: respaldo y luego la real
# integración (make it):
def test_closed_loop():       # mundo con dispatch_delay alta -> alerta -> recomendación -> POST decisión hold -> truth_arrivals con hold_s > 0 tras decided_at -> recovery en FogStore; los 4 eventos comparten correlation_id
```

## Checklist
- [x] `v_alert_timeline` devuelve los cuatro eventos de la alerta de la demo.
- [x] Capturas de los paneles nuevos en `docs/plan/reports/wp09/`.
