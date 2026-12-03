"""Live world: the same engine on a real-time SimPy environment, publishing snapshots on MQTT.

python -m sim.world --seed N --speed 60 [--faults faults.yaml] [--start HH:MM] [--hours H]

Decisions (WP9, spec 9.2 and 9.5): the MQTT callbacks only put messages in a queue; a SimPy
process (`WorldControl.run`) applies them at its next step. A hold decision installs
`HoldPolicy(**params)` on the chosen line and control point from `decided_at` (or from the step,
if that is later) until the alert's recovery arrives; `declined` installs nothing. Optional demo
pause: see config/world.yaml.
"""

import argparse
import json
import queue
import signal
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt
import simpy
from pydantic import BaseModel, ConfigDict

from contracts.envelope import Envelope
from contracts.payloads import Decision, Recommendation, Recovery
from contracts.topics import load_topics
from emtra_common.config import CONFIG_DIR, ROOT, load_model
from emtra_common.corridor import load_corridor, service_datetime
from emtra_common.mqtt import connect, make_client
from sim.engine import Engine
from sim.faults import load_faults
from sim.params import load_sim_config
from sim.policy import BusView, HoldPolicy, StopView
from sim.run import write_run


class WorldConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    control_step_s: float
    pause_on_recommendation: bool
    pause_max_wall_s: float


def load_world_config() -> WorldConfig:
    return load_model(CONFIG_DIR / "world.yaml", WorldConfig)


class WorldControl:
    """The control policy of the live world, fed by messages from other threads.

    on_decision / on_recovery / on_recommendation may be called from any thread: they only
    enqueue. `run` is the SimPy process that applies the queue, one step every
    `control_step_s`; `hold_seconds` is the ControlPolicy the engine asks.
    """

    def __init__(self, cfg: WorldConfig, start: datetime) -> None:
        self.cfg, self.start = cfg, start
        self._inbox: queue.Queue[tuple[str, object]] = queue.Queue()
        self._pending: dict[uuid.UUID, tuple[float, HoldPolicy]] = {}   # alert -> (from, hold)
        self._installed: dict[uuid.UUID, HoldPolicy] = {}
        self._closed: set[uuid.UUID] = set()      # alerts whose recovery arrived
        self._recommended: set[uuid.UUID] = set()
        self._decision_received = threading.Condition()
        self._decisions: set[uuid.UUID] = set()
        self.pause_wall_s: list[float] = []
        self.pauses: list[str] = []               # why each pause ended: decision | timeout

    # -- any thread ----------------------------------------------------------------------
    def on_decision(self, d: Decision) -> None:
        self._inbox.put(("decision", d))
        with self._decision_received:
            self._decisions.add(d.alert_id)
            self._decision_received.notify_all()

    def on_recovery(self, alert_id: uuid.UUID) -> None:
        self._inbox.put(("recovery", alert_id))

    def on_recommendation(self, alert_id: uuid.UUID) -> None:
        self._inbox.put(("recommendation", alert_id))

    # -- SimPy thread --------------------------------------------------------------------
    def installed(self) -> dict[uuid.UUID, HoldPolicy]:
        return dict(self._installed)

    def hold_seconds(self, bus: BusView, stop: StopView, now: float) -> float:
        return max((p.hold_seconds(bus, stop, now) for p in self._installed.values()),
                   default=0.0)

    def run(self, env: simpy.Environment):  # noqa: ANN201
        while True:
            yield env.timeout(self.cfg.control_step_s)
            pending = self._apply(env.now)
            if self.cfg.pause_on_recommendation:
                for alert_id in pending:
                    started = time.monotonic()
                    with self._decision_received:
                        resumed = self._decision_received.wait_for(
                            lambda aid=alert_id: aid in self._decisions, self.cfg.pause_max_wall_s)
                    self.pause_wall_s.append(time.monotonic() - started)
                    self.pauses.append("decision" if resumed else "timeout")
                    if isinstance(env, simpy.rt.RealtimeEnvironment):
                        env.env_start = env.now  # sync() resets only the wall origin
                        env.sync()

    def _apply(self, now: float) -> list[uuid.UUID]:
        """Apply queued events; return newly recommended alerts in arrival order."""
        pending = []
        while True:
            try:
                kind, msg = self._inbox.get_nowait()
            except queue.Empty:
                break
            if kind == "decision":
                assert isinstance(msg, Decision)
                if (msg.action == "hold" and msg.alert_id not in self._closed
                        and msg.alert_id not in self._installed):
                    t = (msg.decided_at - self.start).total_seconds()
                    self._pending[msg.alert_id] = (t, HoldPolicy(**msg.params))
            elif kind == "recovery":
                assert isinstance(msg, uuid.UUID)
                self._closed.add(msg)
                self._pending.pop(msg, None)
                self._installed.pop(msg, None)
            elif isinstance(msg, uuid.UUID) and msg not in self._recommended:
                self._recommended.add(msg)
                pending.append(msg)
        for alert_id, (t, hold) in list(self._pending.items()):
            if t <= now:
                self._installed[alert_id] = hold
                del self._pending[alert_id]
        return pending


def _subscribe(ctl: WorldControl, seed: int) -> mqtt.Client:
    """Clean-session subscriber: the world reacts only to what arrives while it runs."""
    topics = load_topics()
    pre = topics.mqtt_prefix
    filters = {pre + "fog/decisions/": Decision, pre + "fog/recoveries/": Recovery,
               pre + "fog/recommendations/": Recommendation}

    def on_message(_c: mqtt.Client, _u: object, m: mqtt.MQTTMessage) -> None:
        for prefix, model in filters.items():
            if m.topic.startswith(prefix):
                p = Envelope[model].model_validate_json(m.payload).payload  # type: ignore[valid-type]
                if isinstance(p, Decision):
                    ctl.on_decision(p)
                elif isinstance(p, Recovery):
                    ctl.on_recovery(p.alert_id)
                elif isinstance(p, Recommendation):
                    ctl.on_recommendation(p.alert_id)

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-world-{seed}-control",
                    clean_session=True)
    c.on_message = on_message
    c.on_connect = lambda cl, *_: [cl.subscribe(f + "#", qos=1) for f in filters]
    connect(c)
    c.loop_start()
    return c


def _raise_interrupt(signum: int, frame: object) -> None:
    raise KeyboardInterrupt


def main() -> None:
    # A background shell job starts with SIGINT ignored, so Python would never raise
    # KeyboardInterrupt; install the handler explicitly for both signals.
    signal.signal(signal.SIGINT, _raise_interrupt)
    signal.signal(signal.SIGTERM, _raise_interrupt)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--speed", type=float, default=60.0)
    ap.add_argument("--start", default=None, help="HH:MM Madrid time, band-aligned")
    ap.add_argument("--hours", type=float, default=None)
    ap.add_argument("--faults", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--pause", action=argparse.BooleanOptionalAction, default=None)
    a = ap.parse_args()
    specs = load_faults(a.faults) if a.faults else []
    out = Path(a.out) if a.out else ROOT / "runs" / f"world-s{a.seed}"
    client = make_client(f"sim-world-{a.seed}")
    connect(client)
    client.loop_start()

    def publish(stop_id: str, line: str) -> None:
        client.publish(f"emtra/v1/sim/raw/{stop_id}", line, qos=1)

    env = simpy.rt.RealtimeEnvironment(factor=1 / a.speed, strict=False)
    corridor = load_corridor()
    start = service_datetime(corridor, a.start) if a.start else None
    eng = Engine(corridor, load_sim_config(), a.seed, faults=specs, env=env, start=start,
                 horizon_s=None if a.hours is None else a.hours * 3600, on_snapshot=publish)
    eng.collector_id = f"sim-{out.name}"
    cfg = load_world_config()
    if a.pause is not None:
        cfg = cfg.model_copy(update={"pause_on_recommendation": a.pause})
    ctl = WorldControl(cfg, eng.start)
    eng.policy = ctl
    env.process(ctl.run(env))
    control = _subscribe(ctl, a.seed)
    try:
        eng.run()
    except KeyboardInterrupt:
        pass
    finally:
        control.loop_stop()
        control.disconnect()
        client.loop_stop()
        client.disconnect()
        print(write_run(eng, out, "world", specs))
        (out / "pauses.json").write_text(json.dumps({
            "pauses": ctl.pauses, "durations_s": ctl.pause_wall_s,
            "total_s": sum(ctl.pause_wall_s)}, indent=2))


if __name__ == "__main__":
    main()
