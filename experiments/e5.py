"""E5: a timed Kafka outage, independent bus witnesses, API load and decision follow-up."""

import asyncio
import gzip
import json
import sqlite3
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
from confluent_kafka import Consumer, TopicPartition

from contracts.topics import load_topics
from emtra_common.config import load_cloud, load_data_split, load_infra, resolve
from emtra_common.db import connect
from experiments import live
from experiments.e3 import percentile_result, screen
from experiments.kpis import wilson
from experiments.report import load_kpi_config
from experiments.runner import RUNS_ROOT
from scripts.demo_v1_check import load_demo, settle
from sim.evaluator import load_planner_config
from sim.faults import load_faults


def select_seed(cfg):
    split = load_data_split().e5
    with TemporaryDirectory() as tmp:
        fault, = load_faults(cfg.faults)
        for seed in range(split.first, split.last + 1):
            event = screen(Path(tmp), seed, fault.model_dump(), cfg.start)
            if event and event.event_time <= live.local("09:30"):
                return seed, str(event.request.alert_id)
    raise RuntimeError("No matched action_required opening in the E5 block")


async def load_arrivals(cfg):
    async with httpx.AsyncClient(base_url=live.api(passenger=True), timeout=10) as client:
        stops = await client.get("/stops")
        stops.raise_for_status()
        pairs = [(s["stop_id"], line) for s in stops.json() for line in s["lines"]]
        start = time.monotonic()

        async def sample(i):
            due = start + i / cfg.load_rps
            await asyncio.sleep(max(0, due - time.monotonic()))
            stop, line = pairs[i % len(pairs)]
            try:
                reply = await client.get("/arrival", params={"stop_id": stop, "line_id": line})
                code = str(reply.status_code)
            except httpx.RequestError as exc:
                code = type(exc).__name__
            return (time.monotonic() - due) * 1000, code

        samples = await asyncio.gather(*(sample(i) for i in range(cfg.load_s * cfg.load_rps)))
    codes = Counter(code for _, code in samples)
    return percentile_result([ms for ms, _ in samples], "K15"), dict(codes)


def outage(cfg):
    before = live.scalar("SELECT count(*) FROM band_status")
    subprocess.run([*live.COMPOSE, "stop", "kafka"], check=True)
    down = time.monotonic()
    try:
        time.sleep(cfg.outage_s)
        after = live.scalar("SELECT count(*) FROM band_status")
    finally:
        restarting = time.monotonic()
        subprocess.run([*live.COMPOSE, "start", "kafka"], check=True)
    return before, after, down, restarting


def kafka_ids(timeout):
    """Read each fog-to-cloud partition from its beginning through its final high watermark."""
    c = Consumer({"bootstrap.servers": load_infra().kafka_bootstrap, "group.id": "wp12-e5-audit",
                  "enable.auto.commit": False})
    seen = Counter()
    end = time.monotonic() + timeout
    try:
        for route in load_topics().kafka:
            if route.direction != "fog_to_cloud":
                continue
            tp = TopicPartition(route.topic, 0)
            lo, hi = c.get_watermark_offsets(tp, timeout=max(.01, end-time.monotonic()))
            c.assign([TopicPartition(route.topic, 0, lo)])
            pos = lo
            while pos < hi:
                if time.monotonic() >= end:
                    raise TimeoutError(f"Kafka audit at {tp.topic} {pos}/{hi}")
                for m in c.consume(500, .1):
                    if m.error():
                        raise RuntimeError(m.error())
                    seen[json.loads(m.value())["msg_id"]] += 1
                    pos = m.offset() + 1
    finally:
        c.close()
    return seen


def drain():
    with sqlite3.connect(resolve(load_cloud().bridge.outbox_path)) as db:
        return db.execute("SELECT count(*) FROM outbox WHERE sent=0").fetchone()[0] == 0


def run():
    cfg = live.config()
    out = RUNS_ROOT / "e5"
    out.mkdir(parents=True, exist_ok=True)
    seed, alert_id = select_seed(cfg)
    print(f"E5 selected seed {seed}, alert {alert_id}", flush=True)
    (out / "results.json").unlink(missing_ok=True)
    cut = load = None
    decided = {}
    with live.stack(out), live.Observer("e5") as observer, httpx.Client() as client:
        with ThreadPoolExecutor(2) as workers, live.world(out, seed, cfg.e5_hours) as world:
            deadline = time.monotonic() + cfg.e5_hours * 3600 / cfg.speed + cfg.drain_timeout_s
            while world.poll() is None:
                if time.monotonic() > deadline:
                    raise TimeoutError("E5 world")
                watermark, events = observer.snapshot()
                if cut is None and watermark and watermark >= live.local(cfg.outage_at):
                    cut = workers.submit(outage, cfg)
                    load = workers.submit(asyncio.run, load_arrivals(cfg))
                    cut_event_time = watermark
                for _, e in reversed(events):
                    if e["schema_name"] == "emtra.recommendation":
                        rec = e["payload"]
                        if rec["alert_id"] not in decided:
                            if d := live.decide(client, rec, "wp12-e5"):
                                decided[rec["alert_id"]] = d
                time.sleep(.1)
            if world.returncode or cut is None:
                raise RuntimeError("E5 world failed or never reached the outage")
            before, after, down, restarting = cut.result()
            latency, codes = load.result()
        settle(load_demo())
        live.wait_for(drain, cfg.drain_timeout_s, "E5 outbox did not drain")
        kafka = kafka_ids(cfg.drain_timeout_s)
        _, events = observer.snapshot()
        with observer.lock:
            mqtt_ids = observer.ids.copy()
        fallback = [e for t, e in events if down <= t < restarting
                    and e["schema_name"] == "emtra.recommendation"
                    and e["payload"]["alert_id"] == alert_id and e["payload"]["fallback"]]
        metrics = live.scalar("SELECT metrics FROM service_health WHERE service='bridge'")
        with connect() as db:
            decisions = db.execute("SELECT decision_id, decided_at FROM decisions").fetchall()
        recoveries = {e["payload"]["decision_id"] for _, e in events
                      if e["schema_name"] == "emtra.recovery"}
        end = live.local(cfg.start) + timedelta(hours=cfg.e5_hours)
        horizon = timedelta(seconds=load_planner_config().recovery_horizon_s)
        complete = [str(d) for d, t in decisions if t + horizon <= end]
        n, verified = len(complete), len(set(complete) & recoveries)
        with gzip.open(out / "world/raw/snapshots.jsonl.gz", "rt") as raw:
            emitted = sum(len(json.loads(line)["arrivals"]) for line in raw)
        received = live.scalar("SELECT count(*) FROM estimates")
        conf = load_kpi_config().params.confidence
        missing = mqtt_ids - kafka.keys()
        result = {"seed": seed, "alert_id": alert_id, "outage_event": cut_event_time,
                  "bands_at_stop": before, "bands_before_start": after,
                  "kafka_down_s": restarting-down, "fallback_during_cut": len(fallback),
                  "outbox_depth": 0, "producer_restarts": metrics["producer_restarts"],
                  "emitted": emitted, "received": received, "decisions": len(decisions),
                  "recommendation_ids": sorted({e["payload"]["recommendation_id"] for _, e in events
                                               if e["schema_name"] == "emtra.recommendation"}),
                  "verified": verified, "censored": len(decisions)-n, "http": codes,
                  "http_failures": sum(codes.values())-codes.get("200", 0),
                  "mqtt_ids": len(mqtt_ids), "kafka_ids": len(kafka),
                  "duplicates": sum(kafka.values())-len(kafka), "missing_ids": sorted(missing),
                  "K1": {"value": received/emitted, "n": emitted,
                         "ci": wilson(min(received, emitted), emitted, conf)},
                  "K11": {"value": verified/n if n else None, "n": n,
                          "ci": wilson(verified, n, conf)}, "K15": latency,
                  "K16": {"value": len(missing), "n": len(mqtt_ids), "ci": None}}
        live.write_result(out / "results.json", result)
        print(json.dumps(result, default=str), flush=True)
        if after <= before or not fallback or not mqtt_ids or not n:
            raise RuntimeError("E5 outage checks failed; see results.json")


if __name__ == "__main__":
    run()
