"""WP9 extra tests (not in the spec's list): the world applies a decision (spec 9.2 and review
addition 2), the demo-only pause (review addition 5) and the page after a decision (review
addition 6)."""

import threading
import time
import uuid
from datetime import timedelta

import pandas as pd
import simpy
from fastapi.testclient import TestClient

from contracts.payloads import Decision
from services.operator_api.app import create_app
from services.operator_api.core import InMemoryStore
from sim.engine import Engine
from sim.params import load_sim_config
from sim.world import WorldConfig, WorldControl, load_world_config
from tests.acceptance.wp09 import helpers as w

ALERT = uuid.UUID(int=0x919)


def test_world_config_pause_off_by_default():
    cfg = load_world_config()
    assert cfg.pause_on_recommendation is False
    assert cfg.pause_max_wall_s == 300


def test_world_applies_hold_from_decided_at_until_recovery():
    """Batch world 08:00-09:30: the decision (taken at 08:20) is queued before the run; the
    recovery arrives at 09:00. Holds only on the chosen line and stop, only in between."""
    rec = w.recommendation(ALERT, fallback=False)
    d = w.decision(rec, choice=1, decided_at=w.madrid("08:20"))
    start = w.madrid("08:00")
    env = simpy.Environment()
    eng = Engine(w.CORR, load_sim_config(), 42, env=env, start=start, horizon_s=5400)
    ctl = WorldControl(load_world_config(), eng.start)
    eng.policy = ctl
    env.process(ctl.run(env))
    ctl.on_decision(d)                         # what the MQTT callback does: only a queue put
    assert eng.truth == [] and ctl.installed() == {}        # nothing touched yet

    def recovery_arrives():  # noqa: ANN202
        yield env.timeout((w.madrid("09:00") - start).total_seconds())
        ctl.on_recovery(ALERT)

    env.process(recovery_arrives())
    eng.run()
    truth = eng.truth_frame()
    held = truth[truth.hold_s > 0]
    assert len(held) > 0
    assert set(held.line_id) == {"19"} and set(held.stop_id) == {"S04"}
    decided_s = held.departure_time - pd.to_timedelta(held.hold_s, unit="s")
    step = timedelta(seconds=load_world_config().control_step_s)
    assert (decided_s >= w.madrid("08:20")).all()
    assert (decided_s <= w.madrid("09:00") + step).all()    # retired at the next step
    assert ctl.installed() == {}


def test_world_ignores_declined_and_repeated_decisions():
    rec = w.recommendation(ALERT, fallback=False)
    declined = w.decision(rec, choice="declined", decided_at=w.madrid("08:05"))
    assert w.holds_applied(declined) == []
    hold = w.decision(rec, choice=1, decided_at=w.madrid("08:05"))
    once = w.holds_applied(hold)
    env = simpy.Environment()
    eng = Engine(w.CORR, load_sim_config(), 42, env=env, start=w.madrid("08:00"),
                 horizon_s=3600)
    ctl = WorldControl(load_world_config(), eng.start)
    eng.policy = ctl
    env.process(ctl.run(env))
    ctl.on_decision(hold)
    ctl.on_decision(hold)                      # QoS 1 duplicate
    eng.run()
    assert [r for r in eng.truth if r[-1] > 0] == once


# ---------------------------------------------------------------- demo pause

SPEED = 100.0      # simulated seconds per wall second in these tests
UNTIL_S = 60.0     # simulated seconds of each run (0.6 s of wall clock without a pause)


def _paused_run(cfg: WorldConfig, decide_after_wall_s: float | None) -> dict:
    """A real-time environment at SPEED with the world control: the first recommendation
    arrives before the run; the decision (if any) arrives `decide_after_wall_s` later."""
    env = simpy.rt.RealtimeEnvironment(factor=1 / SPEED, strict=False)
    ctl = WorldControl(cfg, w.madrid("08:00"))
    env.process(ctl.run(env))
    samples: list[tuple[float, float]] = []    # (wall, sim)

    def sampler():  # noqa: ANN202
        while True:
            samples.append((time.monotonic(), env.now))
            yield env.timeout(1)

    env.process(sampler())
    ctl.on_recommendation(ALERT)
    if decide_after_wall_s is not None:
        rec = w.recommendation(ALERT, fallback=False)
        d = w.decision(rec, choice="declined", decided_at=w.madrid("08:00"))
        threading.Timer(decide_after_wall_s, ctl.on_decision, args=(d,)).start()
    t0 = time.monotonic()
    env.run(until=UNTIL_S)
    return {"wall_s": time.monotonic() - t0, "samples": samples, "pauses": ctl.pauses}


def _gap(samples: list[tuple[float, float]]) -> tuple[float, float]:
    """(longest wall-clock gap between two samples, wall time of the sample after it)."""
    i = max(range(len(samples) - 1), key=lambda k: samples[k + 1][0] - samples[k][0])
    return samples[i + 1][0] - samples[i][0], samples[i + 1][0]


def _no_jump(samples: list[tuple[float, float]], resumed_wall: float) -> None:
    """After the pause, simulated time advances at SPEED: no burst to catch up the pause."""
    after = [(t, s) for t, s in samples if t >= resumed_wall]
    assert len(after) > 10
    t1, s1 = after[0]
    for t, s in after[1:]:
        assert s - s1 <= (t - t1) * SPEED * 1.25 + 3, (t - t1, s - s1)


def test_pause_resumes_on_decision_without_time_jump():
    cfg = load_world_config().model_copy(update={"pause_on_recommendation": True,
                                                 "pause_max_wall_s": 30})
    out = _paused_run(cfg, decide_after_wall_s=0.5)
    assert out["pauses"] == ["decision"]
    gap, resumed = _gap(out["samples"])
    assert 0.4 <= gap <= 1.0
    # without env.sync() the 0.5 s of pause (50 simulated s) would be run at once
    assert out["wall_s"] >= 0.5 + 0.8 * UNTIL_S / SPEED
    _no_jump(out["samples"], resumed)


def test_pause_resumes_after_max_wall_without_decision():
    cfg = load_world_config().model_copy(update={"pause_on_recommendation": True,
                                                 "pause_max_wall_s": 0.4})
    out = _paused_run(cfg, decide_after_wall_s=None)
    assert out["pauses"] == ["timeout"]
    gap, resumed = _gap(out["samples"])
    assert 0.35 <= gap <= 1.0
    _no_jump(out["samples"], resumed)


def test_no_pause_when_disabled():
    out = _paused_run(load_world_config(), decide_after_wall_s=None)
    assert out["pauses"] == []
    assert out["wall_s"] < 0.5 + UNTIL_S / SPEED


def test_page_shows_decided_recommendation_after_in_flight_request():
    """Review addition 6: a request already in flight when the operator decided brings a newer
    recommendation; the page keeps showing the one decided on, and nothing more is accepted.
    Both when this process took the decision and when the store learnt it from the Monitor."""
    t_rec, t_now = w.madrid("08:17:30"), w.madrid("08:18")
    decided = w.recommendation(ALERT, fallback=False, salt="decided")
    in_flight = w.recommendation(ALERT, fallback=False, salt="in-flight")
    store, published = InMemoryStore(), []
    client = TestClient(create_app(store, published.append, lambda: t_now))
    store.add_recommendation(t_rec, decided)

    def post(rec_id: uuid.UUID, c: TestClient = client):  # noqa: ANN202
        return c.post("/decisions", json={"alert_id": str(ALERT),
                                               "recommendation_id": str(rec_id),
                                               "choice": 1, "operator_id": "op-1"})

    def page_shows(c: TestClient, rec_id: uuid.UUID, other: uuid.UUID) -> bool:
        page = c.get(f"/ui/alerts/{ALERT}")
        return page.status_code == 200 and str(rec_id) in page.text and str(other) not in page.text

    assert page_shows(client, decided.recommendation_id, in_flight.recommendation_id)
    assert post(decided.recommendation_id).status_code == 201
    store.add_recommendation(t_rec + timedelta(minutes=15), in_flight)   # arrives after deciding
    assert page_shows(client, decided.recommendation_id, in_flight.recommendation_id)
    assert post(in_flight.recommendation_id).status_code == 409
    assert [d.recommendation_id for d in published] == [decided.recommendation_id]

    # a new process (restart): it knows of the decision only through the store
    (d,) = published
    store.add_decision(d)
    fresh: list[Decision] = []
    client2 = TestClient(create_app(store, fresh.append, lambda: t_now))
    assert page_shows(client2, decided.recommendation_id, in_flight.recommendation_id)
    assert "ya tiene una decisión" in client2.get(f"/ui/alerts/{ALERT}").text
    assert post(decided.recommendation_id, client2).status_code == 409
    assert fresh == []

    # without a decision the page shows the latest, as before (spec 9.5, point 1)
    store3 = InMemoryStore()
    store3.add_recommendation(t_rec, decided)
    store3.add_recommendation(t_rec + timedelta(minutes=15), in_flight)
    client3 = TestClient(create_app(store3, [].append, lambda: t_now))
    assert page_shows(client3, in_flight.recommendation_id, decided.recommendation_id)
