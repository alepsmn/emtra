"""Clean local stack, subscribed MQTT witness and rank-one operator for WP12."""

import json
import shutil
import subprocess
import sys
import threading
import time
from contextlib import ExitStack, contextmanager
from datetime import datetime
from pathlib import Path

import httpx
import paho.mqtt.client as mqtt
from pydantic import BaseModel

from contracts.topics import load_topics
from emtra_common import mqtt as emqtt
from emtra_common.config import CONFIG_DIR, ROOT, load_model
from emtra_common.corridor import load_corridor, service_datetime
from emtra_common.db import connect
from scripts.demo_v1_check import load_demo, wait_ready
from services.bridge.core import Router
from services.operator_api.config import load_operator_api_config
from services.passenger_info.config import config as passenger_config

COMPOSE = ["docker", "compose", "-f", "infra/docker-compose.yml"]
PY = sys.executable


class LiveConfig(BaseModel):
    start: str
    faults: str
    speed: float
    demo_hours: float
    e5_hours: float
    outage_at: str
    outage_s: float
    load_rps: int
    load_s: int
    drain_timeout_s: float


def config():
    return load_model(CONFIG_DIR / "demo/final.yaml", LiveConfig)


def local(hhmm):
    return service_datetime(load_corridor(), hhmm)


def api(passenger=False):
    cfg = passenger_config() if passenger else load_operator_api_config()
    return f"http://{cfg.host}:{cfg.port}"


def scalar(query, args=()):
    with connect() as db:
        return db.execute(query, args).fetchone()[0]


def wait_for(predicate, timeout, description):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if result := predicate():
            return result
        time.sleep(.1)
    raise TimeoutError(description)


@contextmanager
def process(module, log, *args):
    with log.open("w") as stream:
        child = subprocess.Popen([PY, "-m", module, *map(str, args)], stdout=stream,
                                 stderr=subprocess.STDOUT)
        try:
            yield child
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()


@contextmanager
def stack(out):
    subprocess.run(["make", "check-live-processes"], check=True)
    for name in ("bridge", "lake"):
        path = ROOT / "data" / name
        if path.exists():
            shutil.rmtree(path)
    subprocess.run([*COMPOSE, "down", "-v", "--remove-orphans"], check=True)
    subprocess.run([*COMPOSE, "up", "-d", "--wait", "--wait-timeout", "90"], check=True)
    for command in (["emtra_common.reset"], ["emtra_common.reference", "load"],
                    ["infra.kafka.create_topics"]):
        subprocess.run([PY, "-m", *command], check=True)
    with ExitStack() as children:
        services = ["bridge", "cloud_sink", "ingestor", "reliability_monitor", "action_planner",
                    "operator_api", "passenger_info"]
        for svc in services:
            args = ["--speed", config().speed] if svc == "reliability_monitor" else []
            children.enter_context(process(f"services.{svc}", out / f"{svc}.log", *args))
        wait_ready(load_demo().model_copy(update={"services": services}))
        yield


class Observer:
    """Single MQTT network thread. Snapshot shared state under the same lock as the writer."""

    def __init__(self, label):
        self.lock = threading.Lock()
        self.ids = set()
        self.events = []
        self.watermark = None
        self.router = Router(load_topics())
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id=f"wp12-{label}-witness", clean_session=True)
        self.ready = threading.Event()
        self.client.on_connect = lambda c, *_: c.subscribe(load_topics().mqtt_prefix + "fog/#", 1)
        self.client.on_subscribe = lambda _c, _u, _m, codes, _p: (
            self.ready.set() if all(not code.is_failure for code in codes) else None)
        self.client.on_message = self.receive

    def receive(self, _client, _userdata, msg):
        env = json.loads(msg.payload)
        schema = env["schema_name"]
        with self.lock:
            if self.router.to_kafka(msg.topic):
                self.ids.add(env["msg_id"])
            if schema == "emtra.watermark":
                self.watermark = datetime.fromisoformat(env["event_time"])
            if schema in {"emtra.alert", "emtra.recommendation_request", "emtra.recommendation",
                          "emtra.decision", "emtra.recovery"}:
                self.events.append((time.monotonic(), env))

    def snapshot(self):
        with self.lock:
            return self.watermark, self.events.copy()

    def __enter__(self):
        emqtt.connect(self.client)
        self.client.loop_start()
        if not self.ready.wait(10):
            self.__exit__(None, None, None)
            raise TimeoutError("MQTT witness SUBACK")
        return self

    def __exit__(self, *exc):
        self.client.disconnect()
        self.client.loop_stop()


def world(out, seed, hours, *extra):
    cfg = config()
    return process("sim.world", out / "world.log", "--seed", seed, "--speed", cfg.speed,
                   "--start", cfg.start, "--hours", hours, "--faults", cfg.faults,
                   "--out", out / "world", *extra)


def decide(client: httpx.Client, rec: dict, operator: str):
    body = {"alert_id": rec["alert_id"], "recommendation_id": rec["recommendation_id"],
            "operator_id": operator, "choice": 1}
    response = client.post(api() + "/decisions", json=body)
    if response.status_code == 201:
        return response.json()
    if response.status_code in (404, 409):  # MQTT can precede persistence or a newer ranking.
        return None
    response.raise_for_status()


def write_result(path: Path, result: dict):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, indent=2, default=str) + "\n")
    tmp.replace(path)
