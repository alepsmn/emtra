"""Build docs/design/EMTRA_H4.docx: the H3 document with every change of h4_sections.md applied.

Takes EMTRA_H3.docx as is and, reusing its own paragraph, caption and table formats:
renumbers what moves (chapters 8 and 9, Table 60, Figures 25-31), applies the replacements of
block A, inserts chapters 6 and 7 (blocks B and C, with tables and figures) before the
conclusions, and adds D.1 and D.2. Word refreshes the contents, figure and table lists on open.

    uv run --no-project --with python-docx python scripts/build_h4_docx.py
"""

import copy
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

DESIGN = Path("docs/design")
SRC, OUT, MD = DESIGN / "EMTRA_H3.docx", DESIGN / "EMTRA_H4.docx", DESIGN / "h4_sections.md"
TABLE_WIDTH = 9900   # dxa, as the tables of the H3
DASHBOARD = DESIGN / "figures" / "h4_dashboard.png"
DASHBOARD_CAPTION = ("Figure 20. Operator dashboard: counters, level of service per band, "
                     "indicators over time with alert marks, map, open alerts and service health.")

if OUT.exists() and "--force" not in sys.argv:
    sys.exit(f"{OUT} exists and was proofread by hand after it was generated; "
             "regenerating it would discard those corrections. Use --force to overwrite.")
doc = Document(SRC)
P = doc.paragraphs
body = doc.element.body


def find(prefix: str, start: int = 0) -> int:
    for i in range(start, len(P)):
        if P[i].text.startswith(prefix):
            return i
    raise KeyError(prefix)


def replace_in_runs(p, old: str, new: str) -> None:  # noqa: ANN001
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return
    if old not in p.text:
        raise KeyError(f"{old!r} not in {p.text[:60]!r}")
    text = p.text.replace(old, new)   # split across runs: keep the first run's format
    runs = [r for r in p.runs if r.text]
    runs[0].text = text
    for r in runs[1:]:
        r.text = ""


# ---- templates taken from the H3 itself -----------------------------------------------------
def ppr(i: int):  # noqa: ANN202
    return copy.deepcopy(P[i]._p.pPr)


T_H1 = ppr(find("5. Design"))
T_H2 = ppr(find("5.11. Incremental Delivery"))
T_CAP = ppr(find("Table 50. Increments."))
T_BODY = ppr(find("The first phase defined what EMTRA is"))
T_BULLET = ppr(find("Reliability must be controlled, not only measured."))
PAGE_BREAK = copy.deepcopy(P[find("6. Conclusions and future work") - 1]._p)
for bm in PAGE_BREAK.findall(qn("w:bookmarkStart")) + PAGE_BREAK.findall(qn("w:bookmarkEnd")):
    PAGE_BREAK.remove(bm)
REF_TABLE = next(t for t in doc.tables if t.rows[0].cells[0].text == "Level")
T_TBLPR = copy.deepcopy(REF_TABLE._tbl.tblPr)
T_TCPR_HEAD = copy.deepcopy(REF_TABLE.rows[0].cells[0]._tc.tcPr)
T_TCPR_BODY = copy.deepcopy(REF_TABLE.rows[1].cells[0]._tc.tcPr)
T_CELL_PPR = copy.deepcopy(REF_TABLE.rows[1].cells[0].paragraphs[0]._p.pPr)


def run(text: str, bold: bool = False, italic: bool = False):  # noqa: ANN202
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    for flag, tags in ((bold, ("w:b", "w:bCs")), (italic, ("w:i", "w:iCs"))):
        if flag:
            for tag in tags:
                el = OxmlElement(tag)
                el.set(qn("w:val"), "1")
                rpr.append(el)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    return r


def inline(text: str, bold: bool = False) -> list:
    """Runs for a line with **bold**, *italic* and `code` (shown plain)."""
    out = []
    for tok in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", text):
        if not tok:
            continue
        if tok.startswith("**"):
            out.append(run(tok[2:-2], bold=True))
        elif tok.startswith("*") and len(tok) > 2:
            out.append(run(tok[1:-1], bold=bold, italic=True))
        elif tok.startswith("`"):
            out.append(run(tok[1:-1], bold=bold))
        else:
            out.append(run(tok, bold=bold))
    return out


def para(template, runs: list):  # noqa: ANN001, ANN202
    p = OxmlElement("w:p")
    p.append(copy.deepcopy(template))
    for r in runs:
        p.append(r)
    return p


def cell(text: str, head: bool, span: int = 1, group: bool = False):  # noqa: ANN202
    tc = OxmlElement("w:tc")
    tcpr = copy.deepcopy(T_TCPR_HEAD if head or group else T_TCPR_BODY)
    if group:
        shd = tcpr.find(qn("w:shd"))
        if shd is not None:
            shd.set(qn("w:fill"), "e8eef6")
    if span > 1:
        gs = OxmlElement("w:gridSpan")
        gs.set(qn("w:val"), str(span))
        tcpr.insert(0, gs)
    tc.append(tcpr)
    tc.append(para(T_CELL_PPR, inline(text, bold=head)))
    return tc


def table(rows: list[list[str]]):  # noqa: ANN202
    n = len(rows[0])
    lens = [max(len(re.sub(r"\*", "", r[j])) for r in rows if j < len(r)) for j in range(n)]
    weights = [min(max(x, 6), 60) for x in lens]
    widths = [int(TABLE_WIDTH * w / sum(weights)) for w in weights]
    tbl = OxmlElement("w:tbl")
    tbl.append(copy.deepcopy(T_TBLPR))
    grid = OxmlElement("w:tblGrid")
    for w in widths:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w))
        grid.append(gc)
    tbl.append(grid)
    for k, r in enumerate(rows):
        tr = OxmlElement("w:tr")
        trpr = OxmlElement("w:trPr")
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "1")
        trpr.append(cs)
        if k == 0:
            th = OxmlElement("w:tblHeader")
            th.set(qn("w:val"), "1")
            trpr.append(th)
        tr.append(trpr)
        if k > 0 and r[0].startswith("**") and not any(c.strip() for c in r[1:]):
            tr.append(cell(r[0].strip("*"), head=False, span=n, group=True))
        else:
            for c in r:
                tr.append(cell(c, head=k == 0))
        tbl.append(tr)
    return tbl


def picture(path: Path):  # noqa: ANN202
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Cm(16.5))
    el = p._p
    el.getparent().remove(el)
    return el


# ---- 1. renumber what moves (before inserting anything new) ---------------------------------
for p in P:
    t = p.text
    if p.style.name == "Heading 1" and t.startswith("6. Conclusions"):
        replace_in_runs(p, "6. Conclusions", "8. Conclusions")
    elif p.style.name == "Heading 2" and re.match(r"6\.[1-3]\. ", t):
        replace_in_runs(p, t[:4], "8" + t[1:4])
    elif p.style.name == "Heading 1" and t.startswith("7. References"):
        replace_in_runs(p, "7. References", "9. References")
    elif t.startswith("Table 51. Work Organization Chart"):
        replace_in_runs(p, "Table 51.", "Table 60.")
    elif m := re.match(r"Figure (19|2[0-5])\. ", t):
        replace_in_runs(p, f"Figure {m[1]}.", f"Figure {int(m[1]) + 6}.")

# ---- 2. cover, document information and history ---------------------------------------------
replace_in_runs(P[find("H3")], "H3", "H4")
info = doc.tables[0]
for r in info.rows:
    key, val = r.cells[0], r.cells[1]
    new = {"Milestone number": "H4", "Document Version": "6",
           "Actual Delivery Date": "30/11/2026"}.get(key.text.strip())
    if new:
        val.paragraphs[0].runs[0].text = new
        for extra in val.paragraphs[0].runs[1:]:
            extra.text = ""
history = doc.tables[1]._tbl
last = history.findall(qn("w:tr"))[-1]
row = copy.deepcopy(last)
values = ["6", "29/11/26", "JI, MS, MP",
          "H4: prototype implementation (Chapter 6) and validation (Chapter 7) added; "
          "Section 5.11, introduction and conclusions updated."]
for tc, v in zip(row.findall(qn("w:tc")), values, strict=True):
    ts = list(tc.iter(qn("w:t")))
    ts[0].text = v
    for t in ts[1:]:
        t.text = ""
last.addnext(row)

# ---- 3. block A ------------------------------------------------------------------------------
md = MD.read_text(encoding="utf-8")


def quoted_after(label: str) -> str:
    """The first '> ...' paragraph after the line that contains `label`."""
    tail = md[md.index(label):]
    return re.search(r"^> (.+)$", tail, re.M)[1].strip()


scope = P[find("Scope.")]
scope.runs[1].text = " " + quoted_after("**A.1")
for r in scope.runs[2:]:
    r.text = ""
lim = P[find("The prototype is limited by its data source")]
head = lim.text.split("The prototype therefore records")[0]
lim.runs[0].text = head + quoted_after("**A.2")
for r in lim.runs[1:]:
    r.text = ""
t50 = next(t for t in doc.tables if t.rows[0].cells[0].text == "Increment")
for r in t50.rows[1:3]:
    c = r.cells[1].paragraphs[0]
    old = c.text
    replace_in_runs(c, old, {"H3": "H4", "H4": "H5"}[old])
replace_in_runs(P[find("The first phase defined what EMTRA is")],
                "Implementation and validation have not been carried out yet.",
                quoted_after("**A.4"))
replace_in_runs(P[find("Requirements follow from the operating situations.")],
                "nine non-functional", "two non-functional")

# ---- 4. block D ------------------------------------------------------------------------------
d1 = quoted_after("**D.1")
anchor = P[find("Only alerts that need a decision reach the operator.")]._p
anchor.addnext(para(T_BULLET, inline(d1)))
d2 = re.findall(r"^> (\*\*.+)$", md[md.index("**D.2"):md.index("## E.")], re.M)
first = P[find("Simulator (H3):")]._p
for text in d2:
    first.addprevious(para(T_BULLET, inline(text.strip())))
for lead in ("Risk analysis and KPIs:", "Simulator (H3):", "Implementation and first demo (H3):",
             "Implementation and final demo (H4):"):
    el = P[find(lead)]._p
    el.getparent().remove(el)
P = doc.paragraphs

# ---- 5. blocks B and C: chapters 6 and 7 -----------------------------------------------------
new: list = []
block = md[md.index("## B. "):md.index("## D. ")]
lines = block.splitlines()
i = 0
while i < len(lines):
    ln = lines[i].rstrip()
    if ln.startswith("## "):
        title = ln.split(": ", 1)[1]
        new += [copy.deepcopy(PAGE_BREAK), para(T_H1, [run(title)])]
    elif ln.startswith("### "):
        new.append(para(T_H2, [run(ln[4:])]))
    elif ln.startswith("> ") and "Figure 20." in ln:
        new += [picture(DASHBOARD), para(T_CAP, [run(DASHBOARD_CAPTION)])]
    elif ln.startswith(">") or ln.startswith("---") or not ln:
        pass
    elif ln.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
            i += 1
        new.append(table(rows))
        continue
    elif ln.startswith("!["):
        new.append(picture(DESIGN / re.search(r"\(([^)]+)\)", ln)[1]))
    elif re.fullmatch(r"\*(Table|Figure) \d+\..*\*", ln):
        new.append(para(T_CAP, [run(ln.strip("*"))]))
    elif ln.startswith("- "):
        new.append(para(T_BULLET, inline(ln[2:])))
    else:
        new.append(para(T_BODY, inline(ln)))
    i += 1

anchor = P[find("8. Conclusions and future work") - 1]._p   # its page break stays first
for el in new:
    anchor.addprevious(el)

# ---- 6. Word refreshes contents, figure and table lists on open -----------------------------
settings = doc.settings.element
uf = OxmlElement("w:updateFields")
uf.set(qn("w:val"), "true")
AFTER_UPDATE_FIELDS = ("hdrShapeDefaults", "footnotePr", "endnotePr", "compat", "docVars",
                       "rsids", "mathPr", "attachedSchema", "themeFontLang", "clrSchemeMapping",
                       "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures", "forceUpgrade",
                       "captions", "readModeInkLockDown", "smartTagType", "schemaLibrary",
                       "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator")
nxt = next((c for c in settings if c.tag.split("}")[1] in AFTER_UPDATE_FIELDS), None)
if nxt is None:
    settings.append(uf)
else:
    nxt.addprevious(uf)   # CT_Settings is a sequence: Word rejects it out of order

doc.save(OUT)
print(OUT, f"{len(new)} elements inserted")
