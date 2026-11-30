"""The restructure line's rebuild step: it reads the base draft's reconstruction and refuses what it cannot stand behind.

The reconstruction is the one `draft_judgment.check_artifacts` validates: every element of the problem tree
carries a quote the draft holds word for word, and every part the draft does not state is named in ``unclear``
with a reason. This module reuses that check and hands its applied input to
the sections of ``sections-restructure/``; it never builds an element the check refused.

CLI: ``python -m skills._core.command_center.restructure_rebuild --root <dir> rebuild-check``.
Prints ``{"ok": true, "result": {...}}`` or ``{"ok": false, "code", "message"}``, exits 2 on refusal.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from skills._core.command_center import draft_judgment as dj

#: The check's statuses that mean the rebuild may not run.
REFUSED = {"none": "NO_RECONSTRUCTION", "stale": "RECONSTRUCTION_STALE", "invalid": "RECONSTRUCTION_INVALID"}


class RebuildRefusal(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def rebuild_input(root: Path | str) -> dict[str, Any]:
    """The applied reconstruction the sections are written from. Refuses (raises) when it is not applied."""
    checked = dj.check_artifacts(Path(root))
    status = checked["status"]
    if status != "applied":
        code = REFUSED.get(status, "RECONSTRUCTION_INVALID")
        detail = "; ".join(checked["problems"]) or f"the reconstruction is {status}"
        raise RebuildRefusal(code, f"the sections cannot be rebuilt: {detail}")
    return checked["artifacts"]


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="restructure_rebuild", description="Rebuild the base draft's sections.")
    parser.add_argument("--root", default=".", help="the workspace root")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("rebuild-check")
    args = parser.parse_args(argv)
    try:
        output = rebuild_input(Path(args.root).expanduser().resolve())
    except RebuildRefusal as refusal:
        print(json.dumps({"ok": False, "code": refusal.code, "message": refusal.message}, ensure_ascii=False))
        return 2
    except dj.DraftError as refusal:
        print(json.dumps({"ok": False, "code": refusal.code, "message": refusal.message}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "result": output}, ensure_ascii=False, indent=2), file=sys.stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
