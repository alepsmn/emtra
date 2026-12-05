"""E3 paired action evaluation and trigger-only sampling shared with E5 and the demo."""

import argparse
import hashlib
import json
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import TIMEOUT_MAX

import numpy as np
from pydantic import BaseModel

from emtra_common.config import load_data_split, load_model
from emtra_common.corridor import load_corridor, service_datetime
from emtra_common.rng import rng
from experiments.kpis import _alerts, _faults, wilson
from experiments.matching import match
from experiments.report import load_kpi_config
from experiments.runner import RUNS_ROOT, SCENARIOS
from services.ingestor.batch import run_batch as ingest
from services.reliability_monitor.baseline import BASELINE_PATH
from services.reliability_monitor.batch import load_requests
from services.reliability_monitor.batch import run_batch as monitor
from services.reliability_monitor.core.recommend import RequestEvent, fallback_recommendation
from sim.evaluator import evaluate, load_planner_config, make_pool
from sim.run import run_sim


class Scenario(BaseModel):
    line_id: str
    direction_id: int
    t0: str
    fault_types: list[str]
    severities: list[str]
    per_cell: int
    replications: int
    smoke_replications: int
    batch_end: str

    def fault(self, kind: str, severity: str) -> dict:
        return dict(type=kind, severity=severity, t0=self.t0, line_id=self.line_id)


def scenario() -> Scenario:
    return load_model(SCENARIOS / "e3_damping.yaml", Scenario)


def matched_request(directory: Path) -> RequestEvent | None:
    params = load_kpi_config().params
    (fault, _), = _faults(directory)
    window = timedelta(seconds=params.match_window_s)
    openings = {}
    for event in load_requests(directory):
        openings.setdefault(str(event.request.alert_id), event)
    alerts, _ = _alerts(directory)
    eligible = [a for a in alerts if a.alert_id in openings
                and fault.t0 <= openings[a.alert_id].event_time <= fault.t0 + window]
    pairs = match([fault], eligible, window, params.segment_tolerance).pairs
    return openings.get(pairs.get(fault.fault_id))


def screen(directory: Path, seed: int, fault: dict, start: str | None = None,
           end: str | None = None) -> RequestEvent | None:
    corridor = load_corridor()
    begin = service_datetime(corridor, start or corridor.service_window[0])
    stop = service_datetime(corridor, end or scenario().batch_end)
    run_sim(seed, directory, (stop - begin).total_seconds() / 3600, [fault], start=begin)
    ingest(directory)
    monitor(directory, BASELINE_PATH)
    return matched_request(directory)


def measure(event: RequestEvent, pool, replications: int) -> dict:
    # Complete R even on a slow host. K10 compares the measured duration to the target.
    ev = evaluate(event.request, event.event_time, pool=pool, replications=replications,
                  budget_s=TIMEOUT_MAX / 2)
    if ev.recommendation is None or ev.replications != replications:
        raise RuntimeError(f"Incomplete paired evaluation: {ev.replications}/{replications}")
    ranked = ev.recommendation.candidates
    rule = fallback_recommendation(event.request, event.event_time).candidates[0]
    outcomes = {"best": ranked[0], "no_action": next(c for c in ranked if c.action == "no_action"),
                "fallback": next(c for c in ranked if (c.action, c.params)
                                 == (rule.action, rule.params))}
    state_json = event.request.state.model_dump_json()
    return {"alert_id": str(event.request.alert_id), "opened": event.event_time.isoformat(),
            "state_sha256": hashlib.sha256(state_json.encode()).hexdigest(),
            "as_of": event.request.state.as_of.isoformat(), "replications": ev.replications,
            "runtime_s": ev.recommendation.runtime_s,
            "outcomes": {name: c.model_dump(mode="json") for name, c in outcomes.items()}}


def percentile_result(values: list[float], name: str) -> dict:
    p = load_kpi_config().params
    x = np.asarray(values)
    if not len(x):
        return {"value": None, "ci": None, "n": 0}
    samples = rng(p.bootstrap_seed, "wp12.p95", name).choice(
        x, size=(p.bootstrap_resamples, len(x)))
    ci = np.quantile(np.quantile(samples, .95, axis=1), [(1-p.confidence)/2, (1+p.confidence)/2])
    return {"value": float(np.quantile(x, .95)), "ci": ci.tolist(), "n": len(x)}


def run_e3(root: Path = RUNS_ROOT, smoke: bool = False) -> dict:
    sc = scenario()
    split = load_data_split().e3
    rows, population = [], []
    dest = root / ("e3-smoke" if smoke else "e3")
    dest.mkdir(parents=True, exist_ok=True)
    with make_pool(load_planner_config().workers) as pool, TemporaryDirectory() as tmp:
        for kind in sc.fault_types[:1] if smoke else sc.fault_types:
            for severity in sc.severities:
                hits = []
                for seed in range(split.first, split.last + 1):
                    event = screen(Path(tmp), seed, sc.fault(kind, severity))
                    if event:
                        hits.append(seed)
                        rows.append({"kind": kind, "severity": severity, "seed": seed,
                                     **measure(event, pool, sc.smoke_replications if smoke
                                               else sc.replications)})
                    if len(hits) == (1 if smoke else sc.per_cell):
                        break
                population.append({"kind": kind, "severity": severity, "first": split.first,
                                   "last": seed, "opened": hits, "n": len(hits)})
                print(population[-1], flush=True)
    wins = sum((r["outcomes"]["best"]["damping_ci95"] or [0])[0] > 0 for r in rows)
    n = len(rows)
    result = {"population": population, "scenarios": rows,
              "K9": {"value": wins/n if n else None, "n": n,
                     "ci": wilson(wins, n, load_kpi_config().params.confidence)},
              "K10": percentile_result([r["runtime_s"] for r in rows], "K10")}
    (dest / "results.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    run_e3(smoke=parser.parse_args().smoke)
