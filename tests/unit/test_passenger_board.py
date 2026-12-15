"""GET /board and GET /network of PassengerInfo over a fake store and a real state."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from contracts.payloads import BandStatus, Calibration
from emtra_common.corridor import load_corridor, service_datetime
from emtra_common.timetable import build_timetable
from services.passenger_info.app import create_app
from services.passenger_info.core import PassengerState, scheduled_reference

CORR = load_corridor()
AS_OF = service_datetime(CORR, "08:47") + timedelta(seconds=30)
TIMETABLE = build_timetable(CORR)


def _schedule(stop_id: str) -> list[tuple]:
    rows = TIMETABLE[TIMETABLE.stop_id == stop_id].sort_values("sched_arrival")
    return [(line, int(direction), [t.to_pydatetime() for t in g.sched_arrival])
            for (line, direction), g in rows.groupby(["line_id", "direction_id"])]


class Store:
    """Rows in the order of the SQL: latest poll first, then shortest wait."""

    now = AS_OF
    rows = {"19": [(AS_OF, 240, 0, 1), (AS_OF, 700, 0, 1)],
            "170": [(AS_OF, 400, 0, 1), (AS_OF - timedelta(seconds=30), 430, 0, 1)]}

    def estimate(self, stop_id, line_id):
        return next(iter(self.rows.get(line_id, [])), None)

    def as_of(self):
        return self.now

    def board(self, stop_id):
        return self.now, [(*pair, self.rows.get(pair[0], [])) for pair in _schedule(stop_id)]


def _status(line: str, segment: int, status: str, minutes: int = 0) -> BandStatus:
    return BandStatus(line_id=line, direction_id=0, segment_id=segment, status=status,
                      band_start=AS_OF + timedelta(minutes=minutes), indicator="cvh",
                      value=None, n_obs=3, los=None)


def _calibration() -> Calibration:
    cell = dict(line_id=None, band_group=None, q_lo_s=-60, q_hi_s=90, n=300)
    return Calibration(version=1, valid_from=AS_OF, alpha=0.1,
                       cells=[{**cell, "horizon_band": band} for band in ("3-6", "6-12")])


@pytest.fixture
def state() -> PassengerState:
    return PassengerState()


@pytest.fixture
def client(state) -> TestClient:
    return TestClient(create_app(Store(), state))


def _board(client, stop_id="S04") -> dict:
    response = client.get("/board", params={"stop_id": stop_id})
    assert response.status_code == 200
    return response.json()


def _lines(client, stop_id="S04") -> dict:
    return {ln["line_id"]: ln for ln in _board(client, stop_id)["lines"]}


def test_first_bus_matches_arrival_field_by_field(client, state):
    state.set_calibration(_calibration())
    state.set_status(_status("19", 1, "outside"))
    lines = _lines(client)
    for line_id in ("19", "170"):
        arrival = client.get("/arrival", params={"stop_id": "S04", "line_id": line_id}).json()
        assert lines[line_id]["buses"][0] == arrival
    assert [b["interval_s"] for b in lines["19"]["buses"]] == [[180, 330], [640, 790]]
    assert lines["19"]["low_confidence"] and not lines["170"]["low_confidence"]


def test_buses_come_from_the_latest_poll_only(client):
    lines = _lines(client)
    assert [b["tau_s"] for b in lines["19"]["buses"]] == [240, 700]
    assert [b["tau_s"] for b in lines["170"]["buses"]] == [400]
    assert lines["C1"]["buses"] == []  # scheduled line without any estimate


def test_without_calibration_the_interval_is_null(client):
    bus = _lines(client)["19"]["buses"][0]
    assert bus["interval_s"] is None and bus["confidence"] is None
    assert bus["tau_s"] == 240


def test_unknown_stop_is_404(client):
    assert client.get("/board", params={"stop_id": "S99"}).status_code == 404


def test_scheduled_frequency_and_next_passage(client):
    board = _board(client)
    assert board["stop_id"] == "S04" and board["segment_id"] == 1
    assert board["as_of"] == AS_OF.isoformat().replace("+00:00", "Z")
    lines = _lines(client)
    assert list(lines) == ["170", "19", "C1"]
    assert (lines["19"]["hf"], lines["19"]["headway_s"]) == (True, 360)
    assert (lines["C1"]["hf"], lines["C1"]["headway_s"]) == (True, 450)
    assert (lines["170"]["hf"], lines["170"]["headway_s"]) == (False, 1200)
    expected = min(t for line, _, sched in _schedule("S04") if line == "170"
                   for t in sched if t >= AS_OF)
    assert lines["170"]["next_scheduled"] == expected.isoformat().replace("+00:00", "Z")


def test_scheduled_reference_edges():
    sched = [AS_OF + timedelta(seconds=s) for s in (0, 600, 1800)]
    assert scheduled_reference(sched, AS_OF, 600) == (True, 600, sched[0])
    assert scheduled_reference(sched, sched[1] + timedelta(seconds=1), 600) == (
        False, 1200, sched[2])
    assert scheduled_reference(sched, sched[2] + timedelta(hours=1), 600) == (False, 1200, None)
    assert scheduled_reference(sched[:1], AS_OF, 600) == (False, None, sched[0])
    assert scheduled_reference(sched, None, 600) == (False, None, None)


def test_network_reports_the_worst_status_of_each_segment(client, state):
    def statuses() -> list:
        body = client.get("/network").json()
        assert body["as_of"] == AS_OF.isoformat().replace("+00:00", "Z")
        assert [s["stop_ids"] for s in body["segments"]] == [s.stop_ids for s in CORR.segments]
        return [s["status"] for s in body["segments"]]

    assert statuses() == [None, None]
    for line, status, minutes in (("170", "insufficient_data", 0), ("C1", "inside", 0),
                                  ("19", "warning", 0), ("170", "outside", 15)):
        state.set_status(_status(line, 1, status, minutes))
        assert statuses() == [status, None]
    state.set_status(_status("170", 1, "inside", 30))  # only the latest band counts
    assert statuses() == ["warning", None]


def test_before_the_first_poll(state):
    class Empty(Store):
        now, rows = None, {}

    client = TestClient(create_app(Empty(), state))
    assert client.get("/network").json()["as_of"] is None
    board = _board(client)
    assert board["as_of"] is None
    assert all(ln["buses"] == [] and ln["next_scheduled"] is None for ln in board["lines"])


def test_page_is_self_contained(client):
    page = client.get("/").text
    assert "Ocupación no disponible." in page
    for asset in ("passenger.css", "passenger.js"):
        assert f"/static/{asset}" in page
        text = client.get(f"/static/{asset}").text
        assert "https://" not in text and "@import" not in text
    assert "Fiabilidad baja en este tramo" in client.get("/static/passenger.js").text
