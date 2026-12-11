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
                if p.style.name == f"EMTRA {kind} Caption"
                and (m := re.match(rf"{kind} (\d+)\. ", p.text))]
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
        if (m := re.match(r"(Table|Figure) (\d+)\. ", p.text)) and annex \
                and p.style.name.endswith("Caption"):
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


# -- WP13b: teacher's corrections, table format and the 50-page rule ----------------------------
@pytest.fixture(scope="module")
def built(tmp_path_factory):  # noqa: ANN201
    """The document built once for the WP13b checks, and the builder module."""
    r, out = _build(tmp_path_factory.mktemp("h5"))
    assert r.returncode == 0, r.stdout + r.stderr
    return out, _builder_module()


def _headings(doc) -> list[tuple[int, str, bool]]:  # noqa: ANN001
    """(level, text, auto-numbered) of every non-empty heading, in order."""
    out = []
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading ") and p.text.strip():
            auto = p._p.pPr is not None and p._p.pPr.numPr is not None
            out.append((int(p.style.name.split()[1]), p.text.strip(), auto))
    return out


def test_h5_headings_numbered_without_gaps(built):
    """Body and annexes: every numbered heading continues its chapter or annex (X.1, X.2, ...,
    X.n.1, ...), with no gap, no repeated number and no skipped level."""
    from docx import Document
    doc = Document(str(built[0]))
    where, chapters, last, problems = None, 0, [], []
    for lvl, text, auto in _headings(doc):
        if lvl == 1:
            last = []
            if m := re.match(r"Annex ([A-Z])\. ", text):
                where = m[1]
            elif auto or re.match(r"\d+\. ", text):
                chapters += 1
                where = str(chapters)
                if (m := re.match(r"(\d+)\. ", text)) and int(m[1]) != chapters:
                    problems.append(f"{text[:40]}: expected chapter {chapters}")
            else:
                where = None
            continue
        m = re.match(r"((?:\d+|[A-Z])(?:\.\d+)+)\.? ", text)
        if not m:
            continue
        parts = m[1].split(".")
        expect = (last + [0] * (lvl - 1))[:lvl - 1]
        expect[-1] += 1
        if where is None or parts != [where, *map(str, expect)]:
            problems.append(f"{text[:50]}: expected {'.'.join([str(where), *map(str, expect)])}")
        last = [int(x) for x in parts[1:]]
    assert chapters == 10, chapters       # 1-9 (8: project management, WP13c) and references
    assert not problems, problems


def test_h5_section_refs_exist(built):
    """Every "Section X.Y", "Sections X to Y", "§X.Y" and "Annex B.4" points to a heading of the
    built document."""
    from docx import Document
    doc = Document(str(built[0]))
    numbers = {m[1] for _l, t, _a in _headings(doc)
               if (m := re.match(r"((?:\d+|[A-Z])(?:\.\d+)+)\.? ", t))}
    texts = [p.text for p in doc.paragraphs if not p.style.name.startswith("Heading")]
    texts += [c.text for t in doc.tables for row in t.rows for c in row.cells]
    secref = built[1].SECREF
    missing = [f"{n}: {t[:60]}" for t in texts for m in secref.finditer(t)
               for n in re.findall(built[1].SECNUM, m[2]) if n not in numbers]
    assert numbers and not missing, missing


def test_h5_tables_fill_text_width_and_split_no_word(built):
    """Every table: no indent, as wide as the text, columns that add up to it (grid and cells),
    and no column narrower than its widest unbreakable word with its font and the cell
    margins (soft hyphens are break points)."""
    from docx import Document
    from docx.oxml.ns import qn
    out, mod = built
    doc = Document(str(out))
    b = mod.Builder.__new__(mod.Builder)       # only what Layout needs from a builder
    b.doc, b.body = doc, doc.element.body
    lay = mod.Layout(b)
    problems = []
    for tbl in doc.element.body.iter(qn("w:tbl")):
        name = mod.ptext(tbl)[:30]
        pr = tbl.find(qn("w:tblPr"))
        ind = pr.find(qn("w:tblInd"))
        if ind is None or ind.get(qn("w:w")) != "0":
            problems.append(f"{name}: indent")
        if float(pr.find(qn("w:tblW")).get(qn("w:w"))) != lay.text_width:
            problems.append(f"{name}: width")
        cols = [int(float(g.get(qn("w:w"))))
                for g in tbl.find(qn("w:tblGrid")).findall(qn("w:gridCol"))]
        if sum(cols) != lay.text_width:
            problems.append(f"{name}: grid {sum(cols)}")
        for tc, col, span in lay.grid(tbl):
            width = sum(cols[col:col + span])
            tcw = tc.find(f"{qn('w:tcPr')}/{qn('w:tcW')}")
            if tcw is None or int(tcw.get(qn("w:w"))) != width:
                problems.append(f"{name}: tcW of {mod.ptext(tc)[:20]!r}")
            if lay.need(tc) > width + 1:
                problems.append(f"{name}: {mod.ptext(tc)[:30]!r} needs {lay.need(tc):.0f}"
                                f" of {width}")
    assert lay.text_width == 9746
    assert not problems, problems


def test_h5_figures_within_text_width(built):
    from docx import Document
    from docx.oxml.ns import qn
    doc = Document(str(built[0]))
    limit = 9746 * 635
    wide = [e.get("cx") for e in doc.element.body.iter(qn("wp:extent")) if int(e.get("cx")) > limit]
    assert not wide, wide


def test_h5_captions_uniform_and_kept_with_their_item(built):
    """One caption format, right after its table or picture, and the table's last row (or the
    picture) kept on the page of the caption."""
    from docx import Document
    from docx.oxml.ns import qn
    doc = Document(str(built[0]))
    problems = []
    formats = set()
    for p in doc.paragraphs:
        if not p.style.name.endswith(" Caption") or not re.match(r"(Table|Figure) \d+\. ", p.text):
            continue
        ppr = p._p.pPr
        sp, jc = ppr.find(qn("w:spacing")), ppr.find(qn("w:jc"))
        formats.add((None if sp is None else (sp.get(qn("w:before")), sp.get(qn("w:after"))),
                     None if jc is None else jc.get(qn("w:val"))))
        prev = p._p.getprevious()
        while prev is not None and prev.tag in (qn("w:bookmarkStart"), qn("w:bookmarkEnd")):
            prev = prev.getprevious()
        if p.text.startswith("Table"):
            if prev is None or prev.tag != qn("w:tbl"):
                problems.append(f"not after its table: {p.text[:40]}")
                continue
            last = prev.findall(qn("w:tr"))[-1]
            if not all(x.get(qn("w:val")) == "1" for x in last.iter(qn("w:keepNext"))) \
                    or last.find(".//" + qn("w:keepNext")) is None:
                problems.append(f"last row not kept with caption: {p.text[:40]}")
        elif prev is None or prev.find(".//" + qn("w:drawing")) is None \
                or prev.find(f"{qn('w:pPr')}/{qn('w:keepNext')}") is None:
            problems.append(f"picture not kept with caption: {p.text[:40]}")
    assert len(formats) == 1, formats
    assert not problems, problems


def test_h5_use_case_steps_are_numbered(built):
    """The steps of every use case are a decimal list ("1.", "2.", ...) of their own."""
    from docx import Document
    from docx.oxml.ns import qn
    doc = Document(str(built[0]))
    numbering = doc.part.numbering_part.element
    fmt = {}
    for n in numbering.findall(qn("w:num")):
        aid = n.find(qn("w:abstractNumId")).get(qn("w:val"))
        a = next(x for x in numbering.findall(qn("w:abstractNum"))
                 if x.get(qn("w:abstractNumId")) == aid)
        fmt[n.get(qn("w:numId"))] = a.find(qn("w:lvl")).find(qn("w:numFmt")).get(qn("w:val"))
    ids = []
    for t in doc.tables:
        for row in t.rows:
            if row.cells[0].text.strip() == "Steps":
                ps = [p for p in row.cells[-1].paragraphs if p._p.pPr is not None
                      and p._p.pPr.numPr is not None]
                got = {p._p.pPr.numPr.numId.val for p in ps}
                assert len(got) == 1 and fmt[str(got.pop())] == "decimal", row.cells[0].text
                ids.append(ps[0]._p.pPr.numPr.numId.val)
    assert len(ids) == 11 and len(set(ids)) == 11, ids      # UC00-UC10, one list each


def test_h5_equations_have_no_overline(built):
    """Google Docs draws the combining overline of the H4 means as a raised minus."""
    from docx import Document
    doc = Document(str(built[0]))
    m = "{http://schemas.openxmlformats.org/officeDocument/2006/math}t"
    assert not [t.text for t in doc.element.body.iter(m) if "‾" in (t.text or "")]


def _annex_a_page(docx: Path, workdir: Path) -> int:
    """Page on which Annex A starts in LibreOffice 7.6.7 (pinned container, no network)."""
    import shutil
    shutil.copy(docx, workdir / "h5.docx")
    r = subprocess.run(["docker", "run", "--rm", "--network", "none", "-v", f"{workdir}:/w",
                        "--entrypoint", "soffice", "linuxserver/libreoffice:7.6.7", "--headless",
                        "--convert-to", "pdf", "--outdir", "/w", "/w/h5.docx"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    from pypdf import PdfReader
    pages = [p.extract_text() or "" for p in PdfReader(str(workdir / "h5.pdf")).pages]
    hits = [i for i, t in enumerate(pages, 1)
            if any(ln.strip() == "Annex A. Work Organization Chart" for ln in t.splitlines())]
    return max(hits)             # the first hit is the entry of the table of contents


@pytest.mark.integration      # LibreOffice runs in a container
def test_h5_pages_before_annex_a(built, tmp_path):
    """WP13b rule: at most 50 pages before Annex A (cover, document information, authors,
    contents, lists and Chapters 1-9). Measured in LibreOffice, Annex A must start
    on page 51 at the latest; Google Docs paginates about 6 % shorter, a margin of about
    3 pages."""
    assert _annex_a_page(built[0], tmp_path) <= 51


# -- WP13c: project management ------------------------------------------------------------------
BUDGET = ROOT / "docs/design/budget_inputs.yaml"


def _table_with_header(doc, first: str):  # noqa: ANN001, ANN202
    """Rows (cell texts) of the first table whose header row starts with `first`."""
    for t in doc.tables:
        rows = [[c.text.strip() for c in r.cells] for r in t.rows]
        for k in (0, 1):
            if len(rows) > k and rows[k] and rows[k][0] == first:
                return rows[k:]
    raise AssertionError(f"no table with header {first!r}")


def test_h5_budget_tables_follow_inputs(built):
    """WP13c: effort and budget tables are computed from budget_inputs.yaml. Totals recomputed
    here independently: hours = sum of the tasks, PM = hours / pm_hours, personnel = PM x
    cost/PM, total = (personnel + travel) x (1 + indirect rate)."""
    from docx import Document
    doc = Document(str(built[0]))
    b = yaml.safe_load(BUDGET.read_text())
    tasks = [(m["id"], t) for m in b["milestones"] for t in m["tasks"]]
    assert all(abs(sum(t["shares"]) - 100) < 0.1 for _m, t in tasks)
    hours = sum(t["hours"] for _m, t in tasks)
    direct = hours / b["pm_hours"] * b["cost_per_pm_eur"] + b["travel_eur"]
    total = direct * (1 + b["indirect_rate"])

    effort = _table_with_header(doc, "Milestone")
    assert effort[-1][0] == "Total"
    assert float(effort[-1][-2].replace(",", "")) == pytest.approx(hours)
    assert float(effort[-1][-1]) == pytest.approx(hours / b["pm_hours"], abs=0.005)
    per_ms = {r[0]: float(r[-2].replace(",", "")) for r in effort[1:-1]}
    for ms in {m for m, _t in tasks}:
        assert per_ms[ms] == pytest.approx(sum(t["hours"] for m, t in tasks if m == ms))

    money = {r[0]: float(re.sub(r"[€,]", "", r[-1]))
             for r in _table_with_header(doc, "Concept")[1:]}
    assert money["Direct costs"] == pytest.approx(direct, abs=0.5)
    assert money["Indirect costs"] == pytest.approx(direct * b["indirect_rate"], abs=0.5)
    assert money["Total"] == pytest.approx(total, abs=0.5)
    assert money["Total"] == pytest.approx(money["Direct costs"] * 1.25, abs=1)


def test_h5_annex_a_has_h5_tasks(built):
    """WP13c: the H5 tasks of budget_inputs.yaml are rows of Annex A, with their hours."""
    from docx import Document
    doc = Document(str(built[0]))
    b = yaml.safe_load(BUDGET.read_text())
    h5 = next(m for m in b["milestones"] if m["id"] == "H5")
    annex = next(t for t in doc.tables if "PROJECT WORK ORGANIZATION" in t.rows[0].cells[0].text)
    rows = [[c.text.strip() for c in r.cells] for r in annex.rows]
    assert any(r[0] == "H5." for r in rows)
    for t in h5["tasks"]:
        hit = [r for r in rows if r[0] == t["task"]]
        assert hit and hit[-1][-1] == f"{t['hours']:g}h", t["task"]


def test_h5_risk_register(built):
    """WP13c: 12-16 risks in the four categories, score = P x I, and the matrix of the body
    places every risk of the register at its P and I."""
    from docx import Document
    doc = Document(str(built[0]))
    # the top-5 table also starts with "ID"; the register is the one with a category column
    risks = next([[c.text.strip() for c in r.cells] for r in t.rows][1:] for t in doc.tables
                 if [c.text.strip() for c in t.rows[0].cells][:2] == ["ID", "Category"])
    assert 12 <= len(risks) <= 16
    cats = {r[1].split(" (")[0] for r in risks}
    assert cats == {"Management", "Technological", "Financial and administrative",
                    "Use and exploitation"}, cats
    pi = {}
    for r in risks:
        m = re.fullmatch(r"(\d) ?× ?(\d) ?= ?(\d)", r[3])
        assert m and int(m[1]) * int(m[2]) == int(m[3]), r[:4]
        pi[r[0]] = (int(m[1]), int(m[2]))
    matrix = _table_with_header(doc, "Impact \\ Probability")
    placed = {}
    for row in matrix[1:]:
        imp = int(re.search(r"\((\d)\)", row[0])[1])
        for p, cell in enumerate(row[1:], 1):
            for rid in re.findall(r"R\d+", cell):
                placed[rid] = (p, imp)
    assert placed == pi
