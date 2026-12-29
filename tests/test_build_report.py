"""Checks that report files are joined correctly. Run with: python -m pytest"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from build_report import cover_options, join  # noqa: E402

BUS = ("10_cleaning_1_bus.md", 1, "# 10. Cleaning\n\n## 10.1 Bus\n\nBus text.\n\n"
       "## Sources cited in this section\n\n- Zeta. (2023).\n- Alpha. (2023).\n")
SUBWAY = ("10_cleaning_3_subway.md", 3, "# 10. Cleaning\n\n## 10.3 Subway\n\nSubway text.\n\n"
          "```python\n# 11. a comment, not a heading\n```\n\n"
          "## Sources cited in this section\n\n- Alpha. (2023).\n")


def test_parts_become_one_section_with_one_title():
    sections, _ = join([BUS, SUBWAY])
    assert sections[10].count("# 10. Cleaning") == 1
    assert sections[10].index("Bus text.") < sections[10].index("Subway text.")
    assert "# 11. a comment" in sections[10] and 11 not in sections


def test_sources_are_collected_once_in_order():
    sections, _ = join([BUS, SUBWAY])
    assert sections[24] == "# 24. References\n\n- Alpha. (2023).\n- Zeta. (2023)."
    assert "Sources cited" not in sections[10]


def test_missing_parts_are_named():
    _, missing = join([BUS, SUBWAY])
    assert (10, "Youssef") in missing
    assert (10, "Mohab") not in missing and (10, "Vincent") not in missing


def test_one_file_can_hold_two_sections():
    sections, missing = join([("06_sources.md", None, "# 6. Sources\n\nSix.\n\n# 7. Collection\n\nSeven.\n")])
    assert sections[6].endswith("Six.") and sections[7].endswith("Seven.")
    assert not {(6, "Mohab"), (7, "Mohab")} & set(missing)


def test_different_titles_for_one_section_are_rejected():
    with pytest.raises(SystemExit):
        join([BUS, ("10_cleaning_2_capacity.md", 2, "# 10. Other title\n\nText.\n")])


def test_cover_page_becomes_title_authors_and_date():
    sections, _ = join([("01_cover_page.md", None, "# 1. Cover Page\n\nTitle: a\n\nReport\n\nAda\n\nCourse: b\n\n2027\n")])
    assert cover_options(sections[1]) == [
        "--metadata=title:Title: a", "--metadata=subtitle:Report", "--metadata=author:Ada",
        "--metadata=author:Course: b", "--metadata=date:2027"]
