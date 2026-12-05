"""H5 validation report assembled from the canonical batch populations and the E5 witness."""

import json
from pathlib import Path

from experiments.kpis import wilson
from experiments.report import evaluate, load_kpi_config


def number(value):
    return "—" if value is None else f"{value:.5g}"


def kpi_row(key, experiment, result, targets, missing=""):
    target = targets[key]
    goal = (f"{target.target:g} ± {target.tolerance:g}" if target.op == "within"
            else f"{target.op} {target.target:g}")
    ci = result["ci"]
    interval = "—" if ci is None else f"[{number(ci[0])}, {number(ci[1])}]"
    status = evaluate({key: result}, targets)[key].status
    if missing or status == "N/A":
        status = "not measured — " + (missing or "no eligible observations")
    label = target.name.replace("|", r"\|")
    return (f"| {key} | {experiment} · {label} | {number(result['value'])} | {interval} | "
            f"{result['n']} | {goal} {target.unit} | {status} |")


def distinct_state_summary(scenarios):
    """Describe K9 successes once per complete CorridorState at the alert watermark."""
    distinct = {row["state_sha256"]: row for row in scenarios}
    wins = sum((row["outcomes"]["best"]["damping_ci95"] or [0])[0] > 0
               for row in distinct.values())
    n = len(distinct)
    lo, hi = wilson(wins, n, load_kpi_config().params.confidence)
    return (f"| K9 (informative) | E3 · Rank-one damping by distinct corridor state "
            f"| {wins}/{n} | Wilson [{number(lo)}, {number(hi)}] | {n} | — | — |")


def write_h5(out: Path, root: Path, meta, targets, batch, e3):
    path = root / "e5/results.json"
    e5 = json.loads(path.read_text()) if path.exists() else {}
    blank = {"value": None, "ci": None, "n": 0}
    reason = "" if e5 else "runs/e5/results.json absent; run make it-resilience"
    results = {**batch, **{k: e3[k] for k in ("K9", "K10")}}
    lines = [f"# H5 validation — {'SMOKE' if meta['smoke'] else 'full'}", "",
             f"Batch seeds: {meta['seeds']}. Git: {meta['git']}.",
             "", "| KPI | Experiment and measure | Value | 95% CI | n | Target | Verdict |",
             "|---|---|---:|---|---:|---|---|"]
    for i in range(1, 18):
        k = f"K{i}"
        if k in results:
            lines.append(kpi_row(k, "/".join(targets[k].experiments), results[k], targets))
        if k == "K9" and e3["scenarios"]:
            lines.append(distinct_state_summary(e3["scenarios"]))
        if k in {"K1", "K11", "K15", "K16"}:
            lines.append(kpi_row(k, "E5", e5.get(k, blank), targets, reason))
    lines += ["", "K16 is a census of the published IDs in one outage. A sampling interval "
              "does not apply. K11 counts a verification of either recovery status.",
              "", "## E3 population", "",
              "| Fault | Severity | Seeds screened | Screened | Opened | Final n | Seeds used |",
              "|---|---|---|---:|---:|---:|---|"]
    for r in e3["population"]:
        lines.append(f"| {r['kind']} | {r['severity']} | {r['first']}–{r['last']} | "
                     f"{r['last']-r['first']+1} | {len(r['opened'])} | {r['n']} | "
                     + ", ".join(map(str, r["opened"])) + " |")
    lines += ["", "## E3 paired outcomes", "",
              "Each row uses the same replication seeds in all three policies. A is mean "
              "excess passenger wait in pax·min. The interval for D resamples the paired "
              "replications. K9 counts positive rank-one D with a lower limit above zero.",
              "", "| Fault | Severity | Seed | R | Rank 1 | A best | D best [95% CI] | "
              "Rule | A rule | D rule [95% CI] | A no action | Runtime (s) |",
              "|---|---|---:|---:|---|---:|---|---|---:|---|---:|---:|"]
    for r in e3["scenarios"]:
        row = [r["kind"], r["severity"], str(r["seed"]), str(r["replications"])]
        for label in ("best", "fallback"):
            c = r["outcomes"][label]
            ci = c["damping_ci95"]
            d = ("undefined" if ci is None else
                 f"{number(c['damping_mean'])} [{number(ci[0])}, {number(ci[1])}]")
            row += [c["params"].get("stop_id", c["action"]), number(c["ewt_acc_mean_pax_min"]), d]
        row += [number(r["outcomes"]["no_action"]["ewt_acc_mean_pax_min"]), number(r["runtime_s"])]
        lines.append("| " + " | ".join(row) + " |")
    if not meta["smoke"]:
        lines += ["", "In the reviewed E3 run, breakdown seeds 3210 and 3212 open alerts at 08:30 "
                  "Madrid time, "
                  "while the 1800 s medium breakdown is still active. Within each seed, medium "
                  "and high severity give the same corridor state, A, D and paired interval. "
                  "The ActionPlanner sees the disturbance through bus positions. Its input has "
                  "no fault type or remaining duration. For seed 3223 the alert opens at 08:45, "
                  "after the medium breakdown has ended, and the states and results differ."]
    lines += ["", "## E5 outage", ""]
    if e5:
        lines += [f"Seed {e5['seed']}, matched alert `{e5['alert_id']}`. Kafka stop at event "
                  f"{e5['outage_event']}; {e5['kafka_down_s']:.1f} s from stop confirmation to "
                  f"restart. FogStore bands {e5['bands_at_stop']} → {e5['bands_before_start']}. "
                  f"Matched fallback messages during outage: {e5['fallback_during_cut']}.", "",
                  f"Outbox {e5['outbox_depth']}; producer_restarts {e5['producer_restarts']}. "
                  f"MQTT {e5['mqtt_ids']} distinct IDs, Kafka {e5['kafka_ids']} distinct IDs "
                  f"and {e5['duplicates']} duplicate records. Ingested {e5['received']} of "
                  f"{e5['emitted']} emitted estimates.", "",
                  f"Verified {e5['verified']} decisions; {e5['censored']} censored of "
                  f"{e5['decisions']} total. HTTP outcomes: {e5['http']}; "
                  f"{e5['http_failures']} failures. K15 measures elapsed time from the scheduled "
                  "release of every request, including unsuccessful requests."]
    else:
        lines.append(reason)
    lines += ["", "## Interpretation", "",
              "K9 is conditional on detection. Holds also regularised headways in the clean "
              "WP8 controls. The same simulator generates the world and evaluates candidates. "
              "The ten dispatch-delay scenarios and the smaller breakdown population do not "
              "estimate the effect across all faults." if not meta["smoke"] else
              "Smoke uses reduced populations and replications.", "",
              "F11 uses complete bands starting at or after the decision. Observed recovery time "
              "therefore has a floor at the next band boundary. K10 and K15 describe this host. "
              "K15's request-level interval describes one load run.", ""]
    destination = out / "h5.md"
    destination.write_text("\n".join(lines))
    return destination
