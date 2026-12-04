"""Analisa os CSVs validados do comando de reprodução do Lab05."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy import stats

from lab05.analysis import compare, holm
from lab05.collect import validate_csv
from lab05.pilot import ROOT
from lab05.plots import fig_f1, fig_f2, fig_f3, fig_f4, fig_f5, plt
from lab05.validation import order_effects

BOOTSTRAP_SEED = 42


def cell(rows, mode, metric):
    return np.array([float(row[metric]) for row in rows if row["journal_mode"] == mode])


def describe(values):
    return {
        "n": len(values), "mean": float(values.mean()), "sd": float(values.std(ddof=1)),
        "median": float(np.median(values)), "quartiles": np.quantile(values, [0.25, 0.75]).tolist(),
    }


def median_ratio(wal, delete):
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    a = np.median(rng.choice(wal, size=(10_000, len(wal))), axis=1)
    b = np.median(rng.choice(delete, size=(10_000, len(delete))), axis=1)
    return {
        "median_ratio": float(np.median(wal) / np.median(delete)),
        "ratio_ci95": np.quantile(a / b, [0.025, 0.975]).tolist(),
    }


def analyze_condition(rows, test):
    summaries = {}
    for metric in ("ops_per_second", "p50_ms", "p95_ms", "p99_ms", "max_ms"):
        wal, delete = (cell(rows, mode, metric) for mode in ("wal", "delete"))
        summaries[metric] = {"wal": describe(wal), "delete": describe(delete)}
        if metric != "ops_per_second":
            summaries[metric].update(median_ratio(wal, delete))
            # Teste exploratório (#78): fora das famílias principal e de sensibilidade.
            summaries[metric]["exploratory_mann_whitney_p"] = float(
                stats.mannwhitneyu(wal, delete, alternative="two-sided").pvalue
            )
            continue
        result = compare(wal, delete, seed=BOOTSTRAP_SEED)
        log_ratios = np.log(wal / delete)
        result.update(
            primary_test=test,
            wilcoxon_by_round_p=float(stats.wilcoxon(log_ratios).pvalue) if np.any(log_ratios) else 1.0,
        )
        summaries[metric]["comparison"] = result
    return summaries


LATENCY_METRICS = ("p50_ms", "p95_ms", "p99_ms", "max_ms")


def exploratory_latency(results):
    """Holm exploratório das latências, uma família por condição (p50, p95, p99 e máximo)."""
    return {
        key: holm({metric: metrics[metric]["exploratory_mann_whitney_p"] for metric in LATENCY_METRICS})
        for key, metrics in results.items()
    }


def load(path, environment, key):
    validate_csv(path, rounds=environment["analysis_rounds"], **environment["parameters"][key])
    with path.open(newline="", encoding="utf-8") as stream:
        return [
            {**row, "round": int(row["round"]), "ops_per_second": float(row["ops_per_second"]),
             "p95_ms": float(row["p95_ms"])}
            for row in csv.DictReader(stream)
        ]


def analyze(directory):
    env = json.loads((directory / "environment.json").read_text(encoding="utf-8"))
    primary = load(directory / "collection.csv", env, "primary")
    sensitivity = load(directory / "sensitivity.csv", env, "sensitivity")
    definitions = {
        "write_throughput": (primary, "write", "welch_p"),
        "read_throughput": (primary, "read", "mann_whitney_p"),
        "read_single_transaction": (sensitivity, "read", "mann_whitney_p"),
    }
    if env["fullfsync_sensitivity"]:
        definitions["write_fullfsync"] = (sensitivity, "write", "mann_whitney_p")
    grouped = {
        key: [row for row in rows if row["workload"] == workload]
        for key, (rows, workload, _) in definitions.items()
    }
    results = {key: analyze_condition(rows, definitions[key][2]) for key, rows in grouped.items()}
    p_values = {}
    for key, metrics in results.items():
        result = metrics["ops_per_second"]["comparison"]
        p_values[key] = result[result["primary_test"]]
    correction = {
        "primary": holm({key: p_values[key] for key in ("write_throughput", "read_throughput")}),
        "sensitivity": holm({key: p for key, p in p_values.items() if key not in
                             ("write_throughput", "read_throughput")}),
        "exploratory_latency": exploratory_latency(results),
    }
    analysis = {
        "profile": env["profile"], "bootstrap_seed": BOOTSTRAP_SEED, "conditions": results,
        "holm": correction, "order_effects": order_effects(primary),
    }
    (directory / "analysis.json").write_text(
        json.dumps(analysis, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8",
    )

    conditions = {
        key: {mode: cell(rows, mode, "ops_per_second") for mode in ("wal", "delete")}
        for key, rows in grouped.items()
    }
    label = {"macos": "macOS", "local": "coleta local", "demo": "demonstração"}[env["profile"]]
    power = json.loads((ROOT / "lab05" / "data" / "power.json").read_text(encoding="utf-8"))
    figures = {
        "f1_vazao.png": fig_f1(primary, label=label),
        "f2_ecdf_p95.png": fig_f2(primary, label=label),
        "f3_razao.png": fig_f3(conditions, label=f"{label}, n = {env['analysis_rounds']}"),
        "f4_poder.png": fig_f4(power),
        "f5_deriva.png": fig_f5(primary, label=label),
    }
    for name, fig in figures.items():
        try:
            fig.savefig(directory / name, dpi=150)
        finally:
            plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    analyze(parser.parse_args().directory)


if __name__ == "__main__":
    main()
