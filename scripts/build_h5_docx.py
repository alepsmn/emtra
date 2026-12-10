"""Build docs/design/EMTRA_H5.docx: the delivered H4 (EMTRA_H4.docx) + the directives of
h5_sections.md.

The grammar is in the header of h5_sections.md. Each `:: directive` line is applied generically
to the base document, with the content that follows it (up to the next directive, the next `##`
or a working heading such as `### C.1 — ...` or `**A.3 — ...**`). Notes (`>`) are never pasted.
New elements reuse the paragraph, heading, caption, table and figure formats of the base itself,
and nothing Google Docs cannot import (no fields, text boxes or SmartArt) is created.

After the directives, tables and figures are renumbered in document order (H4 numbers and the
provisional `Table H5-n` / `Figure H5-n`) and every reference in the text is updated. In the
body, the first reference of a paragraph to a table or figure that lives in an annex gets the
annex letter: "Table 40 (Annex E)". A directive
that cannot be applied without interpreting it, or a reference to a table or figure that no longer
exists, is listed and the script exits with code 1 without writing anything.

Do not re-run it once EMTRA_H5.docx has been uploaded to Google Docs and edited there: the build
starts from EMTRA_H4.docx and would discard those edits (hence --force).

    uv run python scripts/build_h5_docx.py [--out docs/design/EMTRA_H5.docx] [--force]
"""

import argparse
import copy
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Emu
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "docs/design"
BASE, MD = DESIGN / "EMTRA_H4.docx", DESIGN / "h5_sections.md"
BUDGET, SCHEDULE = DESIGN / "budget_inputs.yaml", DESIGN / "schedule.yaml"
DEFAULT_OUT = DESIGN / "EMTRA_H5.docx"
TABLE_WIDTH = 9900   # dxa, as the tables of the base

W = qn("w:p"), qn("w:tbl")
LABEL = r"(?:\d+|H5-\d+)"
SECNUM = r"(?:\d+|[A-Z])(?:\.\d+)+"
SECREF = re.compile(rf"(?<![\w.])(Sections?|Annex|§) ?({SECNUM}"
                    rf"(?:(?:, | and | or | to |–){SECNUM})*)")
DIRECTIVE = re.compile(r'^:: ([a-z-]+) "((?:[^"\\]|\\.)*)"(?: => "((?:[^"\\]|\\.)*)")?\s*$')
WORKING = re.compile(r"^(#{2,4} [A-Z](\.\d+)? — |\*\*[A-Z]\.\d+ — |---\s*$)")
NO_BODY = {"replace", "replace-paragraph", "replace-paragraph-start", "set-cell", "remove-figure",
           "move", "move-section", "drop-page-breaks", "replace-math", "number-rows",
           "remove-paragraph", "move-body", "annex-lists"}
OPTIONAL_BODY = {"new-annex"}
TWO_ARGS = {"replace", "replace-paragraph", "replace-paragraph-start", "set-cell", "move",
            "move-section", "drop-page-breaks", "replace-math", "move-body"}
WITH_BODY = {"replace-table", "add-rows", "replace-figure", "insert-before", "insert-after",
             "append-to", "replace-section"}


class Unapplied(Exception):
    pass


@dataclass
class Directive:
    line: int
    name: str
    arg: str
    value: str | None
    body: list[str] = field(default_factory=list)


# -- parsing h5_sections.md ---------------------------------------------------------------------
def parse(md: str) -> tuple[list[Directive], list[str]]:
    errors: list[str] = []
    out: list[Directive] = []
    cur: Directive | None = None
    started = False
    for n, raw in enumerate(md.splitlines(), 1):
        ln = raw.rstrip()
        if ln.startswith("## "):
            started, cur = True, None
            continue
        if not started or ln.startswith(">"):
            continue
        if ln.startswith("::"):
            m = DIRECTIVE.match(ln)
            if not m or m[1] not in NO_BODY | WITH_BODY | OPTIONAL_BODY:
                errors.append(f"line {n}: unknown directive: {ln}")
                cur = None
                continue
            cur = Directive(n, m[1], m[2].replace('\\"', '"'),
                            m[3].replace('\\"', '"') if m[3] is not None else None)
            if (cur.value is None) != (cur.name not in TWO_ARGS):
                errors.append(f"line {n}: '=>' {'missing' if cur.value is None else 'unexpected'}"
                              f" in {cur.name}")
            out.append(cur)
            continue
        if WORKING.match(ln):
            cur = None
            continue
        if not ln.strip():
            if cur is not None and cur.body:
                cur.body.append("")
            continue
        if cur is None:
            errors.append(f"line {n}: text outside any directive: {ln[:70]}")
        elif cur.name in NO_BODY:
            errors.append(f"line {n}: {cur.name} (line {cur.line}) takes no content: {ln[:70]}")
        else:
            cur.body.append(ln)
    for d in out:
        while d.body and not d.body[-1]:
            d.body.pop()
        if d.name in WITH_BODY and not d.body:
            errors.append(f"line {d.line}: {d.name} without content")
    return out, errors


# -- text helpers -------------------------------------------------------------------------------
def texts(el) -> list:  # noqa: ANN001
    return [t for t in el.iter(qn("w:t"))]


def ptext(p) -> str:  # noqa: ANN001
    return "".join(t.text or "" for t in texts(p))


def replace_span(p, start: int, end: int, new: str) -> None:  # noqa: ANN001
    """Replace characters [start, end) of a paragraph's text across its w:t nodes, keeping the
    format of the node where the span starts."""
    pos = 0
    first = True
    for t in texts(p):
        s = t.text or ""
        a, b = pos, pos + len(s)
        pos = b
        if b <= start and not (start == end == b and first and a == b):
            continue
        if a >= end and not first:
            break
        lo, hi = max(start - a, 0), min(end - a, len(s))
        if first:
            t.text = s[:lo] + new + s[hi:]
            first = False
        else:
            t.text = s[:lo] + s[hi:]
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        if a + len(s) >= end:
            break


def run(text: str, bold: bool = False, italic: bool = False,  # noqa: ANN202
        va: str | None = None):
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    for flag, tags in ((bold, ("w:b", "w:bCs")), (italic, ("w:i", "w:iCs"))):
        if flag:
            for tag in tags:
                el = OxmlElement(tag)
                el.set(qn("w:val"), "1")
                rpr.append(el)
    if va:
        el = OxmlElement("w:vertAlign")
        el.set(qn("w:val"), va)
        rpr.append(el)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r.append(t)
    return r


def inline(text: str, bold: bool = False) -> list:
    """Runs for **bold**, *italic*, `code` (shown plain), ^{superscript} and _{subscript}."""
    out = []
    for tok in re.split(r"(\*\*[^*]+\*\*|(?<![\w*])\*[^*\s][^*]*\*(?![\w*])|`[^`]+`"
                        r"|\^\{[^}]+\}|_\{[^}]+\})", text):
        if not tok:
            continue
        if tok.startswith(("^{", "_{")):
            out.append(run(tok[2:-1], bold=bold,
                           va="superscript" if tok[0] == "^" else "subscript"))
        elif tok.startswith("**"):
            out.append(run(tok[2:-2], bold=True))
        elif tok.startswith("*") and len(tok) > 2:
            out.append(run(tok[1:-1], bold=bold, italic=True))
        elif tok.startswith("`"):
            out.append(run(tok[1:-1], bold=bold))
        else:
            out.append(run(tok, bold=bold))
    return out


def set_runs(p, text: str, bold: bool = False) -> None:  # noqa: ANN001
    """Replace the content of a paragraph (pPr kept) by the runs of `text`."""
    for child in list(p):
        if child.tag != qn("w:pPr"):
            p.remove(child)
    for r in inline(text, bold=bold):
        p.append(r)


def para(ppr, text: str, bold: bool = False):  # noqa: ANN001, ANN202
    p = OxmlElement("w:p")
    if ppr is not None:
        p.append(copy.deepcopy(ppr))
    for r in inline(text, bold=bold):
        p.append(r)
    return p


def has_drawing(el) -> bool:  # noqa: ANN001
    return el.tag == qn("w:p") and el.find(".//" + qn("w:drawing")) is not None


M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
MT = f"{{{M_NS}}}t"


def math_runs(text: str, template) -> list:  # noqa: ANN001
    """Equation elements for `text`: plain runs (with the properties of `template`, an m:r)
    and `c_{s}` / `c^{s}` as m:sSub / m:sSup of the character c."""
    def mrun(t: str):  # noqa: ANN202
        r = copy.deepcopy(template)
        r.find(MT).text = t
        return r

    def box(tag: str, *kids):  # noqa: ANN001, ANN202
        el = etree.Element(f"{{{M_NS}}}{tag}")
        for k in kids:
            el.append(k)
        return el

    out = []
    for tok in re.split(r"(.[_^]\{[^}]+\})", text):
        if not tok:
            continue
        if m := re.fullmatch(r"(.)([_^])\{([^}]+)\}", tok):
            kind = ("sSub", "sub") if m[2] == "_" else ("sSup", "sup")
            out.append(box(kind[0], box("e", mrun(m[1])), box(kind[1], mrun(m[3]))))
        else:
            out.append(mrun(tok))
    return out


def md_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for ln in lines:
        s = ln.strip().replace("\\|", "\x00")
        cells = [c.strip().replace("\x00", "|") for c in s.strip("|").split("|")]
        if not all(re.fullmatch(r":?-+:?", c) for c in cells):
            rows.append(cells)
    return rows


# -- tables computed from data files ------------------------------------------------------------
# A content line `{{data:NAME}}` becomes the Markdown table NAME, computed from
# docs/design/budget_inputs.yaml or docs/design/schedule.yaml, so no figure in it is typed by hand.
DATA_LINE = re.compile(r"\{\{data:([a-z_0-9]+)\}\}")


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def num(x: float, digits: int = 1) -> str:
    """1,234.5 / 12 (trailing zeros dropped)."""
    s = f"{x:,.{digits}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def eur(x: float) -> str:
    return f"€{x:,.0f}"


def effort(b: dict) -> list[tuple[str, dict, list[float]]]:
    """(milestone, task, hours of each member) for every task, in file order."""
    out = []
    for m in b["milestones"]:
        for t in m["tasks"]:
            if len(t["shares"]) != len(b["members"]) or abs(sum(t["shares"]) - 100) > 0.1:
                raise Unapplied(f"{m['id']} {t['task']}: shares must be one per member, sum 100")
            out.append((m["id"], t, [t["hours"] * s / 100 for s in t["shares"]]))
    return out


def budget(b: dict) -> dict[str, float]:
    hours = sum(t["hours"] for _, t, _ in effort(b))
    pm = hours / b["pm_hours"]
    personnel = pm * b["cost_per_pm_eur"]
    direct = personnel + b["travel_eur"]
    indirect = direct * b["indirect_rate"]
    return {"hours": hours, "pm": pm, "personnel": personnel, "travel": b["travel_eur"],
            "direct": direct, "indirect": indirect, "total": direct + indirect}


def md(rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(r) + " |" for r in rows[:1]] + \
        ["|" + "---|" * len(rows[0])] + ["| " + " | ".join(r) + " |" for r in rows[1:]]


def data_table(name: str) -> list[str]:
    b = load_yaml(BUDGET)
    first = [m.split()[0] for m in b["members"]]
    if name == "annex_a_h5":
        # rows for the work organization chart of Annex A, in its own format
        head = ["MILESTONE -TASKS", *["NAME OF TEAM MEMBER"] * len(first),
                "DESCRIPTION OF THE ACTIVITIES CARRIED OUT DURING THE MILESTONE", "WORK HOURS"]
        rows = [head, ["H5.", *[""] * (len(first) + 2)]]
        for mid, t, _ in effort(b):
            if mid == "H5":
                rows.append([t["task"], *[f"{num(s, 2)}%" for s in t["shares"]],
                             t.get("description", ""), f"{num(t['hours'])}h"])
        return md(rows)
    if name == "effort_by_milestone":
        rows = [["Milestone", *[f"{f} (h)" for f in first], "Total (h)", "Person-months"]]
        tot = [0.0] * len(first)
        for mid in [m["id"] for m in b["milestones"]]:
            per = [sum(h[i] for m, _, h in effort(b) if m == mid) for i in range(len(first))]
            tot = [a + x for a, x in zip(tot, per, strict=True)]
            rows.append([mid, *[num(x) for x in per], num(sum(per)),
                         num(sum(per) / b["pm_hours"], 2)])
        rows.append(["**Total**", *[f"**{num(x)}**" for x in tot], f"**{num(sum(tot))}**",
                     f"**{num(sum(tot) / b['pm_hours'], 2)}**"])
        return md(rows)
    if name == "budget":
        c = budget(b)
        return md([["Concept", "Basis", "Amount"],
                   ["Personnel", f"{num(c['pm'], 2)} PM × {eur(b['cost_per_pm_eur'])} per PM",
                    eur(c["personnel"])],
                   ["Travel and subsistence", "All work and presentations in Madrid",
                    eur(c["travel"])],
                   ["**Direct costs**", "Personnel + travel and subsistence",
                    f"**{eur(c['direct'])}**"],
                   ["Indirect costs", f"{num(100 * b['indirect_rate'])}% of the direct costs",
                    eur(c["indirect"])],
                   ["**Total**", "Direct + indirect", f"**{eur(c['total'])}**"]])
    if name == "effort_by_task":
        rows = [["Milestone", "Task", "Hours", *[f"{f} (h)" for f in first], "PM"]]
        for mid, t, h in effort(b):
            rows.append([mid, t["task"], num(t["hours"]), *[num(x) for x in h],
                         num(t["hours"] / b["pm_hours"], 2)])
        return md(rows)
    if name == "schedule":
        s = load_yaml(SCHEDULE)
        rows = [["Item", "From", "To", "Source"]]
        prev = s["start"]
        for m in s["milestones"]:
            if m["date"] is None:
                rows.append([m["id"], "—", "—", m["source"]])
                continue
            rows.append([f"{m['id']} tasks (Annex A)", f"{prev:%d %b %Y}", f"{m['date']:%d %b %Y}",
                         m["source"]])
            prev = m["date"]
        for w in s["work_packages"]:
            rows.append([f"{w['id']} {w['name']}", f"{w['first']:%d %b %Y}",
                         f"{w['last']:%d %b %Y}", "git log"])
        return md(rows)
    raise Unapplied(f"unknown data table {name!r}")


def expand_data(lines: list[str]) -> list[str]:
    out: list[str] = []
    for ln in lines:
        m = DATA_LINE.fullmatch(ln.strip())
        out += data_table(m[1]) if m else [ln]
    return out


# -- the document -------------------------------------------------------------------------------
class Builder:
    def __init__(self, base: Path) -> None:
        self.doc = Document(str(base))
        self.body = self.doc.element.body
        P = self.doc.paragraphs
        self.t_h2 = self._ppr(P, lambda p: p.style.name == "Heading 2")
        self.t_h3 = self._ppr(P, lambda p: p.style.name == "Heading 3")
        self.t_body = self._ppr(P, lambda p: p.text.startswith("The chain has four steps"))
        self.t_tcap = self._ppr(P, lambda p: p.style.name == "EMTRA Table Caption")
        self.t_fcap = self._ppr(P, lambda p: p.style.name == "EMTRA Figure Caption")
        chapter = next(p for p in P if p.text.startswith("7. Tests and validation"))
        self.t_h1 = copy.deepcopy(chapter._p.pPr)
        self.t_break = copy.deepcopy(chapter._p.getprevious())
        self.t_bullet = self._ppr(P, lambda p: p._p.pPr is not None
                                  and p._p.pPr.find(qn("w:numPr")) is not None
                                  and p.style.name == "normal")
        cap = self.caption("Table", "53")
        self.ref_table = cap.getprevious()
        assert self.ref_table.tag == qn("w:tbl"), "Table 53 is not right before its caption"
        fig = self.caption("Figure", "22").getprevious()
        assert has_drawing(fig)
        self.t_fig = fig.find(qn("w:pPr"))
        self.fig_width = int(fig.find(".//" + qn("wp:extent")).get("cx"))
        # number of each numbered heading in the base: references in the base and in
        # h5_sections.md use these numbers, whatever the heading becomes
        self.keys = {p: n for p in self.paragraphs() if (n := self.number(p))}
        self.annex_lists: str | None = None

    def number(self, p) -> str | None:  # noqa: ANN001
        """"4.14" of "4.14. Functional Requirements", "B.1" of "B.1. Ingestion..."."""
        m = re.match(rf"({SECNUM})\.? ", ptext(p)) if self.level(p) else None
        return m[1] if m else None

    @staticmethod
    def _ppr(P, pred):  # noqa: ANN001, ANN205
        p = next(p for p in P if pred(p))
        return copy.deepcopy(p._p.pPr)

    # elements of the body, in order (top-level paragraphs and tables)
    def blocks(self) -> list:
        return [el for el in self.body if el.tag in W]

    def paragraphs(self, cells: bool = False) -> list:
        """Top-level paragraphs, or also those in tables. Content controls (the static lists of
        contents, tables and figures of the export) are left out: Google Docs regenerates them."""
        if not cells:
            return [el for el in self.body if el.tag == qn("w:p")]
        return [p for p in self.body.iter(qn("w:p"))
                if not any(a.tag == qn("w:sdt") for a in p.iterancestors())]

    def unique(self, items: list, what: str):  # noqa: ANN205
        if len(items) != 1:
            raise Unapplied(f"{what}: {len(items)} matches, expected 1")
        return items[0]

    def caption(self, kind: str, label: str):  # noqa: ANN201
        return self.unique([p for p in self.paragraphs()
                            if re.match(rf"{kind} {re.escape(label)}\. ", ptext(p))],
                           f"caption {kind} {label}")

    def starting(self, prefix: str):  # noqa: ANN201
        return self.unique([p for p in self.paragraphs() if ptext(p).startswith(prefix)],
                           f"paragraph starting {prefix!r}")

    def heading(self, title: str):  # noqa: ANN201
        hs = [p for p in self.paragraphs() if self.level(p) and ptext(p).startswith(title)]
        return self.unique(hs, f"heading {title!r}")

    @staticmethod
    def level(p) -> int:  # noqa: ANN001
        st = p.find(f"{qn('w:pPr')}/{qn('w:pStyle')}")
        m = re.fullmatch(r"Heading(\d)", st.get(qn("w:val")) if st is not None else "")
        return int(m[1]) if m and ptext(p).strip() else 0

    def section_end(self, head, keep_trailing: bool = False):  # noqa: ANN001, ANN201
        """First element after the section of `head` (next heading of the same or a higher
        level); empty or page-break-only paragraphs right before it stay with the next one,
        unless keep_trailing."""
        lvl = self.level(head)
        el = head.getnext()
        while el is not None and not (el.tag == qn("w:p") and 0 < self.level(el) <= lvl) \
                and el.tag != qn("w:sectPr"):
            el = el.getnext()
        while not keep_trailing and el is not None and el.getprevious() is not head:
            prev = el.getprevious()
            if prev.tag == qn("w:p") and not ptext(prev).strip() and not has_drawing(prev):
                el = prev
            else:
                break
        return el

    # -- content -> elements -------------------------------------------------------------------
    def table(self, rows: list[list[str]]):  # noqa: ANN201
        n = len(rows[0])
        if any(len(r) != n for r in rows):
            raise Unapplied(f"table with rows of different length: {rows[0][:2]}")
        tbl = copy.deepcopy(self.ref_table)
        trs = tbl.findall(qn("w:tr"))
        head_tr, body_tr = trs[0], trs[1]
        for tr in trs:
            tbl.remove(tr)
        widths = self.set_grid(tbl, rows)
        for k, r in enumerate(rows):
            tbl.append(self.row(head_tr if k == 0 else body_tr, r, widths, head=k == 0))
        return tbl

    @staticmethod
    def set_grid(tbl, rows: list[list[str]]) -> list[int]:  # noqa: ANN001
        """Grid of a table built from Markdown rows: the mean text length of each column, so
        the columns with most text get most width (the layout step refines it)."""
        n = len(rows[0])
        lens = [sum(len(re.sub(r"[*`]", "", r[j])) for r in rows) / len(rows) for j in range(n)]
        words = [max(len(w) for r in rows for w in re.sub(r"[*`]", "", r[j]).split() or [""])
                 for j in range(n)]
        weights = [max(x, w + 3, 6) for x, w in zip(lens, words, strict=True)]
        widths = [int(TABLE_WIDTH * w / sum(weights)) for w in weights]
        grid = tbl.find(qn("w:tblGrid"))
        for gc in list(grid):
            grid.remove(gc)
        for w in widths:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(w))
            grid.append(gc)
        return widths

    def row(self, template, values: list[str], widths: list[int] | None = None,  # noqa: ANN001
            head: bool = False):  # noqa: ANN201
        tr = copy.deepcopy(template)
        tcs = tr.findall(qn("w:tc"))
        for tc in tcs:
            tr.remove(tc)
        for j, v in enumerate(values):
            tc = copy.deepcopy(tcs[min(j, len(tcs) - 1)])
            span = tc.find(f"{qn('w:tcPr')}/{qn('w:gridSpan')}")
            if span is not None:
                span.getparent().remove(span)
            vm = tc.find(f"{qn('w:tcPr')}/{qn('w:vMerge')}")
            if vm is not None:
                vm.getparent().remove(vm)
            if widths:
                tcw = tc.find(f"{qn('w:tcPr')}/{qn('w:tcW')}")
                if tcw is not None:
                    tcw.set(qn("w:w"), str(widths[j]))
                    tcw.set(qn("w:type"), "dxa")
            ps = tc.findall(qn("w:p"))
            for p in ps[1:]:
                tc.remove(p)
            set_runs(ps[0], v, bold=head and not v.startswith("**"))
            tr.append(tc)
        return tr

    def picture(self, path: Path):  # noqa: ANN201
        if not path.is_file():
            raise Unapplied(f"figure file missing: {path.relative_to(ROOT)}")
        holder = self.doc.add_paragraph()
        holder.add_run().add_picture(str(path), width=Emu(self.fig_width))
        el = holder._p
        el.getparent().remove(el)
        if self.t_fig is not None:
            old = el.find(qn("w:pPr"))
            if old is not None:
                el.remove(old)
            el.insert(0, copy.deepcopy(self.t_fig))
        return el

    def elements(self, lines: list[str], bullet_ppr=None) -> list:  # noqa: ANN001
        out: list = []
        i = 0
        while i < len(lines):
            ln = lines[i]
            if not ln:
                i += 1
                continue
            if ln.startswith("|"):
                block = []
                while i < len(lines) and lines[i].startswith("|"):
                    block.append(lines[i])
                    i += 1
                out.append(self.table(md_rows(block)))
                continue
            if m := re.fullmatch(r"# (\d+\. .+)", ln):
                # a new chapter: page break and chapter heading, as the chapters of the base
                out += [copy.deepcopy(self.t_break), para(self.t_h1, m[1])]
            elif m := re.fullmatch(r"(#{3,4}) ((?:\d+|[A-Z])(?:\.\d+)*\. .+)", ln):
                out.append(para(self.t_h2 if len(m[1]) == 3 else self.t_h3, m[2]))
            elif ln.startswith("#"):
                raise Unapplied(f"heading without a section number: {ln[:60]}")
            elif m := re.fullmatch(r"!\[((?:Figure) " + LABEL + r"\. .+)\]\(([^)]+)\)", ln):
                out += [self.picture(DESIGN / m[2]), para(self.t_fcap, m[1])]
            elif ln.startswith("!["):
                raise Unapplied(f"figure without a 'Figure N.' caption: {ln[:60]}")
            elif m := re.fullmatch(r"\*((?:Table) " + LABEL + r"\. .+)\*", ln):
                out.append(para(self.t_tcap, m[1]))
            elif ln.startswith("- "):
                out.append(para(bullet_ppr if bullet_ppr is not None else self.t_bullet, ln[2:]))
            else:
                out.append(para(self.t_body, ln))
            i += 1
        return out

    # -- directives ----------------------------------------------------------------------------
    def apply(self, d: Directive) -> None:
        d.body = expand_data(d.body)
        getattr(self, "d_" + d.name.replace("-", "_"))(d)

    def d_replace(self, d: Directive) -> None:
        hits = [(p, m.start()) for p in self.paragraphs(cells=True)
                for m in re.finditer(re.escape(d.arg), ptext(p))]
        p, start = self.unique(hits, f"text {d.arg[:50]!r}")
        if re.search(r"\*\*|`", d.value or ""):
            raise Unapplied("replace: formatting in the new text, use replace-paragraph")
        replace_span(p, start, start + len(d.arg), d.value or "")

    def d_replace_paragraph(self, d: Directive) -> None:
        p = self.unique([p for p in self.paragraphs() if ptext(p).strip() == d.arg],
                        f"paragraph {d.arg[:50]!r}")
        if "**" in (d.value or "") or "`" in (d.value or ""):
            set_runs(p, d.value or "")
        else:
            text = ptext(p)
            replace_span(p, 0, len(text), text.replace(d.arg, d.value or "", 1))

    def d_replace_paragraph_start(self, d: Directive) -> None:
        set_runs(self.starting(d.arg), d.value or "")

    def d_remove_paragraph(self, d: Directive) -> None:
        self.body.remove(self.starting(d.arg))

    def d_set_cell(self, d: Directive) -> None:
        rows = [tr for tr in self.body.iter(qn("w:tr"))
                if (tcs := tr.findall(qn("w:tc"))) and ptext(tcs[0]).strip() == d.arg]
        tr = self.unique(rows, f"row {d.arg!r}")
        tcs = tr.findall(qn("w:tc"))
        if len(tcs) < 2:
            raise Unapplied(f"row {d.arg!r} has one cell")
        ps = tcs[1].findall(qn("w:p"))
        for p in ps[1:]:
            tcs[1].remove(p)
        text = ptext(ps[0])
        replace_span(ps[0], 0, len(text), d.value or "")

    def target_table(self, ref: str):  # noqa: ANN201
        if m := re.fullmatch(r"Table (\d+)", ref):
            tbl = self.caption("Table", m[1]).getprevious()
            if tbl is None or tbl.tag != qn("w:tbl"):
                raise Unapplied(f"{ref}: no table right before its caption")
            return tbl
        return self.unique([t for t in self.body.iter(qn("w:tbl"))
                            if ptext(t.find(qn("w:tr")).find(qn("w:tc"))).strip() == ref],
                           f"table with first header cell {ref!r}")

    def check_header(self, tbl, rows: list[list[str]], ref: str) -> None:  # noqa: ANN001
        """The header of the new rows is the first row of the table, or the second when the
        first is a title merged across the table."""
        trs = tbl.findall(qn("w:tr"))[:2]
        tr = next((t for t in trs if len(t.findall(qn("w:tc"))) == len(rows[0])), trs[0])
        head = [ptext(tc.find(qn("w:p"))).strip() for tc in tr.findall(qn("w:tc"))]
        if [re.sub(r"[*`]", "", c) for c in rows[0]] != head:
            raise Unapplied(f"{ref}: header {rows[0]} differs from the document's {head}")

    def d_add_rows(self, d: Directive) -> None:
        tbl = self.target_table(d.arg)
        rows = md_rows(d.body)
        self.check_header(tbl, rows, d.arg)
        trs = tbl.findall(qn("w:tr"))
        last = trs[-1]
        if len(last.findall(qn("w:tc"))) != len(rows[0]):
            raise Unapplied(f"{d.arg}: last row has merged cells")

        def shape(cells: list[str]) -> list[bool]:
            return [bool(re.sub(r"[*`]", "", c).strip()) for c in cells]

        for r in rows[1:]:
            # the format of the last row with the same filled cells (a milestone row of
            # Annex A copies the previous milestone row), else of the last row
            like = [t for t in trs if len(t.findall(qn("w:tc"))) == len(r)
                    and shape([ptext(tc) for tc in t.findall(qn("w:tc"))]) == shape(r)]
            new = self.row(like[-1] if like else trs[-1], r)
            last.addnext(new)
            last = new

    def d_replace_table(self, d: Directive) -> None:
        tbl = self.target_table(d.arg)
        rows = md_rows(d.body)
        trs = tbl.findall(qn("w:tr"))
        head_cells = len(trs[0].findall(qn("w:tc")))
        # more or fewer columns are allowed: the cells copy the format of the existing ones and
        # the layout step sets the grid and the widths again
        body_tr = next((tr for tr in trs[1:] if len(tr.findall(qn("w:tc"))) == head_cells), None)
        if body_tr is None:
            raise Unapplied(f"{d.arg}: no body row without merged cells to copy")
        widths = self.set_grid(tbl, rows) if len(rows[0]) != head_cells else None
        new_head = self.row(trs[0], rows[0], widths, head=True)
        new_body = [self.row(body_tr, r, widths) for r in rows[1:]]
        for tr in trs:
            tbl.remove(tr)
        tbl.append(new_head)
        for tr in new_body:
            tbl.append(tr)

    def d_remove_figure(self, d: Directive) -> None:
        m = re.fullmatch(r"Figure (\d+)", d.arg)
        if not m:
            raise Unapplied(f"remove-figure {d.arg!r}")
        cap = self.caption("Figure", m[1])
        pic = cap.getprevious()
        if not has_drawing(pic):
            raise Unapplied(f"{d.arg}: no picture right before its caption")
        self.body.remove(pic)
        self.body.remove(cap)

    def d_replace_figure(self, d: Directive) -> None:
        m = re.fullmatch(r"Figure (\d+)", d.arg)
        if not m:
            raise Unapplied(f"replace-figure {d.arg!r}")
        cap = self.caption("Figure", m[1])
        pic = cap.getprevious()
        while pic is not None and (pic.tag in (qn("w:bookmarkStart"), qn("w:bookmarkEnd"))
                                   or (pic.tag == qn("w:p") and not ptext(pic).strip()
                                       and not has_drawing(pic))):
            pic = pic.getprevious()   # bookmarks and empty spacers between picture and caption
        if pic is None or not has_drawing(pic):
            raise Unapplied(f"{d.arg}: no picture right before its caption")
        new = self.elements(d.body)
        if len(new) != 2 or not has_drawing(new[0]) \
                or not ptext(new[1]).startswith(f"Figure {m[1]}. "):
            raise Unapplied(f"{d.arg}: the content must be one image captioned '{d.arg}. ...'")
        pic.addprevious(new[0])
        cap.addprevious(new[1])
        self.body.remove(pic)
        self.body.remove(cap)

    def _bullet_for(self, anchor):  # noqa: ANN001, ANN202
        ppr = anchor.find(qn("w:pPr"))
        return ppr if ppr is not None and ppr.find(qn("w:numPr")) is not None else None

    def d_insert_before(self, d: Directive) -> None:
        anchor = self.starting(d.arg)
        prev = anchor.getprevious()
        if self.level(anchor) == 1 and prev is not None and prev.tag == qn("w:p") \
                and not ptext(prev).strip() and prev.find(f".//{qn('w:br')}") is not None:
            anchor = prev      # before a chapter: in front of the page break that opens it
        for el in self.elements(d.body, self._bullet_for(anchor)):
            anchor.addprevious(el)

    def d_insert_after(self, d: Directive) -> None:
        anchor = self.starting(d.arg)
        # a caption belongs to the table or figure before it; after a heading, content follows
        for el in self.elements(d.body, self._bullet_for(anchor)):
            anchor.addnext(el)
            anchor = el

    def d_append_to(self, d: Directive) -> None:
        end = self.section_end(self.heading(d.arg))
        if end is None:
            raise Unapplied(f"append-to {d.arg!r}: section runs to the end of the document")
        for el in self.elements(d.body):
            end.addprevious(el)

    def d_replace_section(self, d: Directive) -> None:
        head = self.heading(d.arg)
        end = self.section_end(head)
        new = self.elements(d.body)
        if not new or self.level(new[0]) != self.level(head):
            raise Unapplied(f"replace-section {d.arg!r}: content must start with a heading of the "
                            "same level")
        el = head
        while el is not None and el is not end:
            nxt = el.getnext()
            self.body.remove(el)
            el = nxt
        for e in new:
            end.addprevious(e)

    # -- annexes ------------------------------------------------------------------------------
    def annex(self, name: str):  # noqa: ANN201
        """Heading of an annex, by its label ("Annex D")."""
        return self.unique([p for p in self.paragraphs() if self.level(p) == 1
                            and re.match(rf"{re.escape(name)}\. ", ptext(p))], f"annex {name!r}")

    def d_new_annex(self, d: Directive) -> None:
        """A new annex after the last one, with the page break and heading of the last one."""
        m = re.fullmatch(r"(Annex [A-Z])\. .+", d.arg)
        if not m:
            raise Unapplied(f"new-annex {d.arg!r}: expected 'Annex X. Title'")
        annexes = [p for p in self.paragraphs() if self.level(p) == 1
                   and re.match(r"Annex [A-Z]\. ", ptext(p))]
        if not annexes:
            raise Unapplied("new-annex: the document has no annex to follow")
        last = annexes[-1]
        end = self.section_end(last)
        brk = last.getprevious()
        new = []
        if brk is not None and brk.tag == qn("w:p") and not ptext(brk).strip():
            new.append(copy.deepcopy(brk))
        head = copy.deepcopy(last)
        set_runs(head, d.arg)
        new.append(head)
        new += self.elements(d.body)
        for el in new:
            end.addprevious(el)

    def d_move(self, d: Directive) -> None:
        """A table or a figure, with its caption, to the end of an annex."""
        m = re.fullmatch(rf"(Table|Figure) ({LABEL})", d.arg)
        if not m:
            raise Unapplied(f"move {d.arg!r}: expected 'Table N' or 'Figure N'")
        cap = self.caption(m[1], m[2])
        block = [cap]
        item = cap.getprevious()
        while item is not None and (item.tag in (qn("w:bookmarkStart"), qn("w:bookmarkEnd"))
                                    or (item.tag == qn("w:p") and not ptext(item).strip()
                                        and not has_drawing(item))):
            block.insert(0, item)     # bookmarks and empty spacers between item and caption
            item = item.getprevious()
        if item is None or not (item.tag == qn("w:tbl") if m[1] == "Table" else has_drawing(item)):
            raise Unapplied(f"{d.arg}: no {m[1].lower()} before its caption")
        end = self.section_end(self.annex(d.value or ""))
        for el in [item, *block]:
            end.addprevious(el)

    def d_move_section(self, d: Directive) -> None:
        """A section (heading and body) to the end of an annex; its number becomes the annex's
        next one (4.3 -> D.1, 4.3.1 -> D.1.1)."""
        head = self.heading(d.arg)
        annex = self.annex(d.value or "")
        letter = (d.value or "")[-1]
        end = self.section_end(annex)
        old = re.match(r"(\d+(?:\.\d+)*)\. ", ptext(head))
        if not old:
            raise Unapplied(f"move-section {d.arg!r}: heading without a number")
        n = sum(1 for p in self.paragraphs() if self.level(p) == 2
                and re.match(rf"{letter}\.\d+\. ", ptext(p))) + 1
        stop = self.section_end(head, keep_trailing=True)
        el, block = head, []
        while el is not None and el is not stop:
            block.append(el)
            el = el.getnext()
        for b in block:
            if b.tag == qn("w:p") and self.level(b):
                t = ptext(b)
                if t.startswith(old[1] + "."):
                    replace_span(b, 0, len(old[1]), f"{letter}.{n}")
            end.addprevious(b)

    def d_move_body(self, d: Directive) -> None:
        """The content of a section to the end of an annex; its heading, and the page break
        right before the heading, are removed."""
        head = self.heading(d.arg)
        stop = self.section_end(head)
        target = self.section_end(self.annex(d.value or ""))
        el, block = head.getnext(), []
        while el is not None and el is not stop:
            block.append(el)
            el = el.getnext()
        if not any(b.tag in W for b in block):
            raise Unapplied(f"move-body {d.arg!r}: the section is empty")
        prev = head.getprevious()
        if prev is not None and prev.tag == qn("w:p") and not ptext(prev).strip() \
                and any(b.get(qn("w:type")) == "page" for b in prev.iter(qn("w:br"))):
            self.body.remove(prev)
        self.body.remove(head)
        for b in block:
            target.addprevious(b)

    def d_annex_lists(self, d: Directive) -> None:
        """The lists of figures and tables at the front keep only the body; those of the
        annexes are written at the end of this annex (applied by Layout, after numbering)."""
        self.annex(d.arg)
        self.annex_lists = d.arg

    def d_drop_page_breaks(self, d: Directive) -> None:
        """Remove manual page breaks between two headings, except the one that opens a chapter:
        with the reference material in the annexes they only leave half-empty pages."""
        start, stop = self.heading(d.arg), self.heading(d.value or "")
        el, dropped = start.getnext(), 0
        while el is not None and el is not stop:
            nxt = el.getnext()
            if el.tag == qn("w:p"):
                brs = [b for b in el.iter(qn("w:br")) if b.get(qn("w:type")) == "page"]
                follows = nxt
                while follows is not None and follows.tag == qn("w:p") \
                        and not ptext(follows).strip() and not has_drawing(follows):
                    follows = follows.getnext()
                chapter = follows is not None and follows.tag == qn("w:p") \
                    and self.level(follows) == 1
                if brs and not chapter:
                    for b in brs:
                        b.getparent().remove(b)
                    if not ptext(el).strip() and not has_drawing(el):
                        self.body.remove(el)
                    dropped += 1
            el = nxt
        if not dropped:
            raise Unapplied(f"drop-page-breaks {d.arg!r}: no page break found")

    def d_replace_math(self, d: Directive) -> None:
        """Every equation run whose whole text is X becomes Y; in Y, `c_{s}` and `c^{s}` put s
        as a subscript or superscript of the character c."""
        hits = [t for t in self.body.iter(MT) if t.text == d.arg]
        if not hits:
            raise Unapplied(f"no equation run {d.arg!r}")
        for t in hits:
            r = t.getparent()
            for el in math_runs(d.value or "", r):
                r.addprevious(el)
            r.getparent().remove(r)

    def d_number_rows(self, d: Directive) -> None:
        """In every table, the list in the cells of the rows whose first cell is X becomes a
        decimal list of its own ("1.", "2.", ...), restarting in each table."""
        rows = [tr for tr in self.body.iter(qn("w:tr"))
                if (tcs := tr.findall(qn("w:tc"))) and ptext(tcs[0]).strip() == d.arg]
        if not rows:
            raise Unapplied(f"no row whose first cell is {d.arg!r}")
        numbering = self.doc.part.numbering_part.element
        decimal = next((a for a in numbering.findall(qn("w:abstractNum"))
                        if (lv := a.find(qn("w:lvl"))) is not None
                        and lv.find(qn("w:numFmt")).get(qn("w:val")) == "decimal"
                        and lv.find(qn("w:lvlText")).get(qn("w:val")) == "%1."), None)
        if decimal is None:
            raise Unapplied("the document has no '1.' decimal list to copy")
        for tr in rows:
            ps = [p for tc in tr.findall(qn("w:tc"))[1:] for p in tc.iter(qn("w:p"))
                  if p.find(f"{qn('w:pPr')}/{qn('w:numPr')}") is not None]
            if not ps:
                raise Unapplied(f"a {d.arg!r} row without a list")
            num_id = self._new_list(numbering, decimal)
            for p in ps:
                numpr = p.find(f"{qn('w:pPr')}/{qn('w:numPr')}")
                numpr.find(qn("w:ilvl")).set(qn("w:val"), "0")
                numpr.find(qn("w:numId")).set(qn("w:val"), str(num_id))

    @staticmethod
    def _new_list(numbering, template) -> int:  # noqa: ANN001
        """A copy of an abstract list and a num pointing to it; returns the new numId."""
        abs_ids = [int(a.get(qn("w:abstractNumId")))
                   for a in numbering.findall(qn("w:abstractNum"))]
        num_ids = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
        new_abs = copy.deepcopy(template)
        new_abs.set(qn("w:abstractNumId"), str(max(abs_ids) + 1))
        nsid = new_abs.find(qn("w:nsid"))
        if nsid is not None:
            nsid.set(qn("w:val"), f"{0x5A000000 + max(abs_ids) + 1:08X}")
        numbering.findall(qn("w:abstractNum"))[-1].addnext(new_abs)
        num = OxmlElement("w:num")
        num.set(qn("w:numId"), str(max(num_ids) + 1))
        ref = OxmlElement("w:abstractNumId")
        ref.set(qn("w:val"), str(max(abs_ids) + 1))
        num.append(ref)
        numbering.append(num)
        return max(num_ids) + 1

    # -- numbering -----------------------------------------------------------------------------
    def is_chapter(self, p) -> bool:  # noqa: ANN001
        return self.level(p) == 1 and (p.find(f"{qn('w:pPr')}/{qn('w:numPr')}") is not None
                                       or re.match(r"\d+\. ", ptext(p)) is not None)

    def renumber_headings(self) -> list[str]:
        """Number the sections of each chapter and annex in order (X.1, X.1.1, ...) and rewrite
        every "Section X", "Sections X to Y", "§X" and "Annex B.4" written with the number of
        the base (or, for a new heading, the number it was written with)."""
        problems: list[str] = []
        alive = {k for p, k in self.keys.items() if p.getparent() is self.body}
        for p in self.paragraphs():
            if (n := self.number(p)) and p not in self.keys:
                if n in alive:
                    problems.append(f"new heading {n} reuses a number of the base document; "
                                    "write it with an unused number, the builder renumbers it")
                self.keys[p] = n
                alive.add(n)
        final: dict[str, str] = {}
        where, chapters, counters = None, 0, []
        for p in self.paragraphs():
            if not (lvl := self.level(p)):
                continue
            if lvl == 1:
                counters = []
                if m := re.match(r"Annex ([A-Z])\. ", ptext(p)):
                    where = m[1]
                elif self.is_chapter(p):
                    chapters += 1
                    where = str(chapters)
                    if (m := re.match(r"(\d+)\. ", ptext(p))) and int(m[1]) != chapters:
                        replace_span(p, 0, len(m[1]), str(chapters))    # a chapter was added
                else:
                    where = None
                continue
            if (n := self.number(p)) is None:
                continue
            if where is None:
                problems.append(f"numbered heading outside a chapter or annex: {ptext(p)[:50]}")
                continue
            depth = lvl - 1
            counters = (counters + [0] * depth)[:depth]
            counters[-1] += 1
            if 0 in counters:
                problems.append(f"heading {ptext(p)[:50]!r} skips a level")
            new = ".".join([where, *map(str, counters)])
            if new != n:
                replace_span(p, 0, len(n), new)
            final[self.keys[p]] = new

        def remap(m: re.Match) -> str:
            nums = re.findall(SECNUM, m[2])
            seps = re.findall(r", | and | or | to |–", m[2])
            out = []
            for k in nums:
                if k not in final:
                    problems.append(f"reference to {m[1]} {k}, which is not a heading: "
                                    f"{m.string[:60]!r}")
                out.append(final.get(k, k))
            for sep, a, b in zip(seps, out, out[1:], strict=False):
                if sep in (" to ", "–") and a.split(".")[0] != b.split(".")[0]:
                    problems.append(f"range {m[0]!r} now spans {a} and {b}: rewrite it")
            if m[1] == "Annex" and not out[0][0].isalpha():
                problems.append(f"{m[0]!r} now points to chapter section {out[0]}")
            text = out[0] + "".join(s + o for s, o in zip(seps, out[1:], strict=True))
            return f"{m[1]}{' ' if m[0][len(m[1])] == ' ' else ''}{text}"

        for p in self.paragraphs(cells=True):
            if self.level(p):
                continue
            text = ptext(p)
            for m in reversed(list(SECREF.finditer(text))):
                new = remap(m)
                if new != m[0]:
                    replace_span(p, m.start(), m.end(), new)
        return problems

    def renumber(self) -> list[str]:
        """Number captions in document order and rewrite every reference; returns problems."""
        problems = []
        mapping: dict[tuple[str, str], int] = {}
        caps = []
        for p in self.paragraphs():
            if m := re.match(rf"(Table|Figure) ({LABEL})\. ", ptext(p)):
                key = (m[1], m[2])
                if key in mapping:
                    problems.append(f"{m[1]} {m[2]} captioned twice")
                mapping[key] = sum(k[0] == m[1] for k in mapping) + 1
                caps.append(p)
        ref = re.compile(rf"\b(Table|Figure)(s?) ({LABEL}(?:(?:, | and | or | to |–)(?:{LABEL}))*)")

        def renum(kind: str, label: str) -> str:
            if (kind, label) not in mapping:
                problems.append(f"reference to {kind} {label}, which is not in the document")
                return label
            return str(mapping[(kind, label)])

        annex_of = self.annex_of(caps)
        for p in self.paragraphs(cells=True):
            text = ptext(p)
            matches = list(ref.finditer(text))
            notes = (annex_notes([(m[1], re.findall(LABEL, m[3]),
                                   text[m.end():].startswith((" (Annex", " in Annex")),
                                   text.count("(", 0, m.start()) > text.count(")", 0, m.start()))
                                  for m in matches], annex_of)
                     if self.annex_at(p) is None else [""] * len(matches))
            for m, note in zip(reversed(matches), reversed(notes), strict=True):
                labels = re.sub(LABEL, lambda x, k=m[1]: renum(k, x[0]), m[3])
                new = f"{m[1]}{m[2]} {labels}{note}"
                if new != m[0]:
                    replace_span(p, m.start(), m.end(), new)
        return problems

    def annex_at(self, p) -> str | None:  # noqa: ANN001
        """Letter of the annex an element is in (None: before the first annex)."""
        top = p
        while top.getparent() is not self.body:
            top = top.getparent()
        el = top
        while el is not None:
            if el.tag == qn("w:p") and self.level(el) == 1:
                m = re.match(r"Annex ([A-Z])\. ", ptext(el))
                return m[1] if m else None
            el = el.getprevious()
        return None

    def annex_of(self, caps: list) -> dict[tuple[str, str], str]:
        """(kind, label) -> letter of the annex its caption is in, for annexed items only."""
        out = {}
        for c in caps:
            m = re.match(rf"(Table|Figure) ({LABEL})\. ", ptext(c))
            if m and (letter := self.annex_at(c)):
                out[(m[1], m[2])] = letter
        return out


def annex_notes(refs: list[tuple[str, list[str], bool, bool]],
                annex_of: dict[tuple[str, str], str]) -> list[str]:
    """Note to append to each reference of one body paragraph, in order: the first reference
    in the paragraph to a table or figure that lives in an annex gets " (Annex X)", or " in Annex X"
    when the reference is already inside parentheses. Each ref is (kind, labels in the group,
    whether the text already names an annex right after it, whether it is inside parentheses)."""
    seen: set[tuple[str, str]] = set()
    notes = []
    for kind, labels, named, nested in refs:
        new = [(kind, lb) for lb in labels if (kind, lb) in annex_of and (kind, lb) not in seen]
        seen.update((kind, lb) for lb in labels)
        letters = sorted({annex_of[k] for k in new})
        if named or not letters:
            notes.append("")
        else:
            where = (f"Annex {letters[0]}" if len(letters) == 1
                     else f"Annexes {', '.join(letters[:-1])} and {letters[-1]}")
            notes.append(f" in {where}" if nested else f" ({where})")
    return notes


# -- layout: tables, captions and figures -------------------------------------------------------
CELL_MARGIN = 108          # dxa, left and right of every cell
CELL_MARGIN_TB = 0         # dxa, top and bottom of every cell (paragraph spacing gives the air)
WORD_SLACK = 40            # dxa added to the widest word of a column (rounding and kerning)
CAPTION_SPACING = ("120", "240")     # twips before and after every caption
BEFORE_TABLE = "200"       # twips after the paragraph that precedes a table
EMU_PER_DXA = 635
BREAK_AFTER = "-–—/"       # a line may break after these, so a word is measured in pieces
SOFT_HYPHEN = "\u00ad"
HELVETICA_METRICS = {"Arial", "Helvetica", "Liberation Sans", "Arimo"}
# Any other font is measured as Helvetica widened by this factor: Calibri is narrower than
# Arial, but LibreOffice without Calibri or Carlito falls back to Noto Sans, which is wider
OTHER_FONT_FACTOR = 1.08


class Metrics:
    """Advance widths of Helvetica (Arial has the same metrics; Calibri is narrower, so the
    measure errs on the wide side), from the AFM files shipped with matplotlib."""

    def __init__(self) -> None:
        import matplotlib
        from matplotlib._afm import AFM
        from matplotlib._mathtext_data import uni2type1
        afm = Path(matplotlib.get_data_path()) / "fonts/afm"
        self.fonts = {}
        for bold, name in ((False, "phvr8a.afm"), (True, "phvb8a.afm")):
            with open(afm / name, "rb") as fh:
                self.fonts[bold] = AFM(fh)
        self.names = uni2type1
        self.cache: dict[tuple[str, bool], float] = {}

    def char(self, c: str, bold: bool) -> float:
        """Width in 1/1000 em."""
        if (c, bold) not in self.cache:
            afm, w = self.fonts[bold], None
            if c == SOFT_HYPHEN:
                w = 0.0
            elif ord(c) < 128:
                try:
                    w = afm.get_width_char(ord(c))
                except KeyError:
                    w = None
            if w is None and (name := self.names.get(ord(c))):
                try:
                    w = afm.get_width_from_char_name(name)
                except KeyError:
                    w = None
            self.cache[(c, bold)] = 1000.0 if w is None and ord(c) > 0x2000 else (w or 667.0)
        return self.cache[(c, bold)]

    def width(self, chars: list[tuple[str, bool, float]]) -> float:
        """dxa of a sequence of (char, bold, size in half-points)."""
        return sum(self.char(c, b) * hp / 2 * 20 / 1000 for c, b, hp in chars)


def on(el, tag: str) -> bool | None:  # noqa: ANN001
    """Value of a toggle property (w:b) in a w:rPr, or None when it is not set."""
    if el is None or (x := el.find(qn(tag))) is None:
        return None
    return x.get(qn("w:val")) not in ("0", "false", "off")


def child(parent, tag: str, before: tuple[str, ...] = ()):  # noqa: ANN001, ANN202
    """The child `tag` of `parent`, created if missing, before the first of `before`."""
    el = parent.find(qn(tag))
    if el is None:
        el = OxmlElement(tag)
        nxt = next((c for c in parent if c.tag in {qn(b) for b in before}), None)
        if nxt is not None:
            nxt.addprevious(el)
        else:
            parent.append(el)
    return el


TBLPR_ORDER = ("w:tblStyle", "w:tblpPr", "w:tblOverlap", "w:bidiVisual", "w:tblStyleRowBandSize",
               "w:tblStyleColBandSize", "w:tblW", "w:jc", "w:tblCellSpacing", "w:tblInd",
               "w:tblBorders", "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook")
PPR_ORDER = ("w:pStyle", "w:keepNext", "w:keepLines", "w:pageBreakBefore", "w:framePr",
             "w:widowControl", "w:numPr", "w:suppressLineNumbers", "w:pBdr", "w:shd", "w:tabs",
             "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
             "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
             "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
             "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
             "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr",
             "w:sectPr", "w:pPrChange")


def set_ppr(p, tag: str, **attrs: str):  # noqa: ANN001, ANN202
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    el = child(ppr, tag, PPR_ORDER[PPR_ORDER.index(tag) + 1:])
    for k, v in attrs.items():
        el.set(qn(f"w:{k}"), v)
    return el


def is_empty(el) -> bool:  # noqa: ANN001
    """A paragraph with no text, picture, equation, page break or section break."""
    return (el.tag == qn("w:p") and not ptext(el).strip() and not has_drawing(el)
            and el.find(f".//{{{M_NS}}}oMath") is None
            and el.find(f"{qn('w:pPr')}/{qn('w:sectPr')}") is None
            and not any(b.get(qn("w:type")) == "page" for b in el.iter(qn("w:br"))))


class Layout:
    """General format applied to the whole built document: every table as wide as the text,
    with no indent, columns that fit their longest word, and one caption format; figures
    within the text width and kept with their caption."""

    def __init__(self, b: "Builder") -> None:
        self.b = b
        sect = b.body.find(qn("w:sectPr"))
        size, mar = sect.find(qn("w:pgSz")), sect.find(qn("w:pgMar"))
        self.text_width = (int(size.get(qn("w:w"))) - int(float(mar.get(qn("w:left"))))
                           - int(float(mar.get(qn("w:right")))))
        self.metrics = Metrics()
        self.styles = {s.get(qn("w:styleId")): s
                       for s in b.doc.styles.element.findall(qn("w:style"))}
        defaults = b.doc.styles.element.find(f"{qn('w:docDefaults')}/{qn('w:rPrDefault')}"
                                             f"/{qn('w:rPr')}")
        sz = defaults.find(qn("w:sz")) if defaults is not None else None
        self.default_size = int(sz.get(qn("w:val"))) if sz is not None else 22
        font = defaults.find(qn("w:rFonts")) if defaults is not None else None
        self.default_font = font.get(qn("w:ascii")) if font is not None else "Arial"
        self.numbering = b.doc.part.numbering_part.element
        self.hyphenated: list[str] = []

    # -- measuring ------------------------------------------------------------------------------
    def style_prop(self, style_id: str | None, tag: str):  # noqa: ANN201
        while style_id and (st := self.styles.get(style_id)) is not None:
            rpr = st.find(qn("w:rPr"))
            if rpr is not None and (x := rpr.find(qn(tag))) is not None:
                return x
            based = st.find(qn("w:basedOn"))
            style_id = based.get(qn("w:val")) if based is not None else None
        return None

    def chars(self, p) -> list[tuple[str, bool, float]]:  # noqa: ANN001
        st = p.find(f"{qn('w:pPr')}/{qn('w:pStyle')}")
        style = st.get(qn("w:val")) if st is not None else None
        sb = self.style_prop(style, "w:b")
        ssz = self.style_prop(style, "w:sz")
        sfont = self.style_prop(style, "w:rFonts")
        out = []
        for r in p.iter(qn("w:r")):
            rpr = r.find(qn("w:rPr"))
            bold = on(rpr, "w:b")
            if bold is None:
                bold = sb is not None and sb.get(qn("w:val")) not in ("0", "false")
            sz = rpr.find(qn("w:sz")) if rpr is not None else None
            sz = sz if sz is not None else ssz
            hp: float = int(sz.get(qn("w:val"))) if sz is not None else self.default_size
            font = rpr.find(qn("w:rFonts")) if rpr is not None else None
            font = font if font is not None else sfont
            name = font.get(qn("w:ascii")) if font is not None else self.default_font
            if name not in HELVETICA_METRICS:
                hp *= OTHER_FONT_FACTOR
            for t in r:
                if t.tag == qn("w:t"):
                    out += [(c, bold, hp) for c in t.text or ""]
                elif t.tag in (qn("w:tab"), qn("w:br")):
                    out.append((" ", bold, hp))
        return out

    def indent(self, p) -> int:  # noqa: ANN001
        ppr = p.find(qn("w:pPr"))
        ind = ppr.find(qn("w:ind")) if ppr is not None else None
        if ind is None and ppr is not None and (np := ppr.find(qn("w:numPr"))) is not None:
            nid = np.find(qn("w:numId"))
            lvl = np.find(qn("w:ilvl"))
            ind = self.list_indent(nid.get(qn("w:val")) if nid is not None else None,
                                   lvl.get(qn("w:val")) if lvl is not None else "0")
        if ind is None:
            return 0

        def get(*names: str) -> int:
            v = next((ind.get(qn(f"w:{n}")) for n in names if ind.get(qn(f"w:{n}"))), "0")
            return max(0, int(float(v)))
        return get("left", "start") + get("right", "end") + get("firstLine")

    def list_indent(self, num_id: str | None, ilvl: str):  # noqa: ANN201
        num = next((n for n in self.numbering.findall(qn("w:num"))
                    if n.get(qn("w:numId")) == num_id), None)
        if num is None:
            return None
        aid = num.find(qn("w:abstractNumId")).get(qn("w:val"))
        absn = next(a for a in self.numbering.findall(qn("w:abstractNum"))
                    if a.get(qn("w:abstractNumId")) == aid)
        lvl = next((lv for lv in absn.findall(qn("w:lvl")) if lv.get(qn("w:ilvl")) == ilvl),
                   None)
        return lvl.find(f"{qn('w:pPr')}/{qn('w:ind')}") if lvl is not None else None

    def words(self, p) -> list[list[tuple[str, bool, float]]]:  # noqa: ANN001
        """Pieces of a paragraph that a line cannot break: split at spaces, after the
        characters of BREAK_AFTER and at soft hyphens (which then show a hyphen)."""
        out, cur = [], []
        for c in self.chars(p):
            if c[0].isspace():
                if cur:
                    out.append(cur)
                cur = []
            elif c[0] == SOFT_HYPHEN:
                out.append([*cur, ("-", c[1], c[2])])
                cur = []
            else:
                cur.append(c)
                if c[0] in BREAK_AFTER:
                    out.append(cur)
                    cur = []
        if cur:
            out.append(cur)
        return out

    def need(self, tc) -> float:  # noqa: ANN001
        """Narrowest width of a cell (dxa) that no word of it has to be split to fit."""
        best = 0.0
        for p in tc.iter(qn("w:p")):
            ws = [self.metrics.width(w) for w in self.words(p)]
            if ws:
                best = max(best, max(ws) + self.indent(p))
        return best + 2 * CELL_MARGIN + WORD_SLACK

    # -- tables ---------------------------------------------------------------------------------
    @staticmethod
    def grid(tbl) -> list[tuple[object, int, int]]:  # noqa: ANN001
        """(cell, first grid column, span) of every cell."""
        out = []
        for tr in tbl.findall(qn("w:tr")):
            col = 0
            for tc in tr.findall(qn("w:tc")):
                span = tc.find(f"{qn('w:tcPr')}/{qn('w:gridSpan')}")
                n = int(span.get(qn("w:val"))) if span is not None else 1
                out.append((tc, col, n))
                col += n
        return out

    def fit(self, base: list[float], cells, needs) -> list[float] | None:  # noqa: ANN001
        """Column widths summing to the text width, proportional to `base`, widened where a
        word does not fit by taking width from the columns with most room; None if the words
        do not fit at all."""
        n = len(base)
        need = [0.0] * n
        for (_tc, col, span), nd in zip(cells, needs, strict=True):
            if span == 1:
                need[col] = max(need[col], nd)
        w = [x * self.text_width / sum(base) for x in base]
        for _ in range(3):
            for j in range(n):
                while (deficit := need[j] - w[j]) > 1e-6:
                    donors = [k for k in range(n) if k != j and w[k] - need[k] > 1e-6]
                    if not donors:
                        return None
                    k = max(donors, key=lambda k: w[k] - need[k])
                    give = min(deficit, w[k] - need[k])
                    w[k] -= give
                    w[j] += give
            short = False
            for (_tc, col, span), nd in zip(cells, needs, strict=True):
                if span > 1 and sum(w[col:col + span]) < nd:
                    j = max(range(col, col + span), key=lambda j: w[j])
                    need[j] = w[j] + nd - sum(w[col:col + span])
                    short = True
            if not short:
                return w
        return None

    def hyphenate(self, cells, base: list[float]) -> list[float] | None:  # noqa: ANN001
        """When the words cannot fit, soft hyphens at English syllable breaks in the widest
        word of the column that needs most, one word at a time, until the columns fit."""
        import pyphen
        dic = pyphen.Pyphen(lang="en_US")
        for _ in range(60):
            needs = [self.need(tc) for tc, _c, _s in cells]
            if (widths := self.fit(base, cells, needs)) is not None:
                return widths
            single = [(nd, tc) for (tc, _c, span), nd in zip(cells, needs, strict=True)
                      if span == 1]
            word = None
            for _nd, tc in sorted(single, key=lambda x: -x[0]):
                pieces = [("".join(c for c, _b, _h in w), self.metrics.width(w))
                          for p in tc.iter(qn("w:p")) for w in self.words(p)]
                cands = [(wd, txt) for txt, wd in pieces
                         if re.fullmatch(r"[A-Za-z]{6,}[.,;:)]?", txt)
                         and dic.inserted(txt.rstrip(".,;:)")) != txt.rstrip(".,;:)")]
                if cands:
                    word = max(cands)[1].rstrip(".,;:)")
                    break
            if word is None:
                return None
            self.hyphenated.append(word)
            for tc, _c, _s in cells:
                for t in tc.iter(qn("w:t")):
                    t.text = re.sub(rf"\b{word}\b", dic.inserted(word, hyphen=SOFT_HYPHEN),
                                    t.text or "")
        return None

    def table(self, tbl) -> str | None:  # noqa: ANN001
        tblpr = tbl.find(qn("w:tblPr"))
        grid = tbl.find(qn("w:tblGrid"))
        for gc in grid.findall(qn("w:tblGridChange")):
            grid.remove(gc)
        base = [float(gc.get(qn("w:w"))) for gc in grid.findall(qn("w:gridCol"))]
        cells = self.grid(tbl)
        for tc, _col, _span in cells:          # one margin for all cells
            mar = tc.find(f"{qn('w:tcPr')}/{qn('w:tcMar')}")
            if mar is not None:
                mar.getparent().remove(mar)
        widths = self.fit(base, cells, [self.need(tc) for tc, _c, _s in cells])
        if widths is None:
            widths = self.hyphenate(cells, base)
        if widths is None:
            return f"table starting {ptext(tbl)[:40]!r}: its words do not fit the text width"
        cols = [int(x) for x in widths]
        for j in sorted(range(len(cols)), key=lambda j: int(widths[j]) - widths[j])[
                :self.text_width - sum(cols)]:
            cols[j] += 1
        for gc, x in zip(grid.findall(qn("w:gridCol")), cols, strict=True):
            gc.set(qn("w:w"), str(x))
        for tc, col, span in cells:
            tcpr = tc.find(qn("w:tcPr"))
            if tcpr is None:
                tcpr = OxmlElement("w:tcPr")
                tc.insert(0, tcpr)
            tcw = child(tcpr, "w:tcW", tuple(f"w:{t}" for t in (
                "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap", "tcMar",
                "textDirection", "tcFitText", "vAlign", "hideMark")))
            tcw.set(qn("w:w"), str(sum(cols[col:col + span])))
            tcw.set(qn("w:type"), "dxa")
        for tag, attrs in (("w:tblW", {"w": str(self.text_width), "type": "dxa"}),
                           ("w:jc", {"val": "left"}),
                           ("w:tblInd", {"w": "0", "type": "dxa"}),
                           ("w:tblLayout", {"type": "fixed"})):
            el = child(tblpr, tag, TBLPR_ORDER[TBLPR_ORDER.index(tag) + 1:])
            for k, v in attrs.items():
                el.set(qn(f"w:{k}"), v)
        mar = child(tblpr, "w:tblCellMar", ("w:tblLook",))
        for c in list(mar):
            mar.remove(c)
        for side, v in (("top", CELL_MARGIN_TB), ("left", CELL_MARGIN), ("bottom", CELL_MARGIN_TB),
                        ("right", CELL_MARGIN)):
            el = OxmlElement(f"w:{side}")
            el.set(qn("w:w"), str(v))
            el.set(qn("w:type"), "dxa")
            mar.append(el)
        return None

    # -- captions and spacing -------------------------------------------------------------------
    def caption_after(self, item):  # noqa: ANN001, ANN201
        """The caption right after a table or picture (empty paragraphs in between are
        removed), or None."""
        el, empties = item.getnext(), []
        while el is not None and (el.tag in (qn("w:bookmarkStart"), qn("w:bookmarkEnd"))
                                  or is_empty(el)):
            if el.tag == qn("w:p"):
                empties.append(el)
            el = el.getnext()
        kind = "Table" if item.tag == qn("w:tbl") else "Figure"
        if el is None or el.tag != qn("w:p") or not re.match(rf"{kind} \d+\. ", ptext(el)):
            return None
        for e in empties:
            e.getparent().remove(e)
        return el

    def caption(self, cap, template) -> None:  # noqa: ANN001
        """Same style, spacing and alignment for every caption, no page break inside."""
        old = cap.find(qn("w:pPr"))
        new = copy.deepcopy(template)
        for tag in ("w:spacing", "w:jc", "w:ind", "w:keepNext", "w:keepLines", "w:numPr"):
            for x in new.findall(qn(tag)):
                new.remove(x)
        if old is not None:
            cap.remove(old)
        cap.insert(0, new)
        set_ppr(cap, "w:keepNext", val="0")
        set_ppr(cap, "w:keepLines", val="1")
        set_ppr(cap, "w:spacing", before=CAPTION_SPACING[0], after=CAPTION_SPACING[1],
                line="240", lineRule="auto")
        set_ppr(cap, "w:ind", left="0", firstLine="0")
        set_ppr(cap, "w:jc", val="left")
        for br in list(cap.iter(qn("w:br"))):
            if br.get(qn("w:type")) == "page":
                br.getparent().remove(br)

    def before_table(self, tbl) -> None:  # noqa: ANN001
        """No empty paragraphs right before a table, and the same gap above every table."""
        el = tbl.getprevious()
        while el is not None and (el.tag in (qn("w:bookmarkStart"), qn("w:bookmarkEnd"))
                                  or is_empty(el)):
            prev = el.getprevious()
            if el.tag == qn("w:p"):
                el.getparent().remove(el)
            el = prev
        if el is not None and el.tag == qn("w:p") and not self.b.level(el) \
                and not re.match(r"(Table|Figure) \d+\. ", ptext(el)):
            set_ppr(el, "w:spacing", after=BEFORE_TABLE)

    def figure(self, pic) -> None:  # noqa: ANN001
        """A picture no wider than the text, kept on the page of its caption."""
        limit = self.text_width * EMU_PER_DXA
        for ext in pic.iter(qn("wp:extent")):
            cx, cy = int(ext.get("cx")), int(ext.get("cy"))
            if cx > limit:
                k = limit / cx
                ext.set("cx", str(limit))
                ext.set("cy", str(int(cy * k)))
                for a in pic.iter(qn("a:ext")):
                    if a.get("cx") == str(cx):
                        a.set("cx", str(limit))
                        a.set("cy", str(int(int(a.get("cy")) * k)))
        set_ppr(pic, "w:keepNext", val="1")

    # -- contents, list of figures, list of tables ------------------------------------------------
    def bookmark(self, p, name: str) -> None:  # noqa: ANN001
        ids = [int(x.get(qn("w:id"))) for x in self.b.body.iter(qn("w:bookmarkStart"))]
        start, end = OxmlElement("w:bookmarkStart"), OxmlElement("w:bookmarkEnd")
        start.set(qn("w:id"), str(max(ids, default=0) + 1))
        start.set(qn("w:name"), name)
        end.set(qn("w:id"), start.get(qn("w:id")))
        ppr = p.find(qn("w:pPr"))
        if ppr is not None:
            ppr.addnext(start)
        else:
            p.insert(0, start)
        p.append(end)

    @staticmethod
    def short(caption: str) -> str:
        """Number and title of a caption: its first sentence."""
        m = re.match(r"((?:Table|Figure) \d+\. .*?\.)(?=\s+[A-Z]|$)", caption)
        return m[1] if m else caption

    def entries(self, kind: str, body_only: bool) -> list[tuple[int, str, object]]:
        """(level, text, paragraph) of each entry of a list: headings for the contents,
        captions for the lists of figures and tables."""
        out = []
        chapters = 0
        for p in self.b.paragraphs():
            lvl, text = self.b.level(p), ptext(p).strip()
            if kind == "contents" and lvl and lvl <= 3 and text:
                if self.b.is_chapter(p):
                    chapters += 1
                    if p.find(f"{qn('w:pPr')}/{qn('w:numPr')}") is not None:
                        text = f"{chapters}. {text}"
                out.append((lvl, text, p))
            elif kind != "contents" and re.match(rf"{kind} \d+\. ", text):
                if not body_only or self.b.annex_at(p) is None:
                    out.append((1, self.short(text), p))
        return out

    def rebuild_list(self, sdt, kind: str, body_only: bool) -> int:  # noqa: ANN001
        """Rewrite a static list (content control) from the document: one entry per heading
        or caption, linked to a bookmark on it, with the page number left empty."""
        content = sdt.find(qn("w:sdtContent"))
        ps = content.findall(qn("w:p"))
        fld = [f.getparent() for f in content.iter(qn("w:fldChar"))]
        begin = [copy.deepcopy(r) for r in fld
                 if r.find(qn("w:fldChar")).get(qn("w:fldCharType")) in ("begin", "separate")]
        end = [copy.deepcopy(r) for r in fld
               if r.find(qn("w:fldChar")).get(qn("w:fldCharType")) == "end"]
        plain = [p for p in ps if p.find(qn("w:hyperlink")) is not None
                 and p.find(".//" + qn("w:fldChar")) is None]
        t1 = plain[0]
        t2 = next((p for p in plain if p.find(f"{qn('w:pPr')}/{qn('w:ind')}") is not None), t1)
        for p in ps:
            content.remove(p)
        new = []
        for k, (lvl, text, target) in enumerate(self.entries(kind, body_only)):
            name = f"_h5_{kind[:3].lower()}_{k}"
            self.bookmark(target, name)
            p = copy.deepcopy(t1 if lvl == 1 else t2)
            if lvl == 3:
                set_ppr(p, "w:ind", left="720", firstLine="0")
            p.find(qn("w:hyperlink")).set(qn("w:anchor"), name)
            ts = list(p.find(qn("w:hyperlink")).iter(qn("w:t")))
            ts[0].text = text
            for t in ts[1:]:
                t.text = ""
            new.append(p)
        if not new:
            return 0
        first_link = new[0].find(qn("w:hyperlink"))
        for r in begin:
            first_link.addprevious(r)
        for r in end:
            new[-1].append(r)
        for p in new:
            content.append(p)
        return len(new)

    def lists(self) -> None:
        body_only = self.b.annex_lists is not None
        templates = {}
        for sdt in [el for el in self.b.body if el.tag == qn("w:sdt")]:
            instr = "".join(t.text or "" for t in sdt.iter(qn("w:instrText")))
            kind = ("Figure" if "Figure Caption" in instr else "Table" if "Table Caption" in instr
                    else "contents" if "Heading 1" in instr else None)
            if kind in ("Figure", "Table"):
                templates[kind] = copy.deepcopy(next(
                    p for p in sdt.iter(qn("w:p")) if p.find(qn("w:hyperlink")) is not None
                    and p.find(".//" + qn("w:fldChar")) is None))
            if kind:
                self.rebuild_list(sdt, kind, body_only)
        if body_only:
            self.annex_list(self.b.annex_lists or "", templates)

    def annex_list(self, annex: str, templates: dict) -> None:  # noqa: ANN001
        """Static lists of the figures and tables of the annexes, at the end of `annex`: a bold
        label and one entry per caption, linked to it, with no page number."""
        end = self.b.section_end(self.b.annex(annex))
        for kind, label in (("Figure", "Figures of the annexes"),
                            ("Table", "Tables of the annexes")):
            caps = [p for p in self.b.paragraphs() if re.match(rf"{kind} \d+\. ", ptext(p))
                    and self.b.annex_at(p) is not None]
            end.addprevious(para(self.b.t_body, f"**{label}**"))
            for k, cap in enumerate(caps):
                name = f"_h5_annex_{kind.lower()}_{k}"
                self.bookmark(cap, name)
                e = copy.deepcopy(templates[kind])
                e.find(qn("w:hyperlink")).set(qn("w:anchor"), name)
                ts = list(e.find(qn("w:hyperlink")).iter(qn("w:t")))
                ts[0].text = self.short(ptext(cap).strip())
                for t in ts[1:]:
                    t.text = ""
                for tab in list(e.iter(qn("w:tab"))):
                    if tab.getparent().tag == qn("w:r"):
                        tab.getparent().remove(tab)
                end.addprevious(e)

    # -- equations -----------------------------------------------------------------------------
    def equations(self) -> None:
        """n-ary operators (sums) of the export carry no operand and keep their empty limits, and
        radicals have no degree element: LibreOffice then draws empty boxes and drops the rest
        of the equation. The element that follows a sum becomes its operand, an empty limit is
        hidden and a radical gets its (hidden) degree."""
        m = f"{{{M_NS}}}"
        for nary in list(self.b.body.iter(m + "nary")):
            pr = nary.find(m + "naryPr")
            for lim, hide in (("sub", "subHide"), ("sup", "supHide")):
                el = nary.find(m + lim)
                if el is not None and not "".join(t.text or "" for t in el.iter(MT)).strip() \
                        and pr.find(m + hide) is None:
                    flag = etree.Element(m + hide)
                    flag.set(m + "val", "1")
                    ctrl = pr.find(m + "ctrlPr")
                    if ctrl is not None:
                        ctrl.addprevious(flag)
                    else:
                        pr.append(flag)
            if nary.find(m + "e") is None and (nxt := nary.getnext()) is not None \
                    and nxt.tag.startswith(m):
                e = etree.SubElement(nary, m + "e")
                e.append(nxt)
        for rad in self.b.body.iter(m + "rad"):      # m:deg is required, even when hidden
            if rad.find(m + "deg") is None:
                pr = rad.find(m + "radPr")
                deg = etree.Element(m + "deg")
                if pr is not None:
                    pr.addnext(deg)
                else:
                    rad.insert(0, deg)

    def apply(self) -> list[str]:
        problems = []
        self.equations()
        for tbl in [t for t in self.b.body if t.tag == qn("w:tbl")]:
            if (msg := self.table(tbl)) is not None:
                problems.append(msg)
            cap = self.caption_after(tbl)
            if cap is not None:
                self.caption(cap, self.b.t_tcap)
                last = tbl.findall(qn("w:tr"))[-1]
                for p in last.iter(qn("w:p")):
                    set_ppr(p, "w:keepNext", val="1")
                self.before_table(tbl)
        for pic in [p for p in self.b.body if has_drawing(p)]:
            self.figure(pic)
            cap = self.caption_after(pic)
            if cap is not None:
                self.caption(cap, self.b.t_fcap)
        self.lists()
        return problems


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if args.out.exists() and not args.force:
        sys.exit(f"{args.out} exists and may have been edited by hand; regenerating it would "
                 "discard those edits. Use --force to overwrite.")
    directives, problems = parse(MD.read_text(encoding="utf-8"))
    b = Builder(BASE)
    for d in directives:
        try:
            b.apply(d)
        except Unapplied as e:
            problems.append(f"line {d.line}: {d.name} {d.arg[:50]!r}: {e}")
    problems += b.renumber_headings()
    problems += b.renumber()
    leftovers = [ptext(p) for p in b.paragraphs(cells=True)
                 if re.search(r"H5-\d", ptext(p)) or ptext(p).lstrip().startswith(">")]
    problems += [f"left in the document: {t[:70]}" for t in leftovers]
    if not problems:
        layout = Layout(b)
        problems += layout.apply()
        if layout.hyphenated:
            print("soft hyphens in:", ", ".join(sorted(set(layout.hyphenated))))
    if problems:
        print("Not applied:", *problems, sep="\n  ", file=sys.stderr)
        sys.exit(1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    b.doc.save(str(args.out))
    styles = [st.get(qn("w:val")) if (st := p.find(f"{qn('w:pPr')}/{qn('w:pStyle')}")) is not None
              else None for p in b.paragraphs()]
    tables, figures = styles.count("EMTRATableCaption"), styles.count("EMTRAFigureCaption")
    print(f"{args.out}: {len(directives)} directives, {tables} tables, {figures} figures")


if __name__ == "__main__":
    _ = etree   # lxml is python-docx's own dependency
    main()
