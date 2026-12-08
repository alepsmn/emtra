# WP-13 — REPORT

Estado a 6 de diciembre de 2026. Rama `wp-13-docs` desde `main`. Solo la pasada de 13.1 (H5); la de H4 se hizo fuera de los WP.

## Hecho

**Precondiciones.** WP12 marcado `[x]` en PLAN y `git log main..wp-12-validation-final` vacío. La base no pasó la comprobación tal como llegó: el `EMTRA_H4.docx` de trabajo era la descarga con `__%` en el Anexo A, y la exportación del 30-nov (`Downloads/EMTRA_H4.docx`) no tenía las horas de H4 ni algunas frases del PDF. Paré y avisé. Decisión de Milton (6-dic): parchear la exportación del 30-nov desde `G2_EMTRA_H4.pdf` para conservar los formatos de Google Docs. Queda en 13.1.1 del spec.

**Commits** (uno por bloque, como pide 13.1):

| Commit | Bloque | Contenido |
|---|---|---|
| `3665640` | 13.1.1 y aceptación | Tests de WP13 en rojo, `EMTRA_H4.docx` parcheado, `G2_EMTRA_H4.pdf`, sección 13.1 del spec |
| `129c5a6` | 13.1.2 | `h5_sections.md` reorganizado contra la estructura del H4 entregado, con la gramática de directivas del builder |
| `3876b35` | 13.1.3 | Texto nuevo de 6.5, 6.6, 7.2–7.5, 8.2–8.3; `scripts/h5_figures.py` y seis figuras; análisis de recall (`experiments/recall_tradeoff.py` + informe) |
| `d48cae2` | 13.1.4 | `make docs` (`scripts/make_docs.py`) y `scripts/build_h5_docx.py`; filas 42 y 43 de DEVIATIONS en la tabla 52; filas de WP7–WP13 en la tabla 55 |
| `9fcb55f` | 13.1.5 | Panel "Hora simulada" y hora de Madrid en la página del operador; captura `h5_dashboard.png` |
| `b2a2e02` | 13.1.9 | Límite de 50 páginas: anexos D y E con directivas genéricas del builder |
| (último) | 13.1.6–13.1.8 | Glosario de D, nota "Estado a", `EMTRA_H5.docx`, este REPORT, PLAN |

### 13.1.1 Base

Parches aplicados a la exportación del 30-nov para igualarla al PDF entregado (`$S/patch_base.py`, fuera del repo; el resultado es `docs/design/EMTRA_H4.docx`):

- "control system" → "decision-support system"; "A control system needs" → "The control loop needs".
- Frases de presentación de tablas que estaban en el PDF y no en la exportación: "Table 9 lists these technologies…", "Table 38 lists them and what each one forces in the design.", "Table 47 defines the three levels.", y párrafos antes de las tablas 25, 39, 42, 44 y 50; "; this table fixes" → "; Table 43 fixes".
- Párrafo tras el pie de la tabla 56: "K17 was added after K9 to K16 had been numbered…".
- Tabla 51: "ActionPlanner, Operator API" → "ActionPlanner, OperatorDashboard"; "Bridge, CloudSink" → "MQTT–Kafka Bridge, DataManager".
- Anexo A: fila de cabecera "H4." y 5 filas (40/20/40 45 h; 35/30/35 30 h; 35/30/35 13 h; 45/30/25 12 h; 30/35/35 20 h).

Comparación con el PDF (texto normalizado, palabra a palabra): las únicas diferencias que quedan son el índice, las cabeceras de tabla repetidas en cada página, la numeración automática de listas, las ecuaciones (OMML no se extrae del PDF) y las celdas combinadas verticalmente. Comparación con el `.docx` de `f347a9e`: el texto parcheado es igual salvo el Anexo A, es decir, `f347a9e` ya tenía todo el contenido menos las horas.

### 13.1.2 Estructura

Se aplicó la tabla de destinos del spec. Lo que no encajó sin reinterpretar:

- **La tabla 56 del H4 ya tiene K9–K16** (pregunta, objetivo, incremento). Lo que faltaba es la unidad de observación y el origen del objetivo: va en una tabla nueva tras la 56 (tabla 62 del H5) para no cambiar las columnas de la 56.
- **La tabla K9–K16 de resultados** va justo tras la tabla 57 (63 en H5), como pide el spec. El párrafo siguiente del H4 ("Recall is not uniform…") habla de K5 y queda después de la tabla de H5; si se lee raro, moverlo en Google Docs.
- **6.5.4** conserva las tablas de F4 y F12 del borrador (tablas 58 y 59 de H5). Repiten parte de K12–K14 de la tabla 64; es un recorte posible.
- **Tabla 55** cambia el pie a "Acceptance tests of both increments." y recibe una fila por WP7–WP13.

### 13.1.3 Texto y figuras

- Figuras (`scripts/h5_figures.py`, estilo y paleta de `h4_figures.py`, solo leen resultados existentes salvo el análisis de recall): `h5_kpis` (abre 7.3 y sustituye a la figura 21 del H4), `h5_e2` (sustituye a la 22: añade IC de recall y la distribución de retardos frente a 30 min), `h5_f4`, `h5_e3` (14 estados distintos; las parejas idénticas 3210 y 3212 de `breakdown` media/alta en rojo), `h5_f12`, `h5_recall_tradeoff` (sustituye a la 23).
- **E5 sin figura:** `runs/e5/` no tiene serie temporal del outbox ni mensajes por minuto, solo totales (`results.json`). No se generó.
- **Captura del dashboard (6.6):** hecha en 13.1.5, `docs/design/figures/h5_dashboard.png`.
- **"El 68 %".** No aparece como recall en el H4. K5 = 0,65 (26/40, IC 0,50–0,78). El 0,68 que hay en el documento es "+0.68" en la tabla 58 / figura 22: el **cambio del c_vh verdadero** con un bloqueo en el tramo 1 (+0,675 en el REPORT de WP6), no una tasa de detección. El otro porcentaje cercano es K3, 73 % (67–78 %). La lectura más probable es que se tomó el +0,68 por un recall.
- Cada afirmación de diseño lleva su nota `>` con la fuente; cada cifra sale de `experiments/reports/*.md`, `runs/*/results.json` o un REPORT. Cifras corregidas al verificar contra los informes antes del commit: cuotas MBTA (94,7–97,9 % y 97,7–99,5 %), anchuras por horizonte (92 s y 304 s), σ₀ del tramo 2 (0,18 frente a 0,11), evidencia de K3 (196/201 era antes de la regla del tope; la regla final deja K3 en 214/294).

### 13.1.3.5 Recall

`uv run python -m experiments.recall_tradeoff`: mismo `core` del Monitor en batch sobre las 60 ejecuciones de E2 ya cacheadas; L, h y z_max recalculados en memoria para cada ARL₀ con el procedimiento y las corrientes de `tune_detectors.py` sobre los residuos de los días 1000–1019; `config/` sin tocar. En ARL₀ = 2000 reproduce exactamente los límites de `config/reliability.yaml` y el 26/40 y 15/40 de H4 (test `test_recall_tradeoff_reproduces_operating_point`). Tiempo: 1,7 min (presupuesto 1 h).

**Comprobaciones finales** (6-dic, tras el último commit de código):

| Comando | Resultado |
|---|---|
| `make lint test` | ruff y mypy limpios; 140 passed |
| `make accept WP=13` | 9/9, incluido `test_make_docs_runs` (dos pasadas, sha256 iguales) |
| `make it` | 31 passed (38 min 44 s) |
| `make demo-final` | OK en 4 min 9 s: semilla 32, alerta 08:45, decisión 08:48, recuperada 09:00 (720 s), 5 holds en S04, consulta de pasajero de `low_confidence` false a true |

La captura `h5_dashboard.png` se tomó al final de esa demo con Chromium headless (`zenika/alpine-chrome:124`, red del host) sobre el rango 07:00–10:30 de Madrid, con la alerta de la demo seleccionada.

## No hecho / en rojo (con motivo)

- **K3, K5 y K6 siguen en FAIL** (sin cambios: no se tocan detector, `config/` ni umbrales).
- **`scripts/h4_figures.py` ya no corre entero:** su `e2_runs()` recorre todos los escenarios y el YAML de E3 de WP12 tiene otro esquema (pydantic `extra_forbidden`). `h5_figures.py` usa su propio `e2_runs()` filtrado a `e2_detection.yaml`. No arreglado: fuera de alcance (13.1.7).
- **`validate_palette.js` no se ejecutó** (no hay `node`). Se reutilizó la paleta de las figuras de H4.

## Supuestos y decisiones tomadas

- **Dependencia nueva:** `python-docx` (1.2.0, grupo dev). El builder lee y escribe `.docx`; `build_h4_docx.py` ya la usaba con `uv run --with`. Para la comprobación de la base y el recuento de páginas se usaron `pypdf` y `pymupdf` con `uv run --with`, sin añadirlas al proyecto.
- **Directivas del builder.** La gramática está en la cabecera de `h5_sections.md`. El builder no interpreta: si un ancla no es única, una cabecera de tabla no coincide o una figura no existe, lo lista y sale con 1 sin escribir. Renumera tablas y figuras en orden de documento y reescribe "Table N", "Tables N and M", "Figures N–M" en párrafos y celdas. Las listas estáticas de contenidos, tablas y figuras de la exportación (controles de contenido) no se tocan: se regeneran en Google Docs.
- **Cuándo no relanzar el builder:** en cuanto `EMTRA_H5.docx` se suba a Google Docs y se edite allí. El builder parte siempre de `EMTRA_H4.docx` + `h5_sections.md`; relanzarlo y volver a subir perdería esas ediciones. Por eso exige `--force` para sobrescribir. A partir de ese momento los cambios se hacen en Google Docs.
- **A.3 (tabla 52), filas 37–46 de DEVIATIONS:** ya estaban la 37, la 39 y la 41; **añadidas la 42** (API de pasajero) **y la 43** (calibración bajo demanda, K13 contra llegadas detectadas). No van la 38 y la 40 (detalle de implementación) ni la 44–46 (validación y demo; su contenido está en 7.3 y 6.6).
- **`make docs`.** Todo desde el código: topics y payloads (`contracts/`), tablas y vistas (`contracts/sql/fogstore`), estructura del lake (docstring del sink), modelos dbt (`schema.yml`), despliegue (compose + `PROCS` de `scripts/demo_v1.sh`), clases de cada `core` (máx. 10 por servicio, por AST), componentes de la tabla 41 contra rutas que el script comprueba que existen, tests de aceptación (resultado de los que no necesitan Docker y KPI que nombra cada test). Las secuencias salen de `contracts/topics.yaml` (topic, schema, sentido) y de la regla de tiempo de evento de `SCHEMAS`; el orden de los pasos es el del lazo y lo fija el script. PlantUML `plantuml/plantuml:1.2024.8` en contenedor sin red; solo se renderizan las dos secuencias. Idempotente (sha256 iguales en dos pasadas, PNG incluidos). Tarda ~1,3 min por correr los tests de aceptación para `tests_summary.md`.
- **Panel "Hora simulada".** No hay tabla de watermark en FogStore. El panel muestra `max(polled_at)` de `estimates` en Europe/Madrid (HH:MM). El simulador sondea todas las paradas en el mismo instante, así que coincide con el watermark del Ingestor salvo un sondeo (30 s). El filtro es `$__timeFilter(polled_at) OR polled_at > $__timeTo()`: cumple la regla de WP5 (consultas a `estimates` con filtro de tiempo) y no se congela si la demo pasa del final del rango fijo del dashboard (10:00 de Madrid). Las tres stats de arriba pasan a w = 6 y el resto baja 2 filas; los paneles de WP9 siguen al final.

## Cómo reproducir (un comando) y cuánto tarda

| Comando | Qué | Tiempo |
|---|---|---|
| `uv run python -m experiments.recall_tradeoff` | curva recall–falsas alarmas | 1,7 min |
| `uv run python scripts/h5_figures.py` | figuras `h5_*` | < 1 min |
| `make docs` | `docs/design/generated/` | ~1,3 min |
| `uv run python scripts/build_h5_docx.py --force` | `docs/design/EMTRA_H5.docx` | ~2 s |

Páginas: `soffice --headless --convert-to pdf` en `linuxserver/libreoffice:7.6.7` (sin red).

## Resultados medidos (tablas/figuras que sirven al documento)

**Recall frente a falsas alarmas** (`experiments/reports/recall_tradeoff.md`; 40 fallos de la población de K5, 20 días limpios de E2; descriptivo, el punto de operación ARL₀ = 2000 no cambia):

| ARL₀ (bandas) | Regla | Detectados (tramo 1, 2) | Recall [IC 95 %] | Retardo mediano (min) | Falsas / día [IC 95 %] | Falsas / línea·semana |
|---:|---|---|---|---:|---|---:|
| 200 | EWMA + CUSUM | 34/40 (20, 14) | 0,850 [0,709; 0,929] | 30 | 2,45 [1,95; 3,00] | 4,08 |
| 200 | Shewhart | 28/40 (20, 8) | 0,700 | 30 | 1,55 | 2,58 |
| 500 | EWMA + CUSUM | 29/40 (20, 9) | 0,725 [0,572; 0,839] | 45 | 0,90 | 1,50 |
| 500 | Shewhart | 22/40 (17, 5) | 0,550 | 30 | 0,85 | 1,42 |
| 1000 | EWMA + CUSUM | 29/40 (20, 9) | 0,725 [0,572; 0,839] | 45 | 0,45 | 0,75 |
| 1000 | Shewhart | 18/40 (14, 4) | 0,450 | 37,5 | 0,20 | 0,33 |
| **2000** | **EWMA + CUSUM** | **26/40 (19, 7)** | **0,650 [0,495; 0,779]** | **45** | **0,10 [0; 0,25]** | **0,17** |
| 2000 | Shewhart | 15/40 (12, 3) | 0,375 | 45 | 0,10 | 0,17 |
| 5000 | EWMA + CUSUM | 20/40 (17, 3) | 0,500 | 45 | 0,05 | 0,08 |
| 5000 | Shewhart | 13/40 (12, 1) | 0,325 | 45 | 0,05 | 0,08 |

Lectura: bajar el umbral solo gana recall en el tramo 2 (el tramo 1 está en 19–20/20). ARL₀ = 1000 da 29/40 con 0,75 falsas por línea y semana (dentro de K7). El objetivo de K5 (0,80) solo se alcanza con ARL₀ = 200, a 4,1 falsas por línea y semana (4× K7). En todos los ARL₀ EWMA + CUSUM detecta más que Shewhart.

**Páginas.** Límite: 50 páginas de cuerpo (capítulos 1–8; sin portada, índices, anexos ni referencias), confirmado por Milton el 6-dic después de la primera medida. LibreOffice 7.6.7; Google Docs pagina algo más corto (H4: 101 en LibreOffice frente a 95 entregadas, factor ≈ 0,94).

| Documento | Total (LibreOffice) | Cuerpo cap. 1–8 (LibreOffice) | Cuerpo estimado en Google Docs |
|---|---:|---:|---:|
| EMTRA_H4 (entregado) | 101 | 77 (págs. 12–88) | ≈ 72 |
| EMTRA_H5 sin mover nada | 117 | 93 | ≈ 87 |
| EMTRA_H5 sin ninguna tabla ni figura en el cuerpo (medida de viabilidad) | 130 | 52 | ≈ 49 |
| EMTRA_H5 primera entrega de WP13 (6-dic) | 118 | 43 (págs. 12–54) | ≈ 40 |
| EMTRA_H5 revisión, con la tabla 51 en el anexo E (medida de control) | 119 | 46 (págs. 12–57) | ≈ 43 |
| **EMTRA_H5 entregable (revisión 8-dic)** | **119** | **47 (págs. 12–58)** | **≈ 44** |

Cómo se llega a 43 (13.1.9, bloque E de `h5_sections.md`): las secciones 4.3–4.13 (casos de uso y secuencias) y las tablas de requisitos pasan al anexo D; 55 tablas y figuras de apoyo pasan al anexo E con su pie, ordenadas por capítulo; se quitan los saltos de página manuales del cuerpo que quedaban dejando medias páginas vacías (salvo los que abren capítulo). En el cuerpo se quedan: tabla 1 (objetivos), actores, caso de uso general y su figura, decisiones (39), diagrama y tabla de componentes, las dos tablas de integración, las tres tablas de KPIs, el resumen de los 17 KPIs, la captura del dashboard y tres figuras de validación (detección por tipo y tramo, recall frente a falsas alarmas, E3). Ningún texto se ha recortado ni reescrito; la numeración de tablas y figuras sigue el orden del documento, así que las del anexo llevan números altos y las referencias del texto apuntan a ellas.

**Revisión del 8-dic (lo que pidió el tribunal).** Vuelven al cuerpo la tabla de estado de las funcionalidades (H4 51; JF valoró que se dijera lo que no está implementado), las dos secuencias (lazo de control y corte de Kafka, las "tripas del diseño" que cita 6.5) y las figuras de F4 y F12 (7.4 y 7.5 se apoyan en ellas). Coste: 4 páginas de LibreOffice (43 → 47), ≈ 44 en Google Docs, por debajo del tope de 46 que fijó la revisión, así que la tabla 51 se queda; sola ocupa ≈ 1 página (47 → 46 con ella en el anexo). Lista completa de lo que queda en el cuerpo, en números de H4/H5: tabla 1 (objetivos), 25, 26 y figura 1 (actores y caso de uso general), 39 (decisiones), figura 17 y tabla 41 (componentes), 51 (estado de las funcionalidades), 53 y tabla H5-1 (integración), figuras H5-1 y H5-2 (secuencias), 56, 57 y tabla H5-7 (KPIs), figuras H5-4 (resumen de KPIs), 22 (detección por tipo y tramo), 23 (recall frente a falsas alarmas), H5-5 (E3), H5-6 (F4), H5-7 (F12) y H5-3 (dashboard).

**Referencias a anexos.** El builder añade la letra del anexo a la primera referencia de cada párrafo del cuerpo a una tabla o figura que vive en un anexo: "Table 40 (Annex E)"; si la referencia ya está entre paréntesis, "(Table 37 in Annex E)" para no anidar paréntesis. Las referencias que ya nombran el anexo no se tocan. Resultado: 55 referencias anotadas en el cuerpo (la revisión contaba 46; la diferencia sale de contar cada primera referencia por párrafo, incluidas las de las tablas del cuerpo). Tests: `test_annex_notes_first_reference_only` y `test_h5_docx_body_refs_name_their_annex`.

**Suelo del tiempo de recuperación (7.5), comprobado.** FogStore, línea 19, tramo 1, sentido 0: banda 08:45 `warning`, 09:00 `inside`, 09:15 `inside`; decisión a las 08:48, recuperación fechada 09:00 (`runs/demo-final/results.json`, 720 s). Los 720 s son la espera hasta el límite de banda. La recomendación de la demo da `recovery_time_mean_s` = 1650 s a las tres candidatas (dos holds y no acción).

Margen restante: ≈ 6 páginas de Google Docs. Si el índice o la paginación de Google Docs lo comen, lo siguiente que puede ir a anexo es la tabla de integración del segundo incremento (≈ 2 págs.; el texto de 6.5 la resume) y la figura de E3 (≈ 1 pág.).

**Material generado:** `docs/design/generated/` (communication, storage, deployment, `classes_<servicio>`, components_status, tests_summary, dos secuencias `.puml` + `.png`). Solo las dos secuencias entran en el documento (figuras 3 y 4 de H5, en 6.5).

## Filas añadidas a DEVIATIONS.md

Ninguna. No hay cambios de contrato.

## Pasos para humanos (13.1.8)

1. Subir `docs/design/EMTRA_H5.docx` a Google Docs. Regenerar el índice y las listas de tablas y figuras (las de la exportación son estáticas y siguen con números antiguos; los anexos D y E deben aparecer en el índice). Desde aquí, no relanzar el builder.
2. Comprobar la paginación (tablas partidas, figuras huérfanas, cabeceras repetidas) y el recuento de páginas.
3. Comprobar que el cuerpo (capítulos 1–8) queda en ≤ 50 páginas en Google Docs; la estimación es ≈ 44.
4. Revisar el Anexo A y añadir las horas y porcentajes de H5.
5. Insertar las capturas que falten (la del dashboard ya está; revisar que se lea a tamaño de página).
6. Vídeo de H5: subtítulos en inglés; narrar qué panel mirar y qué hora simulada es (panel "Hora simulada", arriba a la izquierda); plano inicial de 20–30 s del dashboard vacío explicando cada panel; modo manual (`DEMO_MANUAL=1 make demo-final`) para que dé tiempo a leer el ranking; y los consejos de vídeo de `h4_sections.md`.
7. Las notas `>` que pedían decisión (K12, "per-segment baseline" en 8.3 y la frase final del suelo de recuperación) se resolvieron en la revisión del 8-dic.
