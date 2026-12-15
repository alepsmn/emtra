"""Figure for the H5 presentation: what the rank-one hold saves at stops and adds on board.

Data: docs/plan/reports/WP-13b-REPORT.md, section WP13c, "Resultado §2.2: coste neto del hold"
(the 16 E3 evaluations of runs/e3/results.json). Run from the repository root:

    uv run python docs/presentation/fig_hold_net_cost.py
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# (scenario, seed, saving in waiting at stops, delay added on board), pax·min
ROWS = [
    ("dispatch delay · medium", 3205, 29.6, 187.8),
    ("dispatch delay · medium", 3208, 12.8, 89.6),
    ("dispatch delay · medium", 3210, 25.7, 185.9),
    ("dispatch delay · medium", 3215, 39.2, 97.0),
    ("dispatch delay · medium", 3217, 35.4, 87.6),
    ("dispatch delay · high", 3205, 27.8, 188.1),
    ("dispatch delay · high", 3208, 23.4, 177.3),
    ("dispatch delay · high", 3210, 27.1, 186.0),
    ("dispatch delay · high", 3213, 29.9, 81.7),
    ("dispatch delay · high", 3214, 27.2, 93.3),
    ("breakdown · medium", 3210, 25.7, 169.0),
    ("breakdown · medium", 3212, 13.6, 136.4),
    ("breakdown · medium", 3223, 17.7, 250.8),
    ("breakdown · high", 3210, 25.7, 169.0),
    ("breakdown · high", 3212, 13.6, 136.4),
    ("breakdown · high", 3223, 10.5, 178.7),
]

BLUE, ORANGE, INK, MUTED = "#2a78d6", "#e8692f", "#1b2430", "#5a6676"


def main() -> None:
    labels = [f"{s} · {seed}" for s, seed, _, _ in ROWS][::-1]
    saved = [r[2] for r in ROWS][::-1]
    onboard = [r[3] for r in ROWS][::-1]
    y = range(len(ROWS))
    fig, ax = plt.subplots(figsize=(12.6, 7.2), dpi=100)
    ax.barh([i + 0.2 for i in y], saved, height=0.38, color=BLUE,
            label="Saved: waiting at stops (A, no action − rank 1)")
    ax.barh([i - 0.2 for i in y], onboard, height=0.38, color=ORANGE,
            label="Added: delay on board (hold × passengers on board)")
    ax.set_yticks(list(y), labels, fontsize=11, color=INK)
    ax.set_xlabel("passenger-minutes per held alert", fontsize=12, color=MUTED)
    ax.set_title("E3, 16 scenarios: the rank-one hold saves 10–39 at stops "
                 "and adds 82–251 on board",
                 fontsize=14, color=INK, loc="left", fontweight="bold", pad=34)
    ax.grid(axis="x", color="#e3e6ea")
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=11, frameon=False)
    fig.text(0.01, 0.01, "On-board delay over 90 simulated min, cohort A over 1 h: different "
             "windows, so not exactly additive. Source: WP-13b-REPORT, WP13c §2.2.",
             fontsize=9.5, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    out = Path(__file__).with_name("fig_hold_net_cost.png")
    fig.savefig(out)
    print(out)


if __name__ == "__main__":
    main()
