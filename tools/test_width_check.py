"""The layout judgments of tools/width_check.py, on made-up measurements."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import width_check as wc  # noqa: E402


def box(left, right):
    return {"left": left, "right": right, "width": right - left}


GOOD = {"scroll": 1700, "client": 1700, "sidebar": box(0, 300), "main": box(330, 1350),
        "column": box(350, 1320), "panel": box(1350, 1640)}


def test_a_clean_layout_has_no_problems():
    assert wc.problems(GOOD) == []


def test_scroll_overlap_and_a_far_panel_are_reported():
    assert "horizontal scroll" in wc.problems({**GOOD, "scroll": 1800})[0]
    assert "overlaps" in wc.problems({**GOOD, "panel": box(1300, 1640)})[0]
    assert "from the text" in wc.problems({**GOOD, "column": box(350, 1100)})[0]
    assert "under the sidebar" in wc.problems({**GOOD, "main": box(280, 1350)})[0]
