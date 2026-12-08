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

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Emu
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT / "docs/design"
BASE, MD = DESIGN / "EMTRA_H4.docx", DESIGN / "h5_sections.md"
DEFAULT_OUT = DESIGN / "EMTRA_H5.docx"
TABLE_WIDTH = 9900   # dxa, as the tables of the base

W = qn("w:p"), qn("w:tbl")
LABEL = r"(?:\d+|H5-\d+)"
DIRECTIVE = re.compile(r'^:: ([a-z-]+) "((?:[^"\\]|\\.)*)"(?: => "((?:[^"\\]|\\.)*)")?\s*$')
WORKING = re.compile(r"^(#{2,4} [A-E](\.\d+)? — |\*\*[A-E]\.\d+ — |---\s*$)")
NO_BODY = {"replace", "replace-paragraph", "replace-paragraph-start", "set-cell", "remove-figure",
           "move", "move-section", "drop-page-breaks"}
OPTIONAL_BODY = {"new-annex"}
TWO_ARGS = {"replace", "replace-paragraph", "replace-paragraph-start", "set-cell", "move",
            "move-section", "drop-page-breaks"}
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
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    r.append(t)
    return r


def inline(text: str, bold: bool = False) -> list:
    """Runs for **bold**, *italic* and `code` (shown plain)."""
    out = []
    for tok in re.split(r"(\*\*[^*]+\*\*|(?<![\w*])\*[^*\s][^*]*\*(?![\w*])|`[^`]+`)", text):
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


def md_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for ln in lines:
        s = ln.strip().replace("\\|", "\x00")
        cells = [c.strip().replace("\x00", "|") for c in s.strip("|").split("|")]
        if not all(re.fullmatch(r":?-+:?", c) for c in cells):
            rows.append(cells)
    return rows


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
        lens = [max(len(re.sub(r"[*`]", "", r[j])) for r in rows) for j in range(n)]
        words = [max(len(w) for r in rows for w in re.sub(r"[*`]", "", r[j]).split() or [""])
                 for j in range(n)]
        weights = [min(max(x, w + 3, 6), 45) for x, w in zip(lens, words, strict=True)]
        widths = [int(TABLE_WIDTH * w / sum(weights)) for w in weights]
        grid = tbl.find(qn("w:tblGrid"))
        for gc in list(grid):
            grid.remove(gc)
        for w in widths:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(w))
            grid.append(gc)
        for k, r in enumerate(rows):
            tbl.append(self.row(head_tr if k == 0 else body_tr, r, widths, head=k == 0))
        return tbl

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
            if m := re.fullmatch(r"(#{3,4}) ((?:\d+|[A-Z])(?:\.\d+)*\. .+)", ln):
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
        head = [ptext(tc.find(qn("w:p"))).strip()
                for tc in tbl.find(qn("w:tr")).findall(qn("w:tc"))]
        if [re.sub(r"[*`]", "", c) for c in rows[0]] != head:
            raise Unapplied(f"{ref}: header {rows[0]} differs from the document's {head}")

    def d_add_rows(self, d: Directive) -> None:
        tbl = self.target_table(d.arg)
        rows = md_rows(d.body)
        self.check_header(tbl, rows, d.arg)
        last = tbl.findall(qn("w:tr"))[-1]
        if len(last.findall(qn("w:tc"))) != len(rows[0]):
            raise Unapplied(f"{d.arg}: last row has merged cells")
        for r in rows[1:]:
            new = self.row(last, r)
            last.addnext(new)
            last = new

    def d_replace_table(self, d: Directive) -> None:
        tbl = self.target_table(d.arg)
        rows = md_rows(d.body)
        trs = tbl.findall(qn("w:tr"))
        head_cells = len(trs[0].findall(qn("w:tc")))
        if head_cells != len(rows[0]):
            raise Unapplied(f"{d.arg}: {head_cells} columns in the document, {len(rows[0])} new")
        body_tr = next((tr for tr in trs[1:] if len(tr.findall(qn("w:tc"))) == head_cells), None)
        if body_tr is None:
            raise Unapplied(f"{d.arg}: no body row without merged cells to copy")
        new_head = self.row(trs[0], rows[0], head=True)
        new_body = [self.row(body_tr, r) for r in rows[1:]]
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
        if not has_drawing(pic):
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

    # -- numbering -----------------------------------------------------------------------------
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
    problems += b.renumber()
    leftovers = [ptext(p) for p in b.paragraphs(cells=True)
                 if re.search(r"H5-\d", ptext(p)) or ptext(p).lstrip().startswith(">")]
    problems += [f"left in the document: {t[:70]}" for t in leftovers]
    if problems:
        print("Not applied:", *problems, sep="\n  ", file=sys.stderr)
        sys.exit(1)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    b.doc.save(str(args.out))
    tables = sum(1 for p in b.paragraphs() if re.match(r"Table \d+\. ", ptext(p)))
    figures = sum(1 for p in b.paragraphs() if re.match(r"Figure \d+\. ", ptext(p)))
    print(f"{args.out}: {len(directives)} directives, {tables} tables, {figures} figures")


if __name__ == "__main__":
    _ = etree   # lxml is python-docx's own dependency
    main()
