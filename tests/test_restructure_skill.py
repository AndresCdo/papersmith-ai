"""The restructure skill's declared objective is the one its document states.

`skills/restructure/objective.py` holds the OBJECTIVE_FLOW; `SKILL.md` states the same flow in
prose and a table. Both are held equal here, so a stage can move in one place only together
with the other (odd/tasks/restructure-line.md, T3).
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "restructure"


def _flow() -> dict:
    spec = importlib.util.spec_from_file_location("restructure_objective", SKILL_DIR / "objective.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.OBJECTIVE_FLOW


def _table_stages(text: str) -> list[str]:
    return re.findall(r"^\| `([a-z-]+)` \|", text, flags=re.MULTILINE)


def _document() -> str:
    return (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")


def test_the_document_states_every_stage_of_the_objective_in_order():
    flow = _flow()
    assert _table_stages(_document()) == [stage["stage"] for stage in flow["stages"]]


def test_the_document_states_the_arrival_and_the_purpose_verbatim():
    flow = _flow()
    text = " ".join(_document().split())
    assert flow["arrival"] in text
    assert flow["purpose"] in text


def test_the_document_states_every_human_stop():
    flow = _flow()
    text = " ".join(_document().split())
    for stop in flow["humanStops"]:
        assert stop in text


def test_the_stages_are_the_ones_the_spec_names():
    assert [stage["stage"] for stage in _flow()["stages"]] == ["read", "rebuilt", "approved"]
