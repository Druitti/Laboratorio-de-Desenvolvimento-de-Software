"""Tabelas em Markdown da análise do Lab05 (#78), geradas a partir de ``analysis.json``.

Evita transcrever números à mão para o documento: ``python -m lab05.tables <pasta>`` imprime
as tabelas da pasta de dados (por exemplo ``lab05/data/s02-windows``) com vírgula decimal.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

CONDITIONS = {
    "write_throughput": ("Escrita (transações/s)", "transações/s"),
    "write_fullfsync": ("Escrita com F_FULLFSYNC (transações/s)", "transações/s"),
    "read_throughput": ("Leitura, 1 transação por consulta (consultas/s)", "consultas/s"),
    "read_single_transaction": ("Leitura, transação única (consultas/s)", "consultas/s"),
}
TEST_NAMES = {"welch_p": "Welch (log)", "mann_whitney_p": "Mann–Whitney"}
LATENCIES = {"p50_ms": "p50", "p95_ms": "p95", "p99_ms": "p99", "max_ms": "máximo"}


def num(value: float, digits: int = 3) -> str:
    """Número com ``digits`` algarismos significativos e vírgula decimal."""
    if value == 0:
        return "0"
    if abs(value) >= 1000:
        text = f"{value:,.0f}".replace(",", ".")
    else:
        decimals = max(0, digits - 1 - math.floor(math.log10(abs(value))))
        text = f"{value:.{decimals}f}".replace(".", ",")
    return text


def pvalue(value: float) -> str:
    if value >= 0.001:
        return num(value, 2)
    mantissa, exponent = f"{value:.1e}".split("e")
    return f"{mantissa.replace('.', ',')} × 10^{int(exponent)}"


def _rows(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def descriptive_table(analysis: dict) -> str:
    rows = []
    for key, (name, _) in CONDITIONS.items():
        if key not in analysis["conditions"]:
            continue
        metric = analysis["conditions"][key]["ops_per_second"]
        for mode in ("delete", "wal"):
            cell = metric[mode]
            rows.append([
                name, mode.upper(), str(cell["n"]), num(cell["mean"]), num(cell["sd"]),
                num(cell["median"]), f"{num(cell['quartiles'][0])} a {num(cell['quartiles'][1])}",
            ])
    return _rows(["Condição", "Modo", "n", "Média", "DP", "Mediana", "Q1 a Q3"], rows)


def throughput_tests_table(analysis: dict) -> str:
    holm = {**analysis["holm"]["primary"], **analysis["holm"]["sensitivity"]}
    rows = []
    for key, (name, _) in CONDITIONS.items():
        if key not in analysis["conditions"]:
            continue
        result = analysis["conditions"][key]["ops_per_second"]["comparison"]
        family = "principal" if key in analysis["holm"]["primary"] else "sensibilidade"
        adjusted = holm[key]
        rows.append([
            name, f"{num(result['geometric_ratio'], 3)}× ({num(result['ratio_ci95'][0], 3)} a "
            f"{num(result['ratio_ci95'][1], 3)})",
            TEST_NAMES[result["primary_test"]], pvalue(result["welch_p"]), pvalue(result["mann_whitney_p"]),
            f"{pvalue(adjusted['p_adjusted'])} ({family})", "sim" if adjusted["reject"] else "não",
            num(result["hedges_g_log"], 3), num(result["probability_of_superiority"], 3),
            pvalue(result["wilcoxon_by_round_p"]),
        ])
    header = ["Condição", "Razão WAL/DELETE (IC 95%)", "Teste primário", "p Welch (log)", "p Mann–Whitney",
              "p ajustado Holm (família)", "Rejeita H0", "g de Hedges", "P(WAL > DELETE)", "p Wilcoxon por rodada"]
    return _rows(header, rows)


def normality_table(analysis: dict) -> str:
    rows = []
    for key, (name, _) in CONDITIONS.items():
        if key not in analysis["conditions"]:
            continue
        shapiro = analysis["conditions"][key]["ops_per_second"]["comparison"]["shapiro_p_log"]
        rows.append([name, pvalue(shapiro["delete"]), pvalue(shapiro["wal"])])
    return _rows(["Condição", "p Shapiro–Wilk DELETE (log)", "p Shapiro–Wilk WAL (log)"], rows)


def latency_table(analysis: dict) -> str:
    rows = []
    for key, (name, _) in CONDITIONS.items():
        if key not in analysis["conditions"]:
            continue
        name = name.split(" (")[0]
        family = analysis["holm"]["exploratory_latency"][key]
        for metric, label in LATENCIES.items():
            cell = analysis["conditions"][key][metric]
            adjusted = family[metric]
            rows.append([
                name, label, num(cell["delete"]["median"]), num(cell["wal"]["median"]),
                f"{num(cell['median_ratio'])}× ({num(cell['ratio_ci95'][0])} a {num(cell['ratio_ci95'][1])})",
                pvalue(adjusted["p_adjusted"]), "sim" if adjusted["reject"] else "não",
            ])
    header = ["Condição", "Latência", "Mediana DELETE (ms)", "Mediana WAL (ms)",
              "Razão das medianas WAL/DELETE (IC 95%)", "p ajustado (Holm exploratório)", "Rejeita H0"]
    return _rows(header, rows)


def order_table(analysis: dict) -> str:
    rows = [
        [
            "Escrita" if row["workload"] == "write" else "Leitura", row["journal_mode"].upper(),
            str(row["runs"]), num(row["rho_position"], 2), num(row["rho_round"], 2),
        ]
        for row in analysis["order_effects"]
    ]
    return _rows(["Carga", "Modo", "Execuções", "ρ com a posição na rodada", "ρ com o número da rodada"], rows)


def render(analysis: dict) -> str:
    sections = [
        ("Estatística descritiva da vazão", descriptive_table(analysis)),
        ("Testes e tamanho do efeito da vazão", throughput_tests_table(analysis)),
        ("Normalidade da vazão em log", normality_table(analysis)),
        ("Latências (testes exploratórios)", latency_table(analysis)),
        ("Efeitos de ordem (Spearman)", order_table(analysis)),
    ]
    return "\n\n".join(f"### {title}\n\n{table}" for title, table in sections) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    analysis = json.loads((args.directory / "analysis.json").read_text(encoding="utf-8"))
    print(render(analysis), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
