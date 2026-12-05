"""E4 passenger intervals on independent E1 days, with a fixed calibration."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from analytics.calibrate import Fit, calibration_runs, fit_runs, outcomes
from experiments.kpis import _percentiles, boot_ratio, k13, k14, resampled_days
from experiments.report import evaluate, load_kpi_config
from experiments.runner import RUNS_ROOT, SCENARIOS, expand, load_scenario, run_one
from services.passenger_info.core import CellIndex, interval

REPORTS = Path(__file__).parent / "reports"
CELL = ["line_id", "horizon_band", "band_group"]


def score(rows: pd.DataFrame, fit: Fit) -> pd.DataFrame:
    """One row per evaluable prediction. A missing interval is a coverage miss."""
    rows = rows.loc[rows.outcome.isin(["fulfilled", "never_fulfilled"]),
                    [*CELL, "time_left_s", "error_s"]].copy()
    index = CellIndex(fit.cells)
    labels = []
    for line, horizon, group in rows[CELL].drop_duplicates().itertuples(index=False, name=None):
        cell = index.lookup(line, horizon, group)
        level, n, low, high = "sin celda", 0, np.nan, np.nan
        if cell is not None:
            level = "horizonte" if cell.line_id is None else (
                "línea+horizonte" if cell.band_group is None else "completo")
            n, low, high = cell.n, cell.q_lo_s, cell.q_hi_s
        labels.append((line, horizon, group, level, n, low, high))
    cells = pd.DataFrame(labels, columns=[*CELL, "nivel", "n_cal", "low", "high"])
    rows = rows.merge(cells, on=CELL, validate="many_to_one")
    wait = rows.time_left_s + rows.error_s   # NaN for never_fulfilled: both comparisons are false
    lo, hi = interval(rows.time_left_s, rows.low, rows.high)
    rows["width_s"] = hi - lo
    rows["covered"] = wait.between(lo, hi, inclusive="both")
    lo, hi = interval(rows.time_left_s, *(fit.single or (np.nan, np.nan)))
    rows["single_width_s"] = hi - lo
    rows["single_covered"] = wait.between(lo, hi, inclusive="both")
    return rows


def width_interval(rows, params):
    """Paired bootstrap over days. Histograms preserve the pooled median after clipping."""
    days = rows.semilla.unique()
    draws = resampled_days(len(days), params, "K14")
    medians = []
    for field in ("width_s", "single_width_s"):
        counts = pd.crosstab(rows.semilla, rows[field]).reindex(days)
        values = counts.columns.to_numpy()
        cumulative = counts.to_numpy()[draws].sum(axis=1).cumsum(axis=1)
        n = cumulative[:, -1]
        lower = (cumulative > ((n - 1) // 2)[:, None]).argmax(axis=1)
        upper = (cumulative > (n // 2)[:, None]).argmax(axis=1)
        medians.append((values[lower] + values[upper]) / 2)
    return _percentiles(medians[0] - medians[1], params.confidence)


def write_report(root: Path = RUNS_ROOT, out: Path = REPORTS, smoke: bool = False) -> dict:
    days = calibration_runs(root, smoke)
    fit = fit_runs(days)
    detected, truth = [], []
    for spec in expand(load_scenario(SCENARIOS / "e1_normal.yaml"), smoke):
        day = root / spec.run_id
        if not day.exists():
            day = run_one(spec, root)
        manifest = json.loads((day / "manifest.json").read_text())
        if manifest["root_seed"] != spec.seed or manifest["faults"]:
            raise ValueError(f"{day}: expected clean E1 seed {spec.seed}")
        detected.append(score(outcomes(day), fit).assign(semilla=spec.seed))
        truth.append(score(outcomes(day, "truth_arrivals"), fit).assign(semilla=spec.seed))
    rows = pd.concat(detected, ignore_index=True)
    truth_rows = pd.concat(truth, ignore_index=True)
    results = {"K13": k13(rows), "K14": k14(rows)}
    cfg = load_kpi_config()
    covered = rows.groupby("semilla").covered.agg(["sum", "count"])
    results["K13"]["ci"] = boot_ratio(covered["sum"].to_numpy(), covered["count"].to_numpy(),
                                      cfg.params, "K13")
    if len(covered) > 1 and results["K14"]["value"] is not None:
        results["K14"]["ci"] = width_interval(rows, cfg.params)
    verdicts = evaluate(results, cfg.kpis)
    details = {"coverage": results["K13"]["value"], **results["K14"]["detail"]}
    daily = rows.groupby("semilla").agg(evaluables=("covered", "size"),
                                        cobertura=("covered", "mean"))
    daily["cobertura_verdad"] = truth_rows.groupby("semilla").covered.mean()
    cells = rows.groupby([*CELL, "nivel", "n_cal"]).agg(
        evaluables=("covered", "size"), cobertura=("covered", "mean"),
        anchura_mediana_s=("width_s", "median")).reset_index()
    cells = cells.merge(truth_rows.groupby(CELL).covered.mean().rename("cobertura_verdad"),
                        on=CELL, how="left", validate="one_to_one")
    lines = [
        "# F12 — Intervalo de espera del próximo autobús", "",
        f"Calibración en {len(days)} días limpios ({days[0].name.split('_')[-1]}–"
        f"{days[-1].name.split('_')[-1]}), con {fit.n:,} estimaciones cumplidas "
        f"y {len(fit.cells)} celdas publicadas. α = {fit.alpha:g}. Evaluación en {len(daily)} días "
        f"independientes de E1 ({daily.index.min()}–{daily.index.max()}).", "",
        "| KPI | Medida | Objetivo | Resultado |", "|---|---:|---|---|",
        f"| K13 · cobertura con llegadas detectadas | {details['coverage']:.4%} | "
        f"{verdicts['K13'].target.target:.0%} ± {verdicts['K13'].target.tolerance:.0%} | "
        f"{verdicts['K13'].status} |",
        f"| K14 · anchura mediana | {details['median_width_s']:g} s | "
        f"≤ {details['single_median_width_s']:g} s (intervalo único) | {verdicts['K14'].status} |",
        "", f"De {len(rows):,} estimaciones evaluables, {rows.error_s.isna().sum():,} son "
        f"never_fulfilled y {rows.width_s.isna().sum():,} carecen de intervalo. Ambas cuentan "
        "como fallos de cobertura. Se excluyen las ventanas censuradas y los horizontes fuera "
        "de rango. Los extremos cuentan como cubiertos y se recortan a cero antes de medir.",
        "", f"Cobertura informativa frente a la verdad: {truth_rows.covered.mean():.4%} "
        f"({len(truth_rows):,} evaluables). Cobertura del intervalo único frente a las llegadas "
        f"detectadas: {rows.single_covered.mean():.4%}.", "",
        "## Variación entre días", "",
        f"Cobertura diaria con llegadas detectadas: mínimo {daily.cobertura.min():.4%}, "
        f"máximo {daily.cobertura.max():.4%}. Los sondeos sucesivos de un autobús están "
        "correlacionados. La cobertura marginal no garantiza la cobertura de cada día.", "",
        daily.reset_index().to_markdown(index=False, floatfmt=(".0f", ".0f", ".5f", ".5f")), "",
        "## Celdas de evaluación", "",
        "Cada fila identifica la línea, horizonte en minutos y grupo del sondeo. "
        "El nivel y n_cal corresponden a la celda publicada que se usó. "
        "Las coberturas de las tablas son proporciones.", "",
        cells.to_markdown(index=False, floatfmt=".5f"), "",
    ]
    out.mkdir(parents=True, exist_ok=True)
    (out / "f12.md").write_text("\n".join(lines), encoding="utf-8")
    return {**details, "kpis": results}


if __name__ == "__main__":
    write_report()
