import csv
import json

from lab05.report import analyze
from lab05.reproduce import main


def test_demo_reproduces_protocol_and_reanalyzes_saved_csv(tmp_path):
    outputs = [tmp_path / "first", tmp_path / "second"]
    designs = []
    for output in outputs:
        assert main([
            "--profile", "demo", "--output-dir", str(output),
            "--storage", "temporário", "--notes", "teste",
        ]) == 0
        metadata = json.loads((output / "environment.json").read_text(encoding="utf-8"))
        assert metadata["discarded"] == {"warmup_primary": 8, "warmup_sensitivity": 4, "invalid": 0}
        assert metadata["analysis_rounds"] == 5
        assert metadata["fullfsync_sensitivity"] is False
        design = []
        for name, expected_rows in (("collection.csv", 20), ("sensitivity.csv", 10)):
            with (output / name).open(newline="", encoding="utf-8") as stream:
                rows = list(csv.reader(stream))[1:]
            assert len(rows) == expected_rows
            design.extend(row[:6] for row in rows)
        designs.append(design)

    assert designs[0] == designs[1]
    first = outputs[0]
    baseline = (first / "analysis.json").read_bytes()
    analyze(first)
    assert (first / "analysis.json").read_bytes() == baseline
    assert len(list(first.glob("f*.png"))) == 5
