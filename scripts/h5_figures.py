"""Figures for the H5 document (docs/design/h5_sections.md), in the style of h4_figures.py.

Reads results that already exist (experiments/reports/*, runs/e3/results.json and the cached E2
runs; it never re-runs an experiment) and writes docs/design/figures/h5_*.png. The recall-false
alert figure reads experiments/reports/recall_tradeoff.csv (python -m experiments.recall_tradeoff).
E5 has no time series of the outbox or of Kafka arrivals in runs/e5/, so it has no figure.

    uv run python -m scripts.h5_figures          (all figures)
    uv run python -m scripts.h5_figures gantt    (only the Gantt chart, from schedule.yaml)
"""

import json
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from experiments import kpis  # noqa: E402
from experiments.report import KPI_CONFIG, load_kpi_config  # noqa: E402
from experiments.runner import RUNS_ROOT, SCENARIOS, expand, load_scenario  # noqa: E402
from scripts.h4_figures import (  # noqa: E402
    AXIS,
    CRITICAL,
    GOOD,
    GRID,
    INK,
    INK2,
    MUTED,
    S1,
    S2,
    S3,
    SURFACE,
    naive_alerts,
    rule_scores,
    style,
)

OUT = Path("docs/design/figures")
REPORTS = Path("experiments/reports")
LINE_COLOR = {"19": S1, "C1": S2, "170": S3}


def e2_runs() -> tuple[list[Path], None]:
    """The cached E2 runs (h4_figures.e2_runs globs every scenario, and the E3 file of WP12 no
    longer has the format of runner.Scenario)."""
    sc = load_scenario(SCENARIOS / "e2_detection.yaml")
    return [RUNS_ROOT / s.run_id for s in expand(sc)], None


def md_tables(path: Path) -> list[pd.DataFrame]:
    """Every pipe table of a Markdown report, as strings."""
    out, rows = [], []
    for line in [*path.read_text(encoding="utf-8").splitlines(), ""]:
        if line.startswith("|"):
            cells = [c.strip().replace("\0", "|") for c in
                     line.replace("\\|", "\0").strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                rows.append(cells)
        elif rows:
            out.append(pd.DataFrame(rows[1:], columns=rows[0]))
            rows = []
    return out


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(OUT / name)
    plt.close(fig)


# ---- 17 KPIs against their target -----------------------------------------------------------
def headroom(kpi: str, v: float, lo: float | None, hi: float | None, op: str, target: float,
             tol: float, k8_shewhart: float) -> tuple[float, float | None, float | None]:
    """Value as a multiple of the target, oriented so that >= 1 meets it (inf: no error at all).
    <=: target / value; >=: value / target; within: tolerance / |value - target|. K8 (target 0
    on a difference) is shown as the ratio of the two recalls; K14 (target 0 on a difference)
    as the ratio of the two widths; K16 (0 lost) has no finite ratio."""
    def inv(x: float | None) -> float | None:
        return None if x is None else (np.inf if x <= 0 else target / x)

    if kpi == "K8":
        r = lambda d: None if d is None else (k8_shewhart + d) / k8_shewhart  # noqa: E731
        return r(v), r(lo), r(hi)
    if kpi == "K14":
        single = 162.0                       # median width of the single interval (f12.md)
        r = lambda d: None if d is None else single / (single + d)  # noqa: E731
        return r(v), r(hi), r(lo)
    if op == "within":
        dev = lambda x: None if x is None else tol / max(abs(x - target), 1e-9)  # noqa: E731
        lo_h = 0.0 if lo is None else min(dev(lo), dev(hi))
        hi_h = np.inf if lo is not None and lo <= target <= hi else max(dev(lo), dev(hi))
        return dev(v), lo_h, hi_h
    if op in ("<=", "<"):
        return inv(v), inv(hi), inv(lo)
    return v / target, None if lo is None else lo / target, None if hi is None else hi / target


def fig_kpis(path: Path) -> None:
    df = pd.read_csv(REPORTS / "kpis.csv")
    h5 = md_tables(REPORTS / "h5.md")[0]
    h5 = h5[~h5.KPI.str.contains("informative")]
    tol = {k: t.tolerance for k, t in load_kpi_config(KPI_CONFIG).kpis.items()}
    k8_shewhart = 0.375   # recall of Shewhart at the same ARL0 (h4.md, K8 detail)
    rows = []
    for kpi in [f"K{i}" for i in range(1, 18)]:
        r = df[df.kpi == kpi]
        if not r.empty:
            r = r.iloc[0]
            v, lo, hi = r.value, r.ci_lo, r.ci_hi
            op, target, status = r.op, r.target, r.status
            lab = f"{kpi}"
        else:   # H5 KPIs: h5.md (first experiment listed)
            r = h5[h5.KPI == kpi].iloc[0]
            v = float(r.Value)
            ci = re.findall(r"-?[\d.]+", r["95% CI"]) if r["95% CI"] != "—" else []
            lo, hi = (float(ci[0]), float(ci[1])) if ci else (None, None)
            m = re.match(r"(<=|>=|<)?\s*([\d.]+)", r.Target)
            op = "within" if "±" in r.Target else m.group(1)
            target = float(m.group(2))
            status = r.Verdict
            lab = kpi
        lo = None if lo is None or pd.isna(lo) else float(lo)
        hi = None if hi is None or pd.isna(hi) else float(hi)
        hv, hlo, hhi = headroom(kpi, float(v), lo, hi, op, float(target), tol.get(kpi, 0.0),
                                k8_shewhart)
        rows.append((lab, hv, hlo, hhi, status))
    lo_x, hi_x = 0.01, 3000
    fig, ax = plt.subplots(figsize=(6.3, 5.2))
    ax.axvspan(1, hi_x, color="#f1f8ee", lw=0)
    ax.axvline(1, color=INK2, lw=1)
    for i, (lab, hv, hlo, hhi, status) in enumerate(rows):
        y = len(rows) - 1 - i
        col = GOOD if status == "PASS" else CRITICAL
        clip = lambda x: min(max(x, lo_x), hi_x)  # noqa: E731
        if hlo is not None and hhi is not None:
            ax.plot([clip(hlo), clip(hhi)], [y, y], color=INK2, lw=1.6, solid_capstyle="round")
        x = clip(hv)
        ax.plot(x, y, "o", color=col, ms=8, mec=SURFACE, mew=1.5, zorder=3)
        if not np.isfinite(hv) or hv >= hi_x:
            ax.annotate("no error", (x, y), xytext=(-6, 5), textcoords="offset points",
                        fontsize=7, color=INK2, ha="right")
        ax.text(lo_x * 0.85, y, lab, ha="right", va="center", fontsize=8.5, color=INK,
                fontweight="bold")
        ax.text(hi_x * 1.15, y, "✓ met" if status == "PASS" else "✗ not met", va="center",
                fontsize=8, color=INK2)
    ax.set_xscale("log")
    ax.set_xlim(lo_x, hi_x)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xticks([0.01, 0.1, 1, 10, 100, 1000], ["0.01", "0.1", "1 = target", "10", "100",
                                                  "1000"])
    ax.set_xlabel("Value against its target (log scale; right of 1 = target met)")
    ax.set_title("The 17 KPIs against their targets", pad=10)
    fig.text(0.01, 0.005, "Bar: 95 % interval. K8: ratio of recalls; K14: ratio of widths; "
             "K13: tolerance / |value − 0.90|; K16: census, 0 lost.", fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0.03, 0.02, 0.93, 1))
    fig.savefig(path)
    plt.close(fig)


# ---- E2: recall by type and segment, and detection delay -------------------------------------
def fig_e2(path: Path) -> None:
    p = load_kpi_config(KPI_CONFIG).params
    runs, _ = e2_runs()
    _, _, delays = kpis._recall_and_delays(runs, p)
    cells = pd.read_csv(REPORTS / "k5_by_cell.csv")
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.6, 2.9), gridspec_kw={"width_ratios": [1.25, 1]})
    names = {"blocked_segment": "Blocked\nsegment", "slowdown": "Slowdown"}
    x = 0
    for typ in ("blocked_segment", "slowdown"):
        for seg, col in ((1, S1), (2, S2)):
            r = cells[(cells.type == typ) & (cells.segment == seg)].iloc[0]
            k, n = int(r.detected), int(r.n)
            lo, hi = kpis.wilson(k, n, p.confidence)
            a.bar(x, k / n, width=0.8, color=col, label=f"Segment {seg}" if x < 2 else None)
            a.plot([x, x], [lo, hi], color=INK2, lw=1.4)
            a.text(x, hi + 0.03, f"{k}/{n}\nΔc_vh {r.d_cvh:+.2f}", ha="center", fontsize=7,
                   color=INK)
            x += 1
        x += 0.6
    a.axhline(0.8, color=INK2, ls="--", lw=1)
    a.text(-0.45, 0.76, "target 0.80", fontsize=7, color=INK2, ha="left", va="top")
    a.set_xticks([0.5, 3.1], [names["blocked_segment"], names["slowdown"]])
    a.set_ylim(0, 1.32)
    a.set_yticks([0, 0.25, 0.5, 0.75, 1])
    a.set_ylabel("Recall (95 % interval)")
    a.legend(loc="upper right", fontsize=7, ncol=2)
    a.set_title("Recall, 10 faults per bar")
    c = Counter(delays.tolist())
    ks = [15, 30, 45, 60]
    b.bar(ks, [c.get(k, 0) for k in ks], width=11, color=S1)
    for k in ks:
        b.text(k, c.get(k, 0) + 0.4, str(c.get(k, 0)), ha="center", fontsize=7.5, color=INK)
    b.axvline(30 + 7.5, color=INK2, ls="--", lw=1)
    b.text(36.5, max(c.values()) * 0.95, "target:\nmedian ≤ 30", fontsize=7, color=INK2,
           ha="right")
    b.set_xticks(ks)
    b.yaxis.get_major_locator().set_params(integer=True)
    b.set_xlabel("Minutes from fault start to alert")
    b.set_ylabel("Detected faults")
    b.set_title(f"Delay of the {len(delays)} detected")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---- F4: MAE against the prediction horizon --------------------------------------------------
def fig_f4(path: Path) -> None:
    tabs = md_tables(REPORTS / "f4.md")
    by_group, k12 = tabs[0], tabs[1]
    order = ["0-3", "3-6", "6-12", "12-30"]
    x = np.arange(len(order))
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    for g, col in (("am_peak", S2), ("midday", S3)):
        d = by_group[by_group.band_group == g].set_index("horizon_band").loc[order]
        ax.plot(x, d.mae_s.astype(float), "-o", color=col, lw=2, ms=6, mec=SURFACE,
                label=f"Line 19, {g.replace('_', ' ')}")
    k = k12.set_index("horizon_band").loc[order]
    ax.plot(x, k.mae_derived_s.astype(float), "-o", color=S1, lw=2, ms=7, mec=SURFACE,
            label="Corridor, detected arrivals")
    ax.plot(x, k.mae_truth_s.astype(float), "--", color=INK2, lw=1.4,
            label="Corridor, true arrivals")
    for i, d in enumerate(k.delta_s.astype(float)):
        ax.annotate(f"K12 {d:.1f} s", (i, float(k.mae_derived_s.iloc[i])), xytext=(14, -14),
                    textcoords="offset points", ha="center", fontsize=7, color=INK2)
    ax.set_xticks(x, ["0–3", "3–6", "6–12", "12–30"])
    ax.set_xlabel("Prediction horizon (min)")
    ax.set_ylabel("Mean absolute error (s)")
    ax.set_ylim(0, None)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_title("Error of the published estimates grows with the horizon (E1)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---- E3: forest plot of D --------------------------------------------------------------------
def fig_e3(path: Path) -> None:
    sc = json.loads((RUNS_ROOT / "e3" / "results.json").read_text())["scenarios"]
    rows: dict[tuple, dict] = {}
    for s in sc:
        best, rule = s["outcomes"]["best"], s["outcomes"]["fallback"]
        key = (s["kind"], s["seed"], round(best["ewt_acc_mean_pax_min"], 6),
               round(s["outcomes"]["no_action"]["ewt_acc_mean_pax_min"], 6))
        r = rows.setdefault(key, {"kind": s["kind"], "seed": s["seed"], "sev": [],
                                  "best": best, "rule": rule})
        r["sev"].append(s["severity"])
    rows_l = sorted(rows.values(), key=lambda r: (r["kind"] != "dispatch_delay", r["seed"],
                                                   r["sev"][0] != "medium"))
    fig, ax = plt.subplots(figsize=(6.6, 4.8))
    n = len(rows_l)
    labels: list[tuple[int, str, bool]] = []
    for i, r in enumerate(rows_l):
        y = n - 1 - i
        for c, dy, col, mk in ((r["best"], 0.15, S1, "o"), (r["rule"], -0.15, S2, "s")):
            lo, hi = c["damping_ci95"]
            ax.plot([lo, hi], [y + dy, y + dy], color=col, lw=1.6)
            ax.plot(c["damping_mean"], y + dy, mk, color=col, ms=6, mec=SURFACE, mew=1)
        sev = " = ".join(r["sev"])
        kind = "dispatch delay" if r["kind"] == "dispatch_delay" else "breakdown"
        labels.append((y, f"{kind} · {r['seed']} · {sev}", len(r["sev"]) > 1))
    ax.axvline(0, color=INK2, lw=1)
    ax.text(0.003, n - 0.4, "no action", fontsize=7, color=INK2)
    ax.plot([], [], "o-", color=S1, label="Rank 1 (simulated ranking)")
    ax.plot([], [], "s-", color=S2, label="Fallback rule")
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)
    ax.set_xlim(-0.05, 0.4)
    ax.set_ylim(-0.7, n - 0.2)
    ax.set_yticks([y for y, _, _ in labels], [t for _, t, _ in labels], fontsize=7)
    for tick, (_, _, twice) in zip(ax.get_yticklabels(), labels, strict=True):
        tick.set_color(CRITICAL if twice else INK)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Damping D against no action (95 % interval)")
    ax.set_title(f"E3: {n} distinct corridor states, 16 scenarios", pad=8)
    fig.text(0.01, 0.005, "Red: medium and high severity gave the same corridor state "
             "(one row, counted twice in K9).", fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path)
    plt.close(fig)


# ---- F12: coverage per cell -------------------------------------------------------------------
def fig_f12(path: Path) -> None:
    tabs = md_tables(REPORTS / "f12.md")
    cells = next(t for t in tabs if "cobertura" in t.columns and "line_id" in t.columns)
    text = (REPORTS / "f12.md").read_text(encoding="utf-8")
    overall = float(re.search(r"K13 · cobertura[^|]*\|\s*([\d.]+)%", text).group(1)) / 100
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    ax.axhspan(0.88, 0.92, color="#f1f8ee", lw=0)
    ax.axhline(overall, color=INK2, lw=1, ls="--")
    ax.text(30000, overall + 0.001, f"all cells: {overall:.4f}", fontsize=7, color=INK2,
            va="bottom")
    ax.text(260, 0.9205, "target 0.90 ± 0.02", fontsize=7, color=INK2, va="bottom")
    for line in ("19", "C1", "170"):
        d = cells[cells.line_id == line]
        ax.plot(d.evaluables.astype(int), d.cobertura.astype(float), "o", color=LINE_COLOR[line],
                ms=6, mec=SURFACE, mew=1, label=f"Line {line}")
    ax.set_xscale("log")
    ax.set_xticks([300, 1000, 3000, 10000, 30000], ["300", "1,000", "3,000", "10,000", "30,000"])
    ax.set_xlabel("Evaluable predictions in the cell (log scale)")
    ax.set_ylabel("Coverage, detected arrivals")
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3)
    ax.set_title(f"Coverage of the 90 % interval in each of the {len(cells)} cells (E4)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---- recall against false alerts ----------------------------------------------------------------
def fig_recall_tradeoff(path: Path) -> None:
    df = pd.read_csv(REPORTS / "recall_tradeoff.csv")
    p = load_kpi_config(KPI_CONFIG).params
    runs, _ = e2_runs()
    naive = {nb: rule_scores(runs, p, lambda d, nb=nb: naive_alerts(d, nb)) for nb in (1, 2, 3)}
    fig, ax = plt.subplots(figsize=(6.3, 3.6))
    ax.axvspan(0.03, 1, color="#f1f8ee", lw=0)
    ax.axhline(0.8, color=INK2, lw=1, ls="--")
    ax.axvline(1, color=INK2, lw=1, ls="--")
    ax.text(0.035, 0.81, "target recall 0.80", fontsize=7, color=INK2, va="bottom")
    ax.text(1.05, 0.04, "target: ≤ 1 false\nalert per line·week", fontsize=7, color=INK2)
    for rule, col, mk, name in (("ewma_cusum", S1, "o", "EWMA + CUSUM"),
                                ("shewhart", S2, "s", "Shewhart")):
        d = df[df.rule == rule].sort_values("arl0")
        x = d.false_alerts_per_line_week.clip(lower=0.04)
        ax.plot(x, d.recall, "-" + mk, color=col, lw=2, ms=6, mec=SURFACE, mew=1, label=name)
        for xi, yi, a in zip(x, d.recall, d.arl0, strict=True):
            ax.annotate(f"{a}", (xi, yi), xytext=(4, 4 if rule == "ewma_cusum" else -10),
                        textcoords="offset points", fontsize=6.5, color=INK2)
    op = df[(df.rule == "ewma_cusum") & (df.arl0 == 2000)].iloc[0]
    ax.plot(op.false_alerts_per_line_week, op.recall, "o", ms=13, mfc="none", mec=INK, mew=1.2)
    ax.annotate("operating point\n(ARL0 2000, fixed\nbefore validation)",
                (op.false_alerts_per_line_week, op.recall), xytext=(0.12, 0.12),
                textcoords="data", fontsize=7, color=INK, ha="left",
                arrowprops={"arrowstyle": "-", "color": INK2, "lw": 0.8})
    for nb, mk in ((1, "^"), (2, "D"), (3, "v")):
        s = naive[nb]
        ax.plot(s["false_per_line_week"], s["recall"], mk, color=MUTED, ms=7, mec=SURFACE)
        ax.annotate(f"outside range {nb} band{'s' if nb > 1 else ''}",
                    (s["false_per_line_week"], s["recall"]), xytext=(4, -12 if nb == 3 else 4),
                    textcoords="offset points", fontsize=7, color=INK2,
                    ha="left" if nb == 3 else "right")
    ax.set_xscale("log")
    ax.set_xlim(0.03, 80)
    ax.set_ylim(0, 1.05)
    ax.set_xticks([0.05, 0.1, 0.3, 1, 3, 10, 30], ["0.05", "0.1", "0.3", "1", "3", "10", "30"])
    ax.set_xlabel("False alerts per line and week (20 fault-free days, log scale)")
    ax.set_ylabel("Recall (40 faults)")
    ax.legend(fontsize=7, loc="lower right")
    ax.set_title("Recall bought with false alerts: detectors at ARL0 200–5000")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---- Gantt chart: Annex A tasks by milestone, and the work packages from git ----------------
# Annex A task -> row of the chart (tasks with the same purpose in several milestones share a row)
GANTT_ROWS = [
    ("Introduction and context", ("Introduction", "Contextualization")),
    ("State of the art", ("SOTA",)),
    ("Requirements and use cases", ("requirements", "Use cases")),
    ("Design and diagrams", ("Sequence", "Class", "Architecture")),
    ("Prototype implementation", ("Prototype",)),
    ("Validation and KPIs", ("Validation",)),
    ("Demonstration and video", ("Demonstration",)),
    ("Project management", ("Project management",)),
    ("Presentation", ("Presentation",)),
    ("Final document and conclusions", ("Final document", "Conclusions")),
]


def fig_gantt(path: Path, schedule: Path = Path("docs/design/schedule.yaml"),
              budget: Path = Path("docs/design/budget_inputs.yaml")) -> None:
    s = yaml.safe_load(schedule.read_text(encoding="utf-8"))
    b = yaml.safe_load(budget.read_text(encoding="utf-8"))
    dated = [m for m in s["milestones"] if m["date"] is not None]
    period, prev = {}, s["start"]
    for m in dated:
        period[m["id"]] = (prev, m["date"])
        prev = m["date"] + timedelta(days=1)
    bars: list[tuple[str, date, date, str]] = []
    for label, keys in GANTT_ROWS:
        for m in b["milestones"]:
            hours = sum(t["hours"] for t in m["tasks"] if any(k in t["task"] for k in keys))
            if hours and m["id"] in period:
                a, z = period[m["id"]]
                bars.append((label, a, z, f"{hours:g} h"))
    wps = [(f"{w['id']} {w['name']}", w["first"], w["last"]) for w in s["work_packages"]]
    rows = [label for label, _ in GANTT_ROWS] + [w[0] for w in wps]
    fig, ax = plt.subplots(figsize=(7.2, 0.15 * len(rows) + 0.9))
    y = {r: i for i, r in enumerate(rows)}
    for label, a, z, txt in bars:
        ax.barh(y[label], (z - a).days + 1, left=a, height=0.7, color=S1, edgecolor=SURFACE)
        ax.text(a + (z - a) / 2, y[label], txt, ha="center", va="center", fontsize=6.5,
                color=SURFACE)
    for label, a, z in wps:
        ax.barh(y[label], (z - a).days + 1, left=a, height=0.6, color=S2)
    ax.axhline(len(GANTT_ROWS) - 0.5, color=AXIS, lw=0.8)
    for m in dated:
        ax.axvline(m["date"] + timedelta(days=1), color=INK2, lw=0.8, ls="--")
        ax.text(m["date"] + timedelta(days=1), -0.9, m["id"], ha="center", va="bottom",
                fontsize=8, color=INK)
    ax.set_yticks(range(len(rows)), rows, fontsize=7)
    ax.set_ylim(len(rows) - 0.5, -1.1)
    ax.xaxis.set_major_locator(matplotlib.dates.WeekdayLocator(byweekday=0, interval=2))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    ax.tick_params(axis="x", labelsize=7)
    ax.grid(axis="x", alpha=0.5)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    if sys.argv[1:] == ["gantt"]:
        style()
        fig_gantt(OUT / "h5_gantt.png")
        return
    style()
    plt.rcParams.update({"axes.edgecolor": AXIS, "grid.color": GRID})
    OUT.mkdir(parents=True, exist_ok=True)
    fig_kpis(OUT / "h5_kpis.png")
    fig_e2(OUT / "h5_e2.png")
    fig_f4(OUT / "h5_f4.png")
    fig_e3(OUT / "h5_e3.png")
    fig_f12(OUT / "h5_f12.png")
    fig_recall_tradeoff(OUT / "h5_recall_tradeoff.png")
    fig_gantt(OUT / "h5_gantt.png")
    print("written to", OUT)


if __name__ == "__main__":
    main()
