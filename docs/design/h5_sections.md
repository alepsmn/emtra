# H5 — changes to the technical document after H4

Documento de trabajo del segundo incremento. El documento H5 = H4 entregado (`EMTRA_H4.docx`, exportación del Google Doc entregado como `G2_EMTRA_H4.pdf`) + estos cambios. Lo monta `scripts/build_h5_docx.py`; no se pega a mano.

> Notas en español entre `>`: instrucciones para vosotros; el builder no las pega. Texto en inglés: va al documento.
>
> **Estado a 3 de diciembre de 2026.** WP7–WP11 integrados en main. WP12 en revisión en la rama de validación. WP13 pendiente.
>
> **Fuentes.** REPORT de WP7–WP12, `experiments/reports/h5.md` y filas 31–46 de `docs/DEVIATIONS.md`.
>
> **Estructura del H4 entregado** (6-dic). 6.1 Scope, 6.2 Changes, 6.3 How the prototype is built, 6.4 Inside the first increment, 6.5 Demonstration; 7.1 Tests, 7.2 What the KPIs measure, 7.3 Validation method and results, 7.4 Comparison with other approaches, 7.5 Why the results are what they are; 8 Conclusions and future work (8.1–8.3). Este fichero se reorganizó contra esa estructura (spec WP13, 13.1.2).
>
> **Directivas del builder.** Una línea que empieza por `::` le dice al builder dónde va lo que sigue; no se pega. Los números de tabla y figura de las directivas y del texto son los del H4 entregado; las tablas y figuras nuevas se escriben `Table H5-n` / `Figure H5-n`. El builder numera todo en orden de documento y actualiza las referencias. Formas:
>
> - `:: replace "X" => "Y"`: X aparece una sola vez en el documento (párrafo o celda).
> - `:: replace-paragraph "X" => "Y"`: el párrafo cuyo texto entero es X. `:: replace-paragraph-start "X" => "Y"`: el único párrafo que empieza por X, entero.
> - `:: set-cell "clave" => "valor"`: segunda celda de la única fila cuya primera celda es "clave".
> - `:: replace-table "Table N"` / `:: add-rows "Table N"` (o el texto de la primera celda de cabecera, si la tabla no tiene pie), seguidas de una tabla markdown con cabecera.
> - `:: remove-figure "Figure N"` / `:: replace-figure "Figure N"` (seguida de `![pie](ruta)`).
> - `:: insert-before "X"` / `:: insert-after "X"`: el párrafo que empieza por X, único. `:: append-to "título"`: al final de esa sección. `:: replace-section "título"`: sustituye título y cuerpo de esa sección.
>
> El contenido de una directiva llega hasta la siguiente directiva o el siguiente `##`. Si una directiva no se puede aplicar sin interpretarla, el builder la lista y sale con código ≠ 0.

---

## A. Cambios al texto de H4

**A.0 — Portada e información del documento.**

:: replace-paragraph "H4" => "H5"
:: set-cell "Milestone number" => "H5"
:: set-cell "Document Version" => "8"
:: add-rows "Version"

| Version | Date | Contributor | Summary of contributions or changes |
|---|---|---|---|
| 8 | 06/12/26 | JI, MS, MP | H5: second increment (Sections 6.5 and 6.6), its validation (Chapter 7) and conclusions added; changes requested in the H4 evaluation. |

> La fecha de entrega ("Actual Delivery Date") la pone un humano en Google Docs.

**A.1 — Table 51. State at H5**

:: replace-table "Table 51"

| Function | State at H5 | Evidence or scope |
|---|---|---|
| F1 · ingestion | Implemented | Derived arrivals, forecast register and the never-fulfilled event. K3 misses its target. |
| F3 · reliability indicators | Implemented | Band-level c_vh and OTP in FogStore. |
| F4 · forecast accuracy | Implemented | Derived and true arrivals compared by prediction horizon in E1. |
| F6 · operator view | Implemented | Grafana displays bands, alerts, ranking and the decision timeline. |
| F9 · anomaly detection | Implemented | EWMA and CUSUM raise alerts. Recall and delay miss their targets in E2. |
| F10 · recommendation | Implemented for holds and no action | Paired candidate ranking in E3 and local fallback during the E5 outage. |
| F11 · decision and verification | Implemented | The operator decision reaches the world. The cloud verifies subsequent bands. |
| F12 · passenger information | Implemented | The stop and line query reports an arrival interval and segment confidence. |
| Cloud tier | Implemented locally | Kafka, SQLite outbox, partitioned sink, DuckDB and dbt. |
| F2, F5, F7, F8, F13 | Design only | Passenger counts, causal diagnosis, planned events and alternatives. |

**A.2 — 6.1, primer párrafo.**

:: replace "The first one, delivered at this milestone, covers the measuring half of the loop: record the service, compute the indicator, detect and alert, and show it to the operator." => "The first increment, delivered at H4, covers the measuring half of the loop: record the service, compute the indicator, detect and alert. The second, delivered at H5, closes it: rank the actions by paired simulation, let the operator decide, apply the decision in the simulated world and verify the recovery; it also adds the cloud tier, the accuracy of the published estimates and the arrival interval for passengers."

**A.3 — Table 52 (changes with respect to the design): filas nuevas.**

:: add-rows "Table 52"

| Design (H3) | Prototype | Reason |
|---|---|---|
| ActionPlanner ranks hold, short-turn, reinforce, detour and no action (Table 41) | Only hold and no action are evaluated | As planned in §5.11; the rest stays as design |
| A hold candidate per control point downstream of the alerted segment; the fallback holds at the first one (§5.8, D5) | Candidates are the control points served by the alerted line in the alerted segment or after it, the last stop excluded, at most two; the fallback uses the first | The corridor has two segments and two control points (S04, S08): read literally, an alert on segment 2 would have no candidate |
| The disturbance is given to the simulator explicitly (§5.8 step 4) | The disturbance is implicit in the corridor state sent with the request: bus positions, latest estimates and loads | The fog does not know the cause of an alert, only what it observes |
| Damping D = 1 − A_action / A_no_action, averaged over the replications (§5.8 step 5) | D = 1 − mean(A_action) / mean(A_no_action) over the R replications, with a 95 % paired percentile bootstrap interval | Within one hour the excess wait without action can be zero or negative in a replication (5–8 % of them), so the per-replication ratio is undefined |
| A = accumulated excess wait of all passengers until the horizon, against scheduled headways (FR10) | A = excess wait of the cohort arriving in the hour after the state, all lines: complete real wait minus complete wait to the next scheduled bus of the timetable; the simulation runs a 30-minute tail so that those waits end | Half the headway as reference ignored the phase of the timetable, and truncating the waits at the horizon left a negative bias on low-frequency lines |
| The ReliabilityMonitor consumes derived arrivals (Table 47) | It also reads the snapshots, to describe where each bus is when it requests a recommendation | The cloud does not read the fog store; the request must carry the state |
| Daganzo's headway-based holding as fallback (D5) | Simplified forward-headway rule: hold = clip(α·(H − h), 0, hold_max) at a control point | Smallest rule that keeps the idea; parameters in configuration |
| Evaluation model fitted independently of the observed world (§5.8) | The ActionPlanner evaluates with the same model that generates the simulated world | Follows from the synthetic corridor. Declared limitation: the measured damping is optimistic |
| The fog asks for a new recommendation whenever the alert's distance to the range moves | Once an alert has a decision (declined included) no further recommendation is requested; the page and the dashboard show the recommendation decided on | After the decision the loop is verifying: a new ranking would offer actions that will not be taken |
| The world keeps running while the operator decides; the fallback covers a late answer | Demo-only option: the simulated world pauses at the first recommendation of an alert until a decision arrives (at most 5 minutes), then resumes without a jump in simulated time; off by default | At 60× a band lasts 15 s: in a recorded demo the operator would have no time to read the ranking |
| F4 classifies an estimate without an arrival in its matching window as never fulfilled (§3.4) | Only estimates whose whole window fits before the last input poll contribute to accuracy. Each cell reports censored estimates separately | On clean seed 3000 all 182 unmatched estimates had incomplete follow-up |

> Criterio: van las filas de `DEVIATIONS.md` que cambian el diseño; las de detalle de implementación, no (de WP9 van la 37 y la 39; la 38 y la 40 son detalle). Revisión de las filas 37–46 en el bloque §4 de WP13.

**A.4 — Frases del H4 que hablaban de H5 en futuro.**

:: replace "This milestone implements and measures the first increment (Sections 6 and 7); the second closes the loop at H5." => "H4 implemented and measured the first increment; this milestone closes the loop with the second (Sections 6 and 7)."
:: replace "one action, hold, to be implemented in the second increment," => "one action, hold, implemented in the second increment,"
:: replace "and why K9 will be read together with K5 and K6." => "and why K9 is read together with K5 and K6."

---

## B. Capítulo 6: segundo incremento

> Destino (13.1.2): B 6.5–6.8 → nueva 6.5 con subsecciones 6.5.1–6.5.4, antes de la Demonstration del H4; la Demonstration del H4 la sustituye la demo del lazo completo y pasa a 6.6.

:: insert-before "6.5. Demonstration"

### 6.5. Inside the second increment: how each part is integrated and why

#### 6.5.1. Cloud tier

**The fog never depends on the cloud.** The bridge is the only path between them. Every message received from MQTT is first written to a local outbox (SQLite) and acknowledged to the broker only after that write; a separate loop delivers the outbox to Kafka in order and marks each message as sent once Kafka confirms it. If the cloud is unreachable, the outbox grows and the fog keeps working; when it returns, the outbox drains. Delivery is at least once: after a crash of the bridge a message can be sent twice, and consumers remove duplicates by the deterministic message identifier.

**Cold storage keeps the cloud layout without a managed service.** A sink writes each Kafka topic to compressed newline-delimited JSON files partitioned by UTC date, the same layout as a cloud bucket. A file becomes visible only when it is complete. dbt models on DuckDB deduplicate by message identifier and test every staging model.

| Measure (acceptance test, Kafka stopped 30 s, 2,000 messages at 50/s) | Value |
|---|---|
| Effective outage | 30.2 s |
| Maximum outbox depth | 1,687 messages |
| Drain after Kafka returns (broker start included) | 4.6 s |
| Messages published in MQTT / distinct in Kafka | 2,000 / 2,000 |
| Lost / duplicated | 0 / 0 |
| Order per key | Preserved |

*Table H5-1. Behaviour of the bridge during a cloud outage.*

> Limitaciones a declarar (REPORT WP7): el outbox no se purga; Mosquitto guarda como mucho 1 000 mensajes QoS 1 para un cliente desconectado, así que un puente caído más de ~20 s a 50 msg/s perdería mensajes antes de llegar a él; el camino de duplicados tras matar el puente está garantizado por diseño y test unitario, no observado.

#### 6.5.2. Ranking of actions (F10)

**An action is evaluated against doing nothing, on the same random numbers.** When an "action required" alert opens, the ReliabilityMonitor sends the state of the corridor (where each bus is, its latest estimate, its load) to the ActionPlanner. The ActionPlanner starts the simulator from that state and runs R = 30 paired replications per candidate: hold at each eligible control point, and no action. Each pair shares its random numbers, so the difference between candidates is the effect of the action and not of the noise.

**The measure is the excess wait of the passengers.** A is the excess wait of the passengers of all lines who arrive in the hour after the state: their complete real wait minus their wait to the next scheduled bus. Damping D = 1 − mean(A_action) / mean(A_no_action), with a 95 % paired bootstrap interval. Candidates are ranked by A.

**The fog never waits for the cloud.** If the ranking does not arrive within its budget, the ReliabilityMonitor issues a fallback recommendation from the holding rule, flagged as such.

| Measure (acceptance test, world at 60×) | Value |
|---|---|
| Ranking time, 30 replications, 4 workers | 0.40 s |
| Alert → recommendation stored in the fog | 0.48 s |
| Alert → fallback stored, ActionPlanner stopped (budget 2 s) | 2.09 s |

*Table H5-2. Response time of the ranking.*

#### 6.5.3. Decision and recovery (F11)

**The operator decides on the ranking; the decision is recorded once.** For each "action required" alert the operator opens a minimal page with the candidates of the recommendation: action and control point, excess wait A, damping D with its 95 % interval, recovery time, and a mark when the recommendation is the fallback (not simulated). There is one button per candidate and one to decline. A decision is accepted only on the latest recommendation of the alert and only once per alert; any other attempt is rejected. Its time is event time: the fog's latest watermark.

**The world applies the decision.** The decision travels to the simulated world, which installs the chosen hold on the chosen line and control point from the time of the decision, and removes it when the verification of that alert ends. A declined decision installs nothing.

**The recovery is verified on observed data.** From the decision on, the ActionPlanner follows the band status of the alerted line and segment. The alert is *recovered* at the start of the first of two consecutive bands inside the range (the rule that closes an alert); if that does not happen within 90 minutes of event time, it is *not recovered within the horizon*. A declined decision is verified in the same way: it is the observed case of no action. Each verification carries the simulated damping of the chosen candidate, so the dashboard shows, per alert, what was expected and what happened. Once an alert has a decision, the fog asks for no further recommendation for it.

**The recovery time has a floor.** The first band considered starts at or after the decision, so `recovery_time_s` is at least the time to the next band boundary.

> Modo pausa de demo (`pause_on_recommendation`, por defecto apagado; DEVIATIONS 37): solo para grabar la demo; en operación rige el respaldo.

#### 6.5.4. Estimate accuracy (F4) and passenger interval (F12)

F4 pairs each estimate with the first subsequent arrival of the same bus at the same stop on the same line, including an arrival at the poll instant. The window ends 30 minutes after the predicted arrival. An estimate contributes to the metrics only when the last input poll reaches that deadline. For fulfilled estimates, a positive signed error means that the bus arrived later than predicted. The cloud model and the pandas reference produced identical counts, errors and shares in all 12 cells of the one-hour acceptance run.

| Prediction horizon (min) | Line 19 MAE (s) | Corridor MAE, derived arrivals (s) | Corridor MAE, true arrivals (s) | K12 absolute difference (s) |
|---|---:|---:|---:|---:|
| 0–3 | 20.196 | 20.339 | 18.770 | 1.569 |
| 3–6 | 33.546 | 34.280 | 33.369 | 0.912 |
| 6–12 | 50.234 | 51.382 | 50.815 | 0.567 |
| 12–30 | 64.575 | 64.860 | 64.530 | 0.329 |

*Table H5-4. Estimate accuracy across ten clean validation days (E1). Each MAE pools fulfilled estimates over the ten runs. K12 meets the 5 s target in all four bands.*

E1 had 616,584 evaluable estimates, all fulfilled, and 15,632 censored estimates. Across the 92 fault runs defined by the E2 scenario, the largest never-fulfilled share was 1,474 of 1,236,908 evaluable estimates (0.119%) during high-severity blocked segments. High-severity breakdowns had 222 of 247,278 (0.090%). These shares count individual forecasts. An Ingestor disappearance can affect multiple forecasts for the same bus.

F12 estimates a 90% waiting-time interval from the signed errors of 1,233,704 fulfilled predictions on 20 independent calibration runs (seeds 2000–2019). Calibration uses arrivals detected by the Ingestor. The cloud publishes 76 cells to Kafka. For each poll the fog uses the most specific published cell for its line, prediction horizon and Madrid time group, falling back to line and horizon, then horizon alone. It clips both waiting-time bounds at zero.

| Interval on the ten E1 validation days | Coverage against detected arrivals | Median width (s) | Coverage against true arrivals |
|---|---:|---:|---:|
| Most specific published cell | 89.93% | 147 | 90.64% |
| Single pair of calibration quantiles | 89.90% | 162 | — |

*Table H5-5. E4, seeds 3000–3009, 616,584 evaluable predictions. K13 meets the 88–92% target. The median interval is 15 s narrower than the single interval (K14).*

Daily coverage against detected arrivals ranged from 89.38% to 90.59%. Consecutive polls of the same bus have correlated errors. Daily coverage and individual cell coverage can differ from the marginal target.

PassengerInfo serves the next bus at the selected stop and line. The estimate and interval refer to the UTC poll time in the response. A retained calibration updates FogStore and the in-memory lookup. The passenger page shows an interval when a cell is available and flags segments whose most recent status is outside the operating range.

> La tabla por celda y por día está en `experiments/reports/f12.md`. El contrato público y los ejemplos para la interfaz de pasajero están en INTERFACES §11.

:: replace-section "6.5. Demonstration"

### 6.6. Demonstration of the complete control loop

At 60×, the local world runs from 07:00 to 10:30 Madrid time. A high dispatch delay on line 19 at 08:00 opens an action-required alert in segment 1 at 08:45. The cloud ranks the candidates. The operator accepts rank one through the HTTP API. The world applies the hold at S04. FogStore links the recommendation, decision and verified recovery to the same alert. The first of the two consecutive inside bands starts at 09:00. For S04 and line 19 the calibrated passenger query reports normal confidence before the alert and low confidence during it.

Seed 32 illustrates the loop. It was the first seed in the prespecified 1–99 search to recover at least one band earlier with the selected action. In paired batch worlds the recovery bands start at 09:00 with the hold and 09:15 without it. E3 supplies the operational validation population. Automatic mode runs continuously. Manual mode pauses the event clock while the operator reads the ranking and records the duration and reason for resumption.

E5 uses a separate world and seed. During the Kafka outage, FogStore continues to record bands and the fog issues a fallback recommendation. After Kafka restarts, the outbox drains.

---

## C. Capítulo 7. Validación del segundo incremento

> Destino (13.1.2): la tabla K9–K16 va en 7.3 tras la tabla de KPI del primer incremento; las poblaciones, al final de 7.3; la discusión se reparte entre 7.4 (comparaciones) y 7.5 (causas).

:: insert-after "Table 57. KPIs of the first increment."

| KPI | Experiment and measure | Value | 95% CI | n | Target | Verdict |
|---|---|---:|---|---:|---|---|
| K9 | E3 · Rank-one positive damping with paired CI above zero | 1 | [0.80639, 1] | 16 | >= 0.7 ratio | PASS |
| K10 | E3 · Ranking runtime p95 | 0.48375 | [0.40724, 0.64441] | 16 | <= 120 s | PASS |
| K11 | E5 · Decisions with a recovery verification | 1 | [0.20655, 1] | 1 | >= 1 ratio | PASS |
| K12 | E1 · Largest absolute difference of derived and true MAE across horizon bands | 1.5687 | [1.5223, 1.6228] | 616584 | <= 5 s | PASS |
| K13 | E4 · Detected-arrival interval coverage | 0.89933 | [0.897, 0.90183] | 616584 | 0.9 ± 0.02 ratio | PASS |
| K14 | E4 · Median cell width minus median single interval width | -15 | [-15, -15] | 616584 | <= 0 s | PASS |
| K15 | E5 · Passenger query p95 at 50 requests/s | 15.116 | [14.986, 15.255] | 3000 | < 200 ms | PASS |
| K16 | E5 · Distinct MQTT IDs missing in Kafka | 0 | — | 6597 | <= 0 messages | PASS |

*Table H5-6. K9–K16. K14 compares median interval widths of 147 s and 162 s. K16 enumerates the messages of a single run, so a sampling interval does not apply. K11 measures verification, including a verified failure to recover.*

:: insert-before "7.4. Comparison with other approaches"

E3 screens consecutive validation seeds from 3200 to 3239 for each fault and severity. A line-19, direction-0 fault is scheduled at 08:00. Eligibility requires a matched alert reaching action-required level within the event-time matching window. Screening stops at the fifth opening or the seed cap. The observed request contains the fog state at the closing watermark. Each selected state supplies 30 paired replications for every candidate.

| Fault | Severity | Seeds screened | Screened | Opened | Final n | Seeds used |
|---|---|---|---:|---:|---:|---|
| dispatch_delay | medium | 3200–3217 | 18 | 5 | 5 | 3205, 3208, 3210, 3215, 3217 |
| dispatch_delay | high | 3200–3214 | 15 | 5 | 5 | 3205, 3208, 3210, 3213, 3214 |
| breakdown | medium | 3200–3239 | 40 | 3 | 3 | 3210, 3212, 3223 |
| breakdown | high | 3200–3239 | 40 | 3 | 3 | 3210, 3212, 3223 |

*Table H5-7. E3 population.*

E5 screens the independent block 3300–3319 before starting the stack. Seed 3300 produced no matched opening. Seed 3301 qualified. The world runs 07:00–11:00 at 60×. Kafka stops at 07:50 for two wall-clock minutes. The operator accepts rank one. The unit of observation for K11 is a decision whose 90-minute event-time horizon fits in the run. The single decision completed follow-up. For K15, 3,000 requests follow a fixed 50 requests/s schedule over 60 s. Latency includes waiting after the scheduled release. An independent MQTT subscriber and a Kafka reader measure K16 after the outbox drains.

:: append-to "7.4. Comparison with other approaches"

The best candidate reduced mean excess passenger wait by 6.6%–25.8% across 16 matched scenarios. Its paired bootstrap interval excluded zero in each scenario. The fallback rule selected the same action as rank one in 11 of 16. Its mean D across these scenarios was 11.9%, compared with 14.3% for rank one.

:: append-to "7.5. Why the results are what they are"

The clean controls from WP8 showed that holds can also reduce excess wait on an undisturbed corridor. K9 includes generic headway regularisation.

Only three breakdowns per severity qualified before the cap. For seeds 3210 and 3212, the alert opens before the 1800 s medium breakdown ends. Within each seed the medium and high cases have identical bus positions, so they yield identical A, D and confidence intervals. The evaluator sees the fault only through those positions and cannot distinguish its severity or remaining duration at that instant. For seed 3223 the alert opens after the medium breakdown ends, and the states differ. K9 counts 16/16 scenarios, including two states twice. All 14 distinct states qualify (95% Wilson CI 0.785–1.000). Damping is also optimistic because the evaluator uses the model that generated the corridor. Neither the screening population nor this model quantifies the benefit for every real-world disruption. E2 measures a different population of segment faults. For those, recall was 65% and the median detection delay was 45 min.

F11 starts verification at the first full band beginning at or after the decision. Even when the service is already within range, the time from the decision to that boundary sets a floor on `recovery_time_s`. Confirmation arrives after the second consecutive inside band. In the automatic demo the recorded recovery time was 720 s. E5 verified 1 eligible decision. Its wide interval limits any inference about the verification rate across outages.

---

## D. Conclusions and future work

> Destino (13.1.2): 8.2 y 8.3, añadido a lo de H4. El párrafo de conclusiones entra como viñeta con el formato de 8.2 (frase inicial en negrita); el de trabajo futuro sustituye la viñeta "Second increment (H5)" del H4, que ya no es trabajo futuro.

:: insert-after "The first increment confirms the measuring half of the loop."

- **The second increment closes the loop.** The prototype closes the control loop in the synthetic corridor. Conditional on an alert opening, paired simulations favour a hold in all 16 measured scenarios. E5 retained all 6,597 observed upstream IDs through one Kafka outage and continued to serve the fog. E4 met the marginal coverage target with narrower median passenger intervals. Missed and late alerts limit the cases in which an action can help. The rate of false never-fulfilled events remains above target.

:: replace-paragraph-start "Second increment (H5):" => "**After the second increment:** distinguish vehicle-specific faults from generic irregularity, study the trade-off between shorter bands and false alerts, and validate the simulator against observed operations. Additional actions such as short turns and reinforcement require separate models and validation."
