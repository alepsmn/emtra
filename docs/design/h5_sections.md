# H5 — changes to the technical document after H4

Documento de trabajo del segundo incremento. El documento H5 = H4 entregado (`EMTRA_H4.docx`, exportación del Google Doc entregado como `G2_EMTRA_H4.pdf`) + estos cambios. Lo monta `scripts/build_h5_docx.py`; no se pega a mano.

> Notas en español entre `>`: instrucciones para vosotros; el builder no las pega. Texto en inglés: va al documento.
>
> **Estado a 6 de diciembre de 2026.** WP0–WP13 hechos (WP13 en revisión en `wp-13-docs`).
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
> - `:: new-annex "Annex X. Título"`: anexo nuevo tras el último (texto opcional debajo). `:: move "Table N" => "Annex X"` / `:: move "Figure N" => "Annex X"`: la tabla o figura, con su pie, al final de ese anexo. `:: move-section "4.3. …" => "Annex X"`: la sección entera al final del anexo, renumerada (4.3 → X.n). `:: drop-page-breaks "título A" => "título B"`: quita los saltos de página manuales entre A y B salvo los que abren capítulo.
> - `:: replace-math "X" => "Y"`: sustituye la secuencia de tokens X en todas las ecuaciones; `c_{s}` / `c^{s}` en Y dan subíndice / superíndice. `:: remove-paragraph "X"`: borra el único párrafo que empieza por X. `:: number-rows "cabecera"`: numera (1., 2., …) los párrafos de la segunda celda de cada fila cuya primera celda es "cabecera", con una lista por fila. `:: move-body "título" => "Annex X"`: lleva el cuerpo de una sección sin número (p. ej. Definitions and Acronyms) al final del anexo y quita su título. `:: annex-lists "Annex X"`: las listas de figuras y tablas del principio solo recogen el cuerpo; las de los anexos se escriben (estáticas) al final de ese anexo.
> - Secciones nuevas: se escriben con un número que no exista en el H4 (p. ej. `3.12`); el builder les da su número final en orden de documento y remapea las referencias "Section x.y". Una referencia a una sección que no existe hace fallar el build.
> - Paso general (sin directiva): tras aplicar las directivas, el builder ajusta todas las tablas al ancho de la caja de texto (sin sangría, columnas proporcionales, ninguna palabra partida; guion blando con `pyphen` si una palabra no cabe), unifica pies y espaciado, mantiene cada pie con su tabla o figura y reconstruye índice y listas a partir de los pies.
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
| The passenger service returns an interval and occupancy, with notices (Table 41, F12, F13) | `GET /arrival` returns the next bus at the latest poll of the stop and line, with its UTC poll time, the interval and the confidence of its segment; empty interval while there is no calibration or cell. `GET /stops` lists the stops and their lines. No occupancy and no notices | A separately served passenger page needs to discover stops and lines, and the poll time to interpret the estimate; occupancy needs passenger counts, which are design only |
| Calibration scheduled daily in the cloud, validated against the truth of the simulation (FR08, D6) | An on-demand batch calibrates on the arrivals detected by the Ingestor in the calibration runs and publishes the three cell levels in one message, versioned by its start of validity; the fog replaces its cells atomically. K13 is measured against detected arrivals; coverage against true arrivals is reported beside it | Production only has detected arrivals. A fresh version lets a recalibration travel through the bridge |

> Criterio: van las filas de `DEVIATIONS.md` que cambian el diseño; las de detalle de implementación, no. Filas 37–46: van la 37, la 39, la 41 (ya estaban) y la 42 y la 43 (añadidas en WP13). La 38 y la 40 son detalle de implementación; la 44, la 45 y la 46 son de validación y demo, y su contenido ya está en 7.3 y 6.6.

**A.4 — Frases del H4 que hablaban de H5 en futuro.**

:: replace "This milestone implements and measures the first increment (Sections 6 and 7); the second closes the loop at H5." => "H4 implemented and measured the first increment; this milestone closes the loop with the second (Sections 6 and 7)."
:: replace "one action, hold, to be implemented in the second increment," => "one action, hold, implemented in the second increment,"
:: replace "and why K9 will be read together with K5 and K6." => "and why K9 is read together with K5 and K6."

**A.5 — Correcciones del profesor al H4 (WP13b).**

> Numeración del profesor = H4 entregado; aquí, como en todo el fichero, los números de tabla, figura y sección son los del H4 (el builder los traduce). Cada corrección lleva su número del spec de WP13b.

> (1) "predicted minute" → "arrival time".

:: replace "sees a single predicted minute with no indication of how much to trust it" => "sees a single arrival time with no indication of how much to trust it"
:: replace "sees a single predicted minute with no indication of how far to trust it" => "sees a single arrival time with no indication of how far to trust it"
:: replace "A single predicted minute hides how reliable it is." => "A single arrival time hides how reliable it is; Table 21 compares the ways of attaching an uncertainty to it."
:: remove-paragraph "Table 21 compares the ways of attaching an uncertainty to it."
:: replace "and passengers receive a single minute." => "and passengers receive a single arrival time."
:: replace "not only a single minute, so" => "not only a single arrival time, so"

> (2) y (3) Negritas de 1: solo la etiqueta de "What EMTRA adds."; "informs" como los otros cuatro verbos.

:: replace-paragraph-start "What EMTRA adds." => "**What EMTRA adds.** EMTRA is a decision-support system that keeps the reliability of each EMT bus line within a target range. It joins measurement, detection, decision and passenger information into a single loop:"
:: replace-paragraph-start "It informs passengers" => "It **informs** passengers with a calibrated interval (“4 to 9 minutes, 9 times out of 10”) instead of a single arrival time."

> (4) Etiqueta del operador entera en negrita ("Passenger:" ya lo está). (16) Por qué la ocupación no lleva intervalo, comprobado contra F12 (tabla 6: "load from F2"), UC02 (la carga se convierte en nivel de ocupación) y la fila de la tabla 52 (sin ocupación en el prototipo porque F2 es solo diseño).

:: replace-paragraph-start "Operator (EMT control centre and staff):" => "**Operator (EMT control centre and staff):** acts on a whole line. Receives indicators, plans, alerts and ranked actions. The operator decides; the system never acts on the vehicles."
:: replace "Receives an interval, an occupancy level and alternatives." => "Receives an interval, an occupancy level and alternatives. The occupancy is given as a level, without a confidence: the loads would come from passenger counting (F2), which is designed but not implemented, so the prototype has no counts to calibrate a confidence with (Section 8.3)."

> (5) Frase de entrada fundida con la referencia. Señaladas por el profesor: ODS (2.3), indicadores (3.3) y métodos de detección (3.6). Revisión del resto del cuerpo: 3.2, 3.5, 3.7, 3.8, 3.9 (arriba, con la 1), 5.6 y 5.8. Lista completa en el REPORT de WP13b.

:: replace "each broken down into specific targets [11]." => "each broken down into specific targets [11]; Table 8 maps EMTRA’s contributions to them."
:: remove-paragraph "Table 8 maps EMTRA’s contributions to specific SDG targets."
:: replace "they consult the timetable and care about punctuality." => "they consult the timetable and care about punctuality; Table 11 compares the main indicators."
:: remove-paragraph "Table 11 compares the main indicators."
:: replace "so a fixed threshold on raw values produces false alerts." => "so a fixed threshold on raw values produces false alerts; Table 17 compares the detection methods."
:: remove-paragraph "Table 17 compares the detection methods."
:: replace "able to anticipate planned changes and mitigate failures." => "able to anticipate planned changes and mitigate failures; Table 10 summarises what each line of work provides, what it lacks and how much of the gap EMTRA covers. What EMTRA does not cover is future work (Section 8.3)."
:: remove-paragraph "Table 10 summarises what each line of work provides and what it lacks."
:: replace "stops for longer and ends up bunching with the bus behind it." => "stops for longer and ends up bunching with the bus behind it; Table 15 compares the ways of counting passengers."
:: remove-paragraph "Table 15 compares the ways of counting passengers."
:: replace "to predict public transport arrivals in event areas [7]." => "to predict public transport arrivals in event areas [7]; Table 18 compares the forecasting models and Table 19 the ways of explaining their forecasts."
:: remove-paragraph "Table 18 compares the forecasting models."
:: remove-paragraph "Table 19 compares the ways of explaining their forecasts."
:: replace "so it is evaluated in simulation." => "so it is evaluated in simulation; Table 20 compares the simulation options."
:: remove-paragraph "Table 20 compares the simulation options."
:: replace "so any figure can be traced back to its source." => "so any figure can be traced back to its source; Table 46 gives the lifecycle of each type of data, from generation to deletion."
:: remove-paragraph "Table 46 gives the data lifecycle"
:: replace "and must return the ranked list within its time budget." => "and must return the ranked list within its time budget; Table 48 defines the simulation process."
:: remove-paragraph "Table 48 defines the simulation process."

> (7) Pie de la tabla 10 (tabla 33 de H5). WP13c §0 (Luengo): la tabla se queda en el cuerpo con una columna "In EMTRA" que dice qué parte de lo que falta cubre EMTRA y dónde; lo que no cubre es trabajo futuro (8.3). Sustituye a la pregunta abierta de WP13b.

:: replace "Comparison of existing public transport practices and the additional value provided by EMTRA." => "Comparison of existing public transport practices and what is missing."
:: replace-table "Table 10"

| Existing practice | What it provides | What is missing | In EMTRA |
|---|---|---|---|
| Arrival prediction research [34], [35] | New predictors, from historical averages and Kalman filters to tree ensembles and neural networks. | Studies use different accuracy measures and often omit a benchmark, so results cannot be compared [34]. Deployed predictors are rarely evaluated. | Covered (Section 6.5.4): the published estimates are evaluated with fixed measures per horizon (F4); EMTRA builds no new predictor. |
| Published prediction accuracy (MBTA, Boston) [6] | The share of accurate predictions, with a tolerance that widens with the prediction horizon. | Measurement only: no link to an action and no interval for the passenger. | Partly (Section 6.5.4): the passenger gets an interval with a stated confidence (F12); accuracy does not trigger an action. |
| Regularity indicators for operators [4], [36] | Standard measures: headway regularity, on-time performance and excess wait time. | Reported after the fact, per period; not used to trigger an action in real time. | Covered (Section 6.4): the indicator of each 15-minute band feeds detectors that raise alerts in real time (F3, F9). |
| Real-time control research [8], [37] | Holding, boarding limits and rescheduling strategies. | Evaluated on analytical models or isolated lines; not connected to event forecasts or to passenger information. | Partly (Section 6.5): the hold is evaluated by paired simulation on three lines that share stops, and the passenger query flags a segment out of range; the link to event forecasts (F7) is future work (Section 8.3). |

> (8) Barra de media (‾, que Google Docs pinta como un menos volado) fuera de las fórmulas de 3.3: H^sch es el intervalo programado medio, μ_d la media de las diferencias y W ya es una media. (9) N → n en el texto y en la OTP. (10) W_obs y W_sch definidas donde aparecen.

:: replace-math "h‾" => "H"
:: replace-math "−d‾" => "−μ_{d}"
:: replace-math "W‾=" => "W="
:: replace-math "W‾" => "W"
:: replace-math "N" => "n"
:: insert-before "A value of 0 means perfect spacing."

Here H^{sch} is the mean scheduled headway of the band and μ_{d} the mean of the differences d_{i}.

:: insert-before "Early departures ("

Here t_{j}^{obs} and t_{j}^{sch} are the observed and scheduled times of departure j, and 1[·] is 1 when the condition in brackets holds and 0 otherwise.

:: replace-paragraph "A positive error means the bus arrived later than announced; a negative one, earlier." => "Here t_{k}^{arr} is the time at which the bus actually arrived. A positive error means the bus arrived later than announced; a negative one, earlier. The measures compared below are taken over the n estimates of each group."
:: replace " is the system count and " => " is the system count, n the number of observations and "
:: replace "Accumulates deviations " => "Accumulates deviations (allowance k, decision limit h) "

:: insert-before "Table 12 shows the TCQSM levels of service"

W^{obs} is that mean wait computed with the observed headways, and W^{sch} computed with the scheduled ones, both at the same stop and in the same time band. Their difference, EWT, is the time that irregularity adds to the average wait of a passenger who arrives at random.

> WP13c §2.2: ninguna frase afirma que el hold ahorra tiempo de pasajero sin la salvedad del retraso a bordo. A solo cuenta la espera en parada (`sim/engine.py`, `excess_wait_pax_min`); el retraso a bordo (`onboard_delay_pax_min`) se muestra como contra y no entra en el orden (`sim/evaluator.py`, `_rank`).

:: replace "It ranks the possible corrective actions by the passenger time each one would save, evaluated in simulation against doing nothing;" => "It ranks the possible corrective actions by the waiting time at stops each one would save, evaluated in simulation against doing nothing, and shows the delay each one adds on board;"
:: replace "ranks the possible actions by the passenger time each one saves." => "ranks the possible actions by the waiting time at stops each one saves, with the delay it adds on board as a con."
:: replace "summed over all affected passengers until recovery)." => "summed over all affected passengers until recovery). The prototype counts the wait at stops only; the delay that an action adds to the passengers on board is reported beside it (Section 7.5)."

> (11) Actor "Time" → "Timer".

:: set-cell "30 s / 15 min / Daily / Retraining Timer" => "Timer"

> (12) UC01 vuelve al cuerpo como 4.3 (su `move-section` del bloque E se ha quitado) con un párrafo que lo explica; el resto sigue en el Anexo D. La numeración de encabezados la rehace el builder: 4.14 y 4.15 pasan a 4.4 y 4.5.

:: insert-after "4.3. Use Case 01"

UC01 builds the record on which every other use case works: what was planned, what was announced and what happened. Every 30 s a timer starts a polling cycle. For each stop, the system requests the published estimates, stores the snapshot with its time and stop-set version, and derives the arrival of each bus that has passed the stop at the midpoint of the two snapshots, so its uncertainty is at most 15 s. A bus that disappears without passing has its estimates marked as never fulfilled. Once a day the system loads the timetable, and every few minutes the incidents, events and weather. UC03, UC04 and UC09 start from this record (Figure 2, Table 27).

> (13) Pasos de todos los casos de uso con números ("1.", "2.", …): lista decimal propia en cada tabla, como las que ya tenían números (Google Docs conserva las listas numeradas de Word).

:: number-rows "Steps"

> (15) NFR02: qué detector y qué quiere decir "compiled", según la tabla de componentes (YOLOv8n compilado con TensorRT).

:: replace "A small detector compiled for an embedded module (D8)." => "The person detector must be a small model (YOLOv8n) compiled with TensorRT, that is, optimised to run on the embedded computer of the bus (D8)."
:: replace "force a small detector compiled for an embedded module." => "force the person detector to be a small model (YOLOv8n) compiled with TensorRT, that is, optimised to run on the embedded computer of the bus."

> (17) Capacidad por línea (`config/corridors/c19.yaml`; en `sim/engine.py` nadie sube por encima de ella). (20) Las tres severidades (`config/sim/c19.yaml`, `faults`; `sim/faults.py`, `sim/engine.py`): tabla nueva en el Anexo E (bloque E). (21) Modelo de tiempo de parada (`config/sim/c19.yaml`, `dwell`); el término de la carga a bordo que cita 3.5 no está en el simulador.

:: replace "demand surge) and three severities." => "demand surge) and three severities, low, medium and high, which set how large and how long each fault is (Table H5-10). Each bus has a fixed capacity per line, 80 passengers on lines 19 and C1 and 60 on line 170, and nobody boards a full bus: a passenger who does not fit waits for the next one."
:: replace "Dwell time grows with the passengers who board, so" => "Dwell time at a stop is d = 8 s + 2.5 s × boardings + 1.5 s × alightings [40]; the effect of the load already on board (Section 3.5) is left out. So"

> (18) "timeliness" es correcto en inglés, pero se reescribe sin la palabra en todas sus apariciones.

:: replace "Each function runs in the tier its timeliness requires (Section 3.11)." => "Each function runs in the tier that matches how fast it must respond (Section 3.11)."
:: replace "Edge–fog–cloud, placed by timeliness:" => "Edge–fog–cloud, placed by how fast each function must respond:"
:: replace "The architecture is placed by timeliness." => "The architecture is placed by how fast each function must respond."
:: replace "Timeliness and data-source independence are handled" => "Response time and data-source independence are handled"

> (19) Fila "On time if 0 ≤ delay ≤ 5 min (§3.3)" de la tabla 52. El TCQSM [4] no respalda la ventana de 1 min antes a 5 min tarde: el propio 3.3 lo cita para 0–5 min y para que las salidas adelantadas no cuenten. Ninguna otra referencia citada la respalda, así que se queda solo la razón propia.

:: replace "The derived arrival carries up to 15 s of uncertainty, and 1 min early to 5 min late is the most common on-time window in practice" => "The derived arrival carries up to 15 s of uncertainty, so a bus that is on time can be recorded slightly early"

> (6) Estado del arte: 3.1–3.3 se quedan; tabla resumen nueva en el cuerpo (sección nueva, escrita 3.12 porque 3.4 es un número del H4; el builder la numera 3.4); 3.4–3.11 pasan enteras al Anexo F (bloque F). Las referencias "Section 3.x" las remapea el builder.

:: replace-paragraph-start "Section 3.1 first reviews the enabling technologies" => "Section 3.1 reviews the enabling technologies on which the whole system rests, Section 3.2 the existing practice and Section 3.3 the reliability indicators, which define the variable that EMTRA controls. Every other function of the system was reviewed in the same way: first the options found in the literature and practice, compared by their strengths and limitations; then the option that EMTRA adopts, why, the baseline it is compared with and the metric used to evaluate it. Section 3.12 summarises those choices, and Annex F gives the full review."
:: replace "Sections 3.2 to 3.11 compare the methods built on top of them" => "Sections 3.2, 3.3 and 3.12, with Annex F, compare the methods built on top of them"
:: replace "Section 3 compares the available options and justifies the one adopted" => "Section 3 and Annex F compare the available options and justify the one adopted"
:: insert-before "3.4. Accuracy of published arrival estimates"

### 3.12. State of the art and EMTRA's choices

For each remaining function, Table H5-11 gives what was compared, what EMTRA chose and why, the baseline it is compared with, the metric that evaluates it and the technology that implements it (Section 5.4). Annex F gives each review in full, with its comparison tables (Sections 3.4 to 3.11).

| Function | Compared | EMTRA's choice and why | Baseline | Metric | Technology |
|---|---|---|---|---|---|
| Accuracy of the published estimates (F4, Section 3.4) | MAE, RMSE, MAPE, median signed error and share within tolerance | MAE, median signed error, share within the MBTA tolerances and share never fulfilled, per line, segment, band and horizon: the signed error exposes the bias that the MAE hides, and EMTRA measures the operator's estimate instead of building another | None: the published estimate is what is measured | The four measures, per horizon band | dbt [25] models on BigQuery; DuckDB in the prototype |
| Passenger counting (F2, Section 3.5) | Manual counts, door sensors, smartcard validations, Wi-Fi or Bluetooth probes and cameras | Cameras with a small YOLO detector and ByteTrack on the bus: the only option that gives boardings and alightings per door with existing hardware | Manual counts | Counting accuracy per door | YOLOv8n [21] compiled with TensorRT, ByteTrack [22], Jetson Orin Nano Super [19] |
| Detection of a line out of range (F9, Section 3.6) | Fixed threshold, EWMA, CUSUM, Bayesian change-point detection and machine-learning anomaly detection | EWMA and CUSUM in parallel: cheap enough for the fog, set from a target time between false alerts, and an operator can see why they fired | Fixed threshold on the raw indicator | Detection delay and false alerts per line and week | Python with NumPy and pandas, in the ReliabilityMonitor |
| Impact of planned changes (F7, F5, Section 3.7) | Historical median, linear regression, gradient-boosted trees and neural networks; permutation importance, LIME and SHAP | Gradient-boosted models for segment running time and boardings, explained with SHAP: its shares are exact for trees and add up to the forecast deviation | Historical median | MAE on event days | XGBoost [27], SHAP [28], MLflow [29] |
| Corrective actions (F10, Section 3.8) | Analytical bunching models, corridor simulation, network traffic simulation and a surrogate model | A corridor discrete-event simulator in SimPy, run on demand from the current state: the smallest model that shows bunching on shared stops and allows paired replications | No action, on the same random numbers | Accumulated excess wait, recovery time and peak deviation | SimPy [30] with Python multiprocessing |
| Uncertainty for the passenger (F12, Section 3.9) | GTFS Realtime uncertainty field, probabilistic travel-time models, split conformal and adaptive conformal prediction | Split conformal prediction on the operator's own estimate: it needs no new predictor, only the pairs that F1 already records | A single interval for the whole network | Coverage and median width | NumPy for split conformal; FastAPI for the passenger query |
| Alternatives for the passenger (F13, Section 3.10) | External journey planners, time-dependent Dijkstra and RAPTOR | RAPTOR on the GTFS feed with the forecast travel times: fast enough for interactive queries and fed with EMTRA's own forecasts | Waiting for the original line | Share of cases in which the alternative arrives earlier | None fixed in the technology stack: F13 is designed only |
| Architecture (Section 3.11) | Cloud only, edge and cloud, edge–fog–cloud; HTTP polling, CoAP, MQTT, AMQP and Kafka | Edge–fog–cloud, with MQTT from the buses and Kafka to the cloud: video stays on the bus and the real-time path works without the cloud | None: an architectural decision | None | Mosquitto [17], Apache Kafka in KRaft mode [18], TimescaleDB [24], Grafana [33], Docker Compose [32] |

*Table H5-11. State of the art and EMTRA's choices.*

---

## B. Capítulo 6: segundo incremento

> Destino (13.1.2): B 6.5–6.8 → nueva 6.5 con subsecciones 6.5.1–6.5.4, antes de la Demonstration del H4; la Demonstration del H4 la sustituye la demo del lazo completo y pasa a 6.6.
>
> Fuentes de la tabla de integración, fila a fila: puente — `services/bridge/__main__.py` (outbox antes del PUBACK; offset tras el ACK del broker), INTERFACES §4–5, DEVIATIONS 14, ADR 0002; sink y dbt — `services/cloud_sink/core.py`, `cloud/dbt/models/staging`, ADR 0002, DEVIATIONS 2; ActionPlanner — `services/action_planner/__main__.py`, `sim/evaluator.py`, `config/action_planner.yaml`, DEVIATIONS 10, 32, 34, 35; OperatorAPI — `services/operator_api/app.py`, DEVIATIONS 39; verificación — `services/action_planner/recovery.py`; mundo — `sim/world.py`, DEVIATIONS 38; calibración — `analytics/calibrate.py`, INTERFACES §11, DEVIATIONS 43; PassengerInfo — `services/passenger_info/`, INTERFACES §11, DEVIATIONS 42.

:: insert-before "6.5. Demonstration"

### 6.5. Inside the second increment: how each part is integrated and why

**The loop crosses the fog–cloud boundary twice, and never waits for it.** An "action required" alert leaves the fog as a request with the state of the corridor; a ranking comes back; the operator decides in the fog; the world applies the hold; the cloud verifies the recovery on the band statuses the fog keeps sending. Every link has one owner and one mechanism. Table H5-1 lists them with the reason for each; Figures H5-1 and H5-2 show the two sequences that cross the boundary, generated from the topic contract of the code.

| Component | Connected to | Mechanism | Why this way |
|---|---|---|---|
| MQTT–Kafka bridge with outbox | MQTT broker (fog) and Kafka (cloud) | Fog to cloud: every routed message (MQTT QoS 1) is inserted in a SQLite outbox keyed by its message identifier, and only then acknowledged to the broker; a sender hands the outbox to Kafka in insertion order, one partition per topic. Cloud to fog: a Kafka consumer republishes at QoS 1 (retained for the calibration) and commits its offset only after the broker acknowledges | The fog keeps working with the cloud down, and no message is lost on either side; delivery is at least once and duplicates are removed by identifier (D4) |
| Sink and dbt | Kafka fog-to-cloud topics; DuckDB | One compressed NDJSON part file per topic and UTC date, written under a temporary name and renamed when complete; offsets committed only after the parts are closed; dbt staging models deduplicate by message identifier and are tested | Same layout as a cloud bucket without a managed service; a crash repeats messages, never loses them |
| ActionPlanner | ReliabilityMonitor, through the bridge (`emtra.rec_requests.v1` → `emtra.recommendations.v1`, key = alert) | The request carries the corridor state; a pool of four processes, started and warm before the first request, runs R = 30 replications in batches of 10 with common random numbers; it answers within the request's budget minus a margin | The cloud does not read the fog store, so the state must travel; common random numbers make the difference between candidates the effect of the action |
| ReliabilityMonitor fallback | Its own timer | If no ranking arrives within the budget (120 s of wall clock divided by the speed of the world), the Monitor publishes the holding rule, flagged as fallback | The only real-time decision that would otherwise need the cloud (D5) |
| OperatorAPI | Operator (HTTP); FogStore; MQTT `fog/decisions/{alert}` | `GET` the recommendation, `POST` a decision: accepted only on the latest recommendation and once per alert; its time is the fog's latest watermark; the call returns after the QoS 1 acknowledgement | One decision per alert, in event time, recorded before the operator sees a confirmation |
| Recovery verification | `emtra.decisions.v1` and `emtra.status.v1` in; `emtra.recoveries.v1` out | Pure core: bands of the alerted line and segment that start at or after the decision; two consecutive bands inside the range → recovered; 90 min of event time → not recovered; statuses are kept per line and segment and replayed when the decision arrives after them | Verified on observed bands with the rule that closes an alert; Kafka gives no order between topics |
| Simulated world | MQTT `fog/decisions` and `fog/recoveries` | MQTT callbacks only queue the message; a simulation process applies it at its next step: the hold is installed from the decision and removed when the alert's verification ends | Applying a message from the network thread would race the simulation |
| Calibration publication | Analytics → `emtra.calibration.v1` (key "current") → bridge → MQTT `calibration/current` (retained) → PassengerInfo | All three cell levels in one message; version = Unix time of its start of validity; PassengerInfo replaces its cells in one transaction | A retained message reaches a PassengerInfo that starts later; a fresh version lets a recalibration travel through the bridge |
| PassengerInfo | FogStore estimates; retained band statuses; HTTP `GET /arrival`, `GET /stops` | Next bus of the pair at its latest poll; interval from the most specific published cell, both bounds clipped at zero; low confidence when the latest status of the segment is outside the range | Answers in the fog, without the cloud (D1) |

*Table H5-1. Integration of the second increment.*

![Figure H5-1. Control loop across the fog–cloud boundary: alert, request, recommendation, decision, hold and verification, with the topic of each message and the time it carries. Generated from the topic contract.](generated/sequence_control_loop.png)

![Figure H5-2. Kafka outage: the bridge keeps acknowledging the fog into its outbox, the Monitor falls back to the holding rule, and the outbox drains in order when Kafka returns. Generated from the topic contract.](generated/sequence_kafka_outage.png)

**One identifier per message, chosen by its content.** Every message carries a deterministic identifier derived from its schema and its natural key. A repeated message, after a restart, a replay or an at-least-once redelivery, has the same identifier: the outbox ignores it, FogStore rejects it on a unique key, and the dbt staging models drop it. No component keeps extra state to deduplicate.

**One alert, one thread.** Request, recommendation, decision and recovery carry the alert identifier as their correlation identifier and as their Kafka key. With one partition per topic, all the messages of an alert stay in order within each topic, and the timeline view joins them without guessing.

**Event time, also across the boundary.** The request is stamped with the band that triggered it, the decision with the fog's watermark, and the recovery with the start of the band that confirmed it. None of them uses the clock of the machine. This is what lets the same loop run at 60 times real time in the demonstration and in seconds in the validation.

**The same core, live and in batch.** The ActionPlanner, the recovery verification and the Monitor's request logic are pure functions of their input messages. The live services wrap them with Kafka or MQTT; the validation of Chapter 7 calls them directly on recorded runs. E3 evaluates the requests that the batch Monitor wrote, with the same evaluator the live ActionPlanner uses.

#### 6.5.1. Cloud tier

**The fog never depends on the cloud.** The bridge acknowledges a message to the broker only after the message is in the outbox, so a message the fog has published is never lost when the cloud is down: it waits in the outbox, in order, until Kafka confirms it. Table H5-2 shows one outage in the acceptance test.

| Measure (acceptance test, Kafka stopped 30 s, 2,000 messages at 50/s) | Value |
|---|---|
| Effective outage | 30.2 s |
| Maximum outbox depth | 1,687 messages |
| Drain after Kafka returns (broker start included) | 4.6 s |
| Messages published in MQTT / distinct in Kafka | 2,000 / 2,000 |
| Lost / duplicated | 0 / 0 |
| Order per key | Preserved |

*Table H5-2. Behaviour of the bridge during a cloud outage.*

**Declared limits.** The outbox is never purged. The broker keeps at most 1,000 QoS 1 messages for a disconnected client, so a bridge that is itself down for more than about 20 s at 50 messages per second would lose messages before they reach it. After a crash of the bridge a message can be sent twice; the path is covered by design and by a unit test, not observed.

> Limitaciones: REPORT WP7.

#### 6.5.2. Ranking of actions (F10)

**An action is evaluated against doing nothing, on the same random numbers.** The ActionPlanner starts the simulator from the corridor state of the request: where each bus is, its latest estimate and its load. The disturbance is not described to it; it is implicit in those positions. It runs R = 30 replications per candidate: hold at each eligible control point (at most two: those the alerted line serves in the alerted segment or after it, its last stop excluded), and no action. Replication r uses the same seed for every candidate, so the difference between two candidates is the effect of the action and not of the noise.

**The measure is the excess wait of the passengers.** A is the excess wait of the passengers of all lines who arrive in the hour after the state: their complete real wait minus their wait to the next scheduled bus. The simulation runs 30 more minutes so that those waits end. Damping D = 1 − mean(A_action) / mean(A_no_action) over the replications, with a 95 % paired bootstrap interval. The ratio of means is used because, within one hour, A without action can be zero or negative in a replication. Candidates are ranked by A.

| Measure (acceptance test, world at 60×) | Value |
|---|---|
| Ranking time, 30 replications, 4 workers | 0.40 s |
| Alert → recommendation stored in the fog | 0.48 s |
| Alert → fallback stored, ActionPlanner stopped (budget 2 s) | 2.09 s |

*Table H5-3. Response time of the ranking.*

> Fuentes: `sim/evaluator.py`, `emtra_common/holding.py`, DEVIATIONS 10, 31, 34, 36.

#### 6.5.3. Decision and recovery (F11)

**The operator decides on the ranking; the decision is recorded once.** For each "action required" alert the operator opens a minimal page with the candidates of the recommendation: action and control point, excess wait A, damping D with its 95 % interval, recovery time, and a mark when the recommendation is the fallback (not simulated). There is one button per candidate and one to decline. Once an alert has a decision, the fog asks for no further recommendation for it, and the page keeps showing the recommendation decided on.

**The world applies the decision without races.** The world installs the chosen hold on the chosen line and control point from the time of the decision, and removes it when the verification of that alert ends. A declined decision installs nothing.

**The recovery is verified on observed data.** The alert is *recovered* at the start of the first of two consecutive bands inside the range; if that does not happen within 90 minutes of event time, it is *not recovered within the horizon*. A declined decision is verified in the same way: it is the observed case of no action. Each verification carries the simulated damping of the chosen candidate, so the dashboard shows, per alert, what was expected and what happened.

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

PassengerInfo serves the next bus at the selected stop and line. The estimate and interval refer to the UTC poll time in the response. The passenger page shows an interval when a cell is available and flags segments whose most recent status is outside the operating range.

> La tabla por celda y por día está en `experiments/reports/f12.md`. El contrato público y los ejemplos para la interfaz de pasajero están en INTERFACES §11.

:: replace-section "6.5. Demonstration"

### 6.6. Demonstration of the complete control loop

At 60×, the local world runs from 07:00 to 10:30 Madrid time. A high dispatch delay on line 19 at 08:00 opens an action-required alert in segment 1 at 08:45. The cloud ranks the candidates. The operator accepts rank one through the HTTP API. The world applies the hold at S04. FogStore links the recommendation, decision and verified recovery to the same alert. The first of the two consecutive inside bands starts at 09:00. For S04 and line 19 the calibrated passenger query reports normal confidence before the alert and low confidence during it.

Seed 32 illustrates the loop. It was the first seed in the prespecified 1–99 search to recover at least one band earlier with the selected action. In paired batch worlds the recovery bands start at 09:00 with the hold and 09:15 without it. E3 supplies the operational validation population. Automatic mode runs continuously. Manual mode pauses the event clock while the operator reads the ranking and records the duration and reason for resumption.

Figure H5-3 shows the operator dashboard at the end of the run. The large panel at the top left gives the simulated Madrid time of the fog: at 60×, a 15-minute band passes in 15 seconds, so every other panel must be read against that clock. Below the H4 panels, the second increment adds the ranking of the selected alert, the link to the decision page, and the timeline alert → recommendation → decision → recovery.

![Figure H5-3. Operator dashboard at the end of the demonstration. Read the simulated time first (top left); the timeline at the bottom links the alert, the ranking, the decision and the verified recovery.](figures/h5_dashboard.png)

E5 uses a separate world and seed. During the Kafka outage, FogStore continues to record bands and the fog issues a fallback recommendation. After Kafka restarts, the outbox drains.

> Paneles: `infra/grafana/dashboards/emtra-operator.json`. Tiempos de la demo: `runs/demo-final/results.json` (decisión 08:48, recuperación 09:00, 720 s) y REPORT WP12.

---

## C. Capítulo 7. Validación del segundo incremento

> Destino (13.1.2): la tabla K9–K16 va en 7.3 tras la tabla de KPI del primer incremento; las poblaciones, al final de 7.3; la discusión se reparte entre 7.4 (comparaciones) y 7.5 (causas). Cifras: `experiments/reports/h5.md`, `h4.md`, `f4.md`, `f12.md`, `recall_tradeoff.md`, `runs/e3/results.json`, `runs/e5/results.json`; figuras de `scripts/h5_figures.py`.

### C.0 — 7.1: pruebas del segundo incremento

> Recuentos: `docs/design/generated/tests_summary.md` (tests de aceptación recogidos por paquete, con los extra de cada WP). Las filas de H4 no se tocan.

:: add-rows "Table 55"

| Package | Acceptance tests | What they check |
|---|---|---|
| Cloud tier: bridge, sink, dbt | 11 | No loss or duplicate during a Kafka outage or a bridge restart, retained cloud-to-fog messages, sink partitions, dbt staging |
| Paired simulation and ranking (F10) | 13 | Corridor state in the request, zero damping for identical policies, ranking by A, budget, fallback when the cloud is silent |
| Decision and verification (F11) | 14 | Hold applied from the decision until the recovery, one decision per recommendation, recovered and horizon cases, the closed loop |
| Estimate accuracy (F4) | 4 | Pairing rules, dbt model equal to the pandas reference, derived against true arrivals |
| Passenger interval (F12) | 10 | Finite-sample quantiles, cell fallback, interval never negative, coverage and width, API contract |
| Validation of the second increment | 5 | E3 smoke run, report with all KPIs, final demonstration from end to end |
| Document material | 11 | Generated material, figures, recall trade-off, document builder and its annex references, demonstration clock |

:: replace "Table 55. Acceptance tests of the first increment." => "Table 55. Acceptance tests of both increments."

### C.1 — 7.2: cómo se observa cada KPI del segundo incremento (David Luengo)

> La tabla 56 del H4 ya tiene filas K9–K16 (pregunta, objetivo, incremento). Lo que faltaba es la unidad de observación y de dónde sale el objetivo; va en una tabla aparte para no cambiar las columnas de la 56. Orígenes: `KPIS.md` (objetivos propuestos y congelados el 30-nov en `config/kpis.yaml`), `config/reliability.yaml` (presupuesto) y la tabla 39 (D4).

:: insert-after "K17 was added after K9 to K16 had been numbered."

Table H5-6 adds, for the KPIs of the second increment, what a single observation is and where its target comes from. Every target was fixed before the measure, in the KPI list of the project.

| KPI | One observation is… | n | Where the target comes from |
|---|---|---:|---|
| K9 | An E3 scenario: an action-required alert matched to a fault, with 30 paired replications of each candidate | 16 | Set before validation: D > 0 with its interval above zero in at least 70% of the scenarios |
| K10 | The ranking time of one E3 request | 16 | The recommendation budget of the design, 120 s |
| K11 | A decision whose 90-minute follow-up fits in the E5 run | 1 | Every decision must be verified (FR11): 100% |
| K12 | A horizon band, comparing the MAE computed with detected arrivals and with true arrivals | 4 bands, 616,584 estimates | Set before validation: 5 s |
| K13 | An evaluable prediction of E4, covered or not by its interval | 616,584 | The stated level of the interval, 90%, with a tolerance of 2 points |
| K14 | An evaluable prediction of E4, with the width of its interval | 616,584 | The single interval for all cells: a per-cell interval is only worth its complexity if it is narrower |
| K15 | One `GET /arrival` request of a fixed 50 requests/s schedule | 3,000 | Set before validation: 200 ms |
| K16 | One message identifier published on MQTT during the E5 run | 6,597 | No message lost while the cloud is unreachable (D4) |

*Table H5-6. Second-increment KPIs: unit of observation and origin of the target.*

### C.2 — 7.3: cómo leer las tablas, resumen gráfico, K9–K16 y poblaciones

:: insert-after "7.3. Validation method and results"

**How to read the KPI tables.** Each row gives the measured value with its 95% confidence interval, the number of observations n behind it, the target, and whether it is met. The interval says how much the value could move with other seeds: a PASS whose interval crosses the target is weaker than one far from it. A FAIL means that the value misses a target fixed before measuring. In this project a target is never lowered after the measure: the cause is measured and reported (Section 7.5), and the target stays. Figure H5-4 puts the 17 KPIs on one scale: each value is divided by its target so that 1 is the target and the right side means met.

![Figure H5-4. The 17 KPIs against their targets. Look at which side of the vertical line each dot falls and how far its interval reaches: K3, K5 and K6 are the three not met.](figures/h5_kpis.png)

:: replace "Figure 21 summarises the first increment: six KPIs met and three not met. Table 57 gives the values." => "Table 57 gives the values of the first increment: six KPIs met and three not met."
:: remove-figure "Figure 21"

:: replace-figure "Figure 22"

![Figure 22. Detection of high-severity segment faults: recall by type and segment with its 95% interval (left), and the delay of the 26 detected faults against the 30-minute target (right). Segment 2 is where recall is lost; 19 of 26 alerts open three bands after the fault.](figures/h5_e2.png)

:: insert-after "Table 57. KPIs of the first increment."

The second increment adds eight KPIs (Table H5-7). They are measured on three more experiments: E3 for the ranking, E4 for the passenger interval and E5 for the full stack with the cloud down.

| KPI | Value (95% CI) | n | Target | Met |
|---|---|---|---|---|
| K9 Scenarios where rank one reduces the excess wait with 95% confidence | 100% (81–100%) | 16 | ≥ 70% | Yes |
| K10 Ranking time, 95th percentile | 0.48 s (0.41–0.64 s) | 16 | ≤ 120 s | Yes |
| K11 Decisions followed by a recovery check | 100% (21–100%) | 1 | 100% | Yes |
| K12 Largest MAE difference, detected against true arrivals | 1.6 s (1.5–1.6 s) | 616,584 | ≤ 5 s | Yes |
| K13 Coverage of the 90% interval | 0.899 (0.897–0.902) | 616,584 | 0.90 ± 0.02 | Yes |
| K14 Median width per cell minus single interval | −15 s | 616,584 | ≤ 0 | Yes |
| K15 Passenger query, 95th percentile at 50 requests/s | 15.1 ms (15.0–15.3 ms) | 3,000 | < 200 ms | Yes |
| K16 Messages lost with the cloud unreachable | 0 | 6,597 | 0 | Yes |

*Table H5-7. KPIs of the second increment. K14 compares median widths of 147 s and 162 s; its bootstrap interval is the single value −15 s. K16 counts every message of one run, so no sampling interval applies. K11 also counts a verified failure to recover.*

:: insert-before "7.4. Comparison with other approaches"

**E3, ranking.** E3 screens consecutive validation seeds from 3200 to 3239 for each fault and severity. A line-19, direction-0 fault is scheduled at 08:00. Eligibility requires a matched alert reaching action-required level within the event-time matching window. Screening stops at the fifth opening or the seed cap. The observed request contains the fog state at the closing watermark. Each selected state supplies 30 paired replications for every candidate.

| Fault | Severity | Seeds screened | Screened | Opened | Final n | Seeds used |
|---|---|---|---:|---:|---:|---|
| dispatch_delay | medium | 3200–3217 | 18 | 5 | 5 | 3205, 3208, 3210, 3215, 3217 |
| dispatch_delay | high | 3200–3214 | 15 | 5 | 5 | 3205, 3208, 3210, 3213, 3214 |
| breakdown | medium | 3200–3239 | 40 | 3 | 3 | 3210, 3212, 3223 |
| breakdown | high | 3200–3239 | 40 | 3 | 3 | 3210, 3212, 3223 |

*Table H5-8. E3 population.*

**E4, passenger interval.** Calibration on the 20 calibration days 2000–2019; evaluation on the ten E1 days 3000–3009 (Table H5-5).

**E5, full stack with the cloud down.** E5 screens the independent block 3300–3319 before starting the stack. Seed 3300 produced no matched opening. Seed 3301 qualified. The world runs 07:00–11:00 at 60×. Kafka stops at 07:50 for two wall-clock minutes. The operator accepts rank one. The unit of observation for K11 is a decision whose 90-minute event-time horizon fits in the run. The single decision completed follow-up. For K15, 3,000 requests follow a fixed 50 requests/s schedule over 60 s. Latency includes waiting after the scheduled release. An independent MQTT subscriber and a Kafka reader measure K16 after the outbox drains.

### C.3 — 7.4: comparaciones (JF)

> Solo comparaciones ya medidas. Literatura: solo [6], [9] y [38], con las cifras que ya cita el H4 (Tabla 14, §3.4, §3.9). La comparación con [38] no es homogénea (otra mezcla de horizontes) y se dice. Cifras: `recall_tradeoff.md`, `h5.md`, `f4.md` (columna `share_within_tolerance` de la línea 19), `f12.md`, `runs/e5/results.json`.

:: replace-figure "Figure 23"

![Figure 23. Recall against false alerts: EWMA + CUSUM and Shewhart at five in-control run lengths (labels: ARL0 in bands), and the simple rules of Table 59. Look at where each curve crosses the vertical target line: left of it, no setting of either detector reaches 0.80.](figures/h5_recall_tradeoff.png)

:: insert-after "The simple rules can reach the recall target, but at a price"

**How much recall a lower threshold buys (K5, K7).** The detectors were also re-run, unchanged, on the same E2 runs with their limits recomputed for other in-control run lengths (ARL0 from 200 to 5,000 bands, same bootstrap on the same baseline days; Figure 23, Table H5-9). This is descriptive. The operating point, ARL0 = 2,000, was fixed before validation, and choosing another one now by looking at E2 would tune the detector on validation data; it is not changed. Going from 2,000 to 1,000 detects three more faults (26 → 29 of 40) and raises false alerts from 0.17 to 0.75 per line and week, still inside the target of 1. Reaching the recall target needs ARL0 = 200: 34 of 40 faults (0.85), at 4.1 false alerts per line and week, four times the target. At every ARL0, EWMA + CUSUM detects more faults than Shewhart.

| ARL0 (bands) | EWMA + CUSUM: detected (segment 1, 2) | Recall [95% CI] | Median delay (min) | False alerts per line and week | Shewhart: detected |
|---:|---|---|---:|---:|---:|
| 200 | 34/40 (20, 14) | 0.85 [0.71, 0.93] | 30 | 4.08 | 28/40 |
| 500 | 29/40 (20, 9) | 0.73 [0.57, 0.84] | 45 | 1.50 | 22/40 |
| 1,000 | 29/40 (20, 9) | 0.73 [0.57, 0.84] | 45 | 0.75 | 18/40 |
| 2,000 (operating point) | 26/40 (19, 7) | 0.65 [0.50, 0.78] | 45 | 0.17 | 15/40 |
| 5,000 | 20/40 (17, 3) | 0.50 [0.35, 0.65] | 45 | 0.08 | 13/40 |

*Table H5-9. Detection at other in-control run lengths, same runs. Segment 1 and segment 2 have 20 faults each. False alerts on the 20 fault-free E2 days.*

:: append-to "7.4. Comparison with other approaches"

**Ranked action against the fallback rule and against no action (K9).** All three are simulated from the same 16 states with the same replications (Figure H5-5). The rank-one hold reduced the mean excess wait at stops by 6.6% to 25.8% against no action, with a paired interval above zero in every scenario; it adds more delay on board than it saves at stops (Section 7.5). The fallback rule chose the same control point in 11 of 16 scenarios; where it differed, it chose S04 and the ranking S08. Its mean D was 11.9% against 14.3% for rank one, and in one scenario (dispatch delay, high, seed 3208) its interval reached below zero.

![Figure H5-5. Damping of the rank-one action and of the fallback rule in the 14 distinct E3 states. Look at the gap between the blue and orange marks: where the rule chose the same control point, they coincide.](figures/h5_e3.png)

**One interval per cell against one interval for all (K14).** On the same 616,584 predictions, the per-cell interval and the single interval cover the same share (89.93% and 89.90%), but the per-cell interval is narrower: a median of 147 s against 162 s. The cells adapt the width to the horizon: on line 19 at the morning peak the median width goes from 92 s at 0–3 minutes to 304 s at 12–30 minutes.

**Accuracy computed with detected arrivals against true arrivals (K12).** The cloud only has the arrivals that the Ingestor derives. Figure H5-6 shows that the MAE computed with them follows the true one at every horizon; the largest difference is 1.6 s, at 0–3 minutes.

![Figure H5-6. MAE of the published estimates by prediction horizon, for the corridor with detected and with true arrivals, and for line 19 at the morning peak and at midday. The two corridor curves overlap: that gap is K12.](figures/h5_f4.png)

**Accuracy against published tolerances.** Section 3.4 cites the horizon-dependent windows of the MBTA [6] (Table 14). On line 19, depending on the time of day, 94.7% to 97.9% of the estimates of 0–3 minutes fall within the 0–3 minute window, and 97.7% to 99.5% of those of 3–6 minutes within theirs. Section 3.4 also cites MAEs of 21 s and 56 s on two routes in Kuala Lumpur [38]; the corridor gives 20 s to 65 s depending on the horizon, but the mix of horizons is not the same, so this is not a like-for-like comparison.

**The fog with the cloud down against normal operation (K1, K16, E5).** During two minutes of Kafka outage (two simulated hours at 60×), FogStore went on recording band statuses (from 15 to 55), the Ingestor recorded all 15,437 emitted estimates, and the Monitor issued one fallback recommendation instead of a simulated one. After Kafka returned, all 6,597 identifiers published on MQTT were in Kafka, without duplicates. In normal operation the recommendation reaches the fog in 0.48 s; during the outage the fallback arrives when the budget expires (2.09 s with the 2 s budget of the acceptance test).

### C.4 — 7.5: por qué salen los resultados (JF)

> Una entrada por KPI de H5 y por cada FAIL. Los FAIL de H4 (K3, K5, K6) ya tienen entrada en el H4; se añade la evidencia nueva justo detrás de cada una. Evidencias: K3 — REPORT WP6 (`scripts/wp06_k3_hidden.py`): 196 de 201, 3 de 60; K5 — `recall_tradeoff.md`, `h4.md` (tabla por tipo y tramo); K6 — distribución de retardos (`h5_figures.py`, figura 22); K9 — REPORT WP8 (tabla con y sin fallo, semillas 3100–3109), DEVIATIONS 11, REPORT WP12; K13 — `f12.md` (celdas); K10/K15 — `h5.md` ("describe this host"); suelo — REPORT WP12.

:: insert-after "Detection depends on the size of the effect (K5)."

**Why segment 2 is not detected, and what a lower threshold does (K5).** Lowering the threshold gains recall only in segment 2 (Table H5-9): segment 1 is already detected 19 or 20 times out of 20 at every ARL0 up to 2,000, while segment 2 goes from 7 to 14 out of 20 between ARL0 2,000 and 200. Those faults are there, but their change of the true indicator (0.12 to 0.14) is below the natural spread of segment 2 (on line 19 at the morning peak, σ₀ = 0.18 in segment 2 against 0.11 in segment 1): a threshold low enough to see them also fires on fault-free days.

:: insert-after "The alert takes three bands (K6)."

**What the delay distribution shows (K6).** Of the 26 detected faults, 3 open an alert 15 minutes after the fault starts, 2 at 30, 19 at 45 and 2 at 60 (Figure 22). The median is set by the bulk at three bands, not by a long tail. A lower threshold moves it: at ARL0 = 200 the median delay is 30 minutes (Table H5-9), at the cost in false alerts given there.

:: insert-after "Never-fulfilled estimates are over-reported under faults (K3)."

**Evidence (K3).** The cause was checked on the data before changing the Ingestor. In blocked segments, in 196 of 201 false never-fulfilled estimates the list of the stop was full for that line in every poll in which the bus was missing; of the 60 genuine never-fulfilled estimates of breakdowns, only 3 had a full list. The rule then implemented (Table 52) discounts a poll only when the list is full and no listed bus is estimated later than the missing one. The estimates of the retained buses keep sliding forward, so most false cases still count: K3 went only from 0.76 to 0.73.

:: append-to "7.5. Why the results are what they are"

**The ranked hold always helps in E3, partly for a generic reason (K9).** K9 is 16 of 16. Three causes are measured. First, a hold also regularises an undisturbed corridor: on the ten scenarios of the ActionPlanner's acceptance test, the same hold gave D = 0.17 to 0.26 with the fault and 0.19 to 0.25 on the same seeds without it, with almost the same reduction of A. Part of K9 is generic headway regularisation, not damping of the fault. Second, the evaluator uses the same model that generates the world, so the measured damping is optimistic; how much is not measured. Third, the breakdown population is small: only three breakdowns per severity opened an alert before the seed cap, and for seeds 3210 and 3212 the alert opens while the 1,800 s medium breakdown is still active, so medium and high give the same bus positions and the same A, D and interval (red rows in Figure H5-5). The evaluator sees the fault only through those positions. K9 counts 16 scenarios with two states twice; on the 14 distinct states it is 14 of 14 (95% Wilson interval 0.785–1.000). E2 measures a different population; there, recall was 65% and the median delay 45 min.

**The hold saves waiting at stops, but adds more delay on board (K9).** A counts the wait at stops of the passengers of all lines who arrive in the hour after the state. The on-board delay adds, for every bus of the held line that passes the control point during the 90 simulated minutes, the hold multiplied by the passengers on board. The two cover different passengers and windows, so they cannot be added exactly; but the gap is large. In all 16 E3 scenarios the rank-one hold reduced A by 10 to 39 passenger-minutes against no action and added 82 to 251 passenger-minutes on board: 2.5 to 17 times as much. The ranking orders the candidates by A only; the on-board delay is shown as a con and does not enter the order. A hold would pay off only if a minute of waiting at a stop weighed more than 2.5 to 17 minutes on board. None of the works cited here gives that weight, so none is applied. Ranking by the total time of the passengers is future work (Section 8.3).

**The ranking is fast because the problem is small (K10).** At most three candidates (two control points and no action), 30 replications each, in four warm processes, from a state of one corridor: the 95th percentile is 0.48 s against a budget of 120 s. How the time grows with more control points, lines or actions is not measured. The value describes this host.

**One decision, one verification (K11).** K11 is 1 of 1 with a 95% interval of 0.21 to 1. The E5 run holds one outage and one eligible decision, so the interval is wide by construction: the rate of verification across outages is not established.

**Detected arrivals are good enough for accuracy (K12).** A derived arrival is within 15 s of the true one in 95% of the cases (K2), and the errors of both signs partly cancel in a mean. The difference is largest at 0–3 minutes (1.6 s), where the estimate error itself is smallest (about 19 s), and falls to 0.3 s at 12–30 minutes.

**The coverage guarantee is marginal, not per cell (K13).** Split conformal prediction guarantees the coverage on average over queries [9], and the pooled value is 89.93%. Cells vary around it: 11 of the 60 evaluation cells fall outside 0.88–0.92, from 0.868 to 0.926, and 10 of those 11 are on line 170, whose cells have the fewest predictions (Figure H5-7). Consecutive polls of the same bus have correlated errors, so a cell holds fewer independent errors than its count suggests. Daily coverage ranged from 89.38% to 90.59%.

![Figure H5-7. Coverage of the 90% interval in each evaluation cell against its number of predictions. Look at the spread: cells with fewer predictions, mostly of line 170, fall further from 0.90; the pooled value is on target.](figures/h5_f12.png)

**The per-cell interval is narrower because errors grow with the horizon (K14).** A single interval must cover the long horizons, so it is too wide for the short ones. The per-cell quantiles follow the growth of the error with the horizon shown in Figure H5-6.

**The passenger query is a lookup in the fog (K15).** `GET /arrival` reads the latest poll of the pair from FogStore and takes the interval from the cells kept in memory; nothing is computed per request. The p95 of 15 ms at 50 requests per second describes this host and one load run; where the time goes inside a request was not measured.

**No message is lost because the bridge acknowledges after storing (K16).** The broker considers a message delivered only once it is in the outbox, so a Kafka outage only makes the outbox grow. The case it does not cover is a bridge that is itself down longer than the broker's queue for it (Section 6.5.1); E5 did not test it.

**The recovery time has a floor.** Verification starts at the first full band beginning at or after the decision. Even when the line is already within range, the time from the decision to that boundary is part of `recovery_time_s`, and confirmation needs a second consecutive band inside. In the demonstration the decision came at 08:48 and the recovery was dated 09:00: 720 s, exactly the time from the decision to the next band boundary: the first band after the decision was already inside the range, so the measured recovery time is the floor itself. The same floor is why the operator page and the dashboard show the same simulated recovery time for every candidate: the evaluator's recovery can only fall on band boundaries, and in this state the three candidates have the same mean, 1,650 s.

> Suelo comprobado (revisión WP13, 8-dic): banda de la línea 19, tramo 1, sentido 0 en FogStore: 08:45 warning, 09:00 inside, 09:15 inside; `recovery_time_mean_s` de la recomendación de la demo: 1650 s en las tres candidatas.

---

## D. Conclusions and future work

> Destino (13.1.2): 8.2 y 8.3, añadido a lo de H4. El párrafo de conclusiones entra como viñeta con el formato de 8.2 (frase inicial en negrita); el de trabajo futuro sustituye la viñeta "Second increment (H5)" del H4, que ya no es trabajo futuro. Lo de recall (13.1.3.5) se añade a la viñeta de "Detection recall and delay".

> WP13c §2.5: las conclusiones recorren O1–O5 con las mismas cifras y el mismo orden que el resumen de resultados de la introducción (bloque H), para leerse uno contra otro. Sustituyen a las viñetas de cada incremento. Cifras: `experiments/reports/h4.md`, `h5.md`, `runs/e3/results.json`.

:: replace-paragraph-start "The first increment confirms the measuring half of the loop." => "**Results against the objectives.** The prototype implements the record, the indicator, detection, the ranking of a hold, the decision and its verification, and the passenger interval. Of the 17 KPIs, 14 meet the target fixed before measuring; K3, K5 and K6 do not. By objective, with the same figures as the introduction:"
:: insert-after "Results against the objectives."

- **O1 Record: met, except the never-fulfilled events.** All published estimates reach the record (K1, 100%) and a derived arrival is within 14.5 s of the real one in 95% of the cases (K2), the limit of polling every 30 s. Of the estimates declared never fulfilled, 73% did arrive, against a target of 1% (K3, not met): the source lists two buses per line, so buses queued behind a blocked segment look missing.
- **O2 Measure: met.** The computed c_vh is within 0.009 of the true one (K4), less than a tenth of a level-of-service class, and the accuracy of the published estimates is measured within 1.6 s of its true value (K12).
- **O3 Explain and anticipate: not implemented.** Cause attribution (F5) and planned events (F7) remain designed (Section 8.3).
- **O4 Propose: detection misses two targets, and the hold costs more than it saves.** 65% of the target faults raise an alert (K5, target 80%), after a median of 45 min (K6, target 30): both not met, because an indicator per band and segment dilutes small, short disturbances. False alerts stay at 0.17 per line and week (K7). The ranking arrives in 0.48 s (K10) and every decision is verified (K11). The ranked hold reduces the wait at stops in all 16 scenarios, by 6.6% to 25.8% (K9), but adds 2.5 to 17 times as much delay on board: ranked as it is, it does not save passenger time.
- **O5 Inform: met for the arrival interval.** The 90% interval covers 89.9% of the arrivals (K13), is 15 s narrower than a single interval (K14) and answers in 15 ms (K15). Occupancy and alternatives are not implemented.

:: replace-paragraph-start "Second increment (H5):" => "**Rank by the total time of the passengers:** order the candidates by the wait at stops plus the delay on board (Section 7.5); in E3 the rank-one hold would then fall below no action in all 16 scenarios. Also separate vehicle faults from generic irregularity, validate the simulator against real operation, and evaluate actions with a model fitted apart from the world."
:: insert-after "Rank by the total time of the passengers:"

- **Towards automatic control:** first recommend, with the operator deciding every alert, as in the prototype; then apply low-risk actions, such as a hold within its maximum, with an operator veto; then act autonomously within limits set by the operator. Each step needs the simulator validated against real operation, the ranking by total passenger time, and a record that the operator would have accepted the automatic choices.
- **Confidence for the occupancy:** the split conformal method of F12 applied to the load, calibrated on the manual counts of F2.

:: replace-paragraph-start "Extensions, if time allows:" => "**Designed but not built, and why:** short-turn and reinforcement need reserve buses and passengers who alight to wait, which the simulator does not model; counting (F2) needs cameras on real buses; causes (F5) and planned events (F7) need a history of real incidents and events; alternatives (F13) need a network, not one corridor. The hold needs none of these, so it was built."
:: insert-after "Designed but not built, and why:"

- **Other uses of the same loop:** measuring, detecting, ranking by paired simulation and verifying do not depend on buses: the loop fits ambulance response times, tram and metro headways, school transport and delivery fleets.

:: replace "short-turn and detour actions; " => ""

:: insert-after "Detection recall and delay:"

- **Recall without paying in false alerts:** the analysis of Table H5-9 shows that a lower threshold only buys recall in segment 2, at up to four times the false-alert target. What is missing is a better signal there, not a lower threshold: the headway-gap rule above, judged on recall and false alerts together.

---

## E. Límite de 50 páginas: material de referencia a anexos

> Decisión de Milton (6-dic): el cuerpo (capítulos 1–8, sin portada ni índices) cabe en 50 páginas; el texto se queda y el material de referencia pasa a dos anexos nuevos, con su número de tabla o figura (el builder renumera en orden de documento, así que las referencias del texto siguen valiendo). Se quedan en el cuerpo: tabla 1 (objetivos), 25 y 26 y figura 1 (actores y caso de uso general), 39 (decisiones), figura 17 y tabla 41 (componentes), 51 (estado de las funcionalidades), 53 y H5-1 (integración), figuras H5-1 y H5-2 (secuencias del lazo y del corte de Kafka), 56, 57 y H5-7 (KPIs), figuras H5-4 (resumen de KPIs), 22 (detección por tipo y tramo), 23 (recall frente a falsas alarmas), H5-5 (E3), H5-6 (F4) y H5-7 (F12), y figura H5-3 (dashboard). Revisión del 8-dic: la tabla 51 y las figuras H5-1, H5-2, H5-6 y H5-7 vuelven al cuerpo a petición del tribunal; las páginas medidas están en el REPORT de WP13. Estas directivas van al final porque mueven también tablas y figuras que crean los bloques B y C.

:: new-annex "Annex D. Use cases, sequence diagrams and requirements"

This annex holds the detail of Chapter 4: one diagram and one table per use case, the sequence diagrams that connect them, and the tables of functional and non-functional requirements.

:: move-section "4.4. Use Case 02" => "Annex D"
:: move-section "4.5. Use Case 03" => "Annex D"
:: move-section "4.6. Use Case 04" => "Annex D"
:: move-section "4.7. Use Case 05" => "Annex D"
:: move-section "4.8. Use Case 06" => "Annex D"
:: move-section "4.9. Use Case 07" => "Annex D"
:: move-section "4.10. Use Case 08" => "Annex D"
:: move-section "4.11. Use Case 09" => "Annex D"
:: move-section "4.12. Use Case 10" => "Annex D"
:: move-section "4.13. Sequence Diagrams" => "Annex D"

:: append-to "Annex D. Use cases, sequence diagrams and requirements"

### D.12. Requirements

:: move "Table 37" => "Annex D"
:: move "Table 38" => "Annex D"

:: insert-before "4.14. Functional Requirements"

Annex D details the other nine use cases, each with its diagram and its table (Sections 4.4 to 4.12), and the four sequence diagrams that connect them (Section 4.13).

:: new-annex "Annex E. Supporting tables and figures"

This annex holds the tables and figures that the chapters cite but do not need inline, in the order in which they are cited.

### E.1. Context of the project (Chapter 2)

:: move "Table 2" => "Annex E"
:: move "Table 3" => "Annex E"
:: move "Table 4" => "Annex E"
:: move "Table 5" => "Annex E"
:: move "Table 6" => "Annex E"
:: move "Table 7" => "Annex E"
:: move "Table 8" => "Annex E"

:: append-to "Annex E. Supporting tables and figures"

### E.2. State of the art (Chapter 3)

:: move "Table 9" => "Annex E"
:: move "Table 11" => "Annex E"
:: move "Table 12" => "Annex E"

:: append-to "Annex E. Supporting tables and figures"

### E.3. Design (Chapter 5)

> WP13c, límite de 50 páginas: candidatos de la tabla de WP13b en su orden (KPIs 56, integración del primer incremento 53, decisiones 39, dashboard H5-3, estado 51, figura H5-4). La tabla 10 (prácticas) vuelve al cuerpo por §0.

:: move "Table 39" => "Annex E"
:: move "Figure 16" => "Annex E"
:: move "Figure 17" => "Annex E"
:: move "Table 40" => "Annex E"
:: move "Table 41" => "Annex E"
:: move "Table 42" => "Annex E"
:: move "Table 43" => "Annex E"
:: move "Figure 18" => "Annex E"
:: move "Table 44" => "Annex E"
:: move "Table 45" => "Annex E"
:: move "Table 46" => "Annex E"
:: move "Table 47" => "Annex E"
:: move "Table 48" => "Annex E"
:: move "Table 49" => "Annex E"
:: move "Table 50" => "Annex E"

:: append-to "Annex E. Supporting tables and figures"

### E.4. Prototype implementation (Chapter 6)

:: move "Table 51" => "Annex E"
:: move "Table 52" => "Annex E"
:: append-to "Annex E. Supporting tables and figures"

| Fault | What it does | Low | Medium | High |
|---|---|---|---|---|
| Slowdown | Multiplies the running times between the stops of one segment, for a period | ×1.3 for 15 min | ×1.6 for 30 min | ×2.2 for 45 min |
| Blocked segment | Holds every bus at its last stop in the segment until the period ends | 10 min | 20 min | 30 min |
| Breakdown | Stops one bus of a line at a stop (by default the first control point) | 10 min | 30 min | Rest of the day |
| Dispatch delay | Delays one departure of a line by a fraction of its scheduled headway | 0.5 headway | 0.75 headway | 1 headway |
| Demand surge | Multiplies the passengers arriving at one stop, for 20 min | ×2 | ×3 | ×5 |

*Table H5-10. Faults of the simulator and what each severity means.*

> WP13b, límite de 50 páginas: la tabla de componentes (41) y la de integración del segundo incremento (H5-1) pasan al anexo; en el cuerpo quedan el diagrama de componentes y el párrafo que resume la integración.

:: move "Table 53" => "Annex E"
:: move "Table H5-1" => "Annex E"

:: move "Table 54" => "Annex E"
:: move "Figure 19" => "Annex E"
:: move "Table H5-2" => "Annex E"
:: move "Table H5-3" => "Annex E"
:: move "Table H5-4" => "Annex E"
:: move "Table H5-5" => "Annex E"
:: move "Figure H5-3" => "Annex E"

:: append-to "Annex E. Supporting tables and figures"

### E.5. Tests and validation (Chapter 7)

:: move "Table 55" => "Annex E"
:: move "Table 56" => "Annex E"
:: move "Table H5-6" => "Annex E"
:: move "Figure H5-4" => "Annex E"
:: move "Table 58" => "Annex E"
:: move "Table H5-8" => "Annex E"
:: move "Table 59" => "Annex E"
:: move "Table H5-9" => "Annex E"
:: move "Figure 24" => "Annex E"

:: append-to "Annex B. Sequence Diagrams between Components"

### B.5. Second increment: control loop and cloud outage

These two sequences are generated from the topic contract of the prototype (Section 6.5): the control loop across the fog–cloud boundary, and the behaviour of the bridge and the Monitor while Kafka is down.

:: move "Figure H5-1" => "Annex B"
:: move "Figure H5-2" => "Annex B"

:: drop-page-breaks "Introduction and executive summary" => "Annex A. Work Organization Chart"

---

## F. Estado del arte en detalle (WP13b)

> Corrección (6) del profesor: el estado del arte se nombra en el cuerpo (introducción, 3.1–3.3 y la tabla resumen de A.5) y su desarrollo pasa a un anexo. Las secciones 3.4–3.11 van enteras, con su texto, sus tablas (que ya no pasan al Anexo E) y sus fórmulas. El builder las numera F.1–F.8 y remapea cada "Section 3.x".

:: new-annex "Annex F. State of the art in detail"

This annex gives the full review of the state of the art for each function of the system, summarised in Section 3.12: the options found, compared in a table by their strengths and limitations, and the option that EMTRA adopts.

:: move-section "3.4. Accuracy of published arrival estimates" => "Annex F"
:: move-section "3.5. Passenger Counting" => "Annex F"
:: move-section "3.6. Detecting a line that has left its range" => "Annex F"
:: move-section "3.7. Forecasting the impact of planned changes" => "Annex F"
:: move-section "3.8. Corrective actions" => "Annex F"
:: move-section "3.9. Uncertainty for the passenger" => "Annex F"
:: move-section "3.10. Alternatives for the passenger" => "Annex F"
:: move-section "3.11. Architecture and interoperability" => "Annex F"

---

## H. WP13c: resultados, impacto, gestión del proyecto y figuras

> WP13c (clase del 9-dic y comentarios de David Luengo). El contenido nuevo va casi entero a anexos; en el cuerpo, solo un resumen. Las tablas de esfuerzo y presupuesto salen de `docs/design/budget_inputs.yaml` y la del calendario de `docs/design/schedule.yaml` (líneas `{{data:...}}`, las calcula el builder); el Gantt lo dibuja `scripts/h5_figures.py gantt` desde los mismos ficheros.

**H.1 — Introducción: resultados del H5, con las mismas cifras y el mismo orden que 8.2.**

:: insert-after "Scope. The project delivers the design"

**Results.** The prototype implements the record, the indicator, detection, the ranking of a hold, the decision and its verification, and the passenger interval; counting, causes, planned events and alternatives remain designed. Of the 17 KPIs, 14 meet the target fixed before measuring; K3, K5 and K6 do not. By objective:

- **O1 Record:** 100% of the published estimates reach the record and derived arrivals are within 14.5 s of the real ones (95th percentile); 73% of the never-fulfilled events are false, against a target of 1% (not met).
- **O2 Measure:** the computed c_vh is within 0.009 of the true value, and the accuracy of the estimates is measured within 1.6 s.
- **O3 Explain and anticipate:** not implemented.
- **O4 Propose:** 65% of the target faults raise an alert (target 80%) with a median delay of 45 min (target 30), both not met, at 0.17 false alerts per line and week; the ranking arrives in 0.48 s. The ranked hold reduces the wait at stops by 6.6% to 25.8% in all 16 scenarios, but adds 2.5 to 17 times as much delay on board.
- **O5 Inform:** the 90% arrival interval covers 89.9% of the arrivals, is 15 s narrower than a single interval and answers in 15 ms.

**H.2 — 7.6: impacto ligado a los objetivos (tarea de clase).** Medido: solo cifras de `experiments/reports/*.md` y `runs/`. Estimado: fórmulas; los parámetros externos sin fuente citada quedan como símbolo (lista en el REPORT de WP13b, sección WP13c). Desarrollo en el Anexo E.

:: append-to "7.5. Why the results are what they are"

### 7.13. Impact on the objectives

Table H5-12 links each specific objective (Section 2.1) to what was measured on the synthetic corridor and, where it can be stated, to its effect for EMT. A measured value comes from the experiments of this chapter. An estimate is a formula: its external parameters stay as symbols unless a cited source gives them, and no value is assumed for them. Section E.6 develops each estimate.

| Objective | Measured in the prototype | Effect for EMT | Kind |
|---|---|---|---|
| O1 Record | 100% of 632,216 estimates recorded (K1); arrivals within 14.5 s (K2); 73% of never-fulfilled events false (K3, not met) | One API account follows about 115 stops: ⌈S / 115⌉ accounts for S stops (Section 5.11) | Measured; formula |
| O2 Measure | c_vh within 0.009 of the truth (K4); estimate accuracy within 1.6 s (K12) | Every line measured per segment and 15-minute band, where no indicator is published today | Measured |
| O3 Explain and anticipate | Not implemented (F5, F7) | — | — |
| O4 Propose | Recall 0.65 (K5) and delay 45 min (K6), not met; 0.17 false alerts per line and week (K7); 0.003 action-required alerts per service hour (K17); ranking in 0.48 s (K10); per held alert, −10 to −39 pax·min waiting at stops and +82 to +251 pax·min on board | Operator time on false alerts: T = 0.17 · L · t_d per week, cost T · c_op. Value of a hold: N_h · (w · ΔW − ΔB) · VoT, which is negative unless w > 2.5 to 17 | Measured; formula |
| O5 Inform | 90% interval covers 89.9% of arrivals (K13), 15 s narrower than a single interval (K14), 15 ms per query (K15) | Not estimated: the effect of a stated confidence on how passengers wait was not measured | Measured |

*Table H5-12. Impact on the objectives: what was measured and what it means for EMT.*

:: append-to "Annex E. Supporting tables and figures"

### E.6. Impact estimates

Each estimate of Table H5-12 is written as a formula. A measured value comes from Chapter 7. An external parameter is used only if a cited source gives it; otherwise it stays as a symbol (Table H5-20).

**Coverage of the network (O1).** The per-stop API allows 250,000 requests per day per account, and polling every 30 s from 06:00 to 24:00 costs 2,160 requests per stop and day, so one account follows about 115 stops (Section 5.11). A network of S stops needs ⌈S / 115⌉ accounts. Section 5.11 gives about 4,900 stops for the EMT network, which would need 43 accounts; that figure is stated in the document, not taken from a cited source.

**Operator time spent on false alerts (O4).** With 0.17 false alerts per line and week (K7), a network of L lines produces 0.17 · L false alerts a week. If reviewing one takes t_d, the operator spends T = 0.17 · L · t_d per week on them, at a cost of T · c_op. Alerts that require action on fault-free days are 0.003 per service hour on the three-line corridor (K17).

**Faults that reach the operator (O4).** Of N_F faults of the target population, 0.65 · N_F raise an alert (K5), a median of 45 minutes after they start (K6). Faults of a single vehicle are detected 5 times out of 24.

**Passenger time of a hold (O4).** Per held alert, E3 measured a saving in waiting at stops of ΔW = 10 to 39 passenger-minutes and an added delay on board of ΔB = 82 to 251 passenger-minutes (Section 7.5). With N_h holds a year, a value of time VoT and a weight w of a minute of waiting against a minute on board, the value of the holds is N_h · (w · ΔW − ΔB) · VoT. It is positive only if w is larger than ΔB / ΔW, between 2.5 and 17 in E3.

**Passenger information (O5).** The interval covers 89.9% of the arrivals with a stated confidence of 90% (K13). Passengers who use real-time information wait about 2 minutes less [1], but EMT already publishes real-time estimates; what a stated confidence adds to that was not measured, so no saving is estimated.

**Ranking time (O4).** The ranking arrives in 0.48 s (95th percentile, K10), inside the band in which the alert opens. No manual baseline was measured, so no saving of operator time is estimated.

| Symbol | Meaning | Value | Source |
|---|---|---|---|
| S | Stops of the EMT network | about 4,900 | Section 5.11 (no cited source) |
| L | Lines of the EMT network | — | To be given |
| t_d | Operator time to review one alert | — | To be given |
| c_op | Hourly cost of an operator | — | To be given |
| N_F | Faults per year of the target population | — | To be given |
| N_h | Holds applied per year | — | To be given |
| VoT | Value of one passenger hour | — | To be given |
| w | Weight of a minute of waiting against a minute on board | — | Not given by the cited works |

*Table H5-20. External parameters of the impact estimates.*

**H.3 — Capítulo nuevo: gestión del proyecto, antes de las conclusiones.** Se escribe 12 (número libre); el builder lo numera 8 y pasa Conclusions a 9 y References a 10. Riesgos: categorías del spec; evidencias en el REPORT (bridge: `docs/plan/reports/FIX-bridge-REPORT.md`; outbox: `docs/plan/WP-09-decisions-recovery.md` §3; K3/K5/K6: `experiments/reports/h4.md`). 1 PM = 162,5 h es un convenio; el coste por PM es un supuesto (los dos los confirma Milton).

:: insert-before "8. Conclusions and future work"

# 12. Project management

### 12.1. Methodology

**Sequential design, then increments with continuous integration.** H1 to H3 were sequential: problem and objectives, state of the art, then requirements, use cases and design, each milestone built on the reviewed previous one. From H4 the prototype was built in fourteen work packages (WP0–WP13), in a fixed order in which each package leaves a working system. Each package starts from a written specification whose acceptance tests, with numerical thresholds, are written first and committed failing; the code follows in small commits, each passing lint and unit tests, and the package closes with its acceptance tests, its integration tests on the full stack and a report. A threshold is never relaxed to make a test pass. The method is therefore incremental with continuous integration, not waterfall: the design was fixed before the code, but each increment was integrated, tested and shown before the next one. Section G.4 states how AI tools were used.

### 12.2. Schedule

Figure H5-8 shows the schedule: the tasks of Annex A for milestones H2 to H5, over the period between the previous delivery and the milestone, and the work packages of the prototype, from their first to their last commit. Implementation took place in the second half of November (WP0–WP9) and the first week of December (WP10–WP13). Table H5-17 gives the dates and their source.

![Figure H5-8. Schedule of the project: tasks of Annex A per milestone, with their hours (blue), and work packages of the prototype from their first to their last commit (orange). Dashed lines mark the deliveries.](figures/h5_gantt.png)

### 12.3. Risk analysis

Fifteen risks were identified in four categories: management; technological, including computational; financial and administrative; and use and exploitation of the results. Probability (P) and impact (I) are scored from 1 (low) to 3 (high), and the score is their product. The view is pessimistic: a risk is listed if it could plausibly happen at this scale, and ten of the fifteen did happen, at least in part. Table H5-13 places every risk; Table H5-14 gives the five with the highest score, ties broken by impact and then by whether the risk occurred. Table H5-18 is the full register.

| Impact \ Probability | Low (1) | Medium (2) | High (3) |
|---|---|---|---|
| High (3) | R8 | R1, R5, R13, R14 | R7, R9 |
| Medium (2) | — | R6, R11, R15 | R2, R3, R10, R12 |
| Low (1) | — | — | R4 |

*Table H5-13. Risk matrix: every risk of the register by probability and impact.*

| ID | Risk | P × I | Mitigation | Occurred |
|---|---|---|---|---|
| R7 | KPI targets not met by the design | 3×3=9 | Targets fixed before measuring; causes measured and reported, never a lowered target | Yes: K3, K5 and K6 (Section 7.5) |
| R9 | The simulator does not represent real operation, so the damping is optimistic | 3×3=9 | Declared as a limitation; validation against real operation planned (Section 8.3) | Yes, as a limitation: the evaluator uses the model of the world, and the hold costs more on board than it saves at stops |
| R5 | Failure of the fog–cloud messaging | 2×3=6 | Outbox before the acknowledgement; producer recreated after a fatal error; regression test | Yes: fatal error of the Kafka producer of the bridge in WP9, fixed on 24 November |
| R14 | The operator does not act on the recommendations | 2×3=6 | Ranked list with pros and cons; the operator decides | Partly: as ranked, the hold costs passenger time (Section 7.5) |
| R1 | A team member becomes unavailable | 2×3=6 | Self-contained specification and report per work package; every task shared by at least two members (Annex A) | No record in the repository |

*Table H5-14. The five highest risks.*

### 12.4. Effort and budget

Effort is counted in person-months (PM). By convention, 1 PM = 37.5 h per week × 4.33 weeks ≈ 162.5 h. The hours are those of Annex A, split among the members by the share of each task (Table H5-15). Personnel is costed at €3,200 per PM, an assumption rather than a measured figure: the gross salary of a junior data engineer in Madrid, about €29,000 a year, plus 31.5% employer social security, divided by 12. Travel and subsistence are zero, because all the work and every presentation took place in Madrid. Indirect costs are 25% of the direct costs (Table H5-16). Table H5-19 breaks the effort down by task and member.

{{data:effort_by_milestone}}

*Table H5-15. Effort by milestone and member, in hours and person-months.*

{{data:budget}}

*Table H5-16. Budget of the project.*

**H.4 — Anexo A: horas del H5, en el formato de los hitos anteriores.**

:: add-rows "Table 60"

{{data:annex_a_h5}}

**H.5 — Figuras (Luengo).** Diagrama de componentes redibujado con colores legibles y al anexo; secuencia "failure and recovery" (figura 14 de H4) redibujada con las acciones en orden; las dos generadas por `scripts/make_docs.py` (no había fuente editable).

:: replace-figure "Figure 17"

![Figure 17. Component diagram: the components of each subsystem and the interfaces between them (Tables 41 and 42), redrawn so that it reads in colour and in grey.](generated/components.png)

:: insert-before "Table 41 explains each component"

Figure 17 shows the components grouped by subsystem and the interfaces between them.

:: replace-figure "Figure 14"

![Figure 14. Sequence — failure and recovery (UC03, UC05, UC06, UC10). The alert is classified first; only an action-required alert produces candidates. Calls are solid, replies dashed.](generated/sequence_failure_recovery.png)

**H.6 — Anexo G: gestión del proyecto en detalle y uso de IA.** La nota de IA está pendiente de aprobación del grupo (REPORT).

:: new-annex "Annex G. Project management in detail"

The detail of Chapter 8: the dates of the schedule, the full register of risks, the effort by task, and how AI tools were used.

### G.1. Schedule

:: move "Figure H5-8" => "Annex G"
:: append-to "Annex G. Project management in detail"

{{data:schedule}}

*Table H5-17. Dates of the schedule and their source.*

### G.2. Risk register

| ID | Category | Risk | P × I | Mitigation | Occurred |
|---|---|---|---|---|---|
| R1 | Management | A team member becomes unavailable (illness, other courses) | 2×3=6 | Self-contained specification and report per work package; every task shared by at least two members | No record in the repository |
| R2 | Management | Two deliveries close together (H4 presentation and document five days apart) overload the team | 3×2=6 | Fixed order of work packages, demonstration first; document built by script | Yes: WP10 started before the H4 document and ended after it |
| R3 | Management | The scope grows beyond what can be built (thirteen functionalities designed) | 3×2=6 | Two increments; core and extensions separated (Section 5.11) | Yes, contained: F2, F5, F7, F8 and F13 stay as design |
| R4 | Management | Corrections after each evaluation force rework of the document | 3×1=3 | Document built from a list of changes, so a correction is one more line | Yes: the corrections of H4 |
| R5 | Technological | Failure of the fog–cloud messaging | 2×3=6 | Outbox before the acknowledgement; producer recreated after a fatal error; regression test | Yes: fatal error of the Kafka producer of the bridge in WP9 |
| R6 | Technological | Silent loss of data: the outbox ignores a repeated message identifier, so a world re-run with the same seed is dropped | 2×2=4 | Temporary outbox, lake and clean Kafka in every test that crosses the bridge | Yes: found in WP9 |
| R7 | Technological | KPI targets not met by the design | 3×3=9 | Targets fixed before measuring; causes measured and reported | Yes: K3, K5 and K6 |
| R8 | Technological (computational) | The paired simulation does not fit its time budget of 120 s | 1×3=3 | Warm pool of processes; fallback holding rule | No: 0.48 s at the 95th percentile |
| R9 | Technological | The simulator does not represent real operation, so the damping is optimistic | 3×3=9 | Declared as a limitation; validation against real operation planned | Yes, as a limitation |
| R10 | Technological | Limits of the data source (two buses per line and stop, 250,000 requests per day) | 3×2=6 | Rule for hidden buses; data source behind an interface (D10) | Yes: cause of K3; one account covers about 115 stops |
| R11 | Financial and administrative | Managed cloud services need payment or account approval | 2×2=4 | The whole prototype runs locally, the cloud tier included | No: avoided by design |
| R12 | Financial and administrative | Access to real EMT data (accounts, AVL feed) is not granted in time | 3×2=6 | Synthetic corridor with ground truth; data source behind an interface | Yes: the prototype uses synthetic data |
| R13 | Financial and administrative | Video on board conflicts with data protection [56] | 2×3=6 | Only counts leave the bus; calibration clips blurred and deleted (NFR01) | No: counting not implemented |
| R14 | Use and exploitation | The operator does not act on the recommendations | 2×3=6 | Ranked list with pros and cons; the operator decides | Partly: as ranked, the hold costs passenger time |
| R15 | Use and exploitation | False alerts wear down the operator's attention | 2×2=4 | False-alert target (K7); limits calibrated for a long run without false signals | No: 0.17 per line and week |

*Table H5-18. Risk register.*

### G.3. Effort by task

{{data:effort_by_task}}

*Table H5-19. Effort by task and member, in hours and person-months.*

### G.4. Use of AI tools

The code of the prototype was written by AI coding agents (Claude Code), one work package at a time, from specifications and acceptance tests defined beforehand. The team fixed the design, the acceptance criteria and the thresholds, and reviewed each package before merging it. In particular, AI tools were used to:

- proofread the document, correct its English and give a uniform format to its text, tables and captions;
- write unit tests from the acceptance criteria of each work package;
- check the YAML configuration of the containers (Docker Compose, Mosquitto, Kafka and Grafana);
- simulate the network between components with stand-ins for the brokers, so that each component could be tested without the full stack;
- diagnose failures found in integration, such as the fatal error of the Kafka producer of the bridge;
- write the scripts that draw the figures and diagrams from the results and the contracts, and the script that assembles this document from a list of changes.

Every output was reviewed by the team, and the results of the experiments come from running the code, not from the AI tools.

---

## G. Límite de páginas (WP13b): acrónimos a un anexo

> Regla nueva: 50 páginas para todo lo que va antes del Anexo A (portada, información, autores, índices, listas, acrónimos y capítulos 1–8). Primer recorte del orden del spec: la tabla de acrónimos (≈ 3 páginas) pasa a un anexo propio. Medidas en el REPORT de WP13b.

:: new-annex "Annex H. Definitions and Acronyms"

The acronyms and terms used in the document, with their definitions.

:: move-body "Definitions and Acronyms" => "Annex H"

> Segundo recorte: las listas de figuras y tablas del principio solo incluyen las del cuerpo; las de los anexos van, estáticas y enlazadas a su pie, en un anexo de listas al final.

:: new-annex "Annex I. Lists of figures and tables of the annexes"

The figures and tables of Annexes A to H, in the order in which they appear. Each entry links to its caption.

:: annex-lists "Annex I"

