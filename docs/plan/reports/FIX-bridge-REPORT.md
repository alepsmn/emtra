# FIX-bridge — REPORT

## Hecho

`Sender` descarta el productor idempotente tras un error fatal, registra el motivo y cuenta el reemplazo en `service_health.metrics.producer_restarts`. Guarda las confirmaciones recibidas, pone a cero `handed_upto` e `in_flight` y reanuda el envío desde la primera fila pendiente.

`make it` y `make demo-v1` comprueban los procesos de Python antes de tocar el stack. Si encuentran un módulo `services.*` o `sim.world`, imprimen su PID y directorio y terminan.

## No hecho / en rojo (con motivo)

Con un volumen Kafka nuevo se observó `Coordinator load in progress` al solicitar el PID. El reintento tuvo éxito. El error fatal de WP9 no se reprodujo. La regresión se cubre con un productor inyectado que falla en `produce`, `poll`, `flush` o `error_cb`.

## Supuestos y decisiones tomadas

La entrega sigue siendo al menos una vez. Si Kafka escribió un mensaje y se perdió su confirmación, el outbox lo reenvía. El sink conserva los duplicados en crudo y staging deduplica por `msg_id`.

## Cómo reproducir (un comando) y cuánto tarda

`make lint test && make it` desde WSL con Docker disponible y sin servicios EMTRA ni mundos vivos. Unos 28 min en esta máquina.

## Resultados medidos (tablas/figuras que sirven al documento)

- `make lint test`: Ruff y mypy pasaron, 117 pruebas aprobadas. `make it`: 26 pruebas aprobadas en 26 min 20 s, incluido el lazo cerrado de WP9.
- En los cuatro casos unitarios, una de las cuatro filas estaba confirmada al reiniciar. Solo se reenviaron las otras tres. Cada fila se marcó una vez, después de su confirmación.
- Arranque en frío con 2.000 filas pendientes. A los 3,9 s desde el inicio de la recreación de Kafka, el puente seguía vivo y quedaban 0 pendientes. Kafka contenía los 2.000 identificadores en orden por clave, con 0 duplicados y 0 reinicios del productor.
- En la integración de WP7, Kafka estuvo parado 30,3 s y el outbox alcanzó 1.725 pendientes. Se vació 4,4 s después de arrancar Kafka. Llegaron los 2.000 identificadores en orden por clave.
- Con dos procesos de prueba en otro directorio, ambos objetivos mostraron los dos PID y su directorio, salieron con código 2 y dejaron vivos ambos procesos.

## Filas añadidas a DEVIATIONS.md

Ninguna. Se usa el campo JSON de métricas del latido. Los contratos siguen vigentes.
