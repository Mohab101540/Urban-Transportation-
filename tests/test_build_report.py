"""Checks on the report. Run with: python -m pytest"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from build_report import SOURCE, check_links  # noqa: E402


def test_every_picture_and_file_in_the_report_exists():
    text = SOURCE.read_text("utf-8")
    assert re.search(r"!\[", text)
    check_links(text)


def test_a_missing_picture_stops_the_build():
    with pytest.raises(SystemExit):
        check_links("![Chart](../outputs/eda/no_such_chart.png)")


def test_every_source_in_the_text_is_in_the_references():
    text, references = SOURCE.read_text("utf-8").split("# 12. References")
    full = {"MTA": "Metropolitan Transportation Authority", "NYC DOT": "New York City Department of Transportation"}
    cited = {(name.strip(), year) for group in re.findall(r"\(([^()]*(?:20\d\d|n\.d\.[^()]*))\)", text)
             for name, year in re.findall(r"([^;]+), (20\d\d|n\.d\.(?:-[a-e])?)", group)}
    assert len(cited) == 11
    for name, year in cited:
        assert re.search(rf"^- {re.escape(full.get(name, name))}\. \({re.escape(year)}[,)]", references, re.M), (name, year)
