"""Write the F4 report from the ten E1 runs and the fault runs present under runs/e2_*."""

import json
from pathlib import Path

import matplotlib
import pandas as pd

from analytics.f4 import band_config, estimate_outcomes, f4_metrics
from experiments.kpis import k12
from experiments.report import OPS, load_kpi_config
from experiments.runner import RUNS_ROOT, SCENARIOS, expand, load_scenario, run_one

REPORTS = Path(__file__).parent / "reports"


def _read(run: Path) -> pd.DataFrame:
    return estimate_outcomes(pd.read_parquet(run / "estimates.parquet"),
                             pd.read_parquet(run / "arrivals.parquet"))


def _counts(rows: pd.DataFrame) -> dict[str, int]:
    counts = rows.outcome.value_counts()
    never = int(counts.get("never_fulfilled", 0))
    return {"runs": 1, "n": int(counts.get("fulfilled", 0)) + never, "n_never_fulfilled": never,
            "n_censored": int(counts.get("censored", 0)),
            "n_excluded": int(counts.get("excluded", 0))}


def _population(counts: list[dict], by: list[str]) -> pd.DataFrame:
    totals = pd.DataFrame(counts).groupby(by, sort=False).sum()
    totals["share_never_fulfilled"] = totals.n_never_fulfilled / totals.n.where(totals.n > 0)
    return totals.reset_index()


def _figure(metrics: pd.DataFrame, path: Path) -> None:
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, ax = plt.subplots(figsize=(6.3, 3.6), layout="constrained")
    ax.plot(metrics.horizon_band, metrics.mae_s, marker="o", color="#215888")
    ax.set(xlabel="Horizonte anunciado (min)", ylabel="MAE (s)", ylim=(0, None),
           title="Línea 19 · Diez días limpios de E1")
    ax.grid(axis="y", alpha=0.25)
    ax.spines[["right", "top"]].set_visible(False)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write_report(root: Path = RUNS_ROOT, out: Path = REPORTS) -> Path:
    e1 = []
    line19 = []
    clean = []
    for spec in expand(load_scenario(SCENARIOS / "e1_normal.yaml")):
        run = root / spec.run_id
        inputs = ["estimates.parquet", "arrivals.parquet", "truth_arrivals.parquet"]
        if not all((run / name).is_file() for name in inputs):
            run = run_one(spec, root, use_cache=False)
        e1.append(run)
        rows = _read(run)
        clean.append({"muestra": "E1", **_counts(rows)})
        line19.append(rows.loc[rows.line_id == "19", ["horizon_band", "band_group", "outcome",
                                                       "error_s", "within_tolerance"]])

    faults = []
    fault_scenarios = set()
    for manifest in sorted(root.glob("e2_*/manifest.json")):
        metadata = json.loads(manifest.read_text())
        events = metadata["faults"]
        if events:
            fault, = events
            fault_scenarios.add((metadata["root_seed"], json.dumps(fault, sort_keys=True)))
            faults.append({"type": fault["type"], "severity": fault["severity"],
                           **_counts(_read(manifest.parent))})

    bands = band_config()
    horizons = [name for _, _, name in bands.horizon_bands]
    line = pd.concat(line19, ignore_index=True)
    line["horizon_band"] = pd.Categorical(line.horizon_band, horizons, ordered=True)
    line["band_group"] = pd.Categorical(line.band_group, list(bands.groups), ordered=True)
    cells = f4_metrics(line, by=["horizon_band", "band_group"])
    out.mkdir(parents=True, exist_ok=True)
    _figure(f4_metrics(line, by=["horizon_band"]), out / "f4_mae.png")

    cfg = load_kpi_config()
    target = cfg.kpis["K12"]
    accuracy = pd.DataFrame(k12(e1, cfg.params)["detail"]["by_horizon"])
    accuracy["resultado"] = ["N/A" if pd.isna(x) else
                             "PASS" if OPS[target.op](x, target.target) else "FAIL"
                             for x in accuracy.delta_s]
    fault_table = "No hay ejecuciones E2 con fallo en los datos de entrada."
    if faults:
        grouped = _population(faults, ["type", "severity"])
        grouped["severity"] = pd.Categorical(grouped.severity, ["low", "medium", "high"],
                                             ordered=True)
        fault_table = grouped.sort_values(["type", "severity"]).to_markdown(
            index=False, floatfmt=".6f")
    text = [
        "# F4 — Precisión de las estimaciones", "",
        "## Línea 19 en los diez días limpios de E1", "",
        "Cada estimación pertenece al grupo horario del sondeo en Madrid. "
        "La tabla agrupa los diez días antes de calcular medias, medianas y cuotas. "
        "`n` cuenta las estimaciones evaluables. El MAE, la mediana del error firmado "
        "(positivo si el bus llega tarde) y la cuota en tolerancia usan las cumplidas.", "",
        cells.to_markdown(index=False, floatfmt=".6f"), "",
        "![MAE por horizonte de la línea 19 en E1](f4_mae.png)", "",
        "La figura agrupa todas las estimaciones cumplidas de la línea 19 por horizonte.", "",
        "## K12 en E1 · todas las líneas", "",
        f"Diferencia absoluta entre los dos MAE por horizonte. Objetivo ≤ {target.target:g} s. "
        "Cada MAE usa las estimaciones cumplidas según su fuente de llegadas.", "",
        accuracy.to_markdown(index=False, floatfmt=".3f"), "",
        "## Nunca cumplidas · todas las líneas", "",
        "Una estimación es evaluable cuando su ventana completa cabe en el registro de su "
        "ejecución. Las tablas dividen las nunca cumplidas por las evaluables y dan los "
        "recuentos de ventanas censuradas y horizontes excluidos por separado.", "",
        "### E1 · días limpios", "",
        _population(clean, ["muestra"]).to_markdown(index=False, floatfmt=".6f"), "",
        "### E2 · ejecuciones con fallo", "",
        f"Se incluyen las {len(faults)} ejecuciones con fallo presentes en `runs/e2_*`, "
        "clasificadas por el tipo y la severidad de su manifiesto. Cada cuota usa la suma "
        f"de los recuentos del grupo. Hay {len(fault_scenarios)} combinaciones distintas de "
        "semilla y configuración del fallo. Las repeticiones cuentan como ejecuciones.",
        "", fault_table, "",
        "E1 y E2 usan semillas de validación. Se aplicaron los parámetros fijados en el spec.", ""]
    path = out / "f4.md"
    path.write_text("\n".join(text), encoding="utf-8")
    return path


if __name__ == "__main__":
    print(write_report())
