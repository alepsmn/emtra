# WP-13b — REPORT

Correcciones del profesor al documento H4, formato de tablas y límite de 50 páginas. Rama `wp-13b-doc-fixes` desde `main` (6ad0d25). Todo pasa por el builder: directivas en `docs/design/h5_sections.md` y un paso general nuevo (`Layout`) en `scripts/build_h5_docx.py`. No se ha tocado código del sistema, `config/` ni umbrales. Nada a mano sobre el `.docx`.

## Hecho

### Las 21 correcciones

Numeración de tablas y figuras: la del H5 generado.

| # | Corrección | Hecho | Dónde | Cómo |
|---|---|---|---|---|
| 1 | "predicted minute" → "arrival time" | sí | 1, 2.2, 3.x, 8 | 6 `replace` (incluye las variantes "single minute", "a single minute") |
| 2 | Solo la etiqueta en negrita en "What EMTRA adds." | sí | 1 | `replace-paragraph-start` con `**…**` solo en la etiqueta |
| 3 | "informs" en negrita | sí | 1 | `replace-paragraph-start` |
| 4 | "Operator (EMT control centre and staff):" entero en negrita | sí | 2.2 | `replace-paragraph-start` |
| 5 | Unir la frase que presenta cada tabla al párrafo anterior | sí | 2.3, 3.2, 3.3, 5.6, 5.8, F.1–F.6 | `replace` + `remove-paragraph`; lista abajo |
| 6 | Estado del arte: 3.1–3.3 en el cuerpo, tabla resumen, 3.4–3.11 al anexo | sí | 3.4 (Table 2), Annex F (F.1–F.8) | sección nueva 3.4 "State of the art and EMTRA's choices" con una fila por cada 3.4–3.11 del H4 (comparado, elección y por qué, línea base, métrica); `new-annex "Annex F"` + 8 `move-section`. Referencias remapeadas por el builder; test `test_h5_section_refs_exist` |
| 7 | Pie de la Tabla 33 del H4 | sí | Table 34 (Annex E) | "Comparison of existing public transport practices and what is missing." |
| 8 | Quitar la barra superior de las fórmulas de 3.3 | sí | 3.3 | `replace-math`: h̄ → H^sch, d̄ → μ_d, W̄ → W; definidos en una frase nueva. Render en LO revisado (capturas abajo) |
| 9 | "out of N departures" → n | sí | 3.3 | `replace-math "N" => "n"` en la fórmula de OTP y texto |
| 10 | Definir W_obs/W_sch y EWT sin ambigüedad | sí | 3.3 | párrafo nuevo tras la fórmula de EWT |
| 11 | Actor "Time" → "Timer" | sí | Table 3 (4.1) | `set-cell` |
| 12 | UC01 al cuerpo como 4.3 explicado; resto en Annex D; numeración | sí | 4.3 UC01, 4.4 FR, 4.5 NFR; D.1–D.11 | se quitó el `move-section` de 4.3; párrafo explicativo con "(Figure 2, Table 27)"; renumeración genérica de títulos; test `test_h5_headings_numbered_without_gaps` |
| 13 | Pasos de todos los casos de uso numerados | sí | 4.3 y Annex D | directiva nueva `number-rows "Steps"`: una lista decimal por caso de uso (11); test `test_h5_use_case_steps_are_numbered` |
| 14 | Diagramas de secuencia al anexo, incluidos los dos de 6.5 | sí | Annex B (B.5), Annex D (Figures 29–32) | `move` de Figure H5-1/H5-2 a "B.5. Second increment: control loop and cloud outage"; 6.5 los cita "(Annex B)" |
| 15 | Reescribir NFR02 (YOLOv8n compilado con TensorRT) | sí | Tabla NFR (4.5), 8.2 | 2 `replace`; no aparece en otro sitio |
| 16 | Ocupación sin intervalo: frase | sí | 2.2 | nivel; por qué no hay intervalo (se calibra con histórico anunciado vs real); F2 diseñado, no implementado; sin conteos reales. Contrastado con WP-11 y el diseño (F2 solo diseño) |
| 17 | Capacidad fija por línea | sí | 6.3 | 80 en 19 y C1, 60 en 170, nadie sube a un bus lleno. Verificado en `config/corridors/c19.yaml` y `sim/engine.py` (`_board` limita a capacidad − carga) |
| 18 | Reescribir "timeliness" | sí | 5.1, Table de decisiones (D1), 5.x, 8.2 | 4 `replace` + 1 `set-cell`: "how fast it must respond" / "response time" |
| 19 | Fila "On time if 0 ≤ delay ≤ 5 min (§3.3)" | sí | Table 47 (Annex E) | el propio 3.3 cita TCQSM [4] para la ventana 0–5 min y para que las salidas adelantadas no cuentan, así que [4] no respalda −1…5 min. Se quitó "most common on-time window in practice"; motivo nuevo: "The derived arrival carries up to 15 s of uncertainty, so a bus that is on time can be recorded slightly early". Sin referencias nuevas |
| 20 | Explicar las tres severidades | sí | 6.3 + Table 48 (Annex E) | frase en 6.3 y tabla nueva con los valores de `config/sim/c19.yaml` (slowdown ×1.3/×1.6/×2.2 durante 15/30/45 min; tramo bloqueado 10/20/30 min; avería 10 min/30 min/resto del día; retraso de salida 0.5/0.75/1 headway; pico de demanda ×2/×3/×5 durante 20 min) |
| 21 | Modelo de permanencia | sí | 6.3 | "d = 8 s + 2.5 s × boardings + 1.5 s × alightings [40]"; se dice que falta el término de carga a bordo (F.3, antigua 3.5). Verificado en `config/sim/c19.yaml` y `sim/engine.py` |

**Uniones de frases (corrección 5).** Unidas al párrafo anterior: SDG (2.3, Table 8 H4), prácticas existentes (3.2), TCQSM (3.3), conteo (F.2), detección (F.3), predicción + explicación (F.4, dos frases en una), simulación (F.5), incertidumbre (F.6), ciclo de vida de datos (5.6), proceso de simulación (5.8). Revisadas y no tocadas porque la frase no sigue a un párrafo del que dependa (va tras título, lista, fórmula o pie): 2.2 (tras la lista), 2.2 Tables 26–29, 3.3 niveles de servicio (tras la fórmula), F.1 medidas (tras la frase del signo), 4.1, 5.1, 5.2, 5.3, 5.6 almacenes, 5.9, 5.11, 7.2, 7.3. No se ha inventado texto: solo se cambia el punto por punto y coma o se encadena.

### Formato de tablas (paso general `Layout`)

- Todas las tablas: sangría 0, ancho = caja de texto (9746 dxa), `tblLayout fixed`, márgenes de celda uniformes; columnas escaladas en `tblGrid` y en cada `tcW` respetando `gridSpan`. Pesos por longitud media del texto de cada columna.
- Ninguna palabra partida: cada columna ≥ palabra más ancha (métricas AFM de Helvetica, compatibles con Arial; otras fuentes ×1.08 porque LO sustituye Calibri por Noto Sans) + márgenes. Si no cabe, se quita a la columna con más holgura; si aun así no cabe, guion blando (U+00AD) con `pyphen` en_US. Palabras con guion blando: Immediately, Ingestor, Uncertainty, Validated, components, consecutive, deduplicated, message, recommendations, timestamp (todas en la tabla de ciclo de vida de datos, columnas estrechas).
- Pies uniformes (mismo estilo, espaciado 6/12 pt, alineados a la izquierda), cada pie unido a su tabla o figura (`keepNext`, última fila incluida); figuras escaladas a la caja si la exceden.
- Fórmulas: los operandos de Σ entran en el operador, límites vacíos ocultos, raíz con grado. Arregla los huecos (□) que LO pintaba en c_vh y W, que ya estaban en el H5 anterior.
- Medido sobre el PDF de LO: 28 palabras partidas en el H5 anterior, 0 ahora.
- Índice y listas: se reconstruyen desde los pies con la numeración H5, con hipervínculo a cada pie; números de página vacíos (ver "Qué rehacer en Google Docs").

### Tests (en `tests/acceptance/wp13/test_wp13.py`)

Nuevos: `test_h5_headings_numbered_without_gaps`, `test_h5_section_refs_exist`, `test_h5_tables_fill_text_width_and_split_no_word`, `test_h5_figures_within_text_width`, `test_h5_captions_uniform_and_kept_with_their_item`, `test_h5_use_case_steps_are_numbered`, `test_h5_equations_have_no_overline`, `test_h5_pages_before_annex_a` (integración: LibreOffice 7.6.7 en Docker, Annex A en página ≤ 51). Los dos tests anteriores de pies identifican ahora el pie por estilo, no por el texto.

### Verificación §3

- Tablas 3–6 del H4 (situaciones y funcionalidades): en Annex E. Sí.
- Casos de uso 4.3–4.12 del H4 (ahora D.1–D.9, salvo UC01 que vuelve a 4.3) y diagramas de secuencia: en Annex D. Sí.

## No hecho / en rojo (con motivo)

Nada en rojo. En una primera pasada, con los pasos 1–3 de la regla aplicados, Annex A empezaba en la página 55 y el test de páginas estaba en rojo; se paró y se dejaron los candidatos de abajo. Milton decidió después ("con que no pierda sentido y quede lo esencial") mover dos tablas al anexo, y con eso Annex A empieza en la 51: 50 páginas antes, que es el límite.

### Páginas (LibreOffice 7.6.7)

| Estado | Portada a listas/acrónimos | Cuerpo (cap. 1–8) | Annex A empieza en | Páginas antes de Annex A | Estimación Google Docs |
|---|---|---|---|---|---|
| H5 anterior (6ad0d25) | 1–11 | 12–58 (47) | 59 | 58 | ≈ 55 |
| Formato de tablas + movimientos obligatorios (§2/§3), listas completas | 1–13 | 14–60 (47) | 61 | 60 | ≈ 56 |
| + paso 1: acrónimos a Annex G | | | 58 | 57 | ≈ 54 |
| + paso 2: listas del principio solo del cuerpo (Annex H) | | | 56 | 55 | ≈ 52 |
| + pesos de columna por longitud media | 1–8 | 9–54 (46) | 55 | 54 | ≈ 51 |
| + componentes (Table 41 H4) e integración del 2.º incremento (H5-1) a Annex E (final) | 1–8 | 9–50 (42) | **51** | **50** | **≈ 47** |

Total del documento: 125 páginas. El índice y las listas se midieron con su contenido real (entradas reconstruidas desde los pies); los números de página los rellena Milton.

### Candidatos para recortar (medidos antes de decidir; aplicados: los dos primeros)

Medidos de uno en uno moviendo el elemento al anexo correspondiente (números de tabla y figura del H4 o `H5-n` de `h5_sections.md`, como en las directivas), sobre el estado con Annex A en la 56 (antes del último ajuste de columnas, que ganó 1 página; los ahorros son aproximadamente aditivos, no exactos).

| Candidato | Annex A empieza en | Ahorro |
|---|---|---|
| Table H5-1, integración del segundo incremento (6.4) | 54 | −2 |
| Tabla de componentes (5.3) | 54 | −2 |
| Tabla de KPIs (7.2) | 54 | −2 |
| Tabla de integración del primer incremento | 55 | −1 |
| Figura E3 (Figure H5-5) | 55 | −1 |
| Figuras H5-6 + H5-7 | 55 | −1 |
| Table 51 del H4 | 55 | −1 |
| Figuras 22 + 23 del H4 | 55 | −1 |
| Figure H5-4 | 55 | −1 |
| Tabla de decisiones arquitectónicas (5.1) | 55 | −1 |
| Figure H5-3, dashboard | 55 | −1 |
| Índice sin subsecciones de anexos | 55 | −1 |
| Índice solo con títulos de anexo + H5-1 + componentes + KPIs | 49 | −7 |

Aplicados: H5-1 y la tabla de componentes (−4 juntos, medido). En el cuerpo quedan el diagrama de componentes (5.3) y los párrafos de 6.5 que explican cada mecanismo de integración; las dos tablas se citan con "(Annex E)". El resto de candidatos sigue disponible si Google Docs pagina peor de lo estimado.

## Supuestos y decisiones tomadas

- Las listas de figuras y tablas del principio solo recogen el cuerpo (paso 2). Las de los anexos son texto estático al final de Annex H, sin números de página, porque es lo más simple que Google Docs conserva al importar.
- Los acrónimos van a Annex G ("Definitions and Acronyms") con su texto completo; el título desaparece del principio.
- Las tablas 13–24 del H4 ya no se mueven al anexo por separado: van con sus secciones a Annex F.
- Medida de páginas en el contenedor `linuxserver/libreoffice:7.6.7` con `--network none`. Calibri no existe ahí (sale Noto Sans, más ancha), así que LO da más páginas que Google Docs. De ahí el factor 0.94.
- Artefacto de LO que ya existía: en la fórmula de MOTA, "GT_t" se pinta con "¿" porque StarMath interpreta "GT" como palabra clave. En Word y Google Docs está bien. No se toca.
- En LO, el título de 3.4 queda al pie de la página 15 y la tabla empieza en la 16. Depende de la paginación final de Google Docs, así que no se fuerza.
- **Dependencias nuevas (solo dev):** `pyphen==0.19.0`, para el guion blando que pide el spec, y `pypdf==7.3.1`, para que el test de páginas lea el PDF de LO sin depender de pymupdf (AGPL). Ninguna entra en el sistema.
- `docs/design/generated/tests_summary.md` se regenera con `make docs` dentro de `make accept`: WP13 pasa de 11 a 19 tests.

## Cómo reproducir (un comando) y cuánto tarda

```bash
uv run python scripts/build_h5_docx.py --force
```

Tarda unos 10 s. Aceptación: `make accept WP=13`, unos 190 s; casi todo es el render de LibreOffice del test de páginas, que necesita Docker.

Resultado: `make lint` en verde; `make test` 149 en verde; `make accept WP=13` 19 en verde (Annex A en la página 51).

## Resultados medidos (tablas/figuras que sirven al documento)

Capturas del render de LibreOffice en `docs/plan/reports/img/wp13b/`:

| Antes (H5 anterior) | Después |
|---|---|
| ![](img/wp13b/before_history.png) | ![](img/wp13b/after_history.png) |
| ![](img/wp13b/before_decisions.png) | ![](img/wp13b/after_decisions.png) |
| ![](img/wp13b/before_lifecycle.png) | ![](img/wp13b/after_lifecycle.png) |
| ![](img/wp13b/before_formulas.png) | ![](img/wp13b/after_formulas.png) |

Tablas nuevas: estado del arte (`new_soa_1.png`, `new_soa_2.png`), integración del segundo incremento (`new_integration.png`) y fallos del simulador (`new_faults.png`).

### Qué rehacer a mano en Google Docs tras subir el `.docx`

1. Índice: Insertar → Índice (o actualizar el existente) para que salgan los números de página.
2. Listas de figuras y tablas del cuerpo: las entradas están, pero los números de página van vacíos. Hay que rellenarlos o regenerarlos.
3. Listas de los anexos (Annex H): son estáticas y sin página. Se dejan así o se completan a mano.
4. Comprobar en Google Docs la página donde empieza Annex A (≤ 51). Si se pasa, aplicar candidatos de la tabla de arriba **en `h5_sections.md`** y regenerar antes de subir. No volver a ejecutar el builder después de editar en Google Docs: sobrescribe el `.docx`.

## Filas añadidas a DEVIATIONS.md

Ninguna: no cambia ningún contrato ni el comportamiento del sistema.

---

# WP13c — REPORT

Segunda pasada sobre el H5 tras la clase del 9-dic y los comentarios de David Luengo. Misma rama (`wp-13b-doc-fixes`). Todo pasa por el builder: directivas en `docs/design/h5_sections.md` (bloque H nuevo y cambios en A–G), datos en `docs/design/budget_inputs.yaml` y `docs/design/schedule.yaml`, y pasos genéricos nuevos en `scripts/build_h5_docx.py`. Las figuras nuevas salen de scripts. No se ha tocado código del sistema, `config/` ni umbrales. Nada a mano sobre el `.docx`.

## Hecho

| § | Punto | Hecho | Dónde (H5) | Cómo |
|---|---|---|---|---|
| 0 | Tabla 33 del H4 (prácticas) con columna "In EMTRA" | sí | 3.2, Table 2 (cuerpo) | `replace-table "Table 10"` de 4 columnas; quitado su `move` al anexo; frase de introducción remite a 9.3 |
| 0 | Pregunta abierta "what EMTRA adds?" | quitada | — | la responde la columna nueva |
| 0 | Columna "Technology" en la tabla de elecciones | sí | 3.4, Table 3 | productos copiados de la tabla de stack (5.4); F13 dice que no hay tecnología fijada |
| 0 | Ocupación: conformal sobre la carga como trabajo futuro | sí | 2.2 (F12) y 9.3 | frase en F12 con "(Section 9.3)"; viñeta "Confidence for the occupancy" |
| 0 | Capacidad 80/80/60 exacta | sin cambio | — | ya está así en el documento |
| 1 | Casos de uso, secuencias y tablas de funcionalidades en anexos; el texto nombra los grupos | verificado | 4.x, Annex D | sin cambios |
| 1 | Tablas del SoA en anexo salvo la 33 y la de elecciones | sí | 3.2, 3.4 | la 33 vuelve al cuerpo por §0 |
| 1 | Frases de introducción de tablas y márgenes | verificado | — | ya en WP13b |
| 1 | Fórmulas: n minúscula y símbolos definidos junto a la fórmula | sí | 3.3, F.1, F.x | añadido: t_j^obs, t_j^sch y 1[·] tras OTP; t_k^arr y "n estimates" en F.1; n en SMAPE; k y h en la fila CUSUM. El resto ya estaba definido. La sospecha de que el gorro de ŷ se perdía en SMAPE era falsa: se renderiza bien |
| 2.1 | Líneas de tiempo del cuerpo al anexo | no aplica | — | ninguna figura del cuerpo es una línea de tiempo (lista abajo) |
| 2.1 | Diagrama de componentes redibujado y al anexo | sí | Annex E (Figure 31); 5.3 lo cita con "(Annex E)" | `scripts/make_docs.py` → `generated/components.puml/.png`; colores claros por subsistema, legibles en gris |
| 2.1 | Secuencia "failure and recovery" redibujada | sí | Annex D.10 (Figure 28) | `generated/sequence_failure_recovery.puml/.png`; interpretación abajo |
| 2.2 | Coste neto del hold | sí | 2.2, 7.4, 7.5, 9.2, 9.3, intro, UC05 | ver "Resultado §2.2" |
| 2.3 | KPIs de impacto ligados a O1–O5 | sí | 7.6 (Table 9), Annex E.6 | medido de `experiments/reports/*.md` y `runs/`; estimado como fórmula; parámetros sin fuente como símbolo |
| 2.4 | Capítulo "Project management" antes de conclusiones | sí | Cap. 8; Conclusions pasa a 9 | `# 12. ...` en el `.md`; el builder lo numera |
| 2.4 | Metodología | sí | 8.1 | secuencial H1–H3, WPs con tests de aceptación primero, `make lint test`, "incremental with continuous integration, not waterfall" |
| 2.4 | Gantt desde fichero de datos | sí | Figure 37 en Annex G.1; tabla de fechas en G.1 | `scripts/h5_figures.py gantt` lee los dos YAML; al anexo para cumplir páginas ("en el cuerpo si cabe": no cabía) |
| 2.4 | Riesgos | sí | 8.3 (matriz + top 5), G.2 (registro, 15 riesgos) | ver abajo |
| 2.4 | PM y presupuesto | sí | 8.4 (Tables 12–13), G.3, Annex A | `{{data:...}}` desde `budget_inputs.yaml` |
| 2.5 | Introducción y resumen con resultados H5 | sí | Cap. 1, "Results." | mismo orden y cifras que 9.2 |
| 2.5 | Conclusiones O1–O5 | sí | 9.2 | sustituye a la viñeta del primer incremento; K3, K5, K6 dichos como están |
| 2.5 | Trabajo futuro | sí | 9.3 | ranking por tiempo total; tres niveles de automatización; short-turn, refuerzo, F2, F5, F7, F13 con su porqué; ocupación; otros usos del lazo |
| 2.5 | Nota sobre IA | sí, **pendiente de aprobación del grupo** | Annex G.4 (después de Annex A: no cuenta en las 50 páginas); 8.1 la cita | código por agentes desde specs y tests; lista de usos concretos que pidió Milton (revisión y formato del texto, tests unitarios, YAML de los contenedores, sustitutos de los brokers para probar sin el stack) más diagnóstico de fallos de integración y scripts de figuras y del documento |

### Pasos genéricos nuevos del builder (con test)

- `# N. Title` crea un capítulo (salto de página + Heading 1 clonados); `insert-before` sobre un capítulo entra delante de su salto; los números de capítulo se reescriben al orden real. Test: `test_h5_headings_numbered_without_gaps` (ahora 10 capítulos).
- Líneas `{{data:NAME}}`: tablas calculadas desde YAML (`effort_by_milestone`, `budget`, `effort_by_task`, `schedule`, `annex_a_h5`). Tests: `test_h5_budget_tables_follow_inputs` (recalcula horas, PM y total = directos × 1,25 de forma independiente), `test_h5_annex_a_has_h5_tasks`.
- `add-rows` reconoce cabeceras en la primera o segunda fila (Annex A tiene una fila de título) y copia el formato de la última fila con la misma forma.
- `replace-table` admite otro número de columnas (rehace la rejilla); `replace-figure` salta marcadores y párrafos vacíos entre imagen y pie.
- Registro de riesgos: `test_h5_risk_register` (12–16 riesgos, 4 categorías, P×I = puntuación, la matriz coloca cada riesgo en su P e I).

### Líneas de tiempo (§2.1)

Figuras del cuerpo (Figures 1–7): caso de uso general, UC01, detección por tipo y tramo, recall frente a falsas alertas, amortiguación E3, MAE por horizonte, cobertura F12. Ninguna es una línea de tiempo. Las que sí lo son ("one run from the inside", el dashboard con su eje temporal, las secuencias y ahora el Gantt) ya estaban o quedan en anexos.

### Secuencia "failure and recovery": interpretación

Participantes en el orden en que actúan: Timer → EMTRA → Storage → Operator → Passenger. Primero se clasifica la alerta; solo si requiere acción (`opt action required`) se generan candidatos y se ordenan. El operador responde con línea discontinua (`apply / decline`); todas las respuestas son discontinuas y las llamadas continuas. Se interpretó "ordenar por cuándo actúan" como orden de primera aparición en el flujo, no por subsistema.

## Resultado §2.2: coste neto del hold

Qué mide cada campo (verificado en el código):

- **A** (`excess_wait_pax_min`, `sim/engine.py`): exceso de espera en parada de la cohorte que llega en la hora siguiente al estado, todas las líneas, esperas completas.
- **Retraso a bordo** (`onboard_delay_pax_min`): Σ hold × carga para cada bus de la línea retenida en la parada de control, en toda la corrida (1 h + 30 min de cola). Incluye pasajeros fuera de la cohorte.
- **Ranking** (`_rank`, `sim/evaluator.py`): ordena solo por la media de A. El retraso a bordo aparece solo como contra.

Las poblaciones no coinciden, así que no se suman exactamente; el retraso a bordo está sobrestimado respecto a la cohorte. Aun así, en las 16 evaluaciones de `runs/e3/results.json` el hold de rango 1 ahorra menos espera en parada de la que añade a bordo:

| Escenario | Semilla | Ahorro A (pax·min) | A bordo (pax·min) | Neto peor (pax·min) |
|---|---|---|---|---|
| dd medium | 3205 | 29.6 | 187.8 | 158.2 |
| dd medium | 3208 | 12.8 | 89.6 | 76.8 |
| dd medium | 3210 | 25.7 | 185.9 | 160.3 |
| dd medium | 3215 | 39.2 | 97.0 | 57.8 |
| dd medium | 3217 | 35.4 | 87.6 | 52.2 |
| dd high | 3205 | 27.8 | 188.1 | 160.3 |
| dd high | 3208 | 23.4 | 177.3 | 153.9 |
| dd high | 3210 | 27.1 | 186.0 | 158.9 |
| dd high | 3213 | 29.9 | 81.7 | 51.8 |
| dd high | 3214 | 27.2 | 93.3 | 66.0 |
| breakdown medium | 3210 | 25.7 | 169.0 | 143.3 |
| breakdown medium | 3212 | 13.6 | 136.4 | 122.8 |
| breakdown medium | 3223 | 17.7 | 250.8 | 233.2 |
| breakdown high | 3210 | 25.7 | 169.0 | 143.3 |
| breakdown high | 3212 | 13.6 | 136.4 | 122.8 |
| breakdown high | 3223 | 10.5 | 178.7 | 168.2 |

Neto peor en 16/16. Cociente a bordo / ahorro: 2,5–17×. Ninguna referencia citada pondera espera frente a tiempo en vehículo, así que no se aplica factor. Se declara en 7.5 y la salvedad acompaña a cada frase que hablaba de ahorro: introducción (viñeta del ranking y resultados), 2.2 (definición de amortiguación), 7.4 (K9), UC05 (Annex D), 9.2 (O4) y 9.3 ("Rank by the total time of the passengers").

## Horas del H5 y coste por PM (confirmado por Milton el 11-dic)

- **1 PM = 37,5 h/semana × 4,33 ≈ 162,5 h.** Convenio declarado como tal en 8.4.
- **Horas H2–H4:** copiadas de Annex A del H4 entregado, tal cual.
- **Horas H5 (128 h):** las fijadas por Milton, en `budget_inputs.yaml` con su descripción y reparto: implementación 40, validación 28, demo y vídeo 14, gestión 10, documento 24, presentación 12. Añadidas a Annex A con el mismo formato.
- **Total:** 401,5 h ≈ 2,47 PM.
- **Coste por PM: 3.200 €** (supuesto). Base: salario bruto de un data engineer junior en Madrid ≈ 29.000 €/año × 1,315 (Seguridad Social a cargo de la empresa) / 12 = 3.178 €, redondeado. Las dos cifras (salario y 31,5 %) no están tomadas de una fuente leída en esta pasada; Milton acepta el supuesto, que el documento declara como tal.
- **Viajes y dietas: 0 €** (Madrid). **Indirectos: 25 %** de los directos.
- **Presupuesto:** personal 7.906 €, directos 7.906 €, indirectos 1.977 €, **total 9.883 €** (= directos × 1,25).

## Parámetros de impacto sin fuente (quedan como símbolo)

No se leyó ninguna fuente nueva en esta pasada; ningún parámetro externo tiene valor.

| Símbolo | Qué es | Dónde |
|---|---|---|
| L | Líneas de la red EMT | operador en falsas alertas |
| t_d | Tiempo del operador por alerta | operador en falsas alertas |
| c_op | Coste horario de un operador | operador en falsas alertas |
| N_F | Fallos al año de la población objetivo | fallos que llegan al operador |
| N_h | Holds aplicados al año | valor del hold |
| VoT | Valor de una hora de pasajero | valor del hold |
| w | Peso de un minuto de espera frente a uno a bordo | valor del hold (umbral de rentabilidad: w > 2,5–17) |
| S ≈ 4.900 | Paradas de la red | dato del propio documento (5.11), sin referencia citada |

Para O5, [1] da ~2 min menos de espera con información en tiempo real, pero eso mide la información en sí, no el intervalo; no se estima ahorro.

## Riesgos

15 riesgos en 4 categorías (gestión 4, tecnológicos 6 incl. 1 computacional, financieros/administrativos 3, uso y explotación 2). P e I de 1 a 3; puntuación P×I. Ocurridos con evidencia en el repo:

- R5 fatal error del productor Kafka del puente: `docs/plan/reports/FIX-bridge-REPORT.md` (24-nov).
- R6 outbox que descarta en silencio con semilla repetida (msg_id determinista + `INSERT OR IGNORE`): `docs/plan/WP-09-decisions-recovery.md` §3.
- R7 K3, K5 y K6 no cumplidos: `experiments/reports/h4.md`, `h5.md`.
- R2 WP10 empezó antes del documento H4 y acabó después: fechas de git en `schedule.yaml`.
- R1 indisponibilidad de un miembro: incluido como riesgo; no hay registro de que ocurriera.

Top 5 del cuerpo: R7, R9, R5, R14, R1.

## Decisiones de Milton (11-dic)

- Confirmados: 1 PM = 162,5 h, 3.200 €/PM, horas y reparto del H5, viajes 0 € e indirectos 25 %.
- Fecha de H1: se queda sin fecha ("not recorded"). Fecha de H2: se queda el 12-oct.
- Parámetros de impacto sin fuente: se quedan como símbolos.
- Nota de IA: se queda la versión actual de G.4 (código por agentes y lista de usos); la revisa el grupo.

## No hecho / en rojo (con motivo)

- Gantt en el cuerpo: no cabía; está en Annex G.1 y 8.2 lo cita.
- Fecha de H1: no consta en el repo (`null` en `schedule.yaml`, la tabla dice "not recorded"). La de H2 (12-oct) se tomó del H3 y es dudosa.
- Nota de IA: escrita, **pendiente de aprobación del grupo**.

## Páginas (LibreOffice 7.6.7, página de inicio de Annex A)

| Estado | Annex A en |
|---|---|
| Final de WP13b | 51 |
| + contenido WP13c (cap. 8, 7.6, resultados, conclusiones, tabla de prácticas de vuelta al cuerpo) | 59 |
| + candidatos WP13b en su orden: tablas 56, 53, 39, 51 y figuras H5-3, H5-4 al Annex E | 53 |
| + Gantt al Annex G | 52 |
| + 9.2–9.3 más compactos (la página 51 quedaba en blanco por el salto antes de Annex A) | **51** |

El margen es justo. Candidatos que quedan, de la tabla de WP13b: figura E3 (−1), figuras MAE + cobertura (−1), figuras de detección (−1), índice sin subsecciones de anexos (−1, necesita un paso nuevo del builder).

## Cómo reproducir

```bash
uv run python scripts/build_h5_docx.py --force
```

Resultado: `make lint` en verde; `make test` 152 en verde; `make accept WP=13` 22 en verde (Annex A en la página 51), unos 255 s.

Gantt: `uv run python -m scripts.h5_figures gantt`. Diagramas: `uv run python scripts/make_docs.py --no-tests`.

## Filas añadidas a DEVIATIONS.md

Ninguna.
