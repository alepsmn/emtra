"""Exercise the manual demo with a delayed operator and an independent MQTT poll witness."""

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime

import httpx
import paho.mqtt.client as mqtt
import pytest

from contracts.topics import load_topics
from emtra_common import mqtt as emqtt
from emtra_common.config import CONFIG_DIR
from experiments import live
from experiments.runner import RUNS_ROOT
from scripts import demo_final


@pytest.mark.slow
@pytest.mark.integration
def test_live_operator_pause(monkeypatch):
    selection = json.loads((CONFIG_DIR / "demo/final_selection.json").read_text())
    aid = selection["alert_id"]
    topics = load_topics()
    rec_topic = topics.mqtt_topic("fog/recommendations/{alert_id}", alert_id=aid)
    samples, offers = [], []
    offered, subscribed = threading.Event(), threading.Event()

    def observe(_client, _userdata, msg):
        data = json.loads(msg.payload)
        if msg.topic == rec_topic:
            offers.append((time.monotonic(), data["payload"]))
            offered.set()
        else:
            samples.append((time.monotonic(), datetime.fromisoformat(data["polled_at"])))

    def operator():
        assert offered.wait(210), "no live recommendation for the selected alert"
        started, rec = offers[0]
        time.sleep(2)  # let the last in-flight poll reach the observer
        frozen = samples[-1]
        time.sleep(max(0, started + 20 - time.monotonic()))
        last = samples[-1]
        with httpx.Client() as client:
            decision = live.decide(client, rec, "wp12-delayed-operator")
        assert decision and decision["choice"] == 1
        assert last == frozen, "world published a new poll during the operator pause"
        return frozen, started + 20

    # Install the witness after the clean broker starts and before the unmodified world starts.
    real_world = live.world

    @contextmanager
    def observed_world(*args):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="wp12-pause-witness",
                             clean_session=True)
        client.on_connect = lambda c, *_: c.subscribe([
            (topics.mqtt_topic("sim/raw/{stop_id}", stop_id="S04"), 1), (rec_topic, 1)])
        client.on_subscribe = lambda *_: subscribed.set()
        client.on_message = observe
        emqtt.connect(client)
        client.loop_start()
        try:
            assert subscribed.wait(10)
            with ThreadPoolExecutor(1) as pool:
                reply = pool.submit(operator)
                with real_world(*args) as world:
                    yield world
                frozen, resumed = reply.result()
            after = [(t, s) for t, s in samples if t >= resumed]
            assert len(after) >= 3 and after[0][0] - resumed < 1.5
            for t, s in after:
                assert (s - frozen[1]).total_seconds() <= 60 * (t - resumed) + 35
        finally:
            client.disconnect()
            client.loop_stop()

    monkeypatch.setenv("DEMO_MANUAL", "1")
    monkeypatch.setattr(live, "world", observed_world)
    demo_final.main()
    record = json.loads((RUNS_ROOT / "demo-final/manual/results.json").read_text())
    assert record["pauses"] == ["decision"]
    assert 19 <= record["total_s"] <= 21
