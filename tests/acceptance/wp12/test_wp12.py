"""WP12 acceptance through the batch and live entry points."""

import json
import re
import subprocess

import pytest

from emtra_common.config import ROOT


def test_e3_smoke(tmp_path):
    from experiments.e3 import run_e3

    data = run_e3(tmp_path, smoke=True)
    assert len(data["scenarios"]) == 2
    for row in data["scenarios"]:
        assert row["replications"] == 10
        assert {"best", "fallback", "no_action"} == row["outcomes"].keys()
    assert data["K9"]["n"] == data["K10"]["n"] == 2
    assert data["K10"]["value"] > 0


def test_report_has_all_kpis():
    report = (ROOT / "experiments/reports/h5.md").read_text()
    for i in range(1, 18):
        rows = [line for line in report.splitlines() if line.startswith(f"| K{i} |")]
        assert rows and all(re.search(r"PASS|FAIL|not measured.+\w", row) for row in rows)


@pytest.mark.slow
@pytest.mark.integration
def test_demo_final_end_to_end():
    subprocess.run([ROOT / "scripts/demo_final.sh"], check=True, timeout=600)
    result = json.loads((ROOT / "runs/demo-final/results.json").read_text())
    assert result["recovery"] == "recovered"
    assert result["before"]["low_confidence"] is False
    assert result["during"]["low_confidence"] is True


def test_report_without_e5(tmp_path):
    from experiments.h5_report import write_h5
    from experiments.report import load_kpi_config

    result = {"value": 0.0, "ci": None, "n": 2}
    e3 = {"scenarios": [], "population": [], "K9": result, "K10": result}
    path = write_h5(tmp_path, tmp_path, {"smoke": True, "seeds": "test", "git": "test"},
                    load_kpi_config().kpis, {}, e3)
    lines = path.read_text().splitlines()
    for k in ("K1", "K11", "K15", "K16"):
        row, = [line for line in lines if line.startswith(f"| {k} | E5")]
        assert "not measured" in row and "e5/results.json absent" in row
    assert any(line.startswith("| K9 |") and "FAIL" in line for line in lines)
