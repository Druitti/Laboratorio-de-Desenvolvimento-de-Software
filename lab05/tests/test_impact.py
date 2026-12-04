import json
import math

from lab05.impact import (
    ACCESS_DATE, DEVICE_GROUPS, OPERATIONS_PER_DAY, PUBLIC_NUMBERS, hours_per_day, per_operation, render,
    saving_per_operation,
)
from lab05.pilot import ROOT

WINDOWS = ROOT / "lab05" / "data" / "s02-windows"
MACOS = ROOT / "lab05" / "data" / "s02-macos"


def test_saving_is_the_difference_between_delete_and_wal_time():
    comparison = {"geometric_ratio": 4.0, "ratio_ci95": [3.0, 5.0]}
    result = saving_per_operation(comparison, delete_mean_ops=100.0)
    assert math.isclose(result["t_delete_s"], 0.01)
    assert math.isclose(result["t_wal_s"], 0.0025)
    assert math.isclose(result["saving_s"], 0.0075)
    assert result["saving_low_s"] < result["saving_s"] < result["saving_high_s"]


def test_hours_per_day_scales_linearly():
    assert math.isclose(hours_per_day(0.0036, 1000, 1e6), 1000.0)
    assert math.isclose(hours_per_day(0.002, 500, 2e6), 2 * hours_per_day(0.002, 500, 1e6))


def test_versioned_analysis_gives_the_documented_savings_and_sources():
    analysis = json.loads((WINDOWS / "analysis.json").read_text(encoding="utf-8"))
    savings = per_operation(analysis)
    assert math.isclose(savings["write_throughput"]["saving_s"] * 1e3, 2.41, abs_tol=0.01)
    assert math.isclose(savings["read_throughput"]["saving_s"] * 1e6, 38.0, abs_tol=0.5)
    text = render(analysis)
    assert ACCESS_DATE in text
    assert all(url in text for _, _, url in PUBLIC_NUMBERS.values())
    assert text.count("### ") == 4  # ganho medido, dois cenários e números públicos
    assert "write_fullfsync" not in savings  # a escrita durável só existe na coleta do macOS
    assert set(OPERATIONS_PER_DAY) >= {"write_throughput", "read_throughput"} and DEVICE_GROUPS


def test_macos_analysis_adds_the_durable_write_and_the_documented_savings():
    analysis = json.loads((MACOS / "analysis.json").read_text(encoding="utf-8"))
    savings = per_operation(analysis)
    assert math.isclose(savings["write_throughput"]["saving_s"] * 1e3, 0.136, abs_tol=0.002)
    assert math.isclose(savings["write_fullfsync"]["saving_s"] * 1e3, 8.6, abs_tol=0.1)
    assert math.isclose(savings["read_throughput"]["saving_s"] * 1e6, 2.2, abs_tol=0.1)
    text = render(analysis)
    assert text.count("### ") == 5  # ganho medido, três cenários e números públicos
    assert "F_FULLFSYNC" in text
