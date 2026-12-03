# WP10 — Precisión de las estimaciones publicadas (F4)

**Hito:** H5 · **Depende de:** WP3 (pandas), WP7 (dbt)

## Objetivo
Medir el error de `time_left_s` por línea, grupo de banda y banda de horizonte, con dos implementaciones independientes que deben coincidir, y validar la medida contra la verdad del simulador.

## Definiciones (sección 3.4 del H3)
- Estimación k: `(polled_at, stop_id, line_id, bus_id, tau_s = time_left_s)`; llegada anunciada `polled_at + tau_s`.
- Emparejamiento: primera llegada derivada del mismo `(stop_id, line_id, bus_id)` con `polled_at ≤ arrival_time ≤ polled_at + tau_s + 1800 s`. Sin pareja → **nunca cumplida**.
- `e_k = arrival_time − (polled_at + tau_s)` en segundos (positivo = llegó tarde).
- Bandas de horizonte por `tau_s`: [0,180), [180,360), [360,720), [720,1800]; > 1800 se excluye.
- Dentro de tolerancia (Tabla 14 del H3):

| Horizonte | Adelanto máx. | Retraso máx. |
|---|---|---|
| 0–3 min | 60 s | 60 s |
| 3–6 min | 90 s | 120 s |
| 6–12 min | 150 s | 210 s |
| 12–30 min | 240 s | 360 s |

- Métricas por celda: `n`, `mae_s`, `median_signed_error_s`, `share_within_tolerance`, `share_never_fulfilled`. RMSE y MAPE no.

## Implementaciones
1. **Referencia pandas** `analytics/f4.py`: `estimate_outcomes(estimates_df, arrivals_df) -> df` y `f4_metrics(outcomes_df, by=[...]) -> df`. Funciones puras. Trabaja sobre `runs/<run_id>/estimates.parquet` + `arrivals.parquet` (o `truth_arrivals.parquet`).
2. **dbt** `cloud/dbt/models/`: `int_estimate_outcomes` (desde `stg_snapshots` y `stg_arrivals`), `mart_f4_accuracy` (por día, línea, grupo de banda, banda de horizonte). Tests `not_null`, `accepted_values(horizon_band)`, `share_within_tolerance` entre 0 y 1.

## Aceptación (`tests/acceptance/wp10/`)
```python
def test_pairing_rules_unit():      # 6 casos a mano: tarde, temprano, nunca cumplida, mismo bus_id reutilizado más tarde, tau > 1800 excluida, límite exacto de tolerancia
def test_f4_vs_truth():             # 3 h de corredor: |MAE con llegadas derivadas - MAE con truth_arrivals| <= 5 s por banda de horizonte   (K12)
def test_dbt_matches_reference():   # integración: 1 h de mundo pasada por puente + sink + dbt -> |mae_dbt - mae_py| < 0,5 s y shares iguales a 1e-6, por celda
```

## Entregable para el documento
`experiments/reports/f4.md`: tabla por banda de horizonte y grupo de banda de la línea 19 y figura MAE vs horizonte, sobre los días de E1. Se añade K12 a `experiments/kpis.py`.

## 10.1 Añadidos de revisión

1. **Censura por la derecha.** En `e1_clean_3000`, las 182 estimaciones sin pareja entre 63 098 tienen el fin de ventana posterior al fin de los datos. Tanto pandas como dbt toman `observed_until = max(polled_at)` de las filas de entrada antes de filtrar horizontes. Solo es evaluable una estimación cuya ventana completa termina en o antes de ese instante, incluso si ya tiene llegada. Las demás se cuentan en `n_censored` por celda y se excluyen de todas las métricas. El séptimo caso de aceptación comprueba esta distinción.
2. **Poblaciones y límites.** `n` cuenta evaluables. La cuota de nunca cumplidas se divide por `n`. MAE, mediana firmada y cuota en tolerancia solo usan las cumplidas. Ambos límites de tolerancia son inclusivos. Los horizontes son [0,180), [180,360), [360,720) y [720,1800] segundos. Los mayores de 1800 se excluyen y cuentan aparte. Día de servicio y grupo se asignan por el sondeo en hora de Madrid, con el calendario y las bandas de `emtra_common`. Las horas en SQL deben proceder de `bands.yaml` o contrastarse con él en un test. Una nunca cumplida de F4 es una estimación evaluable sin pareja. El fichero `never_fulfilled.parquet` del Ingestor cuenta desapariciones de vehículos y no se usa en F4.
3. **Paridad sobre la misma entrada.** Tras ejecutar dbt, pandas lee de DuckDB las filas deduplicadas de `stg_snapshots` y `stg_arrivals`. Se comparan las celdas completas. La hora de mundo atraviesa puente y sink con outbox y lake temporales, Kafka limpio e identificadores propios, siguiendo los helpers de WP7.
4. **Informe.** En E1 se usan las diez ejecuciones `e1_clean_3000` a `3009`, generando las que falten con el arnés de WP6. Se entregan la tabla de la línea 19 por horizonte y grupo, la figura MAE frente a horizonte y K12 por horizonte con PASS/FAIL contra ≤ 5 s. K12 se incorpora a `experiments/kpis.py`. Se muestran por separado la cuota de nunca cumplidas y el número de censuradas en los días limpios de E1 y en las 92 ejecuciones con fallo definidas en `experiments/scenarios/e2_detection.yaml`, agrupadas por tipo y severidad. Se usan los identificadores que genera el arnés de WP6 y se genera con él cualquier ejecución definida que falte. E1 y E2 son de validación. Los incumplimientos se publican sin ajustar parámetros, Ingestor ni umbral.
