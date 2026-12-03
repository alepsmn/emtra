import json
from datetime import timedelta

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from contracts.payloads import BandStatus, Calibration
from tests.acceptance.wp07.helpers import T0


def test_quantiles_finite_sample():
    from analytics.calibrate import order_limits

    assert order_limits(list(reversed(range(1, 100))), 0.1) == (5, 95)
    assert order_limits(range(1, 20), 0.1) == (1, 19)
    assert order_limits(range(18), 0.1) is None


def test_fallback_cells():
    from analytics.calibrate import fit_cells
    from services.passenger_info.core import CellIndex

    frame = pd.DataFrame({"line_id": ["19"] * 250 + ["C1"] * 19,
                          "horizon_band": "0-3",
                          "band_group": ["early"] * 50 + ["midday"] * 200 + ["early"] * 19,
                          "error_s": range(269)})
    index = CellIndex(fit_cells(frame, 0.1, 200))
    assert index.lookup("19", "0-3", "midday").n == 200
    assert index.lookup("19", "0-3", "early").n == 250
    assert index.lookup("C1", "0-3", "early").n == 269
    assert index.lookup("19", "3-6", "early") is None


def test_interval_never_negative():
    from services.passenger_info.core import interval

    assert interval(5, -12, 4) == (0, 9)
    assert interval(5, -12, -6) == (0, 0)


def test_calibration_rejects_validation_manifest(tmp_path):
    from analytics.calibrate import fit_runs

    disguised = tmp_path / "e4_clean_2000"
    disguised.mkdir()
    (disguised / "manifest.json").write_text(json.dumps({"root_seed": 3000}))
    with pytest.raises(ValueError, match="3000"):
        fit_runs([disguised])


@pytest.fixture(scope="module")
def evaluation():
    from experiments.f12_report import write_report

    return write_report()


def test_coverage_on_validation(evaluation):
    assert 0.88 <= evaluation["coverage"] <= 0.92


def test_width_vs_single_interval(evaluation):
    assert evaluation["median_width_s"] <= evaluation["single_median_width_s"]


def test_api_contract():
    from services.passenger_info.app import create_app
    from services.passenger_info.core import PassengerState

    class Store:
        tau = 1800

        def estimate(self, stop_id, line_id):
            if (stop_id, line_id) == ("S04", "19"):
                return T0, self.tau, 0, 1
            return None

        def stops(self):
            return [{"stop_id": "S04", "name": "Centro", "lines": ["19"]}]

    store = Store()
    state = PassengerState()
    client = TestClient(create_app(store, state))
    path = "/arrival?stop_id=S04&line_id=19"
    initial = client.get(path).json()
    assert initial == {"tau_s": 1800, "polled_at": T0.isoformat().replace("+00:00", "Z"),
                       "interval_s": None, "confidence": None, "calibration_version": None,
                       "low_confidence": False}
    state.set_calibration(Calibration(version=int(T0.timestamp()), valid_from=T0, alpha=0.1,
                                      cells=[dict(line_id="19", horizon_band="12-30",
                                                  band_group="early", q_lo_s=-5, q_hi_s=12,
                                                  n=220)]))
    status = BandStatus(line_id="19", direction_id=0, segment_id=1, band_start=T0,
                        indicator="cvh", status="outside", n_obs=10, value=1, los="F")
    state.set_status(status)
    assert client.get(path).json() == {**initial, "low_confidence": True, "confidence": 0.9,
                                       "calibration_version": int(T0.timestamp()),
                                       "interval_s": [1795, 1812]}
    state.set_status(status.model_copy(update={"indicator": "otp", "status": "insufficient_data",
                                               "band_start": T0 + timedelta(minutes=15)}))
    state.set_status(status)  # old duplicate must not roll the state back
    assert not client.get(path).json()["low_confidence"]
    for store.tau in (1801, 50):
        assert client.get(path).json()["interval_s"] is None
    assert client.get("/arrival?stop_id=missing&line_id=19").status_code == 404
    assert client.get("/stops").json() == store.stops()
    assert client.get(path, headers={"Origin": "http://localhost:3000"}).headers[
        "access-control-allow-origin"] == "*"
    assert client.options(path, headers={"Origin": "http://localhost:3000",
                                        "Access-Control-Request-Method": "POST"}).status_code == 400


def test_coverage_population_and_clipped_width():
    from analytics.calibrate import Fit
    from contracts.payloads import CalibrationCell
    from experiments.f12_report import score

    cell = CalibrationCell(line_id=None, horizon_band="0-3", band_group=None,
                           q_lo_s=-20, q_hi_s=4, n=100)
    rows = pd.DataFrame({"time_left_s": 10, "horizon_band": "0-3", "line_id": "19",
                         "band_group": "early", "error_s": [-10, 4, 5, None, None, None],
                         "outcome": ["fulfilled", "fulfilled", "fulfilled", "never_fulfilled",
                                     "censored", "excluded"]})
    scored = score(rows, Fit(0.1, [cell], (-5, 5), 100))
    assert scored.covered.tolist() == [True, True, False, False]
    assert scored.width_s.tolist() == [14] * 4
    assert scored.single_width_s.tolist() == [10] * 4
    assert scored.single_covered.tolist() == [False, True, True, False]


def test_recalibration_in_same_second_has_new_message_id(tmp_path, monkeypatch):
    from analytics import calibrate
    from contracts.envelope import Envelope
    from emtra_common.clock import ManualClock

    clock = ManualClock(T0)
    envelopes = []

    class Producer:
        def __init__(self, _config):
            pass

        def produce(self, topic, key, value, on_delivery):
            envelopes.append(Envelope[Calibration].model_validate_json(value))
            on_delivery(None, None)

        def flush(self, timeout):
            return 0

    monkeypatch.setattr(calibrate, "RUNS_ROOT", tmp_path)
    monkeypatch.setattr(calibrate, "SystemClock", lambda: clock)
    monkeypatch.setattr(calibrate, "Producer", Producer)
    monkeypatch.setattr(calibrate.time, "sleep", clock.advance)
    fit = calibrate.Fit(0.1, [], None, 0)
    first, second = calibrate.publish(fit), calibrate.publish(fit)
    assert first.version == int(first.valid_from.timestamp())
    assert second.version == int(second.valid_from.timestamp()) == first.version + 1
    assert envelopes[0].msg_id != envelopes[1].msg_id
