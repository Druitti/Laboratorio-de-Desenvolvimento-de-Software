"""Coleta, validação e análise reproduzíveis do Lab05 (#77 e #82)."""

import argparse
import csv
import itertools
import json
import os
import platform
import sqlite3
import statistics
import tempfile
from pathlib import Path

import numpy as np
import scipy

from lab05.collect import validate_csv
from lab05.pilot import COLUMNS, JOURNAL_MODES, PAGE_SIZE, WORKLOADS, environment, iter_runs
from lab05.power import DESIGN_RATIO, run_power


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def group(rows, workload, metric="ops_per_second"):
    return {
        mode: [float(row[metric]) for row in rows
               if row["journal_mode"] == mode and row["workload"] == workload]
        for mode in JOURNAL_MODES
    }


def reestimate(primary, sensitivity):
    cells = {
        "write_throughput": group(primary, "write"),
        "read_throughput": group(primary, "read"),
        "read_single_transaction": group(sensitivity, "read"),
    }
    # Centragem separada em log, sem calcular a diferença entre WAL e DELETE.
    for cell in cells.values():
        for mode, values in cell.items():
            logs = np.log(values)
            cell[mode] = np.exp(logs - np.median(logs)).tolist()
    report = run_power(
        cells, metrics=cells, scenarios=("contaminada",),
        sample_sizes=(100, 150, 200, 250, 300), ratios=(1.0, DESIGN_RATIO),
    )
    needed = report["decision"]["analysis_n"]
    cases = {
        key: value["scenarios"]["contaminada"]["n_for_target_power"]
        for key, value in report["metrics"].items()
    }
    # O plano aceita MW sozinho para a sensibilidade de leitura. Para as
    # hipóteses principais, falta de poder de qualquer teste exige o teto.
    unresolved = any(
        n is None for key in ("write_throughput", "read_throughput") for n in cases[key].values()
    )
    capped = needed is None or unresolved
    return {
        "pilot_rounds": 30, "seed": report["seed"], "repetitions": report["repetitions"],
        "grid": report["sample_sizes"], "n_by_test": cases,
        "cap_reached_without_target": capped, "target": 300 if capped else needed,
    }


def record(staging, filename, rows, parameters):
    path = staging / filename
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return validate_csv(path, **parameters)


def collect(staging, args):
    demo = args.profile == "demo"
    official = args.profile == "macos"
    primary = {
        "seed": args.seed, "workloads": WORKLOADS,
        "write_transactions": 20 if demo else 1000,
        "read_rows": 100 if demo else 10_000, "read_queries": 100 if demo else 20_000,
    }
    sensitivity = {
        **primary, "seed": args.seed + 2, "workloads": WORKLOADS if official else ("read",),
        "write_transactions": 20 if demo else 500,
    }
    limit, warmups = (5 if demo else 300), 2
    metadata = environment(args.seed, {"primary": primary, "sensitivity": sensitivity})
    metadata.update(
        profile=args.profile, logical_cpus=os.cpu_count(), storage=args.storage, notes=args.notes,
        temp_dir="Mesmo volume da saída", warmup_rounds=warmups,
        warmup_seeds={"primary": args.seed + 1, "sensitivity": args.seed + 3},
        fullfsync_sensitivity=official,
        software={"numpy": np.__version__, "scipy": scipy.__version__},
        discard_policy="Nenhum descarte por valor. Qualquer falha invalida a coleta inteira.",
    )
    metadata["pragmas"].update(page_size=PAGE_SIZE, fullfsync=0, journal_mode=JOURNAL_MODES)
    configurations = (
        (primary, {}),
        (sensitivity, {"single_transaction": True, "fullfsync": official}),
    )
    streams = []
    counts = []
    for parameters, options in configurations:
        warmup = list(iter_runs(rounds=warmups, base_dir=staging, **options,
                                **{**parameters, "seed": parameters["seed"] + 1}))
        counts.append(len(warmup))
        streams.append(iter_runs(rounds=limit, base_dir=staging, **options, **parameters))
    first = 5 if demo else 30
    print(f"Aquecimento concluído; coletando {first} rodadas iniciais.", flush=True)
    batch = [list(itertools.islice(stream, first * len(JOURNAL_MODES) * len(parameters["workloads"])))
             for stream, (parameters, _) in zip(streams, configurations)]
    if not demo:
        print("Reestimando o tamanho amostral com as 30 primeiras rodadas.", flush=True)
    decision = {"target": first} if demo else reestimate(*batch)
    target = decision["target"]
    print(f"Meta: {target} rodadas analisáveis por condição.", flush=True)
    metadata.update(reestimation=decision, analysis_rounds=target,
                    discarded={"warmup_primary": counts[0], "warmup_sensitivity": counts[1], "invalid": 0})
    for filename, rows, stream, (parameters, _) in zip(
        ("collection.csv", "sensitivity.csv"), batch, streams, configurations,
    ):
        remaining = (target - first) * len(JOURNAL_MODES) * len(parameters["workloads"])
        rows.extend(itertools.islice(stream, remaining))
        print(f"{filename}: {record(staging, filename, rows, {**parameters, 'rounds': target})} execuções validadas",
              flush=True)
    save_json(staging / "environment.json", metadata)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--profile", choices=("macos", "local", "demo"), default="macos")
    parser.add_argument("--seed", type=int, default=5)
    parser.add_argument("--storage", required=True)
    parser.add_argument("--notes", required=True)
    args = parser.parse_args(argv)
    if args.profile == "macos" and (
        platform.system() != "Darwin" or platform.machine() != "arm64" or sqlite3.sqlite_version != "3.54.1"
    ):
        parser.error("O perfil macos exige macOS arm64 e SQLite 3.54.1. Confira também Apple M5 e SSD/APFS.")
    output = args.output_dir.resolve()
    if output.exists():
        parser.error(f"O diretório de saída já existe: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=output.parent) as temp:
            staging = Path(temp) / "results"
            staging.mkdir()
            collect(staging, args)
            from lab05.report import analyze
            analyze(staging)
            staging.rename(output)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        parser.exit(1, f"Falha na reprodução: {exc}\n")
    print(f"Coleta e análise concluídas em {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
