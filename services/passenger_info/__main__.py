"""Live PassengerInfo adapter: retained MQTT calibration and status, FogStore and HTTP."""

import argparse
import logging
import threading
from datetime import datetime

import paho.mqtt.client as mqtt
import psycopg
import uvicorn
from pydantic import ValidationError

from contracts.envelope import Envelope
from contracts.passenger import PassengerStop
from contracts.payloads import BandStatus, Calibration
from contracts.topics import load_topics
from emtra_common import mqtt as emqtt
from emtra_common.config import load_infra
from emtra_common.db import connect
from emtra_common.health import Heartbeat
from services.passenger_info.app import create_app
from services.passenger_info.config import config
from services.passenger_info.core import PassengerState

log = logging.getLogger("passenger_info")


# The order defines the next bus: latest poll of the pair, then shortest wait.
NEXT_BUSES = """
    SELECT e.polled_at, e.time_left_s, e.direction_id, s.segment_id
    FROM estimates e LEFT JOIN stops s USING (stop_id)
    WHERE e.stop_id = %s AND e.line_id = %s
    ORDER BY e.polled_at DESC, e.time_left_s, e.bus_id LIMIT %s
"""
AS_OF = "SELECT max(polled_at) FROM estimates"


class FogStore:
    def estimate(self, stop_id: str, line_id: str):
        with connect() as db:
            return db.execute(NEXT_BUSES, (stop_id, line_id, 1)).fetchone()

    def as_of(self) -> datetime | None:
        with connect() as db:
            return db.execute(AS_OF).fetchone()[0]

    def board(self, stop_id: str) -> tuple[datetime | None, list[tuple]]:
        """Event time and, per line of the stop, its timetable and two nearest estimates."""
        with connect() as db:
            pairs = db.execute("""
                SELECT line_id, direction_id, array_agg(sched_arrival ORDER BY sched_arrival)
                FROM schedule WHERE stop_id = %s
                GROUP BY line_id, direction_id ORDER BY line_id, direction_id
            """, (stop_id,)).fetchall()
            lines = [(line, direction, sched,
                      db.execute(NEXT_BUSES, (stop_id, line, 2)).fetchall())
                     for line, direction, sched in pairs]
            # read last, so that no estimate above is later than as_of
            return db.execute(AS_OF).fetchone()[0], lines

    def stops(self) -> list[PassengerStop]:
        with connect() as db:
            rows = db.execute("""
                SELECT s.stop_id, s.name, array_remove(array_agg(DISTINCT t.line_id
                       ORDER BY t.line_id), NULL)
                FROM stops s LEFT JOIN schedule t USING (stop_id)
                GROUP BY s.stop_id ORDER BY s.stop_sequence
            """)
            return [PassengerStop(stop_id=stop, name=name, lines=lines)
                    for stop, name, lines in rows]

    def replace(self, cal: Calibration | None):
        with connect() as db, db.cursor() as cur:
            cur.execute("DELETE FROM calibration_cells")
            if cal is not None:
                cur.executemany("""
                    INSERT INTO calibration_cells (version, valid_from, alpha, line_id,
                        horizon_band, band_group, q_lo_s, q_hi_s, n)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """, [(cal.version, cal.valid_from, cal.alpha, c.line_id, c.horizon_band,
                       c.band_group, c.q_lo_s, c.q_hi_s, c.n) for c in cal.cells])


class Subscriber:
    def __init__(self, client_id: str, state: PassengerState, store: FogStore):
        self.state, self.store = state, store
        self.stopping = threading.Event()
        topics = load_topics()
        self.calibration = topics.mqtt_topic("calibration/current")
        self.status = topics.mqtt_filter("fog/status/{line_id}/{direction_id}/{segment_id}")
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id,
                                  clean_session=True)
        self.client.on_connect = lambda c, *_: c.subscribe([(self.calibration, 1),
                                                             (self.status, 1)])
        self.client.on_message = self.receive

    def receive(self, _client, _userdata, msg):
        try:
            if msg.topic != self.calibration:
                if msg.payload:
                    status = Envelope[BandStatus].model_validate_json(msg.payload).payload
                    self.state.set_status(status)
                else:
                    line, direction, segment = msg.topic.split("/")[-3:]
                    self.state.status.pop((line, int(direction), int(segment)), None)
                return
            cal = Envelope[Calibration].model_validate_json(msg.payload).payload if msg.payload \
                else None
        except (ValidationError, ValueError) as err:
            log.warning("Invalid retained message on %s: %s", msg.topic, err)
            return
        current = self.state.current
        if current and cal and current[0].version >= cal.version:
            return
        while not self.stopping.is_set():
            try:
                self.store.replace(cal)
                break
            except psycopg.OperationalError:
                log.exception("Could not replace calibration cells")
                self.stopping.wait(load_infra().heartbeat_interval_s)
        else:
            return
        if cal is None:
            self.state.current = None
        else:
            self.state.set_calibration(cal)


def main() -> None:
    cfg = config()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-id", default="passenger-info")
    parser.add_argument("--port", type=int, default=cfg.port)
    args = parser.parse_args()
    state, store = PassengerState(), FogStore()
    sub = Subscriber(args.client_id, state, store)
    emqtt.connect(sub.client)
    sub.client.loop_start()
    heartbeat = Heartbeat("passenger_info")
    heartbeat.start()
    try:
        uvicorn.run(create_app(store, state), host=cfg.host, port=args.port)
    finally:
        sub.stopping.set()
        sub.client.disconnect()
        sub.client.loop_stop()
        heartbeat.stop()


if __name__ == "__main__":
    main()
