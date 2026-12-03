"""Pick the first presentation seed satisfying the prespecified paired recovery criteria."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from contracts.payloads import BandStatus
from emtra_common.corridor import load_corridor
from experiments import live
from experiments.e3 import matched_request
from experiments.runner import RUNS_ROOT
from services.action_planner.recovery import tracker_from_config
from services.ingestor.batch import run_batch as ingest
from services.operator_api.core import make_decision
from services.reliability_monitor.baseline import BASELINE_PATH
from services.reliability_monitor.batch import run_batch as monitor
from sim.engine import Engine
from sim.evaluator import evaluate, load_planner_config, make_pool
from sim.faults import load_faults
from sim.params import load_sim_config
from sim.run import run_sim, write_run
from sim.world import WorldControl, load_world_config


def recovery(directory, event, decision):
    tracker = tracker_from_config()
    tracker.on_request(event.request)
    tracker.on_decision(decision)
    frame = pd.read_parquet(directory / "band_status.parquet").astype(object)
    for row in frame.where(frame.notna(), None).to_dict("records"):
        if result := tracker.on_status(BandStatus.model_validate(row)):
            return result[0].recovery.recovered_at
    return None


def pair(seed, root, pool):
    cfg = live.config()
    start = live.local(cfg.start)
    faults = load_faults(cfg.faults)
    clean = run_sim(seed, root / "no-action", cfg.demo_hours, faults, start=start)
    ingest(clean)
    monitor(clean, BASELINE_PATH)
    event = matched_request(clean)
    if event is None:
        return None
    ranking = evaluate(event.request, event.event_time, pool=pool).recommendation
    if ranking is None:
        raise RuntimeError("Incomplete demo seed evaluation")
    decision = make_decision(ranking, 1, "demo-selection", event.request.state.as_of)
    if decision.action != "hold":
        return None
    ctl = WorldControl(load_world_config(), start)
    engine = Engine(load_corridor(), load_sim_config(), seed, policy=ctl,
                    start=start, horizon_s=cfg.demo_hours * 3600, faults=faults)
    engine.env.process(ctl.run(engine.env))
    ctl.on_decision(decision)  # WorldControl installs only when decided_at is reached.
    engine.run()
    held = write_run(engine, root / "hold", "batch", faults)
    ingest(held)
    monitor(held, BASELINE_PATH)
    with_hold = recovery(held, event, decision)
    if with_hold is None:
        return None
    without = recovery(clean, event, decision)
    return {"seed": seed, "alert_id": str(event.request.alert_id),
            "segment_id": event.request.segment_id, "line_id": event.request.line_id,
            "decided_at": decision.decided_at, "rank1": decision.params,
            "with_hold": with_hold, "without_hold": without,
            "separates": without is None or without - with_hold >= tracker_from_config().band}


def main():
    first = None
    with TemporaryDirectory() as tmp, make_pool(load_planner_config().workers) as pool:
        for seed in range(1, 100):
            row = pair(seed, Path(tmp), pool)
            print(seed, row, flush=True)
            if row:
                first = first or row
                if row["separates"]:
                    first = row
                    break
    if first is None:
        raise RuntimeError("No demo seed has a verified rank-one recovery")
    out = RUNS_ROOT / "demo-final"
    out.mkdir(parents=True, exist_ok=True)
    live.write_result(out / "selection.json", {**first, "last_screened": seed})
    print(json.dumps(first, default=str))


if __name__ == "__main__":
    main()
