"""WP9 9.5.6: the Monitor asks for no recommendation for an alert that has a decision
(any choice, `declined` included: the adapter passes every decision). The re-request rule of
WP8 (`rerequest_distance_delta`) applies only to alerts without a decision."""

import uuid
from datetime import timedelta

from contracts.payloads import Alert, Arrival, Watermark
from emtra_common.corridor import load_corridor
from emtra_common.timetable import build_timetable
from services.reliability_monitor.core.monitor import Monitor
from services.reliability_monitor.core.recommend import Requester, RequestEvent
from tests.acceptance.wp08 import helpers as w

CORR = load_corridor()
T = w.madrid("08:00")
A = uuid.UUID(int=1)


def _alert(distance: float, state: str = "open", alert_id: uuid.UUID = A) -> Alert:
    return Alert(alert_id=alert_id, line_id="19", direction_id=0, segment_id=1, state=state,
                 level="action_required", triggers=["ewma"], distance_to_range=distance,
                 ewma_w=1, cusum_s=1, opened_at=T, updated_at=T,
                 closed_at=T if state == "closed" else None)


def test_requester_stops_after_decision():
    rq = Requester(delta=0.05)
    assert rq.due(_alert(0.10))
    rq.on_decision(A)
    assert not rq.due(_alert(0.30))          # moved 0.20: WP8 would ask again, decided: no
    assert not rq.due(_alert(0.0))
    assert rq.due(_alert(0.30, alert_id=uuid.UUID(int=2)))   # other alerts unaffected


def test_requester_forgets_decision_when_alert_closes():
    rq = Requester(delta=0.05)
    assert rq.due(_alert(0.10))
    rq.on_decision(A)
    assert not rq.due(_alert(0.0, state="closed"))
    assert rq.due(_alert(0.10))              # same id reopened (ids are per opening time)


def _arrival(bus: str, line: str, stop: str, t) -> Arrival:  # noqa: ANN001
    return Arrival(line_id=line, direction_id=0, stop_id=stop,
                   stop_sequence=CORR.stop_sequence(stop), bus_id=bus, arrival_time=t,
                   uncertainty_s=15, last_seen_at=t - timedelta(seconds=15),
                   first_missing_at=t + timedelta(seconds=15))


def _run(decided: uuid.UUID | None) -> list:
    """Line 19 has no arrival in segment 1 in band 07:30 -> action_required at 07:45."""
    tt = build_timetable(CORR)
    m = Monitor(tt, speed=60)
    if decided is not None:
        m.on_decision(decided)
    rows = tt[(tt.sched_arrival >= w.madrid("07:00")) & (tt.sched_arrival < w.madrid("08:00"))]
    for r in rows.itertuples():
        t = r.sched_arrival.to_pydatetime()
        if (r.line_id == "19" and CORR.segment_of(r.stop_id) == 1
                and w.madrid("07:30") <= t < w.madrid("07:45")):
            continue
        m.on_arrival(_arrival(r.trip_id, r.line_id, r.stop_id, t))
    return m.on_watermark(Watermark(watermark=w.madrid("07:47", 0.5)))


def test_monitor_core_no_request_for_decided_alert():
    (ev,) = [o for o in _run(None) if isinstance(o, RequestEvent)]
    out = _run(ev.request.alert_id)
    assert any(isinstance(o, Alert) and o.alert_id == ev.request.alert_id for o in out)
    assert not [o for o in out if isinstance(o, RequestEvent)]
