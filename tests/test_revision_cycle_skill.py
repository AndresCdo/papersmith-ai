"""The revision-cycle skill's declared objective is the one its document states, and its agent is bound to it.

`skills/revision-cycle/objective.py` holds the OBJECTIVE_FLOW the seal reads; `SKILL.md` states the same flow
in prose and a table. Both are held equal here, so a stage can move in one place only together with the other.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "revision-cycle"
AGENT = ROOT / ".claude" / "agents" / "revision-analyst.md"


def _flow() -> dict:
    spec = importlib.util.spec_from_file_location("revision_cycle_objective", SKILL_DIR / "objective.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.OBJECTIVE_FLOW


def _table_stages(text: str) -> list[str]:
    return re.findall(r"^\| `([a-z-]+)` \|", text, flags=re.MULTILINE)


def test_the_document_states_every_stage_of_the_objective_in_order():
    flow = _flow()
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert _table_stages(text) == [stage["stage"] for stage in flow["stages"]]


def test_the_document_states_the_arrival_and_the_purpose_verbatim():
    flow = _flow()
    text = " ".join((SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").split())
    assert flow["arrival"] in text
    assert flow["purpose"] in text


def test_the_document_states_every_human_stop():
    flow = _flow()
    text = " ".join((SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").split())
    for stop in flow["humanStops"]:
        assert stop in text


def test_the_agent_is_bound_to_this_skill_and_stops_at_a_declared_stage():
    flow = _flow()
    agent = AGENT.read_text(encoding="utf-8")
    assert ".claude/skills/revision-cycle/SKILL.md" in agent
    stretch = re.search(r"^stretch: (\S+)$", agent, flags=re.MULTILINE)
    assert stretch is not None
    assert stretch.group(1) in [stage["stage"] for stage in flow["stages"]]
    assert "delegates to the `revision-analyst` agent" in (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8").replace(
        "\n", " ")
