"""Estimativa de impacto do Lab05 (#80): do ganho medido por operação ao tempo agregado por dia.

O ganho por operação vem de ``analysis.json`` (medido). O número de dispositivos que ainda usam
o modo DELETE e o número de confirmações por dispositivo por dia **não são medidos**: são
premissas declaradas, e a saída é uma tabela de cenários, não uma previsão.

    python -m lab05.impact lab05/data/s02-macos     # ambiente da proposta
    python -m lab05.impact lab05/data/s02-windows   # replicação
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from lab05.tables import num

ACCESS_DATE = "03/12/2026"

# Números públicos, com fonte e data de acesso (ver docs/lab05/impacto.md).
PUBLIC_NUMBERS = {
    "bancos_sqlite": (1e12, "mais de 1 trilhão de bancos SQLite em uso (estimativa dos mantenedores)",
                      "https://www.sqlite.org/mostdeployed.html"),
    "smartphones": (4.0e9, "mais de 4,0 bilhões de smartphones em uso, base da estimativa acima",
                    "https://www.sqlite.org/mostdeployed.html"),
    "apple": (2.5e9, "mais de 2,5 bilhões de dispositivos Apple ativos (29/01/2026)",
              "https://www.macrumors.com/2026/01/29/apple-2-5-billion-active-devices/"),
    "android": (3.0e9, "mais de 3 bilhões de dispositivos Android ativos (Google I/O, 18/05/2021)",
                "https://9to5google.com/2021/05/18/android-now-powers-over-3-billion-devices/"),
}

# Premissas (hipotéticas). Cada linha é um cenário de operações por dispositivo por dia: confirmações
# (commits) para a escrita e consultas para a leitura, que são muito mais frequentes.
OPERATIONS_PER_DAY = {
    "write_throughput": {"baixo": 100, "médio": 1_000, "alto": 10_000},
    "read_throughput": {"baixo": 1_000, "médio": 10_000, "alto": 100_000},
    "write_fullfsync": {"baixo": 100, "médio": 1_000, "alto": 10_000},
}
# Colunas: dispositivos que ainda usam journal DELETE.
DEVICE_GROUPS = {
    "1 milhão": 1e6,
    "1% dos dispositivos Apple": 0.01 * PUBLIC_NUMBERS["apple"][0],
}
# Não há grupo Android: o ganho por operação foi medido em Mac e Windows, e não vale para aparelhos Android.

# condição do analysis.json → rótulo da operação. A escrita durável só existe na coleta do macOS
# (perfil com ``fullfsync=1``); nas demais pastas a operação é omitida.
OPERATIONS = {
    "write_throughput": "confirmação de escrita (1 INSERT por transação)",
    "write_fullfsync": "confirmação de escrita durável (F_FULLFSYNC)",
    "read_throughput": "consulta com sua própria transação",
}


def saving_per_operation(comparison: dict, delete_mean_ops: float) -> dict:
    """Segundos economizados por operação: t_DELETE × (1 − 1/razão), para a razão e o IC de 95%."""
    t_delete = 1.0 / delete_mean_ops
    ratio = comparison["geometric_ratio"]
    low, high = comparison["ratio_ci95"]
    return {
        "t_delete_s": t_delete,
        "t_wal_s": t_delete / ratio,
        "ratio": ratio,
        "saving_s": t_delete * (1 - 1 / ratio),
        "saving_low_s": t_delete * (1 - 1 / low),
        "saving_high_s": t_delete * (1 - 1 / high),
    }


def per_operation(analysis: dict) -> dict:
    result = {}
    for key in OPERATIONS:
        if key not in analysis["conditions"]:
            continue
        metric = analysis["conditions"][key]["ops_per_second"]
        result[key] = saving_per_operation(metric["comparison"], metric["delete"]["mean"])
    return result


def hours_per_day(saving_s: float, operations_per_device: float, devices: float) -> float:
    return saving_s * operations_per_device * devices / 3600.0


def scenario_table(saving_s: float, low_s: float, high_s: float, scenarios: dict[str, int]) -> str:
    header = ["Cenário (operações por dispositivo por dia)", "Por dispositivo (s/dia)", *DEVICE_GROUPS]
    lines = [header, ["---"] * len(header)]
    for name, commits in scenarios.items():
        cells = [f"{name} ({commits:,})".replace(",", "."), num(saving_s * commits, 2)]
        for devices in DEVICE_GROUPS.values():
            mid = hours_per_day(saving_s, commits, devices)
            span = (hours_per_day(low_s, commits, devices), hours_per_day(high_s, commits, devices))
            cells.append(f"{num(mid, 2)} h (IC {num(span[0], 2)} a {num(span[1], 2)})")
        lines.append(cells)
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def render(analysis: dict) -> str:
    sections = []
    savings = per_operation(analysis)
    rows = [["Operação", "DELETE (ms)", "WAL (ms)", "Razão", "Economia por operação (ms)"],
            ["---"] * 5]
    for key, s in savings.items():
        label = OPERATIONS[key]
        rows.append([
            label, num(s["t_delete_s"] * 1e3), num(s["t_wal_s"] * 1e3), f"{num(s['ratio'])}×",
            f"{num(s['saving_s'] * 1e3)} ({num(s['saving_low_s'] * 1e3)} a {num(s['saving_high_s'] * 1e3)})",
        ])
    sections.append(("Ganho por operação (medido)", "\n".join("| " + " | ".join(r) + " |" for r in rows)))
    for key, s in savings.items():
        label = OPERATIONS[key]
        sections.append((
            f"Cenários: {label} (horas de espera economizadas por dia)",
            scenario_table(s["saving_s"], s["saving_low_s"], s["saving_high_s"], OPERATIONS_PER_DAY[key]),
        ))
    public = [["Número público", "Valor", "Fonte (acesso em " + ACCESS_DATE + ")"], ["---"] * 3]
    for text_value, text, url in PUBLIC_NUMBERS.values():
        public.append([num(text_value, 2), text, url])
    sections.append(("Números públicos usados", "\n".join("| " + " | ".join(r) + " |" for r in public)))
    return "\n\n".join(f"### {title}\n\n{body}" for title, body in sections) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    analysis = json.loads((args.directory / "analysis.json").read_text(encoding="utf-8"))
    print(render(analysis), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
