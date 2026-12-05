"""Run E1, E2 and F12 validation and write their reports."""

import argparse
from datetime import timedelta
from pathlib import Path

from experiments import f12_report, kpis
from experiments.e3 import run_e3
from experiments.h5_report import write_h5
from experiments.report import KPI_CONFIG, _git_sha, evaluate, load_kpi_config, write_report
from experiments.runner import RUNS_ROOT, SCENARIOS, expand, load_scenario, run_all

REPORTS = Path(__file__).parent / "reports"


def run_experiments(smoke: bool = False, runs_root: Path = RUNS_ROOT, out_dir: Path | None = None,
                    jobs: int | None = None) -> Path:
    out_dir = out_dir or REPORTS / ("smoke" if smoke else "")   # a smoke run never overwrites h4
    cfg = load_kpi_config(KPI_CONFIG)
    runs: dict[str, list[Path]] = {}
    seeds: list[str] = []
    for path in sorted(SCENARIOS.glob("e[12]_*.yaml")):
        sc = load_scenario(path)
        specs = expand(sc, smoke)
        runs[sc.name.upper()] = run_all(specs, runs_root, jobs=jobs)
        clean = sorted(s.seed for s in specs if not s.faults)
        faulty = sorted({s.seed for s in specs if s.faults})
        seeds.append(f"{sc.name.upper()} clean {clean[0]}–{clean[-1]}"
                     + (f", faults {', '.join(map(str, faulty))}" if faulty else ""))
    results = {k: kpis.KPI_FUNCS[k]([d for e in t.experiments for d in runs[e]], cfg.params)
               for k, t in cfg.kpis.items() if k in kpis.KPI_FUNCS}
    matrix, delays = kpis.detection_matrix(runs["E2"], cfg.params)
    fr = kpis.fault_runs(runs["E2"], runs["E2CTL"], cfg.params)
    tables = {"by_cell": kpis.k5_by_cell(fr), "breakdown": kpis.fault_breakdown(fr),
              "informative": kpis.informative_table(fr)}
    meta = {"smoke": smoke, "seeds": "; ".join(seeds), "git": _git_sha(),
            "runs": ", ".join(f"{k} {len(v)}" for k, v in runs.items())}
    e4 = f12_report.write_report(runs_root, out_dir, smoke=smoke)
    e3 = run_e3(runs_root, smoke)
    write_h5(out_dir, runs_root, meta, cfg.kpis, {**results, **e4["kpis"]}, e3)
    return write_report(evaluate(results, cfg.kpis), matrix, delays, tables, meta,
                        out_dir, "h4.md",
                        timedelta(seconds=cfg.params.match_window_s).total_seconds() / 60)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--smoke", action="store_true", help="2 days, 6 faults")
    a = ap.parse_args()
    print(run_experiments(a.smoke).with_name("h5.md"))


if __name__ == "__main__":
    main()
