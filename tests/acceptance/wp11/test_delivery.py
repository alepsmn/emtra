import json
import socket
import subprocess
from contextlib import ExitStack
from datetime import timedelta

import httpx
import pandas as pd
import pytest

from contracts.envelope import Envelope
from contracts.payloads import Calibration
from contracts.topics import load_topics
from emtra_common.config import ROOT
from emtra_common.db import apply_migrations, connect
from emtra_common.reference import load
from tests.acceptance.wp07 import helpers as h


@pytest.mark.integration
def test_calibration_reaches_fog(tmp_path):
    subprocess.run(["make", "check-live-processes"], cwd=ROOT, check=True)
    h.stack_up()
    apply_migrations()
    load()
    h.reset_kafka_topics()
    h.reset_mqtt()
    clean = h.mqtt_client("bridge-wp11")
    clean.disconnect()
    clean.loop_stop()
    cfg = h.cloud_config(tmp_path, bridge={"outbox_path": str(tmp_path / "outbox.sqlite"),
                                          "mqtt_client_id": "bridge-wp11",
                                          "consumer_group": "bridge-wp11"},
                         sink={"lake_dir": str(tmp_path / "lake"), "group_id": "sink-wp11"})
    run = tmp_path / "day"
    run.mkdir()
    (run / "manifest.json").write_text(json.dumps({"root_seed": 2000}))
    polls = pd.date_range(h.T0, periods=250, freq="30s")
    estimates = pd.DataFrame({"stop_id": "S04", "line_id": "19", "bus_id": polls.astype(str),
                              "polled_at": polls, "time_left_s": 90})
    estimates.to_parquet(run / "estimates.parquet")
    estimates.assign(arrival_time=polls + pd.Timedelta(seconds=95)).to_parquet(
        run / "arrivals.parquet")

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with ExitStack() as cleanup:
        bridge = h.start("services.bridge", tmp_path / "bridge.log", "--config", str(cfg),
                         ready="bridge ready")
        cleanup.callback(h.stop, bridge)
        subprocess.run(["make", "calibrate", f"RUNS={run}"], cwd=ROOT, check=True, timeout=60)
        topic = load_topics().mqtt_topic("calibration/current")
        records = h.read_topic("emtra.calibration.v1")
        assert len(records) == 1 and records[0][0] == "current"
        h.wait_until(lambda: h.late_subscriber(topic) is not None, 45, "retained calibration")
        retained = h.late_subscriber(topic)
        assert retained.retain
        env = Envelope[Calibration].model_validate_json(retained.payload)
        assert str(env.msg_id) == records[0][1]["msg_id"]
        cal = env.payload
        assert cal.version == int(cal.valid_from.timestamp())

        # Independent line and buses keep this query isolated from previous integration runs.
        with connect() as db:
            for age, bus, tau in [(30, "older", 10), (0, "near", 90), (0, "far", 160)]:
                db.execute("INSERT INTO estimates VALUES (%s,'S04','wp11',0,%s,%s,0) "
                           "ON CONFLICT DO NOTHING", (h.T0 - timedelta(seconds=age), bus, tau))
        passenger = h.start("services.passenger_info", tmp_path / "passenger.log",
                            "--client-id", "passenger-wp11", "--port", str(port))
        cleanup.callback(h.stop, passenger)
        with httpx.Client(base_url=f"http://127.0.0.1:{port}") as client:
            def delivered():
                assert passenger.poll() is None, (tmp_path / "passenger.log").read_text()
                try:
                    r = client.get("/arrival", params={"stop_id": "S04", "line_id": "wp11"})
                except httpx.ConnectError:
                    return False
                return r.json().get("calibration_version") == cal.version

            h.wait_until(delivered, 30, "late passenger subscriber sees the Kafka version")
            arrival = client.get("/arrival?stop_id=S04&line_id=wp11").json()
            assert arrival["tau_s"] == 90 and arrival["interval_s"] == [95, 95]
            assert "Ocupación no disponible" in client.get("/").text
            stops = client.get("/stops").json()
            assert "19" in next(s["lines"] for s in stops if s["stop_id"] == "S04")
            # A second fit from the same directory replaces the first cell set, including
            # removal of the old horizon. Kafka, the retained topic, HTTP and SQL must agree.
            estimates.assign(time_left_s=240).to_parquet(run / "estimates.parquet")
            subprocess.run(["make", "calibrate", f"RUNS={run}"], cwd=ROOT, check=True, timeout=60)
            second = h.read_topic("emtra.calibration.v1")
            assert len(second) == 2 and second[1][1]["msg_id"] != str(env.msg_id)
            cal = Envelope[Calibration].model_validate(second[1][1]).payload
            assert cal.version > env.payload.version
            h.wait_until(delivered, 30, "replacement calibration")
            assert client.get("/arrival?stop_id=S04&line_id=wp11").json()["interval_s"] is None
            retained = h.late_subscriber(topic)
            assert retained.retain
            assert Envelope[Calibration].model_validate_json(retained.payload).payload == cal
        with connect() as db:
            assert db.execute("SELECT version, count(*) FROM calibration_cells GROUP BY version"
                              ).fetchall() == [(cal.version, len(cal.cells))]
            assert db.execute("SELECT status FROM service_health WHERE service='passenger_info'"
                              ).fetchone() == ("ok",)
