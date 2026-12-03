# WP12 — Validación final (E3–E5) y demo final

**Hito:** H5 · **Depende de:** WP6–WP11 · Definiciones en [KPIS.md](KPIS.md).

## 12.1 Experimentos
Sobre el arnés de WP6:
- **E3** (`scenarios/e3_damping.yaml`): por escenario, simular hasta que el Monitor (batch) abre la alerta `action_required`; construir el `CorridorState` en ese instante; evaluar con `sim.evaluator`. Tres resultados por escenario: mejor candidata simulada, regla de respaldo, no acción. K9, K10. K11 se mide en E5 (necesita el lazo en vivo).
- **E4**: integrar el informe de WP11 (K13, K14).
- **E5** (`make it-resilience`, stack completo):
  1. mundo a 60× durante 1 h simulada con un `dispatch_delay` alto; a mitad, `docker compose stop kafka` 2 min de reloj y `start`. Medir K1 y K16 (msg_id publicados en MQTT frente a msg_id en Kafka al final). Durante el corte, el dashboard sigue actualizándose y la alerta recibe recomendación `fallback`.
  2. un script decide automáticamente cada recomendación (elige rank 1) → K11.
  3. 50 rps durante 60 s contra `GET /arrival` (httpx asíncrono, sin locust) → K15.
- `make experiments` genera `experiments/reports/h5.md`: todos los KPIs K1–K17 con valor, IC, objetivo y PASS/FAIL.

## 12.2 Demo final (`scripts/demo_final.sh`, `make demo-final`)
Guion ≈ 4 min de reloj a 60×, semilla 42:
1. Stack completo desde cero; `make calibrate` con una calibración precalculada.
2. Mundo 07:00–10:30 con un `dispatch_delay` alto de la línea 19 a las 08:00.
3. Alerta `action_required` → ranking en el dashboard.
4. El script espera a la recomendación y acepta el rank 1 por la OperatorAPI (o lo hace un humano con `DEMO_MANUAL=1`).
5. El mundo aplica el hold; el indicador vuelve al rango; aparece el `recovery`.
6. Consulta de pasajero antes y durante la alerta (`low_confidence`).
7. Comprobaciones finales contra FogStore (línea temporal completa de la alerta con el mismo `correlation_id`; `recovery.status == "recovered"`); código ≠ 0 si falla.

## 12.3 Añadidos de revisión

### 1. Semillas

Añade a `config/data_split.yaml` dos bloques nuevos de validación, sin solaparse con los ya usados (3000–3039 y 3100–3109):
- `e3: {first: 3200, last: 3239}`
- `e5: {first: 3300, last: 3319}`

La demo usa semillas por debajo de 1000. Ninguna de estas semillas se usa para ajustar nada.

### 2. E3 (K9, K10)

- **Escenarios:** `experiments/scenarios/e3_damping.yaml`. Cuatro celdas: `dispatch_delay` y `breakdown`, severidad media y alta, en la línea 19, sentido 0, con t0 08:00. Es la misma colocación que midió `scripts/wp08_calibration.py`, así que las tasas de apertura ya se conocen.
- **Población (decidida en WP8):** escenarios cuya alerta `action_required` se abre. Para cada celda se recorren las semillas 3200, 3201, … en orden y se quedan las 5 primeras en las que el Monitor batch abre una alerta `action_required` emparejada con el fallo, según la regla de emparejamiento de `KPIS.md`. El tope es la semilla 3239. Si una celda no completa 5, se queda con las que tenga y se declara su n.
  - Se selecciona por el disparo, nunca por el resultado.
  - En WP8, con semillas de calibración, `breakdown` abrió alerta 1 vez de 20. Es de esperar que sus celdas queden cortas. No se amplía el tope.
- **Medida:** en cada escenario, `CorridorState` en el instante en que se abre la alerta, `sim.evaluator` con R = 30 y los tres resultados (mejor candidata, regla de respaldo y no acción) sobre los mismos números aleatorios.
  - K9 con la definición de `KPIS.md`: D por razón de medias, con IC por bootstrap pareado.
  - K10: p95 de `runtime_s`.
- Basta simular hasta t0 + 60 min. Más allá no se abre ninguna alerta emparejable.
- **Tabla de la población:** semillas recorridas, cuántas abrieron alerta y n final, por celda. Va en el informe.
- **Ya sabido (WP8):** el hold también reduce A sin fallo, así que K9 mide regularización genérica. Va en la discusión; no se corrige.

### 3. E5 (`make it-resilience`: K1, K11, K15, K16)

El spec pide 1 h simulada a 60× con 2 min de reloj de corte. Es incoherente: a 60×, 1 h simulada dura 1 min de reloj y el corte no cabe. Además, K11 necesita que cada decisión cumpla su horizonte de recuperación (90 min de tiempo de evento) antes de que el mundo acabe. Se fija así, con su fila en DEVIATIONS:
- **Semilla:** la primera semilla del bloque `e5` en la que el Monitor batch abre una alerta `action_required` emparejada con el fallo entre 08:00 y 09:30. Se selecciona por el disparo. Se elige antes de lanzar el stack y se escribe en el informe.
- **Mundo:** 07:00–11:00 a 60× (unos 4 min de reloj), con un `dispatch_delay` alto de la línea 19 a las 08:00.
- **Corte de Kafka:** `docker compose stop kafka` cuando el mundo llega a las 07:50 simuladas; `start` 2 min de reloj después. Así la alerta se abre con la nube caída y la recomendación es `fallback` (el presupuesto es de reloj: 120 s / 60).
- **Comprobaciones del corte:**
  - durante el corte siguen entrando filas en `band_status` de FogStore;
  - llega una recomendación con `fallback = true`;
  - tras el `start`, el outbox se vacía. Anota `producer_restarts` del latido del puente.
- **K11:** un script decide el rank 1 de cada recomendación. K11 = decisiones con `emtra.recovery` / decisiones. Una decisión cuyo horizonte acaba después del fin del mundo se excluye y se cuenta aparte, como la censura de F4; con este mundo debería ser 0. Informa n: serán pocas decisiones, dilo.
- **K16:**
  - qué se compara: el conjunto de `msg_id` publicados en MQTT en los topics fog→cloud, capturados con un suscriptor propio desde antes de arrancar el mundo, frente al conjunto de `msg_id` en Kafka;
  - cuándo: al final, cuando el outbox llegue a 0, con un plazo máximo;
  - qué cuenta: K16 = |MQTT − Kafka|. Los duplicados en Kafka están permitidos; cuéntalos aparte.
- **K15:** 50 rps durante 60 s contra `GET /arrival`, con el mundo corriendo.
  - En lazo abierto: las peticiones salen según un calendario fijo y la latencia se mide desde la hora programada, para no esconder colas (coordinated omission).
  - Pares parada–línea que existan.
  - Las respuestas que no sean 200 cuentan como fallo y se informan.
- **Entorno:** antes de arrancar, la misma limpieza que `demo_v1.sh` (`data/bridge`, `data/lake`, volumen de Kafka) y la comprobación de procesos vivos. Usa client ids propios. Al terminar no queda ningún proceso vivo.
- **Salida:** los resultados se escriben en `runs/e5/results.json`, que es lo que lee `h5.md`.

### 4. Demo final (`make demo-final`)

- **Semilla.** Con la semilla 42, el tramo vuelve solo al rango (visto en WP9), así que la recuperación no se puede atribuir al hold. Elige la semilla de la demo con un script declarado (`scripts/wp12_demo_seed.py`, como `wp05_seed_selection.py`), recorriendo las semillas 1–99 en orden, con estos criterios fijados antes de mirar:
  1. el `dispatch_delay` alto de la línea 19 a las 08:00 abre `action_required`;
  2. con el rank 1 aplicado (mundo batch con `WorldControl`), la alerta se recupera dentro del horizonte;
  3. con la misma semilla sin acción, no se recupera, o se recupera al menos una banda más tarde.

  Es una elección de presentación, no una medida. Se dice así en el REPORT, en DEVIATIONS (el spec dice 42) y en el texto de la demo de `h5_sections.md`: lo representativo es E3. Si ninguna semilla cumple el criterio 3, usa la primera que cumpla 1 y 2 y decláralo.
- **Calibración precalculada.** Guarda en el repositorio la calibración de E4 (las 76 celdas, JSON pequeño). Añade a `analytics.calibrate` una opción para publicar ese fichero sin reajustar, con una versión nueva. Así `make demo-final` desde cero no necesita simular 20 días.
- **Limpieza y procesos:** igual que `demo_v1.sh` (`data/bridge`, `data/lake`, volumen de Kafka) y `check-live-processes`.
- **Pausa.** Hasta ahora solo está probada en unitarios.
  - Con `DEMO_MANUAL=1` la pausa está activa; en el modo automático, no.
  - Ejercítala en vivo una vez, como test de integración `@slow`: un "humano" simulado decide 20 s de reloj después de la recomendación. Comprueba que el mundo se para, que reanuda sin salto de tiempo simulado (`env.sync()`) y que `pauses` registra `decision`.
  - Una recomendación que nadie decide deja 300 s de pausa: la demo tiene que registrar el tiempo total en pausa y su causa.
- **Comprobaciones finales del spec:** cadena completa con el mismo `correlation_id`, `recovery.status == "recovered"` y consulta de pasajero con `low_confidence` antes y durante la alerta. Código ≠ 0 si alguna falla.

### 5. Informe `experiments/reports/h5.md` (`make experiments`)

- **Contenido:** K1–K17 con valor, IC, n, objetivo y PASS/FAIL.
  - E5 se lee de `runs/e5/results.json`. Si no existe: "not measured" y el motivo.
- **KPI de H4 (K1–K8, K17):** se recalculan con el código de `main`. Si alguno difiere de la Tabla 56 del documento H4 entregado, pon la diferencia y su causa en el REPORT. No toques `h4_sections.md` ni el docx.
- **KPI en FAIL:** se declaran con su tabla y su causa probable. No se baja ningún umbral ni se toca ningún parámetro del sistema.
- **Discusión, ya conocido:** `recovery_time_s` tiene un suelo igual al tiempo hasta el siguiente límite de banda (lista de espera de WP9). Va en la discusión.

### 6. Documento

Rellena en `docs/design/h5_sections.md`, como delta:
- 6.4 (demo);
- 7.2 (población de E3 y E5);
- 7.3 (tabla de K9–K16);
- 7.4: sustituye las cifras de WP8 por las de E3 y añade el suelo de `recovery_time_s`;
- D (conclusiones y trabajo futuro);
- A.1 (estado de las funcionalidades).

Pon "Estado a" con la fecha.

No amplíes alcance: nada de acciones nuevas (short-turn, refuerzo), ni de locust, ni de cambios al detector o al ActionPlanner. Si algo se sale de lo mínimo, dilo en el REPORT.

## Aceptación (`tests/acceptance/wp12/`)
```python
def test_e3_smoke():                # 2 escenarios, R=10 -> informe con K9 y K10
def test_report_has_all_kpis():     # h5.md contiene K1..K17, cada uno con PASS/FAIL o "not measured" justificado
def test_demo_final_end_to_end():   # integración, @slow: scripts/demo_final.sh sale con 0
```

## Checklist
- [ ] Ningún parámetro del sistema se ha cambiado mirando resultados de semillas de validación.
- [ ] Los KPIs en FAIL están comentados en el REPORT con su causa probable.
