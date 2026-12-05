# WP-12 — REPORT

Estado a 3 de diciembre de 2026.

## Hecho

WP11 figuraba como completado y `git log main..wp-11-f12-interval` salió vacío. La rama `wp-12-validation-final` parte de `main` en `9b7dd16`. El primer commit, `2265896`, fijó la revisión 12.3 y las tres pruebas de aceptación. Las tres fallaron al ejecutarlas antes de implementar E3, el informe y la demo.

E3 evalúa la mejor candidata, el hold de respaldo y la no acción con las mismas réplicas. E5 mide los dos extremos del puente durante un corte real de Kafka. La demo publica las 76 celdas precalculadas de E4 con una versión nueva, acepta el primer candidato mediante OperatorAPI y comprueba la recuperación en FogStore y el cambio de confianza en PassengerInfo. El informe de validación reúne K1–K17. El delta de H5 incorpora las secciones 6.4, 7.2, 7.3, 7.4, D y A.1.

## No hecho / en rojo (con motivo)

Tres objetivos congelados de H4 siguen en FAIL. Los tests que comprueban su medición pasan.

| KPI | Medida | Objetivo | Explicación |
|---|---:|---:|---|
| K3 | 214/294 falsas nunca cumplidas, 72,79 % | ≤ 1 % | El límite de dos buses por parada y línea oculta buses en cola durante los bloqueos. La hora estimada de los buses visibles se desplaza y la regla de gracia sigue confirmando desapariciones transitorias. |
| K5 | 26/40 fallos detectados, 65 % | ≥ 80 % | En el tramo 2 se detectaron 4/10 bloqueos y 3/10 ralentizaciones, frente a 10/10 y 9/10 en el tramo 1. El cambio del indicador verdadero es menor en el tramo 2. |
| K6 | 45 min de mediana, 26 fallos detectados | ≤ 30 min | La primera banda puede incluir servicio normal. La señal tarda en acumular evidencia con bandas de 15 min y límites calibrados para pocas falsas alarmas. |

La aceptación de E3 permitió tres casos por severidad de `breakdown` al alcanzar la semilla 3239. Una sola decisión elegible limita la precisión de K11. Se conservaron los umbrales, el detector, el ActionPlanner y los parámetros operativos.

## Supuestos y decisiones tomadas

- **Población de E3.** Se usa el inicio real del fallo de `faults.parquet`, la apertura de la alerta y la primera petición al alcanzar `action_required`. El tiempo de evento de la petición identifica la banda. Su estado corresponde al watermark que permite cerrarla. El batch incluye una cola hasta las 09:30 para que los fallos que empiezan en ruta y la última banda admisible tengan observación completa. El emparejamiento sigue limitado a 60 min.
- **Inferencia.** D es uno menos la razón de las medias de A. Cada IC de D remuestrea índices de réplica comunes. La fracción K9 lleva un intervalo Wilson nominal. La tabla por escenario conserva los D e IC individuales. El IC de K8 remuestrea los resultados emparejados de ambos detectores por semilla. Los de K2 y K12–K14 remuestrean días. K15 describe las peticiones de una ejecución. K16 es un censo del corte y carece de IC de muestreo.
- **E5.** La semilla 3300 no produjo la apertura emparejada. Se eligió 3301 antes de arrancar la infraestructura. El test empieza con el control global de procesos vivos, una base de FogStore limpia, nuevos volúmenes del compose local y outbox y lake limpios. El observador MQTT confirma su suscripción antes del mundo. El lector final de Kafka consume hasta los offsets altos, con plazo. Se cuentan IDs distintos y duplicados por separado.
- **Decisión durante el corte.** OperatorAPI permite una decisión por alerta. Se aceptó el rank 1 del respaldo. Tras el reinicio llegó también la recomendación de nube para la misma alerta ya decidida. La segunda recomendación no es otra unidad del denominador de K11. Un fin de horizonte posterior al fin del mundo se contabiliza como censura.
- **Semilla de presentación.** `scripts/wp12_demo_seed.py` examinó 1–32 en orden. La primera que cumplió los tres criterios fue la 32. A igualdad de semilla y momento de decisión, la primera banda recuperada empezó a las 09:00 con el hold en S04 y a las 09:15 sin acción. La evidencia de validación sobre la población operativa procede de E3.
- **Pausa.** SimPy `env.sync()` actualiza el origen de reloj de pared. Al reanudar se ancla también el origen simulado al paso actual. La decisión que libera la pausa corresponde a la misma alerta. El mundo registra duración y motivo incluso al agotar los 300 s. El modo manual guarda su traza separada de la pasada automática.

## Cómo reproducir (un comando) y cuánto tarda

Desde la raíz del checkout, con Docker y WSL, la validación completa se ejecuta en este orden para que las pruebas no compitan por el broker compartido.

```bash
make lint test && make it && make it-resilience && make experiments && make demo-final && make accept WP=12
```

| Comprobación | Resultado | Tiempo orientativo en este host |
|---|---|---:|
| `make lint test` | Ruff, mypy y 132 pruebas sin Docker aprobadas | 77 s de pytest |
| `make it` | 30 aprobadas | 32 min 13 s |
| `make it-resilience` | Corte completo, respaldo, carga y drenaje verificados | ~5 min |
| `make experiments` | H5 completo, cuatro experimentos batch y lectura del JSON de E5 | ~70 s con cachés |
| `make demo-final` | Cadena completa, confianza y recuperación verificadas | ~4 min |
| `make accept WP=12` | 5 aprobadas, incluidas las demos manual y automática | 8 min 44 s |

`make experiments SMOKE=1` utiliza la muestra reducida. Sin `runs/e5/results.json`, H5 indica «not measured» y el motivo en las filas de E5. `DEMO_MANUAL=1 make demo-final` espera al operador. Para reproducir la elección de semilla se usa `uv run python -m scripts.wp12_demo_seed`.

## Resultados medidos (tablas/figuras que sirven al documento)

| E3 · fallo | Severidad | Semillas recorridas | Abrieron | n | Semillas evaluadas |
|---|---|---|---:|---:|---|
| dispatch_delay | Media | 3200–3217 (18) | 5 | 5 | 3205, 3208, 3210, 3215, 3217 |
| dispatch_delay | Alta | 3200–3214 (15) | 5 | 5 | 3205, 3208, 3210, 3213, 3214 |
| breakdown | Media | 3200–3239 (40) | 3 | 3 | 3210, 3212, 3223 |
| breakdown | Alta | 3200–3239 (40) | 3 | 3 | 3210, 3212, 3223 |

K9 fue 16/16 con R = 30. Como dato informativo, cumplen **14/14 estados distintos** (IC Wilson del 95 % [0,78469, 1], n = 14).

En `breakdown`, las filas media y alta de la semilla 3210 comparten estado, A, D e IC (A del rank 1 = 171,58 pax·min). Lo mismo ocurre dentro de la semilla 3212 (168,78 pax·min). Ambas alertas se abren a las 08:30 de Madrid, antes de terminar la avería media de 1800 s. El ActionPlanner recibe las posiciones observadas de los buses y carece del tipo de fallo y de su duración restante. En 3223 la alerta se abre a las 08:45, después del final de la avería media, y los estados ya difieren. El K9 por escenario cuenta dos veces cada uno de los dos estados repetidos.

D del rank 1 varió entre 6,58 % y 25,83 %. El respaldo coincidió con el rank 1 en 11/16 escenarios. La media descriptiva de D fue 14,29 % para el rank 1 y 11,91 % para el respaldo. Los controles limpios de WP8 mostraron que el hold también regulariza el corredor sin fallo. K10 dio 0,484 s de p95 frente al presupuesto de 120 s.

| E5 · semilla 3301, 07:00–11:00, velocidad 60× | Medida final |
|---|---:|
| Parada de Kafka / tiempo confirmado hasta iniciar el reinicio | 07:50 Madrid / 120,01 s de reloj |
| Filas de band_status antes y al final del corte | 15 → 55 |
| Recomendaciones de respaldo de la alerta durante el corte | 1 |
| Outbox tras el drenaje / producer_restarts del latido | 0 / 0 |
| K1 · estimaciones registradas / emitidas | 15 437 / 15 437 |
| K11 · decisiones verificadas / elegibles / censuradas | 1 / 1 / 0 |
| K15 · p95 desde la hora programada / respuestas HTTP 200 | 15,12 ms / 3000 de 3000 |
| K16 · IDs en MQTT / distintos en Kafka / perdidos / duplicados | 6597 / 6597 / 0 / 0 |

La demo automática aplicó el hold en cinco pasos de buses por S04. La decisión llegó a las 08:48 y la recuperación se fechó a las 09:00, 720 s después. La primera banda completa pone ese suelo a `recovery_time_s`. La confirmación llegó tras la segunda banda consecutiva dentro de rango. Para S04 y línea 19, la consulta pasó de confianza normal a baja. La demo manual registró 20,03 s de pausa con causa `decision`. El observador independiente comprobó la ausencia de sondeos durante la pausa y el ritmo al reanudar. La demo automática registró 0 s.

**Comparación con el H4 entregado.** En `EMTRA_H4.docx`, la Tabla 56 fija preguntas y objetivos. Las medidas están en la Tabla 57. K1–K8 y K17 coinciden en valor, n y veredicto con la precisión publicada. K2 y K8 incorporan ahora IC por remuestreo. El DOCX y `h4_sections.md` permanecen en la versión entregada. El detalle de K1–K17, los IC y las tres alternativas de E3 están en `experiments/reports/h5.md`.

## Filas añadidas a DEVIATIONS.md

44, población condicional de E3 y bloques de semillas de E3/E5. 45, ventana y corte de E5, con censura explícita de K11. 46, elección de semilla de la demo, publicación de E4 precalculada y pausa manual.
