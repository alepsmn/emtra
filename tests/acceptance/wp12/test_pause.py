"""Observe a live world's polls across a 20-second operator pause on MQTT."""

import json
import time
import uuid
from datetime import datetime

import paho.mqtt.client as mqtt
import pytest

from contracts.payloads import make_envelope
from emtra_common import mqtt as emqtt
from experiments import live
from tests.acceptance.wp09 import helpers


@pytest.mark.slow
@pytest.mark.integration
def test_live_operator_pause(tmp_path):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="wp12-pause-operator",
                         clean_session=True)
    samples = []

    def observe(_client, _userdata, msg):
        samples.append((time.monotonic(), datetime.fromisoformat(json.loads(msg.payload)
                                                                 ["polled_at"])))

    client.on_message = observe
    client.on_connect = lambda c, *_: c.subscribe("emtra/v1/sim/raw/S04", 1)
    emqtt.connect(client)
    client.loop_start()
    try:
        with live.world(tmp_path, 32, .20, "--pause") as world:
            live.wait_for(lambda: len(samples) >= 5, 15, "pre-pause polls")
            alert = uuid.uuid4()
            rec = helpers.recommendation(alert, False)
            now = samples[-1][1]
            envelope = make_envelope("emtra.recommendation", rec, producer="wp12-test",
                                     produced_at=now, event_time=now, correlation_id=alert)
            client.publish(f"emtra/v1/fog/recommendations/{alert}", envelope.model_dump_json(),
                           qos=1).wait_for_publish(5)
            start = time.monotonic()
            time.sleep(2)
            frozen = samples[-1]
            time.sleep(max(0, start + 20 - time.monotonic()))
            assert samples[-1] == frozen
            d = helpers.decision(rec, 1, now)
            env = make_envelope("emtra.decision", d, producer="wp12-test", produced_at=now,
                                correlation_id=alert)
            client.publish(f"emtra/v1/fog/decisions/{alert}", env.model_dump_json(),
                           qos=1).wait_for_publish(5)
            resumed = time.monotonic()
            assert world.wait(timeout=20) == 0
            after = [(t, s) for t, s in samples if t >= resumed]
            assert len(after) >= 3
            assert after[0][0] - resumed < 1.5
            for t, s in after:
                assert (s - frozen[1]).total_seconds() <= 60 * (t - resumed) + 35
            record = json.loads((tmp_path / "world/pauses.json").read_text())
            assert record["pauses"] == ["decision"]
            assert 19 <= record["total_s"] <= 21
    finally:
        client.disconnect()
        client.loop_stop()
