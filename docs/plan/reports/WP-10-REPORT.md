# WP-10 — REPORT

## Hecho

F4 empareja estimaciones y llegadas en pandas (`analytics/f4.py`) y en DuckDB/dbt (`int_estimate_outcomes`, `mart_f4_accuracy`). La clave es parada, línea y bus. El primer commit, `588a522`, contiene la sección 10.1 del spec, la desviación 41 y los tres tests de aceptación. Los tres fallaban por la ausencia de F4. En la rama de partida WP9 estaba marcado y `git log main..fix-bridge-fatal` estaba vacío.

K12 está registrado en `experiments/kpis.py` y `config/kpis.yaml`. El informe reproducible contiene las 20 celdas de la línea 19, su figura, K12 por horizonte y tablas separadas de E1 y E2. La sección 6.8 de H5 recoge el resultado.

## No hecho / en rojo (con motivo)

Aceptación e integración completas en verde. Los cuatro horizontes cumplen K12. La revisión humana y el merge corresponden al flujo posterior al WP.

## Supuestos y decisiones tomadas

- Cada ejecución batch se empareja por separado antes de agruparla. Las réplicas pueden compartir fecha y bus. El corte es el máximo `polled_at` de las estimaciones de entrada, incluidos los horizontes excluidos. Un sondeo sin estimaciones no crea filas en `estimates.parquet` ni en `stg_snapshots`.
- El grupo y la fecha local corresponden al sondeo. Con la ventana de servicio 06:00–24:00, el día de servicio es la fecha en la zona de `bands.yaml`. `service_datetime` convierte una hora de ese día a UTC y sirve para construir los sondeos de la prueba manual. En el sentido inverso, pandas convierte cada sondeo a la zona configurada y usa `band_group`. dbt lee grupos, zona, horizontes y tolerancias desde los YAML en tiempo de compilación.
- La función compartida `horizon_band` de WP1 tiene un test vinculante que excluye 1800 s. F4 incluye ese único extremo según la sección 10.1. `int_estimate_outcomes` conserva una fila `excluded` por estimación fuera de rango. El informe cuenta esas filas antes de agrupar las celdas.
- `n` cuenta evaluables. Una celda que solo tiene censura conserva `n = 0`, su `n_censored` y métricas indefinidas. Cada MAE de K12 usa todas las cumplidas de su propia fuente. El valor escalar del arnés es el máximo de las cuatro diferencias absolutas. Los cuatro pares de MAE y sus denominadores quedan en el detalle.
- La población de E2 sale de `expand(load_scenario(...))` de WP6 sobre `experiments/scenarios/e2_detection.yaml`. Las 92 ejecuciones con fallo estaban disponibles. Los 24 directorios anteriores a la definición por tramo se conservan en `runs/` y quedan fuera del cálculo. El test de regresión reproduce la sustitución de un identificador con sufijo por el antiguo y comprueba la generación de la ejecución que falta y la inclusión exacta de cada identificador. Las semillas de validación solo se usaron para medir.
- En integración se reproduce una hora del mundo batch a través del núcleo del Ingestor y se publican sus snapshots y llegadas por MQTT. Puente, sink, Kafka y dbt son reales. El test usa outbox, lake y DuckDB temporales, limpia Kafka y usa los identificadores `pub-wp10`, `bridge-wp10` y `sink-wp10`. Ambas implementaciones leen las mismas filas de staging.
- dbt añade exclusivamente los dos modelos del spec. La macro auxiliar lee la configuración compartida y el test SQL comprueba el intervalo de la cuota en tolerancia.

## Cómo reproducir (un comando) y cuánto tarda

Desde la raíz del repositorio, con Docker disponible:

```bash
make accept WP=10 && uv run python -m experiments.f4_report
```

El informe y la figura tardaron 9 s con las entradas existentes. Si faltan los datos de una ejecución definida de E1 o E2, el generador los obtiene con el arnés de WP6.

| Comprobación completa | Resultado | Tiempo |
|---|---|---:|
| `make lint test` | ruff y mypy correctos, 120 pruebas superadas | 59 s de pytest |
| `make accept WP=10` | 4 pruebas superadas | 67 s |
| `make it` (antes de esta revisión) | 27 pruebas de integración superadas | 27 min 6 s |

## Resultados medidos (tablas/figuras que sirven al documento)

| Horizonte (min) | K12 en 3 h (s) | K12 en E1 completo (s) | Objetivo ≤ 5 s |
|---|---:|---:|---|
| 0–3 | 2,118 | 1,569 | PASS |
| 3–6 | 1,175 | 0,912 | PASS |
| 6–12 | 1,044 | 0,567 | PASS |
| 12–30 | 1,570 | 0,329 | PASS |

Paridad en la hora del corredor: 2896 estimaciones, 134 llegadas, 12 celdas. Hubo 1033 estimaciones evaluables y 1863 censuradas. Los recuentos coincidieron y la diferencia máxima en MAE, mediana y ambas cuotas fue cero. En una comprobación adicional, los dos modelos sobre las mismas entradas de `e2_blocked_segment_high_3030_s1` coincidieron en las 60 celdas (tolerancia numérica de 1e-10). Esa ejecución incluye 171 nunca cumplidas. Con un lake vacío dbt construyó un mart de cero filas.

En `e1_clean_3000`, 61 596 de 63 098 fueron evaluables. De las 1502 censuradas, 1320 ya tenían una llegada dentro de la ventana y 182 seguían sin pareja. En E1 completo hubo 616 584 evaluables, todas cumplidas, y 15 632 censuradas. En E2 el máximo por tipo y severidad fue el bloqueo de tramo alto: 1474 nunca cumplidas de 1 236 908 evaluables (0,119 %), con 30 824 censuradas en las 20 ejecuciones de ese grupo.

[Tablas completas y figura de la línea 19](../../../experiments/reports/f4.md) · [Figura MAE por horizonte](../../../experiments/reports/f4_mae.png) · [Delta del documento H5](../../design/h5_sections.md).

## Filas añadidas a DEVIATIONS.md

41. Censura al final del registro. Una ventana incompleta queda fuera de las métricas y se contabiliza por separado en pandas y dbt.
