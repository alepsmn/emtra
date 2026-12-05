"""Fit asymmetric error limits on clean calibration runs and publish the version to Kafka."""

import argparse
import fcntl
import json
import math
import time
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
from confluent_kafka import Producer
from pydantic import BaseModel

from analytics.f4 import estimate_outcomes
from contracts.payloads import Calibration, CalibrationCell, make_envelope
from contracts.topics import load_topics
from emtra_common.clock import SystemClock
from emtra_common.config import load_data_split, load_infra
from experiments.runner import RUNS_ROOT, SCENARIOS, expand, load_scenario, run_one
from services.passenger_info.config import config


def order_limits(errors, alpha: float) -> tuple[float, float] | None:
    n = len(errors)
    tail = Fraction(str(alpha)) / 2
    lo = math.floor((n + 1) * tail)
    hi = math.ceil((n + 1) * (1 - tail))
    if lo < 1 or hi > n:
        return None
    ranked = np.partition(np.asarray(errors), (lo - 1, hi - 1))
    return float(ranked[lo - 1]), float(ranked[hi - 1])


def fit_cells(errors: pd.DataFrame, alpha: float, min_n: int) -> list[CalibrationCell]:
    cells = []
    for keys in (["horizon_band", "line_id", "band_group"], ["horizon_band", "line_id"],
                 ["horizon_band"]):
        for values, group in errors.groupby(keys, observed=True):
            if len(keys) > 1 and len(group) < min_n:
                continue
            limits = order_limits(group.error_s, alpha)
            if limits is not None:
                labels = dict.fromkeys(("line_id", "band_group"))
                labels.update(zip(keys, values, strict=True))
                cells.append(CalibrationCell(**labels, q_lo_s=limits[0], q_hi_s=limits[1],
                                             n=len(group)))
    return cells


def calibration_runs(root: Path = RUNS_ROOT, smoke: bool = False) -> list[Path]:
    scenario = load_scenario(SCENARIOS / "e4_calibration.yaml")
    specs = expand(scenario)
    split = load_data_split().calibration
    if [s.seed for s in specs] != list(range(split.first, split.last + 1)):
        raise ValueError("calibration scenario disagrees with data_split.calibration")
    return [run_one(spec, root) for spec in expand(scenario, smoke)]


def outcomes(run: Path, arrivals: str = "arrivals") -> pd.DataFrame:
    return estimate_outcomes(pd.read_parquet(run / "estimates.parquet"),
                             pd.read_parquet(run / f"{arrivals}.parquet"))


@dataclass
class Fit:
    alpha: float
    cells: list[CalibrationCell]
    single: tuple[float, float] | None
    n: int


def fit_runs(runs: list[Path]) -> Fit:
    split = load_data_split().calibration
    seeds = set()
    for run in runs:
        manifest = json.loads((run / "manifest.json").read_text())
        seed = manifest["root_seed"]
        if not split.first <= seed <= split.last:
            raise ValueError(f"{run}: seed {seed} outside data_split.calibration")
        if seed in seeds or manifest.get("faults"):
            raise ValueError(f"{run}: expected distinct clean calibration days, got seed {seed}")
        seeds.add(seed)
    frames = []
    for run in runs:
        rows = outcomes(run)
        frames.append(rows.loc[rows.outcome == "fulfilled",
                               ["line_id", "horizon_band", "band_group", "error_s"]])
    errors = pd.concat(frames, ignore_index=True)
    cfg = config()
    return Fit(cfg.alpha, fit_cells(errors, cfg.alpha, cfg.min_cell_size),
               order_limits(errors.error_s, cfg.alpha), len(errors))


class PublishedCells(BaseModel):
    alpha: float
    cells: list[CalibrationCell]


def publish(fit: Fit | PublishedCells) -> Calibration:
    # Serialise local publications. Two CLI jobs can finish fitting within the same UTC second.
    RUNS_ROOT.mkdir(exist_ok=True)
    with (RUNS_ROOT / ".calibration-version").open("a+") as ledger:
        fcntl.flock(ledger, fcntl.LOCK_EX)
        ledger.seek(0)
        previous = int(ledger.read().strip() or "0")
        clock = SystemClock()
        now = clock.now()
        if previous >= int(now.timestamp()):
            time.sleep(previous + 1 - now.timestamp())
        valid_from = clock.now().replace(microsecond=0)
        cal = Calibration(version=int(valid_from.timestamp()), valid_from=valid_from,
                          alpha=fit.alpha, cells=fit.cells)
        ledger.seek(0)
        ledger.truncate()
        ledger.write(str(cal.version))
        ledger.flush()
        env = make_envelope("emtra.calibration", cal, producer="analytics", produced_at=clock.now())
        producer = Producer({"bootstrap.servers": load_infra().kafka_bootstrap})
        errors = []

        def delivered(error, _msg):
            if error is not None:
                errors.append(error)

        topic = "emtra.calibration.v1"
        producer.produce(topic, key=load_topics().kafka_key(topic), value=env.model_dump_json(),
                         on_delivery=delivered)
        if producer.flush(config().publish_timeout_s) or errors:
            raise RuntimeError(f"Kafka did not acknowledge calibration {cal.version}: {errors}")
        return cal


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--precomputed", type=Path, help="publish stored E4 cells")
    inputs.add_argument("--runs", nargs="+", type=Path, help="existing calibration run directories")
    args = parser.parse_args()
    fit = (PublishedCells.model_validate_json(args.precomputed.read_text()) if args.precomputed
           else fit_runs(args.runs or calibration_runs()))
    cal = publish(fit)
    print(f"Published calibration {cal.version} ({len(cal.cells)} cells)")


if __name__ == "__main__":
    main()
