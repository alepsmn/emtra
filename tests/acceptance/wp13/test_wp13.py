"""WP13 acceptance: generated material, H5 figures, recall trade-off, H5 builder and demo UI."""

import csv
import hashlib
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
GENERATED = ROOT / "docs/design/generated"
FIGURES = ROOT / "docs/design/figures"
TRADEOFF = ROOT / "experiments/reports/recall_tradeoff.csv"
DASHBOARD = ROOT / "infra/grafana/dashboards/emtra-operator.json"

# Table 41 of the H3 (and of the H4 delivered): the 15 components
TABLE_41 = ["CountingUnit", "EdgeAgent", "MQTT Broker", "Kafka", "MQTT–Kafka Bridge", "Ingestor",
            "ReliabilityMonitor", "PassengerInfoService", "DataManager", "Analytics",
            "ActionPlanner", "LineSimulator", "ConfigurationManager", "OperatorDashboard",
            "PassengerApp"]
GENERATED_FILES = ["communication.md", "storage.md", "deployment.puml", "components_status.md",
                   "tests_summary.md", "sequence_control_loop.puml", "sequence_kafka_outage.puml"]
H5_FIGURES = ["h5_kpis.png", "h5_e2.png", "h5_f4.png", "h5_e3.png", "h5_f12.png",
              "h5_recall_tradeoff.png"]


def _digest(folder: Path) -> dict[str, str]:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


@pytest.mark.integration      # PlantUML runs in a container
def test_make_docs_runs():
    first = subprocess.run(["make", "docs"], cwd=ROOT, capture_output=True, text=True)
    assert first.returncode == 0, first.stdout + first.stderr
    before = _digest(GENERATED)
    second = subprocess.run(["make", "docs"], cwd=ROOT, capture_output=True, text=True)
    assert second.returncode == 0, second.stdout + second.stderr
    assert _digest(GENERATED) == before, "make docs is not idempotent"


def test_every_component_listed():
    text = (GENERATED / "components_status.md").read_text(encoding="utf-8")
    missing = [c for c in TABLE_41 if f"| {c} |" not in text]
    assert not missing, missing


def test_generated_files_exist():
    missing = [f for f in GENERATED_FILES if not (GENERATED / f).is_file()]
    assert not missing, missing
    assert list(GENERATED.glob("classes_*.puml")), "no class diagram"


def test_h5_figures_exist():
    missing = [f for f in H5_FIGURES if not (FIGURES / f).is_file()]
    assert not missing, missing


def test_recall_tradeoff_reproduces_operating_point():
    """The re-run at the operating point (ARL0 = 2000) must give the limits in config and the
    recall of H4: EWMA + CUSUM 26/40, Shewhart 15/40. Otherwise the curve is not comparable."""
    rows = list(csv.DictReader(TRADEOFF.open(encoding="utf-8")))
    assert {int(r["arl0"]) for r in rows} == {200, 500, 1000, 2000, 5000}
    op = {r["rule"]: r for r in rows if int(r["arl0"]) == 2000}
    assert (int(op["ewma_cusum"]["detected"]), int(op["ewma_cusum"]["n"])) == (26, 40)
    assert (int(op["shewhart"]["detected"]), int(op["shewhart"]["n"])) == (15, 40)
    cfg = yaml.safe_load((ROOT / "config/reliability.yaml").read_text())
    r = op["ewma_cusum"]
    for ind in ("cvh", "otp"):
        assert float(r[f"L_{ind}"]) == pytest.approx(cfg["ewma"]["L"][ind], abs=0.006)
        assert float(r[f"h_{ind}"]) == pytest.approx(cfg["cusum"]["h"][ind], abs=0.006)
        assert float(op["shewhart"][f"z_max_{ind}"]) == pytest.approx(
            cfg["shewhart"]["z_max"][ind], abs=0.006)
    for rule in ("ewma_cusum", "shewhart"):     # false alerts per day: monotone in ARL0
        fa = [float(r["false_alerts_per_day"]) for r in
              sorted((r for r in rows if r["rule"] == rule), key=lambda r: int(r["arl0"]))]
        assert fa == sorted(fa, reverse=True), (rule, fa)


def _build(tmp_path: Path) -> tuple[subprocess.CompletedProcess, Path]:
    out = tmp_path / "EMTRA_H5.docx"
    r = subprocess.run([sys.executable, "scripts/build_h5_docx.py", "--out", str(out)],
                       cwd=ROOT, capture_output=True, text=True)
    return r, out


def test_h5_sections_has_no_pending_instruction(tmp_path):
    r, out = _build(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert out.is_file()


def test_h5_docx_is_clean(tmp_path):
    from docx import Document
    r, out = _build(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    doc = Document(str(out))
    texts = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            texts += [c.text for c in row.cells]
    assert not [t for t in texts if t.lstrip().startswith(">")], "a note was pasted"
    assert not [t for t in texts if re.search(r"H5-\d", t)], "a provisional H5-n remains"
    for kind in ("Table", "Figure"):
        caps = [int(m.group(1)) for p in doc.paragraphs
                if (m := re.match(rf"{kind} (\d+)\. ", p.text))]
        assert caps == list(range(1, len(caps) + 1)), (kind, caps)
        refs = {int(n) for t in texts for n in re.findall(rf"\b{kind}s? (\d+)\b", t)}
        assert refs <= set(caps), (kind, sorted(refs - set(caps)))


def test_operator_page_madrid_time():
    """The operator page shows Madrid time, as Grafana does: 07:45 UTC in November is 08:45."""
    from fastapi.testclient import TestClient

    from services.operator_api.app import create_app
    from services.operator_api.core import InMemoryStore
    from tests.acceptance.wp09 import helpers as w

    alert = uuid.uuid4()
    t = w.madrid("08:45")
    store = InMemoryStore()
    store.add_recommendation(t, w.recommendation(alert, fallback=False))
    page = TestClient(create_app(store, lambda d: None, lambda: t)).get(f"/ui/alerts/{alert}")
    assert page.status_code == 200
    assert "08:45" in page.text and "07:45" not in page.text and "+00:00" not in page.text


def test_dashboard_sim_time_panel():
    d = json.loads(DASHBOARD.read_text(encoding="utf-8"))
    panels = [p for p in d["panels"] if p.get("title") == "Hora simulada"]
    assert len(panels) == 1
    p = panels[0]
    assert (p["gridPos"]["x"], p["gridPos"]["y"]) == (0, 0)
    assert p["type"] == "stat" and p["targets"] and p["targets"][0]["rawSql"].strip()
    others = [q for q in d["panels"] if q is not p]
    assert all(q["gridPos"]["y"] >= p["gridPos"]["h"] or q["gridPos"]["x"] >= p["gridPos"]["w"]
               for q in others), "the panel overlaps another one"


def _builder_module():  # noqa: ANN202
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_h5_docx",
                                                  ROOT / "scripts/build_h5_docx.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_annex_notes_first_reference_only():
    """Review of WP13: the first reference of a body paragraph to an annexed item names the
    annex; later ones, body items and references that already name it do not."""
    notes = _builder_module().annex_notes
    annex_of = {("Table", "40"): "E", ("Table", "23"): "D", ("Figure", "35"): "E"}
    refs = [("Table", ["40"], False, False), ("Table", ["40"], False, False),
            ("Figure", ["7"], False, False), ("Table", ["23", "40"], False, False),
            ("Figure", ["35"], False, True), ("Table", ["23"], True, False)]
    assert notes(refs, annex_of) == [" (Annex E)", "", "", " (Annex D)", " in Annex E", ""]
    assert notes([("Table", ["23", "40"], False, False)], annex_of) == \
        [" (Annexes D and E)"]


def test_h5_docx_body_refs_name_their_annex(tmp_path):
    """In the built document, every body paragraph that refers to an annexed table or figure
    names that annex; annex paragraphs are left as they are."""
    from docx import Document
    r, out = _build(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    doc = Document(str(out))
    annex_of, annex, body = {}, None, []
    for p in doc.paragraphs:
        if p.style.name == "Heading 1":
            m = re.match(r"Annex ([A-Z])\. ", p.text)
            annex = m[1] if m else None
        if (m := re.match(r"(Table|Figure) (\d+)\. ", p.text)) and annex:
            annex_of[(m[1], m[2])] = annex
        elif annex is None:
            body.append(p.text)
    assert annex_of
    missing = []
    for t in body:
        group = r"\b(Table|Figure)s? (\d+(?:(?:, | and | or | to |–)\d+)*)"
        for kind, labels in re.findall(group, t):
            for n in re.findall(r"\d+", labels):
                letter = annex_of.get((kind, n))
                if letter and f"Annex {letter}" not in t:
                    missing.append(f"{kind} {n}: {t[:60]}")
    assert not missing, missing
