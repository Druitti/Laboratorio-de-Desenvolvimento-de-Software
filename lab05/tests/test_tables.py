import json

import numpy as np

from lab05.pilot import ROOT
from lab05.report import LATENCY_METRICS, analyze_condition, exploratory_latency
from lab05.tables import num, pvalue, render

WINDOWS = ROOT / "lab05" / "data" / "s02-windows"


def _rows(seed=0, shift=1.0, n=30):
    """Linhas sintéticas: DELETE ao redor de 1; WAL multiplicado por ``shift`` na vazão e latências."""
    rng = np.random.default_rng(seed)
    rows = []
    for mode, factor in (("delete", 1.0), ("wal", shift)):
        for _ in range(n):
            noise = rng.lognormal(0, 0.05)
            rows.append({
                "journal_mode": mode, "ops_per_second": 100 * factor * noise,
                "p50_ms": 1 / factor * noise, "p95_ms": 2 / factor * noise,
                "p99_ms": 3 / factor * noise, "max_ms": 4 / factor * noise,
            })
    return rows


def test_latency_family_is_exploratory_and_corrected_by_holm():
    results = {"carga": analyze_condition(_rows(shift=2.0), "mann_whitney_p")}
    family = exploratory_latency(results)["carga"]
    assert set(family) == set(LATENCY_METRICS)
    assert all(item["reject"] and item["p_adjusted"] >= item["p"] for item in family.values())
    for metric in LATENCY_METRICS:
        assert "exploratory_mann_whitney_p" in results["carga"][metric]


def test_latency_family_does_not_reject_without_effect():
    results = {"carga": analyze_condition(_rows(seed=3, shift=1.0), "mann_whitney_p")}
    assert not any(item["reject"] for item in exploratory_latency(results)["carga"].values())


def test_number_formatting_uses_decimal_comma_and_thousands_dot():
    assert num(3.8390301) == "3,84"
    assert num(268660.475) == "268.660"
    assert pvalue(0.4031) == "0,40"
    assert pvalue(2.5621e-34) == "2,6 × 10^-34"


def test_tables_reproduce_the_versioned_analysis():
    analysis = json.loads((WINDOWS / "analysis.json").read_text(encoding="utf-8"))
    text = render(analysis)
    for expected in ("3,84× (3,76 a 3,91)", "11,2× (11,1 a 11,4)", "0,991× (0,968 a 1,01)",
                     "Holm exploratório", "ρ com o número da rodada"):
        assert expected in text
    assert text.count("\n### ") == 4
