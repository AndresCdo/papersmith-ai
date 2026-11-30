"""The base draft's judges: style, AI use and approval, and a final verdict (odd/tasks/paper-revision-cycle.md, S6).

The ``draft-judge`` agent reads a packet of the uploaded draft and writes one scores file. This module owns
the packet, the validation of the scores (a score is an integer 0-100, every judgement has a reason and a quote
that appears word for word in the draft), and the improvement plan the operator approves. A scores file that
fails validation is reported and never applied; a scores file for an older draft version is stale.

Score direction: ``style`` and ``approval`` are higher-is-better; ``ai_use`` is the estimated likelihood that
passages were written by a language model, so higher means more risk.
"""

from __future__ import annotations

import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from skills._core.command_center import paper_revisions as pr
from skills._core.command_center import revision_cycle as rc

DIMENSIONS = ("style", "ai_use", "approval")
VERDICTS = ("approve", "revise", "reject")
DIRECTION = {"style": "higher is better", "ai_use": "higher means more likely model-written",
             "approval": "higher is better"}
EVALUATION_DIR = ".papersmith/revisions/draft-evaluation"
PACKET_FILE = f"{EVALUATION_DIR}/packet.json"
SCORES_FILE = f"{EVALUATION_DIR}/scores.json"
ARTIFACTS_FILE = f"{EVALUATION_DIR}/artifacts.json"
TREE_PARTS = ("central_problem", "causes", "pillars", "hypotheses")
MAX_TEXT_CHARS = 200_000


class DraftError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _squash(text: str) -> str:
    folded = unicodedata.normalize("NFC", text)
    return " ".join(folded.split()).lower()


def _draft(root: Path) -> tuple[dict[str, Any], str]:
    latest = pr.state(root)["draft"]["latest"]
    if latest is None:
        raise DraftError("NO_DRAFT", "no draft has been uploaded yet")
    path = Path(root) / pr.REVISIONS_DIR / "draft" / f"v{int(latest['version']):02d}" / "text.md"
    if not path.is_file():
        raise DraftError("DRAFT_TEXT_MISSING", f"the draft's text was not extracted ({latest.get('text_status')})")
    return latest, path.read_text(encoding="utf-8", errors="replace")


def draft_packet(root: Path) -> dict[str, Any]:
    """The material the draft-judge reads: the draft's text, its structure and the paper-type suggestion."""
    latest, text = _draft(root)
    structure = rc.evaluate_draft(root)
    packet = {"schema": 1, "draft_version": int(latest["version"]), "generated_at": _now(),
              "dimensions": {name: DIRECTION[name] for name in DIMENSIONS}, "verdicts": list(VERDICTS),
              "structure": {k: structure[k] for k in ("words", "headings", "sections_found", "sections_missing",
                                                       "paper_type")},
              "text": text[:MAX_TEXT_CHARS], "text_truncated": len(text) > MAX_TEXT_CHARS}
    path = Path(root) / PACKET_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(packet, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"packet": str(path), "draft_version": packet["draft_version"], "words": structure["words"],
            "scores_file": str(Path(root) / SCORES_FILE)}


def check_scores(root: Path) -> dict[str, Any]:
    """Validate the draft-judge's scores. ``status``: none, stale, invalid (with problems) or applied."""
    path = Path(root) / SCORES_FILE
    if not path.is_file():
        return {"status": "none", "problems": [], "scores": None}
    packet_path = Path(root) / PACKET_FILE
    if not packet_path.is_file():
        raise DraftError("NO_PACKET", "the scores have no packet to check against: run draft-packet first")
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    latest, text = _draft(root)
    if int(latest["version"]) != packet["draft_version"]:
        return {"status": "stale", "problems": [], "scores": None}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return {"status": "invalid", "problems": [f"the scores file does not parse: {error}"], "scores": None}
    problems: list[str] = []
    haystack = _squash(text)
    judges = data.get("judges") if isinstance(data, dict) else None
    if not isinstance(judges, dict):
        problems.append("the scores file needs a `judges` object")
        judges = {}
    for name in DIMENSIONS:
        entry = judges.get(name)
        if not isinstance(entry, dict):
            problems.append(f"{name}: a judgement is required")
            continue
        score = entry.get("score")
        if not isinstance(score, int) or isinstance(score, bool) or not 0 <= score <= 100:
            problems.append(f"{name}: score must be an integer from 0 to 100")
        if not str(entry.get("reason", "")).strip():
            problems.append(f"{name}: a reason is required")
        quote = _squash(str(entry.get("quote", "")))
        if not quote or quote not in haystack:
            problems.append(f"{name}: the quote must appear word for word in the draft")
    final = data.get("final") if isinstance(data, dict) else None
    if not isinstance(final, dict) or final.get("verdict") not in VERDICTS:
        problems.append(f"final: verdict must be one of {', '.join(VERDICTS)}")
    elif not str(final.get("reason", "")).strip():
        problems.append("final: a reason is required")
    improvements = data.get("improvements") if isinstance(data, dict) else None
    if not isinstance(improvements, list):
        problems.append("improvements: a list is required, empty when nothing needs changing")
        improvements = []
    for index, item in enumerate(improvements, start=1):
        if not isinstance(item, dict) or item.get("dimension") not in DIMENSIONS or not str(item.get("text", "")).strip():
            problems.append(f"improvement {index}: needs a dimension of {', '.join(DIMENSIONS)} and a text")
    if problems:
        return {"status": "invalid", "problems": problems, "scores": None}
    scores = {"draft_version": packet["draft_version"], "final": {"verdict": final["verdict"],
                                                                  "reason": str(final["reason"]).strip()},
              "judges": {name: {"score": judges[name]["score"], "reason": str(judges[name]["reason"]).strip(),
                                "quote": str(judges[name]["quote"]).strip()} for name in DIMENSIONS},
              "improvements": [{"dimension": i["dimension"], "text": str(i["text"]).strip()} for i in improvements]}
    return {"status": "applied", "problems": [], "scores": scores}


def add_improvements(root: Path) -> dict[str, Any]:
    """Put the validated improvements into the revision plan, so the operator approves them with the rest."""
    checked = check_scores(root)
    if checked["status"] != "applied":
        raise DraftError("SCORES_NOT_APPLIED", f"the scores are {checked['status']}: nothing to plan")
    plan = rc.load_plan(root)
    if plan is None:
        plan = {"schema": 1, "round": None, "status": "draft", "generated_at": _now(), "items": [],
                "history": []}
    if plan["status"] != "draft":
        raise DraftError("PLAN_APPROVED", "the plan is approved: generate a new plan to change it")
    existing = {(item["source"], item["text"]) for item in plan["items"]}
    added = 0
    for improvement in checked["scores"]["improvements"]:
        source = f"draft:{improvement['dimension']}"
        if (source, improvement["text"]) in existing:
            continue
        number = 1 + max((int(item["id"][1:]) for item in plan["items"]), default=0)
        plan["items"].append({"id": f"p{number}", "source": source, "text": improvement["text"], "judge_rank": None,
                              "action": "", "status": "open"})
        existing.add((source, improvement["text"]))
        added += 1
    plan["history"].append({"at": _now(), "action": "draft-improvements", "detail": f"{added} item(s) from the draft"})
    rc._save_plan(root, plan)
    return {"added": added, "items": len(plan["items"])}


def _cited(entry: Any, haystack: str, label: str, problems: list[str]) -> bool:
    if not isinstance(entry, dict) or not str(entry.get("text", "")).strip():
        problems.append(f"{label}: a text is required")
        return False
    quote = _squash(str(entry.get("quote", "")))
    if not quote or quote not in haystack:
        problems.append(f"{label}: the quote must appear word for word in the draft")
        return False
    return True


def check_artifacts(root: Path) -> dict[str, Any]:
    """Validate the reconstruction: the problem tree and hypotheses the draft states, and what it leaves unclear.

    Every element carries a quote from the draft. A part the draft does not state (no central problem, no causes,
    no pillars, no hypotheses) must be named in ``unclear`` with a reason, so a gap is flagged, never silent.
    """
    path = Path(root) / ARTIFACTS_FILE
    if not path.is_file():
        return {"status": "none", "problems": [], "artifacts": None}
    packet_path = Path(root) / PACKET_FILE
    if not packet_path.is_file():
        raise DraftError("NO_PACKET", "the artifacts have no packet to check against: run draft-packet first")
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    latest, text = _draft(root)
    if int(latest["version"]) != packet["draft_version"]:
        return {"status": "stale", "problems": [], "artifacts": None}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return {"status": "invalid", "problems": [f"the artifacts file does not parse: {error}"], "artifacts": None}
    problems: list[str] = []
    haystack = _squash(text)
    tree = data.get("problem_tree") if isinstance(data, dict) else None
    if not isinstance(tree, dict):
        return {"status": "invalid", "problems": ["the artifacts file needs a `problem_tree` object"], "artifacts": None}
    unclear = data.get("unclear") if isinstance(data, dict) else None
    if not isinstance(unclear, list):
        problems.append("unclear: a list is required, empty when everything is stated")
        unclear = []
    named = {str(item.get("area", "")) for item in unclear if isinstance(item, dict)}
    for item in unclear:
        if not isinstance(item, dict) or not str(item.get("area", "")).strip() or not str(item.get("reason", "")).strip():
            problems.append("unclear: each entry needs an area and a reason")
    central = tree.get("central_problem")
    if central is None:
        if "central_problem" not in named:
            problems.append("central_problem: stated nowhere, so it must be named in unclear with a reason")
    else:
        _cited(central, haystack, "central_problem", problems)
    causes = [c for c in (tree.get("causes") or []) if _cited(c, haystack, "cause", problems)]
    pillars = [p for p in (tree.get("pillars") or []) if _cited(p, haystack, "pillar", problems)]
    hypotheses = [h for h in (tree.get("hypotheses") or []) if _cited(h, haystack, "hypothesis", problems)]
    for index, hypothesis in enumerate(tree.get("hypotheses") or [], start=1):
        pillar = hypothesis.get("pillar") if isinstance(hypothesis, dict) else None
        if pillar is not None and not (isinstance(pillar, int) and 1 <= pillar <= len(pillars)):
            problems.append(f"hypothesis {index}: pillar must be the number of a pillar (1 to {len(pillars)}) or null")
    for part, items in (("causes", causes), ("pillars", pillars), ("hypotheses", hypotheses)):
        if not items and part not in named:
            problems.append(f"{part}: none stated, so it must be named in unclear with a reason")
    if problems:
        return {"status": "invalid", "problems": problems, "artifacts": None}
    artifacts = {"draft_version": packet["draft_version"],
                 "problem_tree": {"central_problem": central, "causes": causes, "pillars": pillars,
                                  "hypotheses": hypotheses},
                 "unclear": [{"area": str(i["area"]).strip(), "reason": str(i["reason"]).strip()} for i in unclear]}
    return {"status": "applied", "problems": [], "artifacts": artifacts}


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(prog="draft_judgment", description="Judge the base draft: style, AI use, approval.")
    parser.add_argument("--root", default=".", help="the workspace root")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("draft-packet")
    commands.add_parser("draft-check")
    commands.add_parser("draft-plan")
    commands.add_parser("artifacts-check")
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser().resolve()
    try:
        if args.command == "draft-packet":
            output = draft_packet(root)
        elif args.command == "artifacts-check":
            output = check_artifacts(root)
        elif args.command == "draft-check":
            output = check_scores(root)
        else:
            output = add_improvements(root)
    except DraftError as refusal:
        print(json.dumps({"ok": False, "code": refusal.code, "message": refusal.message}, ensure_ascii=False))
        return 2
    except rc.CycleError as refusal:
        print(json.dumps({"ok": False, "code": refusal.code, "message": refusal.message}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "result": output}, ensure_ascii=False, indent=2), file=sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
