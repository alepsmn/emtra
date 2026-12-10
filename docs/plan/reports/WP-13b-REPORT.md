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

- **Pregunta abierta para Milton (§4).** El profesor pregunta "what EMTRA adds?" junto a la Table 33 del H4 (Table 34 del H5). No se ha cambiado el título de 3.2 ni la tabla. Lo que sí cambió es el pie (corrección 7) y, por la corrección 6, la tabla resumen 3.4 tiene la columna "choice and why". Queda por decidir si eso responde a la pregunta o si 3.2 debe decir explícitamente qué añade EMTRA.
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
