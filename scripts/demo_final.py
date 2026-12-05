"""Run the selected presentation world and verify the passenger and decision paths."""

import json
import os
import subprocess
import time

import httpx
import pandas as pd

from emtra_common.config import CONFIG_DIR
from emtra_common.corridor import load_corridor
from emtra_common.db import connect
from experiments import live
from experiments.runner import RUNS_ROOT
from scripts.demo_v1_check import load_demo, settle
from sim.faults import load_faults


def passenger(client, pair):
    response = client.get(live.api(passenger=True) + "/arrival", params=pair)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    row = response.json()
    return row if row["interval_s"] is not None else None


def verify(out, selection, events, before, during, pair):
    aid = selection["alert_id"]
    pauses = json.loads((out / "world/pauses.json").read_text())
    print(f"World pauses: {pauses}", flush=True)
    with connect() as db:
        timeline = db.execute(
            "SELECT recommendation_id, decision_id, choice, action, recovery_status, "
            "recovered_at, recovery_time_s, decided_at, fallback FROM v_alert_timeline "
            "WHERE alert_id=%s "
            "AND decision_id IS NOT NULL", (aid,)).fetchall()
    if len(timeline) != 1:
        raise RuntimeError(f"Expected one decision in FogStore for {aid}: {timeline}")
    rid, did, choice, action, status, recovered_at, delay, decided_at, fallback = timeline[0]
    cycle = {e["schema_name"] for _, e in events if e["correlation_id"] == aid
             and e["payload"].get("alert_id") == aid
             and e["payload"].get("decision_id", str(did)) == str(did)
             and e["payload"].get("recommendation_id", str(rid)) == str(rid)}
    truth = pd.read_parquet(out / "world/truth_arrivals.parquet")
    decision = next((e["payload"] for _, e in events if e["schema_name"] == "emtra.decision"
                     and e["payload"]["decision_id"] == str(did)), {})
    holds = truth[(truth.line_id == pair["line_id"]) & (truth.hold_s > 0)
                  & (truth.stop_id == decision.get("params", {}).get("stop_id"))
                  & (truth.departure_time >= decided_at)]
    opened = any(e["schema_name"] == "emtra.alert" and e["correlation_id"] == aid
                 and e["payload"]["state"] == "open" and e["payload"]["level"] == "action_required"
                 for _, e in events)
    result = {"seed": selection["seed"], "alert_id": aid, "recommendation_id": rid,
              "decision_id": did, "decided_at": decided_at, "fallback": fallback,
              "choice": choice, "action": action, "holds": len(holds),
              "cycle": sorted(cycle), "recovery": status, "recovered_at": recovered_at,
              "recovery_time_s": delay, "pair": pair, "before": before, "during": during, **pauses}
    live.write_result(out / "results.json", result)
    print(json.dumps(result, default=str), flush=True)
    required = {"emtra.alert", "emtra.recommendation_request", "emtra.recommendation",
                "emtra.decision", "emtra.recovery"}
    if (cycle != required or str(choice) != "1" or not opened or fallback
            or action != "hold" or holds.empty
            or status != "recovered" or not before or before["low_confidence"]
            or not during or not during["low_confidence"]):
        raise RuntimeError("Demo checks failed; see results.json")


def main():
    cfg = live.config()
    sc = json.loads((CONFIG_DIR / "demo/final_selection.json").read_text())
    manual = os.environ.get("DEMO_MANUAL") == "1"
    out = RUNS_ROOT / "demo-final"
    if manual:
        out = out / "manual"
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").unlink(missing_ok=True)
    fault, = load_faults(cfg.faults)
    segment = next(s for s in load_corridor().segments if s.segment_id == sc["segment_id"])
    pair = {"line_id": sc["line_id"], "stop_id": segment.stop_ids[len(segment.stop_ids)//2]}
    with live.stack(out), live.Observer("demo") as witness, httpx.Client() as client:
        subprocess.run(["make", "calibrate", f"PRECOMPUTED={CONFIG_DIR / 'demo/e4_cells.json'}"],
                       check=True)
        live.wait_for(lambda: live.scalar("SELECT count(*) FROM calibration_cells") == 76,
                      cfg.drain_timeout_s, "E4 calibration delivery")
        aid = sc["alert_id"]
        print(f"Dashboard: {load_demo().dashboard_url}\nDecision: {live.api()}/ui/alerts/{aid}",
              flush=True)
        before = during = decision = None
        with live.world(out, sc["seed"], cfg.demo_hours, "--pause" if manual else "--no-pause"
                        ) as world:
            while world.poll() is None:
                mark, events = witness.snapshot()
                if not before and mark and mark < live.local(fault.t0):
                    sample = passenger(client, pair)
                    if sample and not sample["low_confidence"]:
                        before = sample
                recent = [e for _, e in events if e["payload"]["alert_id"] == aid]
                active = next((e["payload"]["state"] == "open" for e in reversed(recent)
                               if e["schema_name"] == "emtra.alert"), False)
                if active and not during:
                    sample = passenger(client, pair)
                    if sample and sample["low_confidence"]:
                        during = sample
                if not manual and not decision:
                    for e in reversed(recent):
                        if e["schema_name"] == "emtra.recommendation":
                            decision = live.decide(client, e["payload"], "demo-final")
                            break
                time.sleep(.15)
            if world.returncode:
                raise RuntimeError(f"World failed: {world.returncode}")
        settle(load_demo())
        verify(out, sc, witness.snapshot()[1], before, during, pair)


if __name__ == "__main__":
    main()
