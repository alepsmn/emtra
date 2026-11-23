"""Helpers of the WP9 acceptance tests (test code: wall clock is fine here)."""

import json
import signal
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx
import pandas as pd
import simpy
import yaml

from contracts.envelope import Envelope
from contracts.payloads import (
    Alert,
    Candidate,
    CorridorState,
    Decision,
    Recommendation,
    RecommendationRequest,
    Recovery,
)
from contracts.topics import load_topics
from emtra_common.bands import los_cvh
from emtra_common.config import ROOT
from emtra_common.corridor import load_corridor

MEASURES = ROOT / "runs" / "wp09"      # numbers for the REPORT (runs/ is outside git)
CORR = load_corridor()


def madrid(hhmmss: str) -> datetime:
    """A time of the service date, Madrid wall time, as UTC."""
    parts = [int(x) for x in hhmmss.split(":")] + [0]
    d = CORR.service_date
    return datetime(d.year, d.month, d.day, parts[0], parts[1], parts[2],
                    tzinfo=ZoneInfo(CORR.timezone)).astimezone(UTC)


def los(value: float) -> str:
    return los_cvh(value)


def record(name: str, data: dict) -> None:
    MEASURES.mkdir(parents=True, exist_ok=True)
    (MEASURES / f"{name}.json").write_text(json.dumps(data, indent=2, default=str) + "\n")


# ---------------------------------------------------------------- payloads

def _candidate(rank: int, action: str, params: dict, damping: float | None,
               ci: tuple[float, float] | None, metrics: bool) -> Candidate:
    return Candidate(rank=rank, action=action, params=params,  # type: ignore[arg-type]
                     ewt_acc_mean_pax_min=100.0 if metrics else None,
                     ewt_acc_ci95=(90.0, 110.0) if metrics else None,
                     recovery_time_mean_s=1800.0 if metrics else None,
                     peak_deviation_mean=0.2 if metrics else None,
                     damping_mean=damping if metrics else None,
                     damping_ci95=ci if metrics else None,
                     onboard_delay_pax_min=10.0 if metrics else None,
                     pros=["p"], cons=["c"])


def recommendation(alert_id: uuid.UUID, fallback: bool, salt: str = "") -> Recommendation:
    """A hold at S04 of line 19 (rank 1) and no action (rank 2)."""
    rid = uuid.uuid5(uuid.NAMESPACE_URL, f"wp09|{alert_id}|{fallback}|{salt}")
    hold = {"stop_id": "S04", "line_id": "19", "alpha": 0.6, "hold_max_s": 120}
    return Recommendation(
        recommendation_id=rid, alert_id=alert_id, fallback=fallback,
        runtime_s=0.0 if fallback else 0.4, replications=0 if fallback else 30,
        candidates=[_candidate(1, "hold", hold, 0.18, (0.10, 0.25), not fallback),
                    _candidate(2, "no_action", {}, 0.0, (0.0, 0.0), not fallback)])


def request(alert_id: uuid.UUID, line_id: str = "19", segment_id: int = 1) -> RecommendationRequest:
    return RecommendationRequest(
        alert_id=alert_id, line_id=line_id, direction_id=0, segment_id=segment_id, budget_s=2.0,
        state=CorridorState(as_of=madrid("08:17:30"), corridor_id=CORR.corridor_id, buses=[]))


def decision(rec: Recommendation, choice: int | str, decided_at: datetime) -> Decision:
    from services.operator_api.core import make_decision

    return make_decision(rec, choice, "op-1", decided_at)  # type: ignore[arg-type]


def tracker():  # noqa: ANN201
    from services.action_planner.recovery import tracker_from_config

    return tracker_from_config()


def holds_applied(d: Decision, seed: int = 42) -> list[tuple]:
    """Truth rows with hold_s > 0 of a batch world 08:00-09:00 that receives decision `d`."""
    from sim.engine import Engine
    from sim.params import load_sim_config
    from sim.world import WorldControl, load_world_config

    start = madrid("08:00")
    env = simpy.Environment()
    eng = Engine(CORR, load_sim_config(), seed, env=env, start=start, horizon_s=3600)
    ctl = WorldControl(load_world_config(), eng.start)
    eng.policy = ctl
    env.process(ctl.run(env))
    ctl.on_decision(d)
    eng.run()
    return [r for r in eng.truth if r[-1] > 0]


# ---------------------------------------------------------------- live loop (integration)

def _api_url() -> str:
    from services.operator_api.config import load_operator_api_config

    cfg = load_operator_api_config()
    return f"http://{cfg.host}:{cfg.port}"


def _decide(alert_id: uuid.UUID, deadline: float) -> Decision:
    """Decide on the latest recommendation of the alert: the best-ranked hold. A newer
    recommendation can arrive between the GET and the POST (409): then ask again."""
    url = _api_url()
    while True:
        assert time.monotonic() < deadline, "no decision accepted"
        rec = httpx.get(f"{url}/alerts/{alert_id}/recommendation", timeout=10)
        if rec.status_code == 200:
            body = rec.json()
            hold = min((c for c in body["candidates"] if c["action"] == "hold"),
                       key=lambda c: c["rank"])
            r = httpx.post(f"{url}/decisions", timeout=10, json={
                "alert_id": str(alert_id), "recommendation_id": body["recommendation_id"],
                "choice": hold["rank"], "operator_id": "wp09-test"})
            if r.status_code == 201:
                return Decision.model_validate(r.json())
            assert r.status_code == 409, r.text
        time.sleep(0.1)


def closed_loop(tmp: Path) -> dict:
    """The world of closed_loop.yaml at its speed against live Ingestor, Monitor, bridge,
    ActionPlanner (with the recovery tracker) and OperatorAPI. The test decides the first
    action_required alert with a hold, waits for its recovery in FogStore and stops the world."""
    from emtra_common.db import connect
    from emtra_common.reference import load as load_reference
    from emtra_common.reset import truncate_tables
    from tests.acceptance.wp07 import helpers as h

    sc = yaml.safe_load((Path(__file__).parent / "closed_loop.yaml").read_text(encoding="utf-8"))
    faults = tmp / "faults.yaml"
    faults.write_text(yaml.safe_dump({"faults": sc["faults"]}))
    truncate_tables()
    load_reference()
    # temporary outbox and lake: msg_ids are deterministic and the default outbox is never
    # purged, so a repeated world would be dropped in silence (spec 9.5, point 3)
    cfg = h.cloud_config(tmp, bridge={"outbox_path": str(tmp / "outbox.sqlite"),
                                      "mqtt_client_id": "bridge-wp09",
                                      "consumer_group": f"bridge-wp09-{time.time_ns()}"},
                         sink={"lake_dir": str(tmp / "lake")})
    topics = load_topics()
    seen: list[tuple[float, str, bytes]] = []
    sub = h.mqtt_client(f"wp09-observer-{time.time_ns()}")
    sub.on_message = lambda _c, _u, m: seen.append((time.time(), m.topic, m.payload))
    patterns = {"alert": ("fog/alerts/{line_id}/{direction_id}", Alert),
                "recommendation": ("fog/recommendations/{alert_id}", Recommendation),
                "decision": ("fog/decisions/{alert_id}", Decision),
                "recovery": ("fog/recoveries/{alert_id}", Recovery)}
    for pat, _ in patterns.values():
        sub.subscribe(topics.mqtt_filter(pat), qos=1)

    def first_alert() -> uuid.UUID | None:
        with connect() as c:
            row = c.execute("SELECT a.alert_id FROM alerts a JOIN recommendations r "
                            "USING (alert_id) WHERE a.level = 'action_required' "
                            "ORDER BY a.opened_at LIMIT 1").fetchone()
        return None if row is None else row[0]

    def recoveries(alert_id: uuid.UUID) -> list[dict]:
        cols = ("decision_id", "alert_id", "status", "recovered_at", "recovery_time_s",
                "peak_deviation", "damping_sim_mean")
        with connect() as c:
            return [dict(zip(cols, r, strict=True)) for r in c.execute(
                f"SELECT {', '.join(cols)} FROM recoveries WHERE alert_id = %s", (alert_id,))]

    procs = [h.start("services.bridge", tmp / "bridge.log", "--config", str(cfg),
                     ready="bridge ready"),
             h.start("services.action_planner", tmp / "planner.log",
                     ready="action_planner ready"),
             h.start("services.operator_api", tmp / "operator_api.log",
                     ready="operator_api ready"),
             h.start("services.ingestor", tmp / "ingestor.log"),
             h.start("services.reliability_monitor", tmp / "monitor.log",
                     "--speed", str(sc["speed"]))]
    world = None
    wall: dict[str, float] = {}
    try:
        time.sleep(4)                                          # MQTT subscriptions of the services
        world = h.start("sim.world", tmp / "world.log", "--seed", str(sc["seed"]), "--speed",
                        str(sc["speed"]), "--start", sc["start"], "--hours", str(sc["hours"]),
                        "--faults", str(faults), "--out", str(tmp / "w"))
        deadline = time.monotonic() + sc["hours"] * 3600 / sc["speed"] + 30
        while (alert_id := first_alert()) is None:
            assert world.poll() is None, "the world ended with no recommendation"
            assert time.monotonic() < deadline, "no action_required alert with a recommendation"
            time.sleep(0.1)
        wall["recommendation_in_fogstore"] = time.time()
        d = _decide(alert_id, deadline)
        wall["decision_accepted"] = time.time()
        while not recoveries(alert_id):
            assert world.poll() is None, "the world ended with no recovery"
            assert time.monotonic() < deadline, "no recovery in FogStore"
            time.sleep(0.2)
        wall["recovery_in_fogstore"] = time.time()
        time.sleep(2)                                          # late duplicates, if any
    finally:
        if world is not None and world.poll() is None:
            h.stop(world, signal.SIGINT)
        for p in reversed(procs):
            h.stop(p)
        sub.loop_stop()
        sub.disconnect()

    with connect() as c:
        cur = c.execute("SELECT * FROM v_alert_timeline WHERE alert_id = %s "
                        "ORDER BY recommended_at", (alert_id,))
        names = [x.name for x in cur.description]
        timeline = [dict(zip(names, r, strict=True)) for r in cur.fetchall()]
    envelopes: dict[str, list] = {}
    for name, (pat, model) in patterns.items():
        prefix = topics.mqtt_prefix + pat.split("{")[0]
        envs = [Envelope[model].model_validate_json(p) for _, topic, p in seen
                if topic.startswith(prefix)]
        envelopes[name] = [e for e in envs if getattr(e.payload, "alert_id", None) == alert_id]
    return {"scenario": sc, "alert_id": alert_id, "decision": d,
            "recoveries": recoveries(alert_id), "timeline": timeline, "envelopes": envelopes,
            "wall": wall, "truth": pd.read_parquet(tmp / "w" / "truth_arrivals.parquet")}


def loop_measures(run: dict) -> dict:
    """Event times of the cycle (from v_alert_timeline) and wall-clock marks of the test."""
    d: Decision = run["decision"]
    tl = [r for r in run["timeline"] if r["decision_id"] == d.decision_id]
    row = next(r for r in tl if r["recommendation_id"] == d.recommendation_id)
    opened = row["opened_at"]

    def since_alert(t: datetime | None) -> float | None:
        return None if t is None else (t - opened).total_seconds()

    truth = run["truth"]
    held = truth[truth.hold_s > 0]
    return {
        "seed": run["scenario"]["seed"], "speed": run["scenario"]["speed"],
        "alert_id": str(run["alert_id"]), "timeline_rows": len(run["timeline"]),
        "opened_at": opened, "recommended_at": row["recommended_at"],
        "fallback": row["fallback"], "decided_at": row["decided_at"],
        "recovery_status": row["recovery_status"], "recovered_at": row["recovered_at"],
        "recovery_time_s": row["recovery_time_s"], "damping_sim_mean": row["damping_sim_mean"],
        "event_s_from_alert": {"recommendation": since_alert(row["recommended_at"]),
                               "decision": since_alert(row["decided_at"]),
                               "recovery": since_alert(row["recovered_at"])},
        "decision": d.model_dump(mode="json"),
        "holds": {"n": len(held), "total_s": float(held.hold_s.sum()),
                  "first": held.departure_time.min(), "last": held.departure_time.max()},
        "wall_s_from_recommendation": {k: v - run["wall"]["recommendation_in_fogstore"]
                                       for k, v in run["wall"].items()},
        "recovery": [{k: str(v) for k, v in r.items()} for r in run["recoveries"]],
    }

