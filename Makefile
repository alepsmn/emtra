.PHONY: check-live-processes setup lint test it accept up down demo-v1 baseline experiments demo-final dbt calibrate it-resilience docs

COMPOSE = docker compose -f infra/docker-compose.yml

setup:
	uv sync

lint:
	uv run ruff check .
	uv run mypy contracts emtra_common

# unit tests only (no Docker); also runs the acceptance tests that need none
test:
	uv run pytest tests/unit tests/acceptance -q -m "not integration"

check-live-processes:
	@python3 scripts/check_live_processes.py

it: check-live-processes
	$(COMPOSE) up -d --wait --wait-timeout 90
	uv run pytest tests -q -m integration

# usage: make accept WP=03
accept:
	@test -n "$(WP)" || { echo "usage: make accept WP=03"; exit 2; }
	uv run pytest tests/acceptance/wp$(WP) -q

up:
	$(COMPOSE) up -d --wait --wait-timeout 90
	uv run python -m emtra_common.reference load
	uv run python -m infra.kafka.create_topics
	scripts/demo_v1.sh cloud

down:
	scripts/demo_v1.sh stop
	$(COMPOSE) down

demo-v1: check-live-processes
	scripts/demo_v1.sh

# ingestor grace, detector baseline, its residuals (+ hash) and the tuned L, h, z_max: always
# together (~1.5 min)
baseline:
	uv run python -m services.ingestor.tune_grace
	uv run python -m services.reliability_monitor.baseline
	uv run python -m services.reliability_monitor.tune_detectors

# usage: make experiments [SMOKE=1]
experiments:
	uv run python -m experiments $(if $(SMOKE),--smoke)

demo-final: check-live-processes
	scripts/demo_final.sh

dbt:
	mkdir -p data
	uv run dbt build --project-dir cloud/dbt --profiles-dir cloud/dbt

calibrate:
	uv run python -m analytics.calibrate $(if $(RUNS),--runs $(RUNS)) $(if $(PRECOMPUTED),--precomputed $(PRECOMPUTED))

it-resilience: check-live-processes
	uv run python -m experiments.e5

# generated material for the document (WP13); PlantUML runs in a pinned container
docs:
	uv run python scripts/make_docs.py
