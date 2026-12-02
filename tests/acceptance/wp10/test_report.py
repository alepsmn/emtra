"""Regression for the E2 population used by the published F4 report."""

import json
from collections import Counter

import pandas as pd

from experiments import f4_report
from experiments.runner import SCENARIOS, expand, load_scenario


def test_report_uses_exact_e2_fault_population(tmp_path, monkeypatch):
    specs = [s for s in expand(load_scenario(SCENARIOS / "e2_detection.yaml")) if s.faults]
    expected = Counter(s.run_id for s in specs)
    assert len(expected) == sum(expected.values()) == 92
    missing = next(s for s in specs if s.run_id == "e2_slowdown_high_3030_s1")
    legacy = "e2_slowdown_high_3030"

    # Share tiny parquet inputs. Only the directory names determine population membership.
    sample = tmp_path / "sample"
    sample.mkdir()
    t = pd.Timestamp("2026-11-16T07:00:00Z")
    estimates = pd.DataFrame({"line_id": "19", "stop_id": "S04", "bus_id": "B",
                              "polled_at": [t, t + pd.Timedelta(hours=1)], "time_left_s": 60})
    arrivals = estimates.assign(arrival_time=estimates.polled_at + pd.Timedelta(seconds=60))
    estimates.to_parquet(sample / "estimates.parquet")
    arrivals.to_parquet(sample / "arrivals.parquet")
    (sample / "truth_arrivals.parquet").symlink_to(sample / "arrivals.parquet")
    (sample / "manifest.json").write_text(json.dumps({"root_seed": missing.seed,
                                                      "faults": missing.faults}))
    for s in expand(load_scenario(SCENARIOS / "e1_normal.yaml")):
        (tmp_path / s.run_id).symlink_to(sample, target_is_directory=True)
    for name in (set(expected) - {missing.run_id}) | {legacy}:
        (tmp_path / name).symlink_to(sample, target_is_directory=True)

    generated = []
    observed = []
    read = f4_report._read

    def generate(spec, root, use_cache=True):
        generated.append(spec)
        path = root / spec.run_id
        path.symlink_to(sample, target_is_directory=True)
        return path

    def read_run(path):
        if path.name.startswith("e2_"):
            observed.append(path.name)
        return read(path)

    monkeypatch.setattr(f4_report, "run_one", generate)
    monkeypatch.setattr(f4_report, "_read", read_run)
    report = f4_report.write_report(tmp_path, tmp_path / "report")
    assert Counter(observed) == expected
    assert generated == [missing]

    fault_table = report.read_text().split("### E2 · ejecuciones con fallo")[1]
    reported = {}
    for line in fault_table.splitlines():
        if line.startswith("| "):
            typ, severity, runs, *_ = (cell.strip() for cell in line.strip("|").split("|"))
            if runs.isdigit():
                reported[typ, severity] = int(runs)
    assert reported == Counter((s.faults[0]["type"], s.faults[0]["severity"]) for s in specs)
