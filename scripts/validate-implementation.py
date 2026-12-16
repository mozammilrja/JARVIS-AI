#!/usr/bin/env python3
"""Consistency checks between the implementation tracker, traceability matrix,
evidence files and `.jarvis` state. Exits non-zero on any error.

Checks:
  * every task / requirement status is one of the six valid values;
  * BLOCKED, IN_PROGRESS and IMPLEMENTED+ task rows carry a note;
  * nothing is VERIFIED unless its phase gate evidence exists;
  * every requirement marked beyond NOT_STARTED is linked from at least one
    task that is also beyond NOT_STARTED;
  * every `.jarvis/...`, `spikes/...`, `tests/...`, `scripts/...` path cited in
    tracker notes or phase/POC reports exists;
  * `.jarvis/implementation-state.json` parses and contains no secret-like values.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALID = {"NOT_STARTED", "IN_PROGRESS", "BLOCKED", "IMPLEMENTED", "TESTED", "VERIFIED"}
TRACKER = ROOT / "docs/14-roadmap/IMPLEMENTATION-TRACKER.md"
TRACE = ROOT / "docs/16-validation/REQUIREMENTS-TRACEABILITY.md"
STATE = ROOT / ".jarvis/implementation-state.json"
SECRET_RE = re.compile(r"(?i)(token|secret|password|api[_-]?key)\"?\s*[:=]\s*\"?[A-Za-z0-9_\-]{16,}")
PATH_RE = re.compile(r"`((?:\.jarvis|spikes|tests|scripts|apps|packages)/[^`*\s]+)`")

errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def main() -> int:
    tracker = TRACKER.read_text(encoding="utf-8")
    tasks = re.findall(
        r"^\| `(P\d\d-T\d{3})` \| .*? \| `[\w-]+` \| (.*?) \| `(\w+)` \| (.*) \|$", tracker, flags=re.M
    )
    if not tasks:
        err("no task rows parsed from tracker")
    active_reqs: set[str] = set()
    for tid, reqs, status, note in tasks:
        if status not in VALID:
            err(f"{tid}: invalid status {status}")
        if status != "NOT_STARTED":
            if note.strip() in {"", "—"} and status != "NOT_STARTED":
                err(f"{tid}: status {status} without a note/evidence")
            active_reqs.update(re.findall(r"`([A-Z]+-\d{3})`", reqs))
        if status == "VERIFIED":
            phase = tid[1:3]
            if not (ROOT / f"docs/16-validation/phase-reports/PHASE-{phase}-REPORT.md").exists():
                err(f"{tid}: VERIFIED without phase report")

    trace = TRACE.read_text(encoding="utf-8")
    req_rows = re.findall(r"^\| `([A-Z]+-\d{3})` \|.*\| `(\w+)` \|$", trace, flags=re.M)
    if not req_rows:
        err("no requirement rows parsed from traceability matrix")
    for rid, status in req_rows:
        if status not in VALID:
            err(f"{rid}: invalid status {status}")
        if status != "NOT_STARTED" and rid not in active_reqs:
            err(f"{rid}: status {status} but no started task lists it")
        if status == "VERIFIED":
            err(f"{rid}: VERIFIED requires a signed-off phase gate (none recorded)")

    cited_docs = [TRACKER, *sorted((ROOT / "docs/16-validation/phase-reports").glob("*.md"))]
    cited_docs += sorted((ROOT / "docs/16-validation/poc").glob("*.md"))
    for doc in cited_docs:
        for rel in PATH_RE.findall(doc.read_text(encoding="utf-8")):
            rel = rel.rstrip(".,;:)")
            if not (ROOT / rel).exists():
                err(f"{doc.relative_to(ROOT)}: cited path does not exist: {rel}")

    if not STATE.exists():
        err(".jarvis/implementation-state.json missing")
    else:
        raw = STATE.read_text(encoding="utf-8")
        try:
            json.loads(raw)
        except json.JSONDecodeError as e:
            err(f"implementation-state.json invalid JSON: {e}")
        if SECRET_RE.search(raw):
            err("implementation-state.json contains a secret-like value")

    print(f"Checked {len(tasks)} tasks, {len(req_rows)} requirements: {len(errors)} error(s).")
    for e in errors:
        print(f"ERROR: {e}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
