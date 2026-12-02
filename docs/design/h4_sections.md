# H4 — text to add to the technical document

> **30-nov: el documento maestro es `EMTRA_H4.docx`.** Se corrigió a mano después de generarlo (proofreading). Este fichero ya no está sincronizado con él y no hay que regenerar el docx desde aquí: el script se niega salvo con `--force`.

Texto listo para pegar en el documento (en inglés, mismo estilo que el H3: frase inicial en negrita y explicación corta). Las notas en español entre `>` son instrucciones para vosotros y no se pegan.

> **Versión 29-nov, tras la presentación.** Recoge las correcciones de los profesores:
> - KPIs poco claros → 7.2 explica cada KPI con la pregunta que responde, y una figura resume si se cumple (Figura 21).
> - Validación más gráfica → cuatro figuras nuevas (Figuras 21–24) generadas desde los datos.
> - Explicar por qué salen los resultados y compararlos con otras cosas → 7.4 compara con el límite teórico, con un gráfico de Shewhart y con tres reglas sencillas sobre las mismas ejecuciones (Tabla 59, Figura 23); 7.5 explica la causa de cada resultado.
> - Mejorar el recall → 7.4 mide qué costaría subirlo con otras reglas; la vía elegida queda en trabajo futuro.
> - Más tripas del diseño → nueva sección 6.4: cómo se integra cada pieza, con qué mensaje, por qué, y los algoritmos con sus fórmulas (Tabla 53, Figura 19).
>
> **Documento ya montado:** `docs/design/EMTRA_H4.docx` es el H3 con todo lo de este fichero aplicado (capítulos 6 y 7 con tablas y figuras, renumeraciones, bloques A y D, portada e historial). Se regenera con `uv run --no-project --with python-docx python scripts/build_h4_docx.py`. El mapa de pegado de abajo solo hace falta si se edita a mano otro borrador. `EMTRA_H4_draft.docx` queda obsoleto.
>
> **Figuras:** están en `docs/design/figures/` y se regeneran con `.venv/bin/python -m scripts.h4_figures` (lee las ejecuciones ya guardadas en `runs/`, no las repite, y comprueba que dan las cifras entregadas: 26/40). Insertarlas en Word a ancho de columna.
>
> **Origen de las cifras:** `experiments/reports/h4.md` y `kpis.csv` (commit `f969550`, sin cambios tras WP7–WP10). La comparación de reglas (Tabla 59) la calcula `scripts/h4_figures.py` sobre esas mismas ejecuciones.
>
> **Numeración:** los dos capítulos nuevos van entre el 5 (Design) y el actual 6 (Conclusions). Conclusions pasa a ser 8 y References 9. Tablas nuevas 51–59; la del Anexo A pasa a Table 60. Figuras nuevas 19–24; las de los anexos (19–25 en el H3) pasan a 25–31.
>
> **Portada:** cambiar "H3" por "H4" y añadir una línea al historial del documento.

## Mapa de pegado en `EMTRA_H4_draft.docx`

> Busca con Ctrl+F el texto de la columna "Ancla" (está tal cual en el borrador). Estilos del documento: capítulo = Título 1 (Heading 1), sección = Título 2, pie de tabla o figura = Título 4, **debajo** de la tabla o figura, como en el resto del H3. Orden recomendado: de abajo arriba (así los anclas de arriba no se mueven).

| # | Bloque de este fichero | Ancla en el borrador (Ctrl+F) | Qué hacer |
|---|---|---|---|
| 1 | — | `Changes with respect to the H3 design (working section for H4)` (al final, tras References) | **Borrar** el título, su párrafo y su tabla de 18 filas: la sustituye la Tabla 52 (bloque B, 6.2) |
| 2 | — | `7. References` | Renumerar a `9. References` |
| 3 | — | `Table 51. Work Organization Chart` (Anexo A) | Renumerar a `Table 60`; rellenar horas de H4 (E.2) |
| 4 | — | `Figure 19. Sequence — ingestion` … `Figure 25` (Anexos B y C) | Renumerar a `Figure 25` … `Figure 31` |
| 5 | D.2 | `Risk analysis and KPIs:` (6.3 Future work) | **Borrar** esta entrada: los objetivos ya están en la Tabla 56 y los parámetros en la Tabla 54 |
| 6 | D.2 | `Simulator (H3):`, `Implementation and first demo (H3):`, `Implementation and final demo (H4):` | Borrar las tres y poner en su lugar las entradas de D.2 |
| 7 | D.1 | `Only alerts that need a decision reach the operator.` (último punto de 6.2 Conclusions) | Añadir el párrafo de D.1 **debajo**, mismo estilo de lista |
| 8 | A.5 | `nine non-functional` (6.2 Conclusions) | Cambiar `nine` por `two` |
| 9 | A.4 | `Implementation and validation have not been carried out yet.` (6.2 Conclusions) | Sustituir esa frase por la de A.4 |
| 10 | — | `6. Conclusions and future work` y sus secciones 6.1–6.3 | Renumerar a `8.`, `8.1`, `8.2`, `8.3` |
| 11 | B y C | Justo **antes** de `6. Conclusions and future work` (tras la Tabla 50 y el párrafo de 5.11) | Insertar el capítulo 6 (bloque B) y a continuación el 7 (bloque C), con las Tablas 51–59 y las Figuras 19–24 |
| 12 | A.3 | `Table 50. Increments.` (5.11) | En la tabla de encima, columna *Milestone*: incremento 1 → H4, incremento 2 → H5 |
| 13 | A.2 | `The prototype therefore records contiguous segments` (5.11) | Sustituir desde esa frase hasta el final del párrafo por el texto de A.2 |
| 14 | A.1 | `Scope. The project delivers the design` (Introduction) | Dejar `Scope.` en negrita y sustituir **todo** el resto del párrafo por el texto de A.1 |
| 15 | — | Índice, lista de figuras, lista de tablas (`Table of Contents`, `Table of Figures`, `Tables`) | Clic derecho → Actualizar campos → toda la tabla |
| 16 | — | Portada e historial | "H3" → "H4"; línea nueva en el historial |

---

## A. Cambios en el texto que ya existe

> Cinco sustituciones. El resto del H3 no se toca: las diferencias con el prototipo van en la Tabla 52.

**A.1 — Introduction, párrafo "Scope".** Sustituir todo el párrafo tras "Scope." (que dice que el registro se construye con el horario y las estimaciones que EMT publica y que los datos sintéticos se ajustan al histórico) por:

> The project delivers the design of the system and its validation on a prototype. The prototype runs on a synthetic corridor: the timetable, the arrival estimates, the passenger arrivals and the failures are generated by the corridor simulator, which also keeps the ground truth that every measure is compared with. The data source is behind an interface, so an operator deployment would replace the simulator by the EMT API or by the AVL feed (D10).

**A.2 — Section 5.11, párrafo "The prototype is limited by its data source".** Sustituir la última parte ("The prototype therefore records contiguous segments…") por:

> The prototype therefore does not use recorded data: every measure needs a ground truth, and only the simulator provides one. The corridor, its lines and its timetable are defined in configuration. An operator deployment would read its AVL feed through the same interface (D10).

**A.3 — Table 50 (Increments).** Columna *Milestone*: incremento 1 → H4; incremento 2 → H5.

**A.4 — Section 6.2 (ahora 8.2), primer párrafo.** Sustituir "Implementation and validation have not been carried out yet." por:

> The first increment is now implemented and measured (Sections 6 and 7); the second closes the loop at H5.

**A.5 — Section 6.2 (ahora 8.2), "Requirements follow from the operating situations".** Cambiar "nine non-functional requirements" por "two non-functional requirements" (la Tabla 38 tiene dos).

---

## B. Capítulo nuevo: 6. Prototype implementation

### 6.1. Scope of the first increment

The prototype implements the design in two increments (Section 5.11). The first one, delivered at this milestone, covers the measuring half of the loop: record the service, compute the indicator, detect and alert, and show it to the operator. Table 51 gives the state of every functionality.

| Functionality | Component | State at H4 |
|---|---|---|
| F1 Record service | Ingestor | Implemented |
| F3 Reliability status | ReliabilityMonitor | Implemented |
| F9 Detection and alert | ReliabilityMonitor | Implemented |
| F6 Operator dashboard | Dashboard (Grafana on FogStore) | Implemented |
| Corridor simulator (world and ground truth) | LineSimulator | Implemented |
| F10 Ranked actions, F11 Decision and recovery | ActionPlanner, Operator API | Increment 2 (H5) |
| F4 Estimate accuracy, F12 Passenger interval | Analytics, PassengerInfo | Increment 2 (H5) |
| Cloud tier (Kafka, bridge, cold storage) | Bridge, CloudSink | Increment 2 (H5) |
| F2, F5, F7, F8, F13; hot configuration (FR17) | — | Designed, not implemented |

*Table 51. State of the functionalities in the prototype.*

### 6.2. Changes with respect to the design

Building the prototype forced some decisions that the design had left open, and a few changes. Table 52 lists the ones that affect the design; the complete log is kept in the repository.

| Design (H3) | Prototype | Reason |
|---|---|---|
| Simulator fitted to recorded EMT data (§5.8, §5.11) | Fully synthetic corridor defined in configuration | Every measure needs a ground truth, which only the simulator provides |
| GCS, BigQuery, dbt and Airflow in the cloud tier (D6) | Local directory with the same partition layout, DuckDB and dbt; jobs launched by command | No managed service is needed to demonstrate the design; going back is a change of adapter and path |
| Edge, fog and cloud as containers on one virtual machine (§5.5) | Infrastructure in containers on a laptop; EMTRA services as processes | Simpler to run and record; tier boundaries are unchanged |
| Closing of a 15-minute band not specified (Annex B.1) | The Ingestor publishes a watermark; the ReliabilityMonitor closes a band when the watermark passes its end plus an allowed lateness | With event time, a band without arrivals would never close and a blocked segment could not be detected |
| c_vh computed per stop (§3.3) | Headways of all stops of a segment are pooled in each band; sample standard deviation | One stop gives about two headways per band: too few to classify |
| Level-of-service limits with gaps between classes (Table 12) | Inclusive upper limits up to B, exclusive from C | Removes the ambiguity between two printed limits |
| On time if 0 ≤ delay ≤ 5 min (§3.3) | On time if −60 s ≤ delay ≤ 5 min | With the literal definition an arrival 2 s ahead of schedule is not on time |
| "Action required" when the forecast deviation exceeds the action threshold (Table 47) | "Action required" when the band is outside the range and a detector signals, or the segment is blocked | The first increment has no deviation forecast; the rule uses what is measured |
| One set of detector limits | EWMA, CUSUM and Shewhart limits calibrated separately for c_vh and OTP, same in-control run length | The residuals of the two indicators have different distributions (skewness 1.1 and 3.3) |
| A bus that leaves the list of a stop is "never fulfilled" after a grace time | A poll in which the list limit of the source may hide the bus is not counted as an absence; grace calibrated on fault-free days | The source shows at most two buses per line and stop, so a bus can leave the list and come back |
| Message identifier unspecified (Annex C.3) | Deterministic identifier derived from the schema and the natural key | Consumers remove duplicates after restarts and replays without extra state |
| Increment 1 at H3, increment 2 at H4 (Table 50) | Increment 1 at H4, increment 2 at H5 | Milestones shifted by one |

*Table 52. Changes with respect to the design.*

### 6.3. How the prototype is built

**One contract, written once.** Messages, topics, tables and shared modules are defined in a single interface document and in one code package that every service imports. A change of contract is made in both and logged.

**Each service is a pure core and a thin adapter.** The core takes events and returns events, with no broker and no database. The same core runs live, connected to MQTT and FogStore, and in batch over files. The validation of Section 7 runs in batch; the demonstration runs live. An acceptance test checks that both give identical results.

**Event time, never wall-clock time.** All domain logic uses the times carried by the messages. This is what allows the simulated world to run 60 times faster than real time and the experiments to run in seconds.

**Reproducible randomness.** Every random stream is derived from a root seed and a name. Two runs with the same seed give the same messages, with the same identifiers. Seeds are split by use: baseline, calibration and validation never share a seed.

**The simulated corridor.** Twelve stops in two segments of six, shared by three lines: 19 and C1 (high frequency, measured by c_vh) and 170 (low frequency, measured by OTP). The simulator publishes a snapshot of arrival estimates per stop every 30 s, as the EMT API would, limited to two buses per line, and stores the true arrivals, the waiting times and the injected faults. The fault catalogue has five types (slowdown, blocked segment, breakdown, dispatch delay, demand surge) and three severities.

**The corridor is designed for its structure, not copied from a real route.** Line labels and stop names are illustrative, and the stop coordinates only place the stops on the map: no computation uses geometry. The simulator works with travel times between stops and dwell times at stops, and the indicator with arrival times per stop and segment, so a real route shape would give the same results. The parameters are set by hand to plausible values: about 400 m between stops, 90 s of mean travel time per link plus dwell, which gives a commercial speed of about 13 km/h, and peak headways of 6, 7.5 and 20 minutes. What the corridor reproduces on purpose is what stresses the system: lines that share stops, high- and low-frequency lines, and bunching. Dwell time grows with the passengers who board, so a late bus finds more passengers, dwells longer and falls further behind, while the bus behind it catches up; headways spread along the route even on a fault-free day.

### 6.4. Inside the first increment: how each part is integrated and why

**The chain has four steps, and each one has a single owner.** A snapshot of estimates becomes an arrival in the Ingestor; arrivals become a band status in the ReliabilityMonitor; consecutive band statuses become an alert in the same component; FogStore keeps everything and the dashboard only reads it. Table 53 lists every link of the chain: what travels, how, and why it was built that way.

| From → to | What travels | Channel and guarantee | Why this way |
|---|---|---|---|
| Simulator → Ingestor | Snapshot of one stop: up to two buses per line, each with its seconds to arrival | MQTT, QoS 1, every 30 s per stop | Same shape as the EMT API, so the simulator can be replaced by the real source without touching the Ingestor (D10) |
| Ingestor → ReliabilityMonitor, FogStore | Arrival (stop, line, bus, time) | MQTT, QoS 1; deterministic identifier; unique key in FogStore | At-least-once delivery may repeat a message after a restart; a repeated arrival has the same identifier and is discarded, so no headway is counted twice |
| Ingestor → ReliabilityMonitor | Watermark: the earliest last-poll time over the active stops | MQTT, each time it advances | Tells the Monitor that no earlier arrival can still come, so a band can be closed even if it received no arrival at all |
| Ingestor → FogStore | Never-fulfilled estimate | MQTT | Feeds the accuracy measures of increment 2 (F4); the Monitor does not use it |
| ReliabilityMonitor → FogStore, dashboard | Band status (indicator value, level of service, inside / warning / outside) | MQTT, one per line, segment and band | The operator sees every band, not only the alerts |
| ReliabilityMonitor → FogStore, operator | Alert (open, updated, closed; warning or action required) | MQTT, one alert per line, direction and segment | Bounds the operator's load: a new signal updates the open alert instead of creating another one |
| FogStore → dashboard | SQL views, read-only role | Grafana queries, refreshed every 5 s | The dashboard cannot write; all logic stays in the services |

*Table 53. Integration of the first increment.*

**Recording an arrival (F1).** The source never says "the bus has arrived": it only stops listing the bus. The Ingestor follows each (stop, line, bus) and decides when it disappears. If its last estimate was 90 s or less, the bus has arrived, and the arrival time is the midpoint between the last snapshot with the bus and the first without it. With polls every 30 s, the error of this rule is at most 15 s, which is the bound against which K2 is set. If the bus disappears while still far away, it becomes a candidate never-fulfilled estimate, confirmed only after 180 s and seven consecutive polls without it. A poll whose list for that line is full, with every listed bus estimated before the missing one, does not count: the source shows at most two buses per line, so a third one may be hidden, not gone. The grace values are calibrated on fault-free calibration days: the smallest value that removes every bus that comes back.

**Closing a band.** Arrivals can come late, because each stop is polled on its own. A band is closed when the watermark passes its end by 150 s; only then is its indicator computed. Without the watermark, a band with no arrivals (exactly the case of a blocked segment) would never close.

**Computing the indicator (F3).** For high-frequency lines, the headways of all the stops of the segment in the band are pooled, and c_vh = s_d / mean(h_sch), where d = h_obs − h_sch and s_d is the sample standard deviation; at least six headways are needed. For the low-frequency line, OTP is the share of arrivals with −60 s ≤ delay ≤ 300 s, with at least three arrivals. The value is classified into a level of service (A ≤ 0.21, B ≤ 0.30, C < 0.40, D < 0.53, E < 0.75, F otherwise, for c_vh) and into inside, warning or outside the operator's range. A band without enough observations is marked "insufficient data" and does not feed the detectors.

**Detecting a drift (F9).** A single bad band is not a failure: a fault-free corridor already moves between levels A and E. The detectors look for a sustained shift with respect to what is normal for that line, segment and time of day. Each band value x (c_vh, or 1 − OTP, so that both grow when reliability worsens) is standardised with the mean μ₀ and standard deviation σ₀ of the same line, segment and band group over 20 fault-free baseline days: z = (x − μ₀) / max(σ₀, 0.02). Two detectors run on z:

- EWMA: w_t = λ·z_t + (1 − λ)·w_{t−1}, with λ = 0.2; it signals when w_t > L·√(λ/(2 − λ)). It averages the last bands, so it reacts to moderate shifts that last.
- CUSUM: S_t = max(0, S_{t−1} + z_t − k), with k = 0.5; it signals when S_t > h. It accumulates evidence, so it reacts to small shifts that persist.

**Calibrating the limits.** L and h set the false-alarm rate. They are not taken from tables, because those assume normal residuals, and the residuals here are skewed (skewness 1.1 for c_vh and 3.3 for 1 − OTP). Instead, the residuals of the baseline days are resampled (bootstrap) to simulate in-control runs, and L and h are the smallest values whose average run length before a false signal reaches 2,000 bands (ARL₀). Table 54 gives the result. With 72 bands per day and two segments per line, ARL₀ = 2,000 means at most about one false signal every three weeks per line and detector.

| Cells | Baseline residuals | EWMA L | CUSUM h | Shewhart z_max (comparison) |
|---|---|---|---|---|
| c_vh (high frequency) | 4,302 | 3.95 | 7.47 | 5.08 |
| OTP (low frequency) | 2,558 | 5.28 | 10.36 | 7.25 |

*Table 54. Detector limits calibrated on the baseline days for ARL₀ = 2,000 bands.*

**Raising and closing an alert.** A signal of either detector opens an alert for that line, direction and segment. It is "action required" if the band is also outside the operator's range, or if the segment is blocked (no arrival with at least two scheduled); otherwise it is a warning. While open, each band updates the same alert, never a new one. The alert closes after two consecutive bands inside the range, and the detectors restart from zero. Alert identifiers are derived from the line, segment and opening time, so replaying the same data produces the same alert.

Figure 19 shows the whole mechanism on one run of the validation. A slowdown affects segment 1 from 07:30 to 08:15. The c_vh of line 19 in that segment rises from level B to level E in the next two bands. The EWMA statistic crosses its limit in the band that ends at 08:00, and an "action required" alert opens then; CUSUM approaches its limit but does not cross it. After the slowdown both statistics fall back, the indicator returns to the range, and the alert closes at 09:15, after two bands inside it.

![Figure 19](figures/h4_inside_one_run.png)

*Figure 19. One run from the inside: indicator, EWMA and CUSUM of line 19, segment 1, against their limits (validation seed 3031, high-severity slowdown at 07:30).*

### 6.5. Demonstration

The demonstration starts from an empty system with one command and runs the corridor from 06:00 to 10:15 at 60 times real time. The first hour is warm-up. At 08:00 a high-severity slowdown starts in segment 1. The dashboard shows three counters at the top (active alerts, line segments out of range in the last band, healthy services); the level of service of every line and segment per 15-minute band; the regularity of the high-frequency lines and the punctuality of the low-frequency line over time, against the level-of-service bands, with the opening and closing of each alert marked on the time axis; the map of the corridor; the open alerts; and the health of the services. The regularity of line 19 in segment 1 degrades, the detectors signal the drift, and an "action required" alert opens at 08:30. The slowdown then reaches the other lines that cross the segment: line 170 opens an alert at 08:45 and line C1, downstream in segment 2, at 09:00. The alerts close between 09:15 and 09:30, when the indicator is back in range after the slowdown ends; the first increment does not act on the corridor. The run ends by checking that the alert of line 19 is stored in FogStore. Two consecutive runs give identical contents.

> Figure 20: en el docx va `figures/h4_dashboard.png`, recortada de la captura de WP9 (solo los paneles de H4). Si tenéis una captura del vídeo de H4 con la alerta de la línea 19 en el tramo 1, sustituidla.

---

## C. Capítulo nuevo: 7. Tests and validation

### 7.1. Tests

Each work package has acceptance tests written before the code, with numerical thresholds fixed in its specification. A threshold is not relaxed to make a test pass: when one could not be met, the cause was measured and either the code or, when the threshold itself was wrong, the specification was corrected and the change logged. Table 55 summarises them.

| Package | Acceptance tests | What they check |
|---|---|---|
| Repository and infrastructure | 2 | The stack starts from zero |
| Contracts and shared modules | 15 | Messages, bands, seeded streams, timetable |
| Corridor simulator | 10 | Clean-day indicator in range, effect of each fault, determinism |
| Ingestor (F1) | 21 | Arrival error, never-fulfilled estimates, live equals batch, no duplicates after a restart |
| ReliabilityMonitor (F3, F9) | 19 | Indicator error, calibrated run length, step detection, alert rules |
| Dashboard and demonstration (F6) | 10 | The demonstration from a clean state, repeatable |
| Validation harness | 18 | Alert–fault matching, KPI functions, report |

*Table 55. Acceptance tests of the first increment.*

### 7.2. What the KPIs measure

**Each KPI answers one question about one link of the chain.** The chain is the one of Section 6.4: the system must first see the service correctly, then warn when it should and only then, and only after that can an action help. A link is only worth measuring if the previous one holds, so the KPIs follow the same order. Table 56 gives, for every KPI, the question in plain words, the target and when it is measured. All targets were set before measuring.

| KPI | Question it answers | Target | Increment |
|---|---|---|---|
| **Does the system see the service correctly?** | | | |
| K1 | Of the estimates the source publishes, how many reach the register? | ≥ 99 % | 1 (end to end at 2) |
| K2 | How far is a derived arrival from the real one? (95 % of them within…) | ≤ 15 s | 1 |
| K3 | When the system says an estimate was never fulfilled, how often did the bus in fact arrive? | ≤ 1 % | 1 |
| K4 | How far is the indicator the system computes from the one computed with the real arrivals? | ≤ 0.05 c_vh | 1 |
| **Does it warn when it should, and only then?** | | | |
| K5 | Of the faults that matter, how many raise an alert? (recall) | ≥ 80 % | 1 |
| K6 | How long after the fault starts does the alert open? (median) | ≤ 30 min | 1 |
| K7 | How many alerts does a line get on days without any fault? | ≤ 1 per line and week | 1 |
| K8 | Do EWMA and CUSUM detect more than the simplest control chart, at the same false-alarm rate? | ≥ 0 | 1 |
| K17 | How many "action required" alerts does the operator receive per hour? | ≤ 2 | 1 |
| **Does acting help, and is the passenger informed?** | | | |
| K9 | Does the best-ranked action reduce the passengers' excess wait against doing nothing? | Reduction > 0 with 95 % confidence in ≥ 70 % of scenarios | 2 |
| K10 | Does the ranking arrive in time? (95th percentile) | ≤ 120 s | 2 |
| K11 | Is every decision followed by a recovery check? | 100 % | 2 |
| K12 | How far is the computed accuracy of the published estimates from the true one? | ≤ 5 s | 2 |
| K13 | Does the 90 % arrival interval given to passengers contain the real arrival 90 % of the times? | 0.90 ± 0.02 | 2 |
| K14 | Is the interval narrower when computed per stop and horizon than one interval for all? | ≤ global | 2 |
| K15 | How fast does the passenger query answer under load? (95th percentile at 50 requests/s) | < 200 ms | 2 |
| K16 | How many messages are lost when the cloud is unreachable for two minutes? | 0 | 2 |

*Table 56. Validation KPIs: the question each one answers.*

**K5, K6 and K7 must be read together.** Any detector can reach 100 % recall by alerting on every band, and zero false alerts by never alerting. The design target is the combination: most faults detected (K5), soon (K6), with almost no alerts on normal days (K7). Section 7.4 shows what happens when one of them is pushed at the expense of the others.

### 7.3. Validation method and results

The system is validated in batch against the ground truth of the simulator, on seeds that were not used to calibrate anything. Two experiments cover the first increment:

- **E1, normal operation.** Ten fault-free days. Measures the record (F1) and the indicator (F3).
- **E2, detection.** Twenty fault-free days and 92 runs with one injected fault each. Forty of them are the target population: high-severity slowdown and blocked segment, in both segments, ten seeds each, with the start time moved every 15 minutes between 07:15 and 09:30. The other 52 (lower severities and the single-vehicle faults) are reported without a target.

An alert is attributed to a fault if it opens in the segment of the fault or an adjacent one within 60 minutes of its start. The size of a fault is measured independently of the detector, as the change of the true indicator between the run with the fault and the same seed without it.

Two definitions were corrected after the first run and are declared here. The detection target applies to high-severity segment faults only (it first included medium severity), because lower severities change the true c_vh by less than 0.05, well inside the normal variation. A never-fulfilled estimate counts as false only if the bus arrives within five minutes of the last estimated time. No target was changed.

Figure 21 summarises the first increment: six KPIs met and three not met. Table 57 gives the values.

![Figure 21](figures/h4_kpis.png)

*Figure 21. KPIs of the first increment against their targets.*

| KPI | Value (95 % CI) | n | Target | Met |
|---|---|---|---|---|
| K1 Estimates that reach the register | 100 % | 632,216 | ≥ 99 % | Yes |
| K2 Arrival error, 95th percentile | 14.5 s | 30,902 | ≤ 15 s | Yes |
| K3 Never-fulfilled estimates whose bus did arrive | 0.73 (0.67–0.78) | 294 | ≤ 0.01 | No |
| K4 Error of c_vh, mean absolute | 0.009 | 2,158 | ≤ 0.05 | Yes |
| K5 Detection recall | 0.65 (0.50–0.78) | 40 | ≥ 0.80 | No |
| K6 Detection delay, median | 45 min | 26 | ≤ 30 min | No |
| K7 False alerts per line and week | 0.17 (0–0.42) | 20 days | ≤ 1 | Yes |
| K8 Recall of EWMA + CUSUM minus Shewhart | +0.275 | 40 | ≥ 0 | Yes |
| K17 "Action required" alerts per service hour | 0.003 | 20 days | ≤ 2 | Yes |

*Table 57. KPIs of the first increment.*

Recall is not uniform: it depends on where the fault is (Figure 22, Table 58).

![Figure 22](figures/h4_detection_by_cell.png)

*Figure 22. Detection of high-severity segment faults by type and segment.*

| Fault | Segment | Detected | Median delay | Change of true c_vh |
|---|---|---|---|---|
| Blocked segment | 1 | 10/10 | 45 min | +0.68 |
| Slowdown | 1 | 9/10 | 45 min | +0.24 |
| Blocked segment | 2 | 4/10 | 45 min | +0.12 |
| Slowdown | 2 | 3/10 | 45 min | +0.14 |

*Table 58. Detection of high-severity segment faults by type and segment.*

### 7.4. Comparison with other approaches

**A result only means something against a reference.** Four references were measured on the same runs and seeds, so the comparison is paired and fair.

**Against the theoretical limit (K2).** The source is polled every 30 s, so no rule based on it can place an arrival better than ±15 s. The 95th percentile of the error is 14.5 s: the Ingestor reaches the limit of the source. A better K2 needs a better source (vehicle positions from the operator's AVL), not a better algorithm.

**Against a standard control chart (K8).** A Shewhart chart alerts when one band alone is far from normal. Calibrated to the same false-alarm rate, it detects 15 of the 40 faults; EWMA and CUSUM detect 26. The difference is what they are designed for: Shewhart catches large isolated jumps, EWMA and CUSUM catch shifts that last several bands, which is what a degraded segment produces.

**Against the textbook setting.** The usual 3σ Shewhart limit assumes normal data and gives one false signal every 370 points. In this corridor that would mean about two false alerts per line and week, twice the target, and more in practice because the residuals are skewed. This is why the limits were calibrated by bootstrap on the baseline days instead of taken from tables.

**Against simple rules an operator could apply without EMTRA.** The most obvious rule is "alert when a line segment is outside its range for n consecutive bands". Table 59 and Figure 23 compare it with EMTRA on the same 40 faults and 20 fault-free days.

| Rule | Recall | Median delay | False alerts per line and week |
|---|---|---|---|
| Outside the range for 1 band | 40/40 (1.00) | 15 min | 42.8 |
| Outside the range for 2 bands | 36/40 (0.90) | 30 min | 10.7 |
| Outside the range for 3 bands | 24/40 (0.60) | 45 min | 3.3 |
| Shewhart, same ARL₀ as EMTRA | 15/40 (0.38) | 45 min | 0.17 |
| **EWMA + CUSUM (EMTRA)** | **26/40 (0.65)** | **45 min** | **0.17** |

*Table 59. Detection rules compared on the same runs.*

![Figure 23](figures/h4_rules_compared.png)

*Figure 23. Recall against false alerts of each rule (top left is better).*

The simple rules can reach the recall target, but at a price the operator cannot pay: with two bands, more than ten false alerts per line and week, about two a day on every line. With three bands, which has the same delay as EMTRA, they detect fewer faults and raise 20 times more false alerts. EMTRA is the only rule inside the false-alert target, and at that rate it detects the most. **This is how recall can be raised, and what it costs:** every point of recall gained by a lower threshold is paid in false alerts, and each false alert in the second increment becomes a hold that delays passengers for nothing. The recall target has to be reached by a better signal, not by a lower threshold (Section 7.5).

### 7.5. Why the results are what they are

**The record and the indicator are accurate (K1, K2, K4).** K2 is at the limit of the source (Section 7.4). The indicator differs from the true one by 0.009 on average because it pools all headways of the segment: one wrong arrival changes two headways out of more than six, and the error of each one is under 15 s against headways of 6 to 20 minutes. 0.009 is less than a tenth of the width of a level-of-service class, so the operator sees the same class as with perfect data.

**Detection depends on the size of the effect (K5).** Figure 24 places every fault by how much it really changed c_vh. Faults that change it by less than the natural spread of the indicator on fault-free days (σ₀ ≈ 0.12 on average at the morning peak) are detected in 3 runs out of 33; between 0.12 and 0.2, in 7 out of 27; above 0.2, in 26 out of 32, and segment faults above 0.2 in 22 out of 23. Segment 1 faults change the true c_vh by 0.24 to 0.68 and are detected 19 times out of 20. Segment 2 faults change it by 0.12 to 0.14 and are detected 7 times out of 20. Segment 2 is the end of the corridor: the buses arrive there already bunched, so it is noisier on normal days (σ₀ of line 19 at the morning peak is 0.18 in segment 2 against 0.11 in segment 1) and a fault adds less to what is already there. The recall of 0.65 is the average of two very different situations.

![Figure 24](figures/h4_detection_vs_effect.png)

*Figure 24. Detection against the true size of each fault. One dot per fault type, severity and segment.*

**The alert takes three bands (K6).** Figure 19 shows why: the first band after the fault is still partly normal, the indicator needs a full band to show the change, and EWMA needs two or three bad bands to cross a limit set for one false signal every 2,000 bands. Each band is 15 minutes, so the median delay is 45 minutes. A shorter delay at the same false-alarm rate needs shorter bands or a different signal; a lower limit would shorten it at the cost of false alerts, as Table 59 shows.

**False alerts are rare by construction (K7, K17).** The limits were calibrated for one false signal every 2,000 bands per detector, and an alert also needs the band to be outside the range to require action. The measured 0.17 alerts per line and week (one every six weeks) is consistent with that calibration.

**Single-vehicle faults are mostly missed.** A breakdown or a dispatch delay affects one bus. It changes the true c_vh by up to 0.33, but only for the one or two bands that the gap takes to cross the segment; they are detected 5 times out of 24. A per-band indicator of a segment averages over all buses and over 15 minutes, so a short gap of one bus is diluted. Demand surges have no measurable effect on the true indicator and are, correctly, not detected.

**Never-fulfilled estimates are over-reported under faults (K3).** On fault-free days almost none is emitted. With a fault, and above all downstream of a blocked segment, most of the buses declared never fulfilled do arrive close to their last estimate. The cause is the source limit of two buses per line and stop: buses queue behind the block, the list of the stop stays full, and a third bus is hidden while it approaches (the list was full in 196 of 201 cases examined). The rule that discounts those polls removes the cases caused by other faults but not these, because the queued buses keep a moving estimate; a stricter rule would also hide the buses that really fail to arrive. It does not affect the indicator or the alerts, which use arrivals only. It does affect the accuracy measures of the second increment (F4), which report fault-free and faulty days separately.

**Limitations of the prototype.** The Ingestor and the ReliabilityMonitor keep their state in memory: after a restart there is a gap in the arrivals of the buses being tracked, never a duplicate, and open alerts are closed. A bus retired at a stop produces one derived arrival at that stop that the ground truth does not record. K1 is 100 % by construction in batch; the end-to-end loss is measured with the full stack at H5.

**What the three unmet KPIs mean for the design.** The detection design works as specified where the disturbance is large and sustained. The rest is a limit of the signal, not of the detector: a per-band, per-segment indicator dilutes short and local disturbances. Two changes would address it without raising false alerts: a second rule on the headway gap between consecutive vehicles, which sees a single late bus directly, and bands shorter than 15 minutes on high-frequency lines, which would cut the delay.

**Detection sets the ceiling for any action.** The actions of the second increment are triggered by alerts, so they inherit these results. A hold can only help on the faults that are detected, two out of three in the target population, and it starts about three bands after the fault. Every false alert would become a hold that delays the passengers on board for nothing. The benefit for the passenger is roughly the share of faults detected times the improvement of the action once triggered: an excellent action on a poor detection gives little. This is why the detection was validated first, and why K9 will be read together with K5 and K6.

---

## D. Añadidos a Conclusions y Future work (ahora capítulo 8)

**D.1 — Conclusions, añadir al final de la lista:**

> **The first increment confirms the measuring half of the loop.** Arrivals are derived at the accuracy limit of the source and the indicator within 0.01 of the truth. Sustained faults with a large effect are detected with almost no false alerts, and EWMA and CUSUM outperform both a standard control chart and the simple rules an operator would use. Faults whose effect stays within the natural spread of the corridor are not detected, and the alert takes three bands. The limits of a per-band indicator are now measured, not assumed, and they bound what the actions of the second increment can achieve.

**D.2 — Future work: borrar la entrada "Risk analysis and KPIs" (ya resuelta por las Tablas 54 y 56) y sustituir las entradas "Simulator (H3)", "Implementation and first demo (H3)" e "Implementation and final demo (H4)" por:**

> **Second increment (H5):** F10 with hold evaluated by paired simulation, F11 with the hold applied in the simulated world and the recovery verified, F4 and F12, and the cloud tier with the bridge and its outbox; every KPI checked in the four operating situations.
>
> **Detection recall and delay:** a rule on the headway gap between consecutive vehicles, to detect single-vehicle faults directly, and bands shorter than 15 minutes on high-frequency lines, to cut the delay. Both must be judged on recall and false alerts together (Table 59), never on recall alone.

---

## E. Lo que falta por hacer a mano

1. Insertar las figuras: 19, 21, 22, 23 y 24 desde `docs/design/figures/`; la 20 es la captura del dashboard sacada del vídeo, con la alerta de la línea 19 abierta.
2. Anexo A: horas por persona de este hito.
3. Actualizar índice, lista de tablas y lista de figuras en Word.
4. Comprobar el límite de páginas: los capítulos 6 y 7 añaden unas 9 con figuras. Si sobra, lo primero que se puede recortar es la Tabla 55 (tests) y la columna "Increment" de la Tabla 56.
5. Borrar la sección de trabajo del final del borrador (fila 1 del mapa).

**Para el vídeo de H5 (no va en el documento):** subtítulos en inglés; un reloj grande con la hora simulada sobreimpreso (el salto de 30 min en 30 s despistó); antes de cada momento clave, un rótulo que diga qué mirar ("08:00 — slowdown starts in segment 1", "08:30 — alert opens"); y encuadrar o ampliar el panel del que se habla en vez de enseñar el dashboard entero.
