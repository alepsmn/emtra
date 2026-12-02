"""Figures and comparison numbers for the H4 document (docs/design/h4_sections.md).

Reads the cached E2 runs under runs/ (it never re-runs them, so the numbers stay those of the
H4 validation) and writes PNGs to docs/design/figures/. Prints the comparison table of
detection rules. Usage: .venv/bin/python -m scripts.h4_figures
"""

from datetime import timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from emtra_common.bands import band_group  # noqa: E402
from experiments import kpis  # noqa: E402
from experiments.matching import AlertEvent, match  # noqa: E402
from experiments.report import KPI_CONFIG, load_kpi_config  # noqa: E402
from experiments.runner import RUNS_ROOT, SCENARIOS, expand, load_scenario  # noqa: E402
from services.reliability_monitor.baseline import indicator_x, load_baseline  # noqa: E402
from services.reliability_monitor.config import load_monitor_config  # noqa: E402
from services.reliability_monitor.core.detectors import Cusum, Ewma  # noqa: E402

OUT = Path("docs/design/figures")
BAND = timedelta(minutes=15)

# Palette (dataviz reference instance, light mode: the document is printed)
INK, INK2, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, AXIS, SURFACE = "#e1e0d9", "#c3c2b7", "#ffffff"
S1, S2, S3, S4, S5 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
GOOD, CRITICAL = "#0ca30c", "#d03b3b"
LOS_FILL = {"A": "#e3f1e3", "B": "#eef6e6", "C": "#fbf3dc", "D": "#fbe7d6",
            "E": "#f8d9d3", "F": "#f3c6c6"}
LOS_LIMITS = [("A", 0, 0.21), ("B", 0.21, 0.30), ("C", 0.30, 0.40), ("D", 0.40, 0.53),
              ("E", 0.53, 0.75), ("F", 0.75, 1.2)]


def style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
        "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.edgecolor": AXIS,
        "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.dpi": 200,
        "legend.frameon": False, "text.color": INK})


def e2_runs() -> tuple[list[Path], list[Path]]:
    """(E2 runs, E2 control runs) as the harness lists them, read from the cache."""
    out = {}
    for path in sorted(SCENARIOS.glob("*.yaml")):
        sc = load_scenario(path)
        out[sc.name] = [RUNS_ROOT / s.run_id for s in expand(sc)]
    return out["e2"], out["e2ctl"]


# ---- naive rules: alert when a tern is outside its range for n consecutive bands ----------
def naive_alerts(d: Path, n_bands: int) -> list[AlertEvent]:
    bs = pd.read_parquet(d / "band_status.parquet").sort_values("band_start")
    events = []
    for (line, direction, seg), g in bs.groupby(["line_id", "direction_id", "segment_id"]):
        run, open_ = 0, False
        for r in g.itertuples():
            if r.status == "outside":
                run += 1
                if run >= n_bands and not open_:
                    open_ = True
                    events.append(AlertEvent(
                        alert_id=f"{d.name}:{line}:{seg}:{r.band_start}", line_id=line,
                        direction_id=int(direction), segment_id=int(seg),
                        t_open=(r.band_start + BAND).to_pydatetime()))
            elif r.status in ("inside", "warning"):
                run, open_ = 0, False
    return events


def rule_scores(runs: list[Path], p, alerts_of) -> dict:  # noqa: ANN001
    k = n = fp_clean = 0
    weeks = 0.0
    n_ld = 3   # line-directions of the corridor
    delays = []
    for d in runs:
        faults = kpis._faults(d)
        alerts = alerts_of(d)
        if not faults:
            fp_clean += len(alerts)
            weeks += n_ld / p.service_days_per_week
            continue
        m = match([f for f, _ in faults], alerts, timedelta(seconds=p.match_window_s),
                  p.segment_tolerance)
        t_open = {a.alert_id: a.t_open for a in alerts}
        for f, sev in faults:
            if f.type in p.detection_types and sev in p.detection_severities:
                n += 1
                if f.fault_id in m.pairs:
                    k += 1
                    delays.append((t_open[m.pairs[f.fault_id]] - f.t0).total_seconds() / 60)
    return {"recall": k / n, "k": k, "n": n, "false_per_line_week": fp_clean / weeks,
            "median_delay": float(np.median(delays)) if delays else None}


# ---- figure: KPI scorecard (one bullet per KPI) --------------------------------------------
def fig_kpis(path: Path) -> None:
    rows = pd.read_csv("experiments/reports/kpis.csv").set_index("kpi")
    spec = [  # kpi, label, scale, axis max, unit text
        ("K2", "K2  Arrival error, p95 (s)", 1, 20, "s"),
        ("K4", "K4  Indicator error, MAE (c_vh)", 1, 0.06, ""),
        ("K5", "K5  Detection recall", 100, 100, "%"),
        ("K6", "K6  Detection delay, median (min)", 1, 60, "min"),
        ("K7", "K7  False alerts per line·week", 1, 1.2, ""),
        ("K3", "K3  False never-fulfilled (%)", 100, 100, "%"),
    ]
    fig, axes = plt.subplots(len(spec), 1, figsize=(6.3, 4.8))
    for ax, (k, label, sc, xmax, _u) in zip(axes, spec, strict=True):
        r = rows.loc[k]
        v, t = r.value * sc, r.target * sc
        ok = r.status == "PASS"
        lo, hi = (r.ci_lo * sc, r.ci_hi * sc) if not np.isnan(r.ci_lo) else (None, None)
        if r.op == "<=":
            ax.axvspan(0, t, color="#e3f1e3", lw=0)
        else:
            ax.axvspan(t, xmax, color="#e3f1e3", lw=0)
        ax.axvline(t, color=INK2, lw=1.2)
        if lo is not None and hi - lo > xmax * 0.01:
            ax.plot([lo, hi], [0, 0], color=INK2, lw=1.5, solid_capstyle="round")
        ax.plot(v, 0, "o", ms=8, color=GOOD if ok else CRITICAL, mec=SURFACE, mew=1.5, zorder=3)
        txt = (f"{v:.2g}" if v < 1 else f"{v:.1f}") + (" %" if sc == 100 else "") \
            + ("   ✓ met" if ok else "   ✗ not met")
        ax.annotate(txt, (v, 0), xytext=(-4, 7), va="bottom", textcoords="offset points",
                    fontsize=8, color=INK)
        ax.set_xlim(0, xmax)
        ax.set_ylim(-0.8, 1.6)
        ax.set_yticks([])
        ax.grid(False)
        ax.spines["left"].set_visible(False)
        ax.set_title(label, fontsize=8.5, pad=2)
        ax.tick_params(axis="x", labelsize=7.5)
    fig.text(0.01, 0.005, "Green area: target met. Vertical line: target. Bar: 95 % interval.",
             fontsize=7.5, color=MUTED)
    fig.tight_layout(h_pad=0.6)
    fig.savefig(path)
    plt.close(fig)


# ---- figure: detection against size of the true effect -------------------------------------
def fig_effect(path: Path, sigma_clean: float) -> None:
    b = pd.read_csv("experiments/reports/breakdown.csv")
    b["k"], b["w"] = b.detected, b.d_cvh * b.n
    g = b.groupby(["type", "severity", "segment"]).agg(k=("k", "sum"), n=("n", "sum"),
                                                        w=("w", "sum")).reset_index()
    g["eff"] = g.w / g.n
    g["rate"] = g.k / g.n
    colors = {"blocked_segment": S1, "slowdown": S2, "breakdown": S3, "dispatch_delay": S4,
              "demand_surge": S5}
    names = {"blocked_segment": "Blocked segment", "slowdown": "Slowdown",
             "breakdown": "Breakdown (one bus)", "dispatch_delay": "Dispatch delay (one bus)",
             "demand_surge": "Demand surge"}
    fig, ax = plt.subplots(figsize=(6.3, 3.4))
    ax.axvspan(0, sigma_clean, color="#f0efec", lw=0)
    ax.text(sigma_clean / 2, 1.06, "natural spread\n(1 sd, fault-free)", ha="center",
            va="bottom", fontsize=7.5, color=MUTED)
    for t, c in colors.items():
        s = g[g.type == t]
        ax.scatter(s.eff, s.rate, s=20 + 14 * s.n, color=c, edgecolor=SURFACE, lw=1.5,
                   label=names[t], zorder=3, alpha=0.95)
    ax.set_xlabel("Change of the true c_vh caused by the fault (fault run − same seed without)")
    ax.set_ylabel("Share of faults detected")
    ax.set_ylim(-0.05, 1.25)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
    ax.set_yticklabels(["0", "25 %", "50 %", "75 %", "100 %"])
    ax.set_xlim(-0.02, 0.8)
    ax.legend(loc="lower right", fontsize=7.5, handletextpad=0.3, labelspacing=0.3)
    ax.set_title("Detection grows with the size of the effect")
    fig.text(0.01, 0.005, "One dot per fault type, severity and segment; size = number of runs.",
             fontsize=7.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---- figure: detection by type and segment -------------------------------------------------
def fig_by_cell(path: Path) -> None:
    c = pd.read_csv("experiments/reports/k5_by_cell.csv")
    fig, ax = plt.subplots(figsize=(6.3, 2.6))
    labels = {"blocked_segment": "Blocked segment", "slowdown": "Slowdown"}
    x = np.arange(2)
    w = 0.36
    for i, (seg, col) in enumerate([(1, S1), (2, S2)]):
        s = c[c.segment == seg].set_index("type").loc[["blocked_segment", "slowdown"]]
        bars = ax.bar(x + (i - 0.5) * (w + 0.02), s.detected / s.n * 100, w, color=col,
                      label=f"Segment {seg}", zorder=3)
        for bar, (_, r) in zip(bars, s.iterrows(), strict=True):
            ax.annotate(f"{int(r.detected)}/{int(r.n)}\nΔc_vh +{r.d_cvh:.2f}",
                        (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                        xytext=(0, 3), textcoords="offset points", ha="center", fontsize=7.5,
                        color=INK)
    ax.axhline(80, color=INK2, lw=1, ls="--")
    ax.text(1.62, 81, "target 80 %", fontsize=7.5, color=INK2, ha="right", va="bottom")
    ax.set_xticks(x, [labels[t] for t in ["blocked_segment", "slowdown"]])
    ax.set_ylim(0, 128)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_ylabel("Detected (%)")
    ax.legend(loc="upper right", fontsize=7.5, ncols=2)
    ax.set_title("High-severity segment faults, 10 seeds each")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---- figure: the rules compared, recall against false alerts -------------------------------
def fig_rules(path: Path, scores: dict) -> None:
    fig, ax = plt.subplots(figsize=(6.3, 3.3))
    ax.axvspan(0, 1, ymin=0, ymax=1, color="#f6faf3", lw=0)
    ax.axhline(0.8, color=INK2, lw=1, ls="--")
    ax.axvline(1, color=INK2, lw=1, ls="--")
    ax.text(0.045, 0.81, "target recall 0.80", fontsize=7.5, color=INK2, va="bottom")
    ax.text(1.03, 0.04, "target: ≤ 1 false\nalert per line·week", fontsize=7.5, color=INK2)
    style_of = {"EWMA + CUSUM (EMTRA)": (S1, "o", 9), "Shewhart, same ARL0": (S2, "s", 8),
                "Outside range, 1 band": (MUTED, "^", 8), "Outside range, 2 bands": (MUTED, "D", 7),
                "Outside range, 3 bands": (MUTED, "v", 8)}
    for name, s in scores.items():
        col, mk, ms = style_of[name]
        x = max(s["false_per_line_week"], 0.05)
        ax.plot(x, s["recall"], mk, color=col, ms=ms, mec=SURFACE, mew=1.5, zorder=3)
        d = f", {s['median_delay']:.0f} min" if s["median_delay"] is not None else ""
        right = x > 5
        ax.annotate(f"{name}\n{s['k']}/{s['n']}{d}", (x, s["recall"]),
                    xytext=(-8 if right else 8, -4), textcoords="offset points", fontsize=7.5,
                    color=INK, va="top", ha="right" if right else "left")
    ax.set_xscale("log")
    ax.set_xlim(0.04, 60)
    ax.set_ylim(0, 1.05)
    ax.set_xticks([0.05, 0.1, 0.3, 1, 3, 10, 30], ["≤0.05", "0.1", "0.3", "1", "3", "10", "30"])
    ax.set_xlabel("False alerts per line and week (fault-free days, log scale)")
    ax.set_ylabel("Recall (40 faults)")
    ax.set_title("Detection rules compared on the same runs")
    fig.text(0.01, 0.005, "Labels: detected/total, median delay. Top left is better.",
             fontsize=7.5, color=MUTED)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---- figure: inside one run: indicator, EWMA and CUSUM against their limits ----------------
def fig_trace(path: Path, run: Path, line: str, seg: int) -> None:
    cfg = load_monitor_config()
    base = load_baseline()
    bs = pd.read_parquet(run / "band_status.parquet")
    bs = bs[(bs.line_id == line) & (bs.segment_id == seg)].sort_values("band_start")
    f0 = pd.read_parquet(run / "faults.parquet").iloc[0].t0
    al = pd.read_parquet(run / "alerts.parquet")
    al = al[(al.line_id == line) & (al.segment_id == seg) & (al.opened_at >= f0)]
    f = pd.read_parquet(run / "faults.parquet").iloc[0]
    L, h = cfg.ewma.L.model_dump(), cfg.cusum.h.model_dump()
    ew, cu = Ewma(cfg.ewma.lam, L), Cusum(cfg.cusum.k, h)
    closes = set(al.closed_at.dropna())   # the Monitor resets both detectors when an alert closes
    rows = []
    for r in bs.itertuples():
        if r.value is None or np.isnan(r.value):
            continue
        cell = base.cell(line, seg, band_group(r.band_start))
        z = (indicator_x(r.indicator, r.value) - cell.mu0) / max(cell.sigma0, cfg.sigma_floor)
        ew.update(z, r.indicator)
        cu.update(z, r.indicator)
        rows.append((r.band_start, r.value, ew.w, cu.s, r.indicator))
        if r.band_start + BAND in closes:
            ew.reset()
            cu.reset()
    t = pd.DataFrame(rows, columns=["band", "value", "w", "s", "ind"])
    t["band"] = t.band.dt.tz_convert("Europe/Madrid")
    t = t[(t.band.dt.hour >= 7) & (t.band.dt.hour < 11)]
    ind = t.ind.iloc[0]
    lim_w = L[ind] * np.sqrt(cfg.ewma.lam / (2 - cfg.ewma.lam))
    lim_s = h[ind]
    t0 = f.t0.tz_convert("Europe/Madrid")
    opened = al.opened_at.min().tz_convert("Europe/Madrid") if len(al) else None
    closed = al[al.opened_at == al.opened_at.min()].closed_at.dropna()
    closed = closed.min().tz_convert("Europe/Madrid") if len(closed) else None
    x = t.band + BAND / 2
    fig, axes = plt.subplots(3, 1, figsize=(6.3, 5.0), sharex=True,
                             gridspec_kw={"height_ratios": [1.3, 1, 1]})
    ax = axes[0]
    for los, lo, hi in LOS_LIMITS:
        ax.axhspan(lo, hi, color=LOS_FILL[los], lw=0)
        ax.text(1.005, (lo + min(hi, 1.0)) / 2, los, transform=ax.get_yaxis_transform(),
                fontsize=7, color=MUTED, va="center")
    ax.plot(x, t.value, "-o", color=S1, lw=2, ms=4, zorder=3)
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("c_vh")
    ax.set_title(f"Line {line}, segment {seg}: one run from the inside (seed "
                 f"{run.name.split('_')[-2]})")
    axes[1].plot(x, t.w, "-o", color=S1, lw=2, ms=4, zorder=3)
    axes[1].axhline(lim_w, color=CRITICAL, lw=1.2, ls="--")
    axes[1].text(x.iloc[0], lim_w, "  limit L·σ_w", fontsize=7.5, color=CRITICAL, va="bottom")
    axes[1].set_ylabel("EWMA w")
    axes[2].plot(x, t.s, "-o", color=S1, lw=2, ms=4, zorder=3)
    axes[2].axhline(lim_s, color=CRITICAL, lw=1.2, ls="--")
    axes[2].text(x.iloc[0], lim_s, "  limit h", fontsize=7.5, color=CRITICAL, va="bottom")
    axes[2].set_ylabel("CUSUM S")
    for a in axes:
        a.axvline(t0, color=INK2, lw=1)
        if opened is not None:
            a.axvline(opened, color=CRITICAL, lw=1)
        if closed is not None:
            a.axvline(closed, color=MUTED, lw=1, ls=":")
    axes[0].text(t0, 0.97, " fault starts", fontsize=7.5, color=INK2, va="top")
    if opened is not None:
        axes[0].text(opened, 0.88, " alert opens", fontsize=7.5, color=CRITICAL, va="top")
    if closed is not None:
        axes[0].text(closed, 0.97, " alert closes", fontsize=7.5, color=MUTED, va="top")
    import matplotlib.dates as mdates
    axes[2].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=t.band.dt.tz))
    axes[2].set_xlabel("Simulated time (each dot is one 15-minute band)")
    fig.tight_layout(h_pad=0.4)
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    style()
    OUT.mkdir(parents=True, exist_ok=True)
    p = load_kpi_config(KPI_CONFIG).params
    runs, _ctl = e2_runs()
    missing = [d for d in runs if not (d / "band_status.parquet").exists()]
    assert not missing, f"runs not in cache: {missing[:3]}"

    def emtra(d: Path) -> list[AlertEvent]:
        return kpis._alerts(d)[0]

    def shew(d: Path) -> list[AlertEvent]:
        return kpis._alerts(d, shewhart=True)[0]

    scores = {"EWMA + CUSUM (EMTRA)": rule_scores(runs, p, emtra),
              "Shewhart, same ARL0": rule_scores(runs, p, shew)}
    for nb in (1, 2, 3):
        scores[f"Outside range, {nb} band{'s' if nb > 1 else ''}"] = rule_scores(
            runs, p, lambda d, nb=nb: naive_alerts(d, nb))
    print(pd.DataFrame(scores).T.to_string())
    assert scores["EWMA + CUSUM (EMTRA)"]["k"] == 26, "cache does not match the H4 numbers"

    base = load_baseline()
    sig = [c.sigma0 for c in base.cells if c.indicator == "cvh" and c.band_group == "am_peak"]
    sigma_clean = float(np.mean(sig))
    print("mean am_peak sigma0 c_vh:", round(sigma_clean, 3))

    fig_kpis(OUT / "h4_kpis.png")
    fig_by_cell(OUT / "h4_detection_by_cell.png")
    fig_effect(OUT / "h4_detection_vs_effect.png", sigma_clean)
    fig_rules(OUT / "h4_rules_compared.png", scores)
    fig_trace(OUT / "h4_inside_one_run.png", RUNS_ROOT / "e2_slowdown_high_3031_s1", "19", 1)
    print("written to", OUT)


if __name__ == "__main__":
    main()
