# H5 — Presentación final

30 minutos: 25 de diapositivas y 5 de vídeo de la demo narrado en directo. Tres presentadores, 10 minutos cada uno.

**Deck (21 diapositivas, en inglés):** https://claude.ai/artifact/LArbPanK7ewKxnmeAFL26q
Se descarga como .pptx o PDF desde el propio deck (Share › Export). Cada diapositiva lleva en sus notas
su tiempo y la fuente de cada cifra.

| Fichero | Qué es |
|---|---|
| `guion_P1.md`, `guion_P2.md`, `guion_P3.md` | Las palabras exactas de cada diapositiva, con tiempo, marca de paso, relevo y recuento |
| `guion_demo.md` | Plan de grabación (A), narración en directo (B), cobertura (C) |
| `demo_en.srt` | Subtítulos en inglés, tiempos aproximados del montaje |
| `capturas/` | La página del pasajero en las dos tomas de la demo (07:00 y la pausa) |
| `preguntas.md` | 28 preguntas con su respuesta, su fuente y quién responde |
| `fig_hold_net_cost.py` → `fig_hold_net_cost.png` | Figura nueva de la diapositiva 16 (coste neto del hold), desde la tabla de WP13c §2.2. `uv run python docs/presentation/fig_hold_net_cost.py` |

## Tiempos

| Persona | Bloques | Diapositivas | Objetivo | Palabras | A 130 ppm |
|---|---|---|---:|---:|---:|
| P1 | Introducción · Motivación y objetivos · Estado del arte (tecnologías habilitadoras) · ODS | 1–7 | 10:00 | 1 320 | 10:09 |
| P2 | KPIs · Riesgos · Arquitectura · Diseño | 8–14 | 10:00 | 1 319 | 10:09 |
| P3 | Validación (3:00) · Demo (5:00) · Conclusiones y trabajo futuro (2:00) | 15–20 + vídeo | 10:00 | 651 + 556 de vídeo | 5:00 + 5:00 |
| — | Preguntas | 21 | — | — | — |

Línea de tiempo: P1 0:00–10:00 · P2 10:00–20:00 · P3 20:00–23:00 validación y transición · vídeo
23:00–28:00 · P3 28:00–30:00.

## Línea de tiempo de la demo (hora simulada de Madrid)

Fallo 08:00 (dispatch delay alto, línea 19) · alerta 08:45 · ranking 08:47 (pausa en modo manual) ·
decisión 08:48 · hold en S04 · recuperación fechada 09:00 (720 s) · alerta cerrada 09:30. Detalle y
fuentes en `guion_demo.md`.

## Cifras usadas y su fuente

| Cifra | Valor | Fuente |
|---|---|---|
| KPIs cumplidos | 14 de 17; no: K3, K5, K6 | `EMTRA_H5.docx` Introducción y 9.2; `experiments/reports/h5.md` |
| K1 | 100 % (632 216 en E1; 15 437 de 15 437 en E5) | `h5.md` |
| K2 | 14,5 s (p95) | `h5.md` |
| K3 | 73 % (objetivo ≤ 1 %); lista llena en 196 de 201 | `h5.md`; doc 7.5 |
| K4 | 0,009 | `h5.md` |
| K5 | 0,65 [0,50–0,78], 26/40; tramo 1 19/20, tramo 2 7/20 | `h5.md`; `recall_tradeoff.md` |
| K6 | 45 min; 19 de 26 a las tres bandas | `h5.md`; doc 7.5 |
| K7 / K17 | 0,17 falsas alarmas por línea y semana / 0,003 por hora | `h5.md` |
| K8 | +0,275; EWMA + CUSUM 26/40 frente a Shewhart 15/40 | `h5.md`; `recall_tradeoff.md` |
| Recall frente a falsas alarmas | ARL0 1 000: 29/40, 0,75; ARL0 200: 34/40, 0,85, 4,08 | `recall_tradeoff.md` |
| Efecto en el tramo 2 | Δc_vh 0,12–0,14; σ₀ 0,18 (tramo 1: 0,11) | doc 7.5 |
| K9 | 16/16 [0,81–1]; 14/14 estados distintos; D 6,6–25,8 % | `h5.md`; doc 7.4 |
| Coste neto del hold | ahorra 10–39 pax·min en parada, añade 82–251 a bordo (2,5–17×) | `WP-13b-REPORT.md` WP13c §2.2; doc 7.5 |
| Regularización genérica | D 0,19–0,25 sin fallo frente a 0,17–0,26 con fallo | doc 7.5 |
| Regla de respaldo | mismo punto en 11/16; D medio 11,9 % frente a 14,3 % | doc 7.4; `WP-12-REPORT.md` |
| K10 | 0,48 s (p95) frente a 120 s | `h5.md` |
| K11 | 1 de 1 [0,21–1] | `h5.md` |
| K12 | 1,6 s | `h5.md`; `f4.md` |
| K13 | 89,9 %; 11 de 60 celdas fuera, 10 de la línea 170 | `h5.md`; doc 7.5; `f12.md` |
| K14 | 147 s frente a 162 s (−15 s) | `h5.md`; doc 7.4 |
| K15 | 15 ms (p95, 50 peticiones/s) | `h5.md` |
| K16 | 0 de 6 597 perdidos | `h5.md` |
| Ranking de la demo | S04: A 177, D 0,181 [0,129–0,236]; S08: A 197, D 0,089; no acción: A 216; recuperación 28 min (1 650 s) | `docs/design/figures/h5_dashboard.png`; doc 7.5 |
| Demo: tiempos | decisión 08:48, recuperada 09:00, 720 s, 5 pasos con hold | `runs/demo-final/results.json`; `WP-12-REPORT.md` |
| Demo: pasajero | antes 239–386 s («3 a 7 min»); durante 7–99 s («0 a 2 min», fiabilidad baja) | `runs/demo-final/results.json`; `services/passenger_info/static/passenger.js` |
| Riesgos | 15, 10 ocurridos; top: R7, R9 (9), R5, R14, R1 (6) | doc 8.3, Tables 10–11 y 79 |
| Presupuesto | 401,5 h, 2,47 PM, 1 PM = 162,5 h, 3 200 €/PM (supuesto), total 9 883 € | doc 8.4, Tables 12–13; WP13c |
| Nivel de referencia | TCQSM B: c_vh ≤ 0,30, OTP ≥ 90 % | doc 2.1 y Table 35 |
| Diseño del fog | error ≤ 15 s; marca de agua +150 s; ≥ 6 intervalos; ARL0 2 000; asimetría 1,1 y 3,3 | doc 6.4 |
| Información en tiempo real | unos 2 min menos de espera [1] | doc 2.1 |

Figuras del deck: `docs/design/figures/h5_kpis.png`, `h5_e2.png`, `h5_recall_tradeoff.png`, `h5_f12.png`;
`docs/design/generated/components.png`, `sequence_control_loop.png`; y la nueva
`docs/presentation/fig_hold_net_cost.png`.

## Lo que pidió el tribunal en H4, y dónde está

| Punto | Dónde |
|---|---|
| KPIs claros, con cómo leer la tabla | Diapositivas 8 (qué pregunta cada KPI) y 9 (figura con «How to read it»); guion de P2 |
| Validación más gráfica | Diapositivas 15–17: cuatro figuras y una nueva (coste neto del hold) |
| El porqué de los resultados, y comparaciones | 15 (efecto frente a ruido; EWMA + CUSUM frente a Shewhart y reglas), 16 (frente a no acción y a la regla de respaldo), 17 (por celda frente a intervalo único) |
| Las tripas del diseño | 12 (Ingestor y Monitor), 13 (secuencia del lazo), 14 (simulación pareada) |
| Más técnico | 12–14 y las notas de cada diapositiva |
| Demo: hora simulada en voz alta y un panel cada vez | `guion_demo.md`, tabla B: cada tramo dice la hora y nombra un panel |

## Lo que queda para los humanos

1. **Nombres:** sustituir `[P1 name]`, `[P2 name]`, `[P3 name]` en la portada y `[P2]`, `[P3]` en los relevos.
2. **Grabar la demo** según `guion_demo.md` A. Apuntar el retraso a bordo de las tres candidatas en la
   página del operador y escribirlo en los huecos ⟦X⟧ de `guion_demo.md` y `demo_en.srt`. Comprobar el
   intervalo de la consulta de antes del fallo (si no es «3 a 7 min», corregirlo en los dos ficheros).
3. **Ajustar el `.srt`** a los tiempos del montaje final.
4. **Revisar el deck en pantalla:** no se pudo previsualizar aquí (no hay navegador para el render).
   Las diapositivas más cargadas, por si algo se sale del margen: 5 (tecnologías), 6 (estado del arte),
   7 (ODS), 14 (ranking) y 19 (conclusiones).
5. **Ensayar con cronómetro** cada bloque contra la tabla de tiempos; los recuentos están hechos a 130
   palabras por minuto, y la voz real varía.
6. La figura de la diapositiva 16 es nueva: si el grupo la quiere en el documento, añadirla por el builder.
