# WP13 — Material para el documento técnico

**Hito:** se ejecuta dos veces: tras WP6 (documento H4, 30-nov) y tras WP12 (documento H5, 17-dic) · **Depende de:** lo que haya en `main`.

El documento técnico está en inglés y lo montan los humanos. Este WP genera las piezas listas para pegar; no edita el `.docx`.

## Entregables (`docs/design/generated/`, todo en inglés)
`make docs` genera desde el código, sin texto escrito a mano:
- `communication.md` — tablas de topics MQTT y Kafka desde `contracts/topics.yaml`; tabla de mensajes (schema, campos, productor) desde los modelos pydantic.
- `storage.md` — tablas y vistas de FogStore desde `contracts/sql/`; estructura de `data/lake/` y modelos dbt.
- `deployment.puml` — servicios, puertos y volúmenes desde `infra/docker-compose.yml` + procesos Python del Makefile.
- `classes_<service>.puml` — un diagrama de clases por servicio con las clases del `core` (a mano si `pyreverse` sale ilegible; máx. 10 clases por diagrama).
- `components_status.md` — cada componente de la Tabla 41 del H3 con su módulo real o "designed, not implemented".
- `tests_summary.md` — por WP: nº de tests de aceptación, en verde/rojo, y el KPI que cubre cada uno.

Colores de subsistema en los diagramas: Edge `#BB7BBB`, Communication Management `#8C5924`, Knowledge & Intelligence `#2D5D1F`, Configuration Management `#5A3081`, User Interface `#2A609B`.

Además, a mano y en inglés:
- `docs/design/h4_sections.md` (primera pasada) y `h5_sections.md` (segunda): borrador de las secciones nuevas del documento — detailed design, implementation, tests, validation — construido con los REPORT de cada WP, `docs/DEVIATIONS.md` y `experiments/reports/*.md`. Frases cortas, sin relleno, cifras con su origen.

## Aceptación
```python
def test_make_docs_runs():          # make docs sale con 0 y regenera sin diferencias (idempotente)
def test_every_component_listed():  # los 15 componentes de la Tabla 41 aparecen en components_status.md
```

## Para humanos (no agente)
- Pegar las secciones en el documento, renderizar los `.puml`, revisar el límite de 50 páginas.
- Vídeo de H4: `make demo-v1` + grabación de pantalla + subtítulos a partir del guion del REPORT de WP5.
- Anexo A: horas por persona.

## 13.1 Añadidos de revisión

Decidido en revisión tras la evaluación de H4 (6-dic). Es la única pasada de WP13; la de H4 se hizo fuera de los WP (`scripts/build_h4_docx.py`, `scripts/h4_figures.py`). Orden de trabajo, con un commit al cerrar cada bloque: 13.1.1–13.1.2 → 13.1.3 (texto y figuras) → 13.1.4 (builder) → 13.1.5 (UI de la demo) → 13.1.6–13.1.8.

Este WP ya no es solo montaje: hay que escribir texto nuevo en `h5_sections.md` para responder a la evaluación de H4 (13.1.3).

### 13.1.1 Documento base

- **El H4 entregado es el Google Doc `EMTRA_H4`**, entregado como `G2_EMTRA_H4.pdf` (95 páginas). El `EMTRA_H4.docx` del commit `f347a9e` es anterior a la subida: le falta lo completado en Google Docs (horas y porcentajes de H4 en el Anexo A, que ahí están como `__%` y `__h`, y el índice).
- **La base del builder es `docs/design/EMTRA_H4.docx`**: la exportación a .docx del Google Doc entregado. Sustituye a la del repo. `G2_EMTRA_H4.pdf` es la referencia visual de lo entregado. Ni la base ni `EMTRA_H3.docx` se modifican después.
- **Decisión de Milton (6-dic):** no hay exportación del Google Doc final. La base es la exportación de Google Docs del 30-nov parcheada a partir del PDF entregado (Anexo A de H4, frases de presentación de tablas, Tabla 51, párrafo de K17, etc.; lista completa en el REPORT). Así se conservan los formatos que trae Google Docs.
- **Primer paso:** comprobar que el texto de la base coincide con el del PDF (salvo el índice) y que contiene el del `EMTRA_H4.docx` de `f347a9e`. Diferencias al REPORT. Si hay diferencias de contenido que no sean el Anexo A ni el índice, parar y avisar.
- **Google Docs:** el builder reutiliza los formatos de párrafo, título, tabla y pie que encuentre en la base, como `build_h4_docx.py`. El resultado se vuelve a subir a Google Docs: nada de campos, cuadros de texto ni SmartArt.

### 13.1.2 Estructura de `h5_sections.md`

`h5_sections.md` se escribió contra un borrador anterior al H4 entregado, cuya estructura es: 6.1 Scope, 6.2 Changes, 6.3 How the prototype is built, 6.4 Inside the first increment: how each part is integrated and why, 6.5 Demonstration; 7.1 Tests, 7.2 What the KPIs measure, 7.3 Validation method and results, 7.4 Comparison with other approaches, 7.5 Why the results are what they are; 8 Conclusions and future work (8.1–8.3).

| Sección en `h5_sections.md` | Destino en H5 |
|---|---|
| A.1 Table 51, A.2 6.1, A.3 Table 52 | igual (tablas 51 y 52 y §6.1 del entregado) |
| B 6.5–6.8 (Cloud tier, Ranking, Decision and recovery, F4/F12) | nueva **6.5 Inside the second increment: how each part is integrated and why**, subsecciones 6.5.1–6.5.4 (13.1.3.6) |
| B "6.4 Demonstration of the complete control loop" | sustituye a la 6.5 Demonstration del H4, que pasa a **6.6** |
| C 7.2 Validation populations | dentro de **7.3**, después de lo de H4 |
| C 7.3 tabla K9–K16 | en **7.3**, tras la tabla de KPI del primer incremento |
| C 7.4 Discussion | se reparte: comparaciones a **7.4**, causas a **7.5** |
| D | **8.2** y **8.3**, añadido a lo de H4 |

Lo que no encaje sin reinterpretarlo se anota en el REPORT.

### 13.1.3 Evaluación de H4: cambios al documento

Comentarios del tribunal. **David Luengo:** no quedó clara la parte de KPIs; el vídeo estaba bien, pero era fácil perderse con las horas (avanzaban de 30 en 30 min) y faltaba explicación del dashboard. **JF:** le gustaron el trabajo, la presentación y la validación aunque los datos sean sintéticos; lo que más, los KPIs tabulados y decir lo no implementado (se mantiene). Pide: darle una vuelta al recall ("el 68 %"); validación más gráfica; decir por qué salen los resultados y compararlos con otras cosas; ver las tripas del diseño (cómo se integra cada parte y por qué); subtítulos del vídeo en inglés; más técnico.

Todo el texto nuevo va en `h5_sections.md`, en inglés y con el estilo del H4: oraciones cortas, cifras con su n y su IC. Cada cifra sale de un informe del repo (`experiments/reports/*.md`, REPORTs, `runs/*/results.json`). Cada afirmación de diseño sale del código, de `INTERFACES.md`, de un ADR o de `DEVIATIONS.md`, y una nota `>` dice de cuál. No se inventa nada.

1. **KPIs comprensibles.** Filas K9–K16 en la tabla de 7.2 con el mismo formato (pregunta, unidad de observación, origen del objetivo en `KPIS.md`). Al principio de 7.3, un párrafo de cómo leer las tablas de KPI (valor, IC, n, objetivo, veredicto) y qué significa un FAIL: el umbral se fijó antes de medir y no se baja.
2. **Validación más gráfica.** `scripts/h5_figures.py` → `docs/design/figures/h5_*.png`, mismo estilo que `scripts/h4_figures.py`, solo leyendo resultados existentes (salvo 13.1.3.5): resumen de los 17 KPIs normalizados a su objetivo con IC y PASS/FAIL (abre 7.3); E2 recall por tipo y tramo y retardo frente a 30 min (reutilizar la de H4 si existe); F4 MAE frente al horizonte; E3 bosque de D (rank 1 y respaldo, IC, 14 estados distintos, marcando las dos parejas de `breakdown` media/alta idénticas); F12 cobertura por celda frente a 0,90 ± 0,02 con el global; E5 backlog del outbox o mensajes/min con el corte sombreado (solo si `runs/e5/` tiene datos); recall frente a falsas alarmas (13.1.3.5). Cada figura con pie de una o dos frases que diga qué mirar, citada en el texto; sustituyen texto donde puedan. Captura del dashboard para 6.6: existente o paso manual.
3. **Por qué salen los resultados → 7.5.** Una entrada por KPI de H5 y por cada FAIL (K3, K5, K6): resultado, causa y evidencia medida; si no está medida, "not measured". Material: K3 (`wp06_k3_gaps.py`, `wp06_k3_hidden.py`); K5 (en el tramo 2 el indicador real cambia menos); K6 (la detección llega en la primera banda o no llega); K9 (regularización genérica, controles limpios de WP8, modelo de evaluación igual al del mundo); K13 por celda (garantía conformal marginal); suelo de `recovery_time_s`.
4. **Comparar → 7.4.** Rank 1 frente a respaldo y a no actuar (E3); intervalo por celda frente a único (K14); EWMA+CUSUM frente a Shewhart a igual ARL₀ (K8, ampliado con 13.1.3.5); llegadas detectadas frente a reales (K12); fog con la nube caída frente a normal (E5). Literatura solo con referencias ya en la bibliografía y cifras ya citadas en el H4.
5. **Recall.** K5 = 65 % (26/40, IC 0,50–0,78); el 68 % no aparece como recall en el documento: comprobar de dónde sale (p. ej. "+0.68" de la tabla por tipo y tramo es un cambio del indicador) y decirlo en el REPORT. Análisis sin tocar el sistema: curva recall–falsas alarmas repitiendo el detector (mismo `core`, batch) sobre las ejecuciones de E2 existentes para ARL₀ ∈ {200, 500, 1000, 2000, 5000}, recalculando L y h con el mismo procedimiento y los mismos días de línea base (1000–1019), sin tocar `config/`. En cada punto: recall en las 40 ejecuciones con fallo y falsas alarmas por día en las limpias de E2, con IC; también Shewhart. Descriptivo: el punto de operación (ARL₀ = 2000) se fijó antes de validar y no se cambia (decirlo en 7.4). Salida `experiments/reports/recall_tradeoff.md` + figura; en 7.4 cuánto recall se gana y cuántas falsas alarmas cuesta; en 7.5 por qué no se detecta el tramo 2; en 8.3 qué haría falta. Presupuesto: 1 h de reloj.
6. **Tripas del diseño → nueva 6.5** "Inside the second increment: how each part is integrated and why", como la 6.4 del entregado: tabla de integración con el formato de la tabla 53 (componente, con qué se conecta, mecanismo concreto, por qué con ADR o fila de DEVIATIONS) para puente con outbox, sink y dbt, ActionPlanner con CRN, OperatorAPI, verificación de recuperación, publicación de la calibración y PassengerInfo; dos diagramas de secuencia generados desde el código (lazo alerta → petición → recomendación → decisión → hold → verificación; corte de Kafka con outbox); subsecciones 6.5.1–6.5.4 con el texto de B 6.5–6.8 sin lo que repita la tabla, más idempotencia por `msg_id`, ACK tras escribir el outbox, `correlation_id` de extremo a extremo, tiempo de evento y watermark, núcleo puro + adaptador, CRN y hold sin carreras.
7. **Vídeo y demo:** pasos manuales (13.1.8) y 13.1.5.

### 13.1.4 Material generado y builder

- `make docs` (idempotente) genera en `docs/design/generated/`, en inglés y desde el código: `communication.md`, `storage.md`, `deployment.puml`, `classes_<service>.puml`, `components_status.md`, `tests_summary.md` y los dos `.puml` de secuencia. PlantUML en contenedor con imagen fijada por versión (no hay Java en el host); si no se puede, se dejan los `.puml` y se anota como paso manual. Solo se renderizan a PNG los que entran en el documento.
- `scripts/build_h5_docx.py` escribe `docs/design/EMTRA_H5.docx` = `EMTRA_H4.docx` + `h5_sections.md`: aplica A (sustituciones, filas nuevas, cambios de estado) de forma genérica, las secciones nuevas o sustituidas y los añadidos a 7.2–7.5 y 8.2–8.3. No pega las notas `>`. Numera tablas y figuras en orden de documento y actualiza las referencias del texto. Si una instrucción no se puede aplicar sin interpretarla, la lista y sale con código ≠ 0. `--force` para sobrescribir, como el de H4.
- A.3: la tabla 52 de H5 recoge las filas 37–46 de `DEVIATIONS.md` que cambian el diseño; las que falten se añaden.
- Páginas: `EMTRA_H4.docx` y `EMTRA_H5.docx` a PDF con LibreOffice headless en contenedor fijado; ambas cifras, incremento y recortes posibles al REPORT. No se recorta nada.

### 13.1.5 UI de la demo (último commit de código)

- Grafana: un panel "Hora simulada" grande, arriba a la izquierda, con la hora de Madrid del último watermark. Único panel nuevo.
- Página del operador (`services/operator_api/app.py`): horas en Europe/Madrid. Nada más.
- `make it` y una vez `make demo-final`; captura del dashboard al final: `docs/design/figures/h5_dashboard.png`.

### 13.1.6 Correcciones pequeñas

- `AGENTS.md`, glosario: D = 1 − media(A_acción)/media(A_no acción) sobre las R réplicas, con A = exceso de espera de la cohorte que llega en la hora siguiente, frente al horario (WP8, DEVIATIONS).
- Nota "Estado a" de `h5_sections.md`: fecha y "WP0–WP13 hechos".

### 13.1.7 Lo que no se hace

Ni cambios al detector, a `config/` ni a umbrales; ni experimentos nuevos aparte de 13.1.3.5; ni secciones aparte de 13.1.2 y 13.1.3; ni código del sistema aparte de 13.1.5.

### 13.1.8 Pasos para humanos (al REPORT)

Subir `EMTRA_H5.docx` a Google Docs y regenerar índice y listas; comprobar paginación; confirmar el límite de páginas; revisar el Anexo A y añadir horas de H5; insertar capturas que falten; vídeo de H5 con subtítulos en inglés, narración de qué panel mirar y qué hora simulada es, plano inicial de 20–30 s del dashboard vacío, modo manual (`DEMO_MANUAL=1`) y los consejos de vídeo de `h4_sections.md`.

### 13.1.9 Límite de 50 páginas (decisión de Milton, 6-dic)

El cuerpo (capítulos 1–8, sin portada, índices, anexos ni referencias) cabe en 50 páginas. El texto se queda; el material de referencia pasa a dos anexos nuevos: D (casos de uso 4.3–4.12, diagramas de secuencia 4.13 y tablas de requisitos) y E (tablas y figuras de apoyo de los capítulos 2, 3, 5, 6 y 7). En el cuerpo se quedan las tablas y figuras clave (lista en el bloque E de `h5_sections.md`). El builder lo hace con directivas genéricas (`new-annex`, `move`, `move-section`, `drop-page-breaks`). Esto amplía 13.1.7 ("ni secciones aparte de 13.1.2 y 13.1.3") y lo sustituye en este punto.

### Aceptación de 13.1

```python
def test_generated_files_exist():        # los ficheros de generated/, incluidos los dos .puml de secuencia
def test_h5_figures_exist():             # h5_kpis, h5_e2, h5_f4, h5_e3, h5_f12, h5_recall_tradeoff
def test_recall_tradeoff_reproduces_operating_point():  # en ARL0 = 2000: EWMA+CUSUM 26/40, Shewhart 15/40
def test_h5_sections_has_no_pending_instruction():  # el builder aplica todo h5_sections.md (código 0)
def test_h5_docx_is_clean():             # sin notas '>', sin 'H5-n', sin números de tabla/figura repetidos ni saltos
def test_operator_page_madrid_time():    # la página muestra la hora de Europe/Madrid
def test_dashboard_sim_time_panel():     # panel "Hora simulada" arriba a la izquierda
```
