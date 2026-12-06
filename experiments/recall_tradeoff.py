"""Recall against false alerts of the detectors for several in-control run lengths (WP13 13.1.3.5).

Descriptive analysis, not a change of the system: the operating point (arl0_target = 2000 in
config/reliability.yaml) was fixed before validation and stays. For each ARL0 the limits L, h
(bootstrap of the baseline residuals of days 1000-1019, the procedure of tune_detectors.py with
the same streams) and z_max are recomputed in memory; the same Monitor core is replayed in batch
over the cached E2 runs (it never re-simulates and never writes config/). Recall on the 40 runs of
the K5 population and false alerts on the 20 clean E2 days, with their intervals.

    uv run python -m experiments.recall_tradeoff        # ~10-20 min, writes
    experiments/reports/recall_tradeoff.{csv,md}
"""

import time
from datetime import timedelta
from math import ceil
from pathlib import Path

import numpy as np
import pandas as pd

from contracts.payloads import Alert
from experiments import kpis
from experiments.matching import AlertEvent, match
from experiments.report import load_kpi_config
from experiments.runner import RUNS_ROOT, SCENARIOS, expand, load_scenario
from services.reliability_monitor.baseline import BASELINE_PATH, load_baseline
from services.reliability_monitor.batch import load_events, replay
from services.reliability_monitor.config import MonitorConfig, load_monitor_config
from services.reliability_monitor.core.monitor import Monitor
from services.reliability_monitor.tune_detectors import (
    cusum_step,
    ewma_step,
    load_residuals,
    shewhart_z_max,
    smallest,
)

ARL0S = (200, 500, 1000, 2000, 5000)
OUT = Path("experiments/reports")
RULES = ("ewma_cusum", "shewhart")


def limits(arl0: float, cfg: MonitorConfig) -> dict[str, dict[str, float]]:
    """L, h and z_max for this ARL0, exactly as tune_detectors.main computes them."""
    out: dict[str, dict[str, float]] = {"L": {}, "h": {}, "z_max": {}}
    for ind, pool in load_residuals().items():
        out["L"][ind], _ = smallest(lambda L: ewma_step(cfg.ewma.lam, L), 1.0, 15.0,  # noqa: N803
                                    pool, f"ewma.{ind}", arl0)
        out["h"][ind], _ = smallest(lambda h: cusum_step(cfg.cusum.k, h), 1.0, 40.0, pool,
                                    f"cusum.{ind}", arl0)
        out["z_max"][ind] = ceil(shewhart_z_max(pool, arl0) * 100) / 100
    return {k: {i: round(v, 2) for i, v in d.items()} for k, d in out.items()}


def with_limits(cfg: MonitorConfig, lim: dict[str, dict[str, float]]) -> MonitorConfig:
    return cfg.model_copy(update={
        "ewma": cfg.ewma.model_copy(update={"L": cfg.ewma.L.model_copy(update=lim["L"])}),
        "cusum": cfg.cusum.model_copy(update={"h": cfg.cusum.h.model_copy(update=lim["h"])}),
        "shewhart": cfg.shewhart.model_copy(
            update={"z_max": cfg.shewhart.z_max.model_copy(update=lim["z_max"])})})


def alert_events(run: Path, cfg: MonitorConfig, shewhart: bool) -> list[AlertEvent]:
    """The alerts (opening band) of one cached run replayed with these limits."""
    m = Monitor(pd.read_parquet(run / "timetable.parquet"), load_baseline(BASELINE_PATH),
                cfg=cfg, shewhart=shewhart)
    arrivals, marks = load_events(run)
    first: dict[str, Alert] = {}
    for o in replay(m, arrivals, marks, None):
        if isinstance(o, Alert) and str(o.alert_id) not in first:
            first[str(o.alert_id)] = o
    return [AlertEvent(alert_id=a, line_id=o.line_id, direction_id=o.direction_id,
                       segment_id=o.segment_id, t_open=o.opened_at) for a, o in first.items()]


def measure(arl0: float, cfg: MonitorConfig, fault_runs: list[Path], clean_runs: list[Path],
            p: kpis.Params, lim: dict) -> list[dict]:
    out = []
    n_ld = len({(ln.line_id, ln.direction_id) for ln in kpis.load_corridor().lines})
    for rule in RULES:
        shewhart = rule == "shewhart"
        k = n = 0
        by_seg = {1: 0, 2: 0}
        delays: list[float] = []
        for d in fault_runs:
            faults = [(f, s) for f, s in kpis._faults(d) if kpis._in_scope(f.type, s, p)]
            alerts = alert_events(d, cfg, shewhart)
            m = match([f for f, _ in kpis._faults(d)], alerts,
                      timedelta(seconds=p.match_window_s), p.segment_tolerance)
            t_open = {a.alert_id: a.t_open for a in alerts}
            for f, _ in faults:
                n += 1
                if f.fault_id in m.pairs:
                    k += 1
                    by_seg[f.segment_id] += 1
                    delays.append((t_open[m.pairs[f.fault_id]] - f.t0).total_seconds() / 60)
        fa = np.array([len(alert_events(d, cfg, shewhart)) for d in clean_runs], dtype=float)
        days = np.ones(len(fa))
        ci_day = kpis.boot_ratio(fa, days, p, f"tradeoff.{rule}.{arl0}")
        week = n_ld / p.service_days_per_week          # line-direction-weeks per day (as K7)
        rec_ci = kpis.wilson(k, n, p.confidence)
        out.append({
            "arl0": int(arl0), "rule": rule, "detected": k, "n": n, "recall": k / n,
            "recall_lo": rec_ci[0], "recall_hi": rec_ci[1],
            "detected_seg1": by_seg[1], "detected_seg2": by_seg[2],
            "median_delay_min": float(np.median(delays)) if delays else None,
            "false_alerts": int(fa.sum()), "clean_days": len(fa),
            "false_alerts_per_day": fa.sum() / len(fa),
            "fa_day_lo": ci_day[0], "fa_day_hi": ci_day[1],
            "false_alerts_per_line_week": fa.sum() / (len(fa) * week),
            "L_cvh": lim["L"]["cvh"], "L_otp": lim["L"]["otp"],
            "h_cvh": lim["h"]["cvh"], "h_otp": lim["h"]["otp"],
            "z_max_cvh": lim["z_max"]["cvh"], "z_max_otp": lim["z_max"]["otp"]})
    return out


def write_md(df: pd.DataFrame, elapsed_s: float) -> None:
    def ci(lo: float, hi: float, fmt: str) -> str:
        return f"[{lo:{fmt}}, {hi:{fmt}}]"

    lines = [
        "# Recall against false alerts (WP13, descriptive)",
        "",
        "Same Monitor core replayed in batch over the cached E2 runs. For each ARL0 the limits "
        "are recomputed with the procedure of `tune_detectors.py` on the residuals of the baseline "
        "days 1000–1019; `config/` is not touched. Recall: the 40 runs of the K5 population "
        "(Wilson 95% CI). False alerts: alerts of any level on the 20 clean E2 days (3010–3029), "
        "95% bootstrap CI over days. The operating point, ARL0 = 2000, was fixed before validation "
        "and is not changed by this analysis.",
        "",
        "| ARL0 (bands) | Rule | Detected (segment 1, 2; 20 each) | Recall [95% CI] | "
        "Median delay (min) | "
        "False alerts / day [95% CI] | False alerts / line·week | L (c_vh, OTP) | "
        "h (c_vh, OTP) | z_max (c_vh, OTP) |",
        "|---:|---|---:|---|---:|---|---:|---|---|---|"]
    for r in df.itertuples():
        ew = r.rule == "ewma_cusum"
        lines.append(
            f"| {r.arl0} | {'EWMA + CUSUM' if ew else 'Shewhart'} | {r.detected}/{r.n} "
            f"({r.detected_seg1}, {r.detected_seg2}) | "
            f"{r.recall:.3f} {ci(r.recall_lo, r.recall_hi, '.3f')} | "
            f"{'—' if pd.isna(r.median_delay_min) else f'{r.median_delay_min:g}'} | "
            f"{r.false_alerts_per_day:.2f} {ci(r.fa_day_lo, r.fa_day_hi, '.2f')} | "
            f"{r.false_alerts_per_line_week:.2f} | "
            + (f"{r.L_cvh:.2f}, {r.L_otp:.2f} | {r.h_cvh:.2f}, {r.h_otp:.2f} | — |" if ew
               else f"— | — | {r.z_max_cvh:.2f}, {r.z_max_otp:.2f} |"))
    lines += ["", f"Wall-clock time of the analysis: {elapsed_s / 60:.1f} min.", ""]
    (OUT / "recall_tradeoff.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    start = time.monotonic()
    p = load_kpi_config().params
    base = load_monitor_config()
    e2 = [RUNS_ROOT / s.run_id for s in expand(load_scenario(SCENARIOS / "e2_detection.yaml"))]
    clean = kpis._clean(e2)
    faulty = [d for d in e2 if any(kpis._in_scope(f.type, s, p) for f, s in kpis._faults(d))]
    assert (len(faulty), len(clean)) == (40, 20), (len(faulty), len(clean))
    rows = []
    for a in ARL0S:
        lim = limits(a, base)
        rows += measure(a, with_limits(base, lim), faulty, clean, p, lim)
        print(f"ARL0 {a}: {rows[-2]['detected']}/40, {rows[-1]['detected']}/40 "
              f"({(time.monotonic() - start) / 60:.1f} min)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "recall_tradeoff.csv", index=False)
    write_md(df, time.monotonic() - start)


if __name__ == "__main__":
    main()
