# WP-11 — REPORT

## Hecho

F12 calibra el intervalo asimétrico con las llegadas detectadas por el Ingestor. El arnés de WP6 genera los 20 días del escenario de calibración. El ajuste valida las semillas de los manifiestos antes de leer los parquet. `make calibrate` publica el sobre con clave `current` en Kafka y comprueba la confirmación de entrega.

PassengerInfo consume la calibración y el estado de tramo retenidos, sustituye las celdas en una transacción de FogStore y consulta la estimación del próximo autobús. Sirve `GET /stops`, `GET /arrival` y la página móvil en el puerto local 8001. El arranque del stack lo incluye y el servicio escribe su latido en `service_health`.

El primer commit (`4da57de`) contiene el contrato HTTP, las decisiones de revisión y las pruebas en rojo. Las 120 pruebas previas sin Docker pasaron en ese commit. La sección 6.8 de H5 recoge la medida de E4. El desglose de las 60 celdas de evaluación y los diez días está en `experiments/reports/f12.md`.

## No hecho / en rojo (con motivo)

Todas las pruebas de aceptación e integración pasaron. La interfaz propia de Mariano sigue en su rama. La ocupación sigue en diseño (F2). La prueba de carga K15 pertenece a E5/WP12.

## Supuestos y decisiones tomadas

- La calibración lee `estimates.parquet`, `arrivals.parquet` y `manifest.json` de `runs/`. Reproducir las instantáneas de veinte días por el puente solo duplicaría los datos que ya entregó el Ingestor. El mensaje de calibración sí recorre Kafka, puente y MQTT.
- Las ejecuciones se emparejan por separado con F4 porque los identificadores y las fechas sintéticas pueden repetirse. Solo las estimaciones cumplidas aportan un error de calibración. En E4 las nunca cumplidas quedan en el denominador, fuera de la cobertura. Los intervalos se calculan para cada τ antes de tomar la mediana de su anchura.
- La selección del intervalo usa el nivel publicado más específico. El punto 1800 s comparte función con F4. Ambos extremos se recortan a cero, incluso cuando τ + q_hi es negativo. Los cuantiles usan índices enteros exactos y los límites de cobertura son inclusivos.
- Sin calibración vigente, confianza, intervalo y versión son nulos. El estado pertenece a la banda más reciente por línea, sentido y tramo, aunque cambie el indicador entre bandas. Los mensajes antiguos o duplicados no hacen retroceder la versión ni el estado.
- Dos procesos de calibración local pueden terminar en el mismo segundo. Un bloqueo en `runs/.calibration-version` serializa la publicación y reserva un segundo UTC distinto para cada versión en este checkout.
- `make experiments` escribe también el informe F12. El modo `SMOKE=1` usa las poblaciones reducidas del arnés y escribe en el directorio de smoke. Las cifras de este REPORT proceden de los 30 días completos.
- La integración usa un conjunto pequeño de la semilla 2000, un outbox SQLite temporal, configuración de lake temporal e identificadores propios. El sink no interviene en la ruta cloud→fog. Un suscriptor tardío comprueba el retenido. Una segunda calibración sustituye el horizonte anterior en la API y en FogStore.

## Cómo reproducir (un comando) y cuánto tarda

Desde la raíz, con Docker disponible y los servicios Python del stack detenidos:

```bash
make accept WP=11
```

La aceptación genera `f12.md` antes de comprobar K13 y K14. El cálculo de E4 por separado se reproduce con `uv run python -m experiments.f12_report`. Con los parquet existentes, las pruebas batch y HTTP de WP11 tardaron unos 5 s.

| Comprobación | Resultado | Tiempo de pytest |
|---|---|---:|
| `make lint test` | Ruff y mypy correctos, 129 pruebas aprobadas | 66 s |
| `make accept WP=11` | 10 pruebas aprobadas | 24 s |
| `make it` | 28 pruebas aprobadas | 27 min 28 s |

## Resultados medidos (tablas/figuras que sirven al documento)

| Medida | Resultado | Objetivo |
|---|---:|---|
| Errores de calibración cumplidos, 2000–2019 | 1 233 704 | 20 días limpios |
| Celdas publicadas | 76 | 60 completas, 12 de línea y horizonte, 4 de horizonte |
| Estimaciones evaluables, E1 3000–3009 | 616 584 | 10 días limpios |
| K13, cobertura global con intervalos por celda frente a detecciones | 89,9334 % | 88–92 %, PASS |
| K14, mediana por celda frente a mediana global | 147 s frente a 162 s | ≤ intervalo único, PASS |
| Cobertura del intervalo único frente a detecciones | 89,9016 % | Informativa |
| Cobertura por celda frente a verdad | 90,6362 % | Informativa |
| Cobertura diaria mínima y máxima frente a detecciones | 89,3795 % y 90,5896 % | Informativa |

E1 tuvo cero nunca cumplidas evaluables. Una prueba controlada comprueba los dos extremos inclusivos, la nunca cumplida como fallo y la exclusión de censuradas y horizontes fuera de rango. Los sondeos de un mismo autobús están correlacionados. El objetivo marginal de K13 se evalúa sobre las estimaciones de los diez días agrupadas. α se mantuvo en 0,10.

La publicación normal con `make calibrate` dejó retenida la versión `1796298563`. FogStore guardó sus 76 celdas. La API devolvió esa versión para S04 y línea 19, con sondeo `2026-11-16T08:04:30Z`, τ = 0 s e intervalo [0, 62] s. La página mínima también se comprobó en Chrome con un ancho de 390 px y datos controlados: selección de parada y línea, intervalo de 4 a 9 min y respuesta sin estimación.

## Filas añadidas a DEVIATIONS.md

42 (contrato público de llegada y catálogo de paradas) y 43 (publicación, persistencia, origen de calibración y población de K13).
