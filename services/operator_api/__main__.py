"""Live OperatorAPI: FogStore recommendations in, decisions out on MQTT fog/decisions/{alert_id}
(python -m services.operator_api).

decided_at is event time: the latest watermark the fog has seen (fog/watermark), never earlier
than the recommendation's own event time. The decision is stored by the Monitor when it comes
back on MQTT (spec 9.4), like every other loop event.
"""

import logging
import threading
import time
import uuid
from datetime import UTC, datetime

import paho.mqtt.client as mqtt
import uvicorn

from contracts.envelope import Envelope
from contracts.payloads import Decision, Recommendation, Watermark, make_envelope
from contracts.topics import load_topics
from emtra_common import mqtt as emqtt
from emtra_common.db import connect
from emtra_common.health import Heartbeat
from services.operator_api.app import create_app
from services.operator_api.config import load_operator_api_config
from services.operator_api.core import StoredRecommendation

PRODUCER = "operator_api"
log = logging.getLogger(PRODUCER)


class FogStore:
    def recommendations(self, alert_id: uuid.UUID) -> list[StoredRecommendation]:
        with connect() as c:
            rows = c.execute("SELECT event_time, recommendation_id, alert_id, fallback, runtime_s, "
                             "replications, candidates FROM recommendations WHERE alert_id = %s",
                             (alert_id,)).fetchall()
        return [StoredRecommendation(r[0], Recommendation(
            recommendation_id=r[1], alert_id=r[2], fallback=r[3], runtime_s=r[4],
            replications=r[5], candidates=r[6])) for r in rows]

    def decided_recommendation(self, alert_id: uuid.UUID) -> uuid.UUID | None:
        with connect() as c:
            row = c.execute("SELECT recommendation_id FROM decisions WHERE alert_id = %s",
                            (alert_id,)).fetchone()
        return None if row is None else row[0]


class Fog:
    """MQTT side: the watermark as the event clock, and the decision publisher."""

    def __init__(self, timeout_s: float) -> None:
        self.timeout_s = timeout_s
        self.watermark: datetime | None = None
        self.topic = load_topics().mqtt_prefix + "fog/watermark"
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="operator-api",
                                  clean_session=True)
        self.client.on_connect = lambda c, *_: c.subscribe(self.topic, qos=1)
        self.client.on_message = self._on_message
        self.decisions = 0

    def _on_message(self, _c: mqtt.Client, _u: object, m: mqtt.MQTTMessage) -> None:
        w = Envelope[Watermark].model_validate_json(m.payload).payload.watermark
        if self.watermark is None or w > self.watermark:
            self.watermark = w

    def now(self) -> datetime | None:
        return self.watermark

    def publish(self, d: Decision) -> None:
        env = make_envelope("emtra.decision", d, producer=PRODUCER,
                            produced_at=datetime.now(UTC),     # latency measurement only
                            correlation_id=d.alert_id)
        topic = load_topics().mqtt_topic("fog/decisions/{alert_id}", alert_id=d.alert_id)
        info = self.client.publish(topic, env.model_dump_json(), qos=1)
        info.wait_for_publish(timeout=self.timeout_s)
        if not info.is_published():
            raise RuntimeError("the broker did not acknowledge the decision")
        self.decisions += 1
        log.info("decision %s on %s: %s %s", d.decision_id, d.recommendation_id, d.choice,
                 d.action)

    def start(self) -> None:
        emqtt.connect(self.client)
        self.client.loop_start()

    def stop(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    cfg = load_operator_api_config()
    fog = Fog(cfg.publish_timeout_s)
    fog.start()
    hb = Heartbeat(PRODUCER, lambda: {"decisions": fog.decisions})
    hb.start()
    server = uvicorn.Server(uvicorn.Config(create_app(FogStore(), fog.publish, fog.now),
                                           host=cfg.host, port=cfg.port, log_level="warning"))

    def announce() -> None:
        while not server.started:
            time.sleep(0.05)
        log.info("operator_api ready on http://%s:%d", cfg.host, cfg.port)

    threading.Thread(target=announce, daemon=True).start()
    try:
        server.run()                  # handles SIGINT / SIGTERM
    finally:
        hb.stop()
        fog.stop()


if __name__ == "__main__":
    main()
