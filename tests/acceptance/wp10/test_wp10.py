"""WP10 acceptance: pairing, accuracy against truth, and independent cloud aggregation."""

import json
import os
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

from contracts.payloads import Arrival, make_envelope
from contracts.topics import load_topics
from emtra_common.config import ROOT
from emtra_common.corridor import load_corridor, service_datetime
from services.ingestor.batch import run_batch
from services.ingestor.core import ArrivalDeriver
from services.ingestor.sources import FileSource
from sim.run import run_sim
from tests.acceptance.wp07 import helpers as h

BANDS = ["0-3", "3-6", "6-12", "12-30"]
CELL = ["service_day", "line_id", "band_group", "horizon_band"]


def test_pairing_rules_unit():
    from analytics.f4 import estimate_outcomes, f4_metrics

    start = service_datetime(load_corridor(), "07:00")
    # The excluded row sets the observation end for every estimate (including another bus).
    polls = [("late", 0, 100), ("early", 0, 180), ("missing", 0, 10),
             ("reused", 400, 360), ("upper", 0, 1800), ("lower", 0, 720),
             ("outside", 0, 180), ("window", 0, 100), ("censored", 1791, 10),
             ("seen_censored", 1791, 10), ("over", 3600, 1801)]
    est = pd.DataFrame(polls, columns=["bus_id", "t", "time_left_s"]).assign(
        stop_id="S04", line_id="19", polled_at=lambda x: start + pd.to_timedelta(x.t, unit="s"))
    times = [("late", 130), ("early", 90), ("reused", 100), ("reused", 800), ("reused", 850),
             ("upper", 2160), ("lower", 480), ("outside", 301), ("window", 1900),
             ("missing", 1811), ("seen_censored", 1801)]
    arr = pd.DataFrame(times, columns=["bus_id", "t"]).assign(
        stop_id="S04", line_id="19", arrival_time=lambda x: start + pd.to_timedelta(x.t, unit="s"))
    out = estimate_outcomes(est, arr).set_index("bus_id")
    assert len(out) == len(est)
    assert out.loc["late", "error_s"] == 30
    assert out.loc["early", "error_s"] == -90
    assert out.loc["reused", "error_s"] == 40
    assert out.loc["window", "error_s"] == 1800
    assert out.loc["missing", "outcome"] == "never_fulfilled"
    assert out.loc["over", "outcome"] == "excluded"
    assert out.loc["censored", "outcome"] == out.loc["seen_censored", "outcome"] == "censored"
    assert list(out.loc[["late", "early", "reused", "upper"], "horizon_band"]) == BANDS
    assert out.loc[["early", "lower", "upper"], "within_tolerance"].all()
    assert not out.loc["outside", "within_tolerance"]
    metrics = f4_metrics(out, by=["horizon_band"]).set_index("horizon_band")
    cell = metrics.loc["0-3"]
    assert (cell.n, cell.n_censored) == (3, 2)
    assert cell.share_never_fulfilled == pytest.approx(1 / 3)
    assert (cell.mae_s, cell.median_signed_error_s, cell.share_within_tolerance) == (915, 915, 0.5)
    accounted = metrics.n.sum() + metrics.n_censored.sum() + (out.outcome == "excluded").sum()
    assert accounted == len(est)


def test_f4_vs_truth(tmp_path):
    from analytics.f4 import estimate_outcomes, f4_metrics

    run = run_sim(3000, tmp_path / "world", hours=3)
    run_batch(run)
    estimates = pd.read_parquet(run / "estimates.parquet")

    def mae(source):
        outcomes = estimate_outcomes(estimates, pd.read_parquet(run / source))
        return f4_metrics(outcomes, by=["horizon_band"]).set_index("horizon_band").mae_s

    delta = (mae("arrivals.parquet") - mae("truth_arrivals.parquet")).abs()
    assert set(delta.index) == set(BANDS)
    assert (delta <= 5).all(), delta


def _publish_hour(world):
    """Replay a simulated hour through the Ingestor core onto its real fog topics."""
    topics = load_topics()
    client = h.mqtt_client("pub-wp10")
    deriver = ArrivalDeriver()
    count = 0
    try:
        for s in FileSource(world / "raw/snapshots.jsonl.gz").snapshots():
            messages = [("emtra.snapshot", topics.mqtt_topic("fog/snapshots/{stop_id}",
                                                              stop_id=s.stop_id), s)]
            for a in deriver.process(s):
                if isinstance(a, Arrival):
                    topic = topics.mqtt_topic("fog/arrivals/{line_id}/{direction_id}",
                                              line_id=a.line_id, direction_id=a.direction_id)
                    messages.append(("emtra.arrival", topic, a))
            for name, topic, payload in messages:
                env = make_envelope(name, payload, producer="wp10", produced_at=s.polled_at)
                info = client.publish(topic, env.model_dump_json(), qos=1)
                count += 1
        info.wait_for_publish(timeout=30)
        assert info.is_published()
    finally:
        client.disconnect()
        client.loop_stop()
    return count


@pytest.mark.integration
def test_dbt_matches_reference(tmp_path):
    from analytics.f4 import estimate_outcomes, f4_metrics

    world = run_sim(3000, tmp_path / "world", hours=1)
    lake, outbox = tmp_path / "raw", tmp_path / "outbox.sqlite"
    bridge_id, group = "bridge-wp10", "sink-wp10"
    h.stack_up()
    h.stop_processes()
    h.reset_kafka_topics()
    h.reset_mqtt()
    # Clear this persistent session too, including messages queued by other WPs.
    clean = h.mqtt_client(bridge_id)
    clean.disconnect()
    clean.loop_stop()
    cfg = h.cloud_config(tmp_path, bridge={"outbox_path": str(outbox), "mqtt_client_id": bridge_id,
                                          "consumer_group": bridge_id},
                         sink={"lake_dir": str(lake), "group_id": group})
    with ExitStack() as processes:
        for module, ready in [("services.bridge", "bridge"), ("services.cloud_sink", "sink")]:
            proc = h.start(module, tmp_path / f"{ready}.log", "--config", str(cfg),
                           ready=f"{ready} ready")
            processes.callback(h.stop, proc)
        count = _publish_hour(world)
        h.wait_until(lambda: h.outbox_counts(outbox) == (count, 0), 120, "all fog messages")
        topics = ["emtra.snapshots.v1", "emtra.arrivals.v1"]
        h.wait_until(lambda: h.sink_caught_up(group, topics), 90, "sink commits")
    wh = tmp_path / "wh.duckdb"
    env = {**os.environ, "EMTRA_DUCKDB": str(wh), "DBT_TARGET_PATH": str(tmp_path / "target"),
           "DBT_LOG_PATH": str(tmp_path / "logs")}
    args = ["--project-dir", "cloud/dbt", "--profiles-dir", "cloud/dbt",
            "--vars", json.dumps({"lake_dir": str(lake)})]
    for cmd in ("run", "test"):
        subprocess.run([Path(sys.executable).with_name("dbt"), cmd, *args], cwd=ROOT, env=env,
                       check=True, timeout=300)
    with duckdb.connect(str(wh), read_only=True) as db:
        estimates = db.table("stg_snapshots").df()
        arrivals = db.table("stg_arrivals").df()
        mart = db.table("mart_f4_accuracy").df()
    assert len(estimates) and len(arrivals)
    py = f4_metrics(estimate_outcomes(estimates, arrivals), by=CELL)
    mart["service_day"] = pd.to_datetime(mart.service_day).dt.date
    py, sql = [frame.set_index(CELL, verify_integrity=True).sort_index() for frame in (py, mart)]
    pd.testing.assert_index_equal(py.index, sql.index)
    assert sql.n.sum() > 0 and sql.n_censored.sum() > 0
    for col in ("n", "n_censored"):
        np.testing.assert_array_equal(py[col], sql[col])
    for col in ("mae_s", "median_signed_error_s"):
        assert py[col].isna().equals(sql[col].isna())
        assert ((py[col] - sql[col]).dropna().abs() < 0.5).all()
    for col in ("share_within_tolerance", "share_never_fulfilled"):
        np.testing.assert_allclose(py[col], sql[col], rtol=0, atol=1e-6, equal_nan=True)
