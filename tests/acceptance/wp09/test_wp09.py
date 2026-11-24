"""WP9 acceptance: operator decision, recovery verification, closed loop.

Names are those of docs/plan/WP-09-decisions-recovery.md (binding). Only the last one needs the
compose stack (`make it`).

Review additions (spec 9.5) applied here:
- a decision is accepted only on the latest recommendation of the alert, and only while the
  alert has no decision; otherwise 409 (test_decision_only_on_latest_recommendation);
- recovery horizon and recovery time are event time.
"""

import uuid
from datetime import timedelta

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from contracts.payloads import BandStatus, Decision, Recovery
from emtra_common.bands import range_limit
from services.operator_api.app import create_app
from services.operator_api.core import InMemoryStore
from tests.acceptance.wp09 import helpers as w

ALERT = uuid.UUID(int=0x919)
T_REC = w.madrid("08:17:30")          # event time of the request (watermark that closes 08:00)
T_NOW = w.madrid("08:18")             # the fog's event clock when the operator decides


def _client(store: InMemoryStore, published: list[Decision]) -> TestClient:
    return TestClient(create_app(store, published.append, lambda: T_NOW))


def _post(client: TestClient, rec_id: uuid.UUID, choice: int | str = 1,
          alert_id: uuid.UUID = ALERT):
    return client.post("/decisions", json={"alert_id": str(alert_id),
                                           "recommendation_id": str(rec_id),
                                           "choice": choice, "operator_id": "op-1"})


# ---------------------------------------------------------------- OperatorAPI

def test_decision_requires_existing_recommendation():
    store, published = InMemoryStore(), []
    client = _client(store, published)
    assert _post(client, uuid.uuid4()).status_code == 404            # nothing stored
    assert client.get(f"/alerts/{ALERT}/recommendation").status_code == 404
    assert client.get(f"/ui/alerts/{ALERT}").status_code == 404
    # a recommendation of another alert does not exist for this one
    other = w.recommendation(uuid.UUID(int=7), fallback=False)
    store.add_recommendation(T_REC, other)
    assert _post(client, other.recommendation_id).status_code == 404
    assert published == []


def test_one_decision_per_recommendation():
    store, published = InMemoryStore(), []
    rec = w.recommendation(ALERT, fallback=False)
    store.add_recommendation(T_REC, rec)
    client = _client(store, published)

    got = client.get(f"/alerts/{ALERT}/recommendation")
    assert got.status_code == 200
    assert got.json()["recommendation_id"] == str(rec.recommendation_id)

    r = _post(client, rec.recommendation_id, choice=1)
    assert r.status_code == 201
    (d,) = published
    hold = rec.candidates[0]
    assert (d.alert_id, d.recommendation_id, d.choice) == (ALERT, rec.recommendation_id, 1)
    assert (d.action, d.params) == (hold.action, hold.params)       # copied from the candidate
    assert d.operator_id == "op-1"
    assert d.decided_at == T_NOW                                     # event time, not wall clock
    assert Decision.model_validate(r.json()) == d

    assert _post(client, rec.recommendation_id, choice=2).status_code == 409   # second one
    assert _post(client, rec.recommendation_id, choice="declined").status_code == 409
    assert len(published) == 1

    # a new API process: the decision is known only through FogStore (written by the Monitor)
    store.add_decision(d)
    fresh: list[Decision] = []
    assert _post(_client(store, fresh), rec.recommendation_id, choice=2).status_code == 409
    assert fresh == []


def test_decision_only_on_latest_recommendation():
    """Review addition 1: the fallback arrives, then the simulated recommendation of the same
    request; a decision on the fallback is 409, on the simulated one it is accepted."""
    store, published = InMemoryStore(), []
    client = _client(store, published)
    fb = w.recommendation(ALERT, fallback=True)
    store.add_recommendation(T_REC, fb)
    assert client.get(f"/alerts/{ALERT}/recommendation").json()["recommendation_id"] == \
        str(fb.recommendation_id)
    real = w.recommendation(ALERT, fallback=False)
    store.add_recommendation(T_REC, real)                            # same request, later

    assert client.get(f"/alerts/{ALERT}/recommendation").json()["recommendation_id"] == \
        str(real.recommendation_id)
    page = client.get(f"/ui/alerts/{ALERT}")
    assert page.status_code == 200 and "text/html" in page.headers["content-type"]
    assert str(real.recommendation_id) in page.text                  # always the latest one
    assert str(fb.recommendation_id) not in page.text

    assert _post(client, fb.recommendation_id).status_code == 409
    assert published == []
    assert _post(client, real.recommendation_id).status_code == 201
    assert [d.recommendation_id for d in published] == [real.recommendation_id]

    # a later request (distance_to_range moved) supersedes the earlier recommendation too
    store2, published2 = InMemoryStore(), []
    client2 = _client(store2, published2)
    first = w.recommendation(ALERT, fallback=False, salt="first")
    later = w.recommendation(ALERT, fallback=False, salt="later")
    store2.add_recommendation(T_REC, first)
    store2.add_recommendation(T_REC + timedelta(minutes=15), later)
    assert _post(client2, first.recommendation_id).status_code == 409
    assert _post(client2, later.recommendation_id).status_code == 201


# ---------------------------------------------------------------- RecoveryTracker

def _status(band: str, value: float | None, status: str, line: str = "19",
            segment: int = 1) -> BandStatus:
    return BandStatus(line_id=line, direction_id=0, segment_id=segment,
                      band_start=w.madrid(band), indicator="cvh", value=value, n_obs=10,
                      status=status, los=None if value is None else w.los(value))


def test_recovery_tracker_recovered():
    tr = w.tracker()
    rec = w.recommendation(ALERT, fallback=False)
    tr.on_request(w.request(ALERT))
    tr.on_recommendation(rec)
    out = []
    out += tr.on_status(_status("08:15", 0.90, "outside"))   # its band began before the decision
    out += tr.on_status(_status("08:30", 0.45, "outside"))   # arrives before the decision does
    decision = w.decision(rec, choice=1, decided_at=T_NOW)
    out += tr.on_decision(decision)
    out += tr.on_status(_status("08:30", 0.45, "outside", line="C1"))   # another tern
    out += tr.on_status(_status("08:45", 0.55, "outside"))
    out += tr.on_status(_status("09:00", 0.25, "inside"))
    assert out == []                                          # one inside band is not enough
    out += tr.on_status(_status("09:15", 0.20, "inside"))
    (ev,) = out
    r = ev.recovery
    assert isinstance(r, Recovery)
    assert (r.alert_id, r.decision_id, r.status) == (ALERT, decision.decision_id, "recovered")
    assert r.recovered_at == w.madrid("09:00")                # start of the first inside band
    assert r.recovery_time_s == (w.madrid("09:00") - T_NOW).total_seconds() == 42 * 60
    assert r.peak_deviation == pytest.approx(0.55 - range_limit("cvh"))   # 0.90 is before
    chosen = rec.candidates[0]
    assert r.damping_sim_mean == chosen.damping_mean
    assert r.damping_sim_ci95 == chosen.damping_ci95
    assert ev.event_time == r.recovered_at
    # once
    assert tr.on_status(_status("09:30", 0.20, "inside")) == []
    assert tr.on_decision(decision) == []


def test_recovery_tracker_horizon():
    tr = w.tracker()
    fb = w.recommendation(ALERT, fallback=True)
    tr.on_request(w.request(ALERT))
    tr.on_recommendation(fb)
    decision = w.decision(fb, choice=1, decided_at=T_NOW)
    assert tr.on_decision(decision) == []
    out = []
    values = {"08:30": 0.50, "08:45": 0.70, "09:00": 0.60, "09:15": 0.45}
    for band, v in values.items():
        out += tr.on_status(_status(band, v, "outside"))
    # two inside bands, but the second one ends after the horizon (08:18 + 90 min = 09:48)
    out += tr.on_status(_status("09:30", 0.25, "inside"))
    assert out == []
    out += tr.on_status(_status("09:45", 0.25, "inside"))
    (ev,) = out
    r = ev.recovery
    assert r.status == "not_recovered_within_horizon"
    assert r.recovered_at is None and r.recovery_time_s is None
    assert ev.event_time == T_NOW + timedelta(minutes=90)    # end of the horizon, event time
    assert r.peak_deviation == pytest.approx(0.70 - range_limit("cvh"))
    assert r.damping_sim_mean is None and r.damping_sim_ci95 is None    # it was the fallback
    assert tr.on_status(_status("10:00", 0.25, "inside")) == []


def test_declined_is_recorded_as_no_action():
    store, published = InMemoryStore(), []
    rec = w.recommendation(ALERT, fallback=False)
    store.add_recommendation(T_REC, rec)
    r = _post(_client(store, published), rec.recommendation_id, choice="declined")
    assert r.status_code == 201
    (d,) = published
    assert d.choice == "declined" and d.action == "no_action" and d.params == {}

    # it is verified like any other decision: the observed no-action case
    tr = w.tracker()
    tr.on_request(w.request(ALERT))
    tr.on_recommendation(rec)
    assert tr.on_decision(d) == []
    out = tr.on_status(_status("08:30", 0.25, "inside")) + \
        tr.on_status(_status("08:45", 0.25, "inside"))
    (ev,) = out
    assert ev.recovery.decision_id == d.decision_id and ev.recovery.status == "recovered"
    no_action = next(c for c in rec.candidates if c.action == "no_action")
    assert ev.recovery.damping_sim_mean == no_action.damping_mean

    # and the world installs nothing for it
    assert w.holds_applied(d) == []


# ---------------------------------------------------------------- integration (make it)

@pytest.mark.integration
def test_closed_loop(stack, tmp_path):
    run = w.closed_loop(tmp_path)
    alert_id, d = run["alert_id"], run["decision"]
    assert d.action == "hold"

    # the world held buses of the chosen line, at the chosen stop, after decided_at
    truth = run["truth"]
    held = truth[truth.hold_s > 0]
    assert len(held) > 0, "no bus was held"
    assert set(held.line_id) == {d.params["line_id"]}
    assert set(held.stop_id) == {d.params["stop_id"]}
    assert (held.departure_time - pd.to_timedelta(held.hold_s, unit="s") >= d.decided_at).all()

    # recovery in FogStore, for that decision
    (rv,) = run["recoveries"]
    assert rv["decision_id"] == d.decision_id and rv["alert_id"] == alert_id

    # the four events share correlation_id = alert_id
    ev = run["envelopes"]
    for kind in ("alert", "recommendation", "decision", "recovery"):
        assert ev[kind], f"no {kind} envelope on MQTT"
        assert {e.correlation_id for e in ev[kind]} == {alert_id}, kind
    assert d.recommendation_id in {e.payload.recommendation_id for e in ev["recommendation"]}

    # v_alert_timeline holds the whole cycle
    tl = run["timeline"]
    assert any(r["decision_id"] == d.decision_id and r["recovery_status"] is not None
               for r in tl)
    w.record("closed_loop", w.loop_measures(run))
