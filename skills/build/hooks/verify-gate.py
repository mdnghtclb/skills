#!/usr/bin/env python3
"""Stop hook for the build skill: don't let a turn end while the active plan has an open check.

Walks up from the session's folder to the first `.scratch/build/ACTIVE` (line 1: the plan's path
from that folder; line 2: the build session's id). Only that session is gated: no id, or another
one, and nothing happens, so any other session is never blocked. If the plan's `status:` is
implementing with an open task, or verifying with any open `- [ ]` box, blocks once with the list.
A second stop in a row (stop_hook_active) always passes, so a question to the person is never
trapped. Anything missing or unreadable: does nothing.

The build session also uses it to write and remove that marker, from the project's root:
    verify-gate.py --start <plan path, from the project root> <session id>
    verify-gate.py --stop [<session id>]
The session id can also come from CLAUDE_CODE_SESSION_ID when the runtime sets it.
"""
import json
import os
import re
import sys
from pathlib import Path

GATED = {"implementing", "verifying"}


def status_of(text):
    m = re.search(r"""^status:\s*["']?([\w-]+)""", text, re.M)
    return m.group(1) if m else None


def find_marker(start: Path):
    for d in [start, *start.parents]:
        m = d / ".scratch" / "build" / "ACTIVE"
        if m.is_file():
            return d, m
    return None, None


def mark(args):
    root = Path.cwd()
    marker = root / ".scratch" / "build" / "ACTIVE"
    if args and args[0] == "--stop" and len(args) <= 2:
        session = args[1] if len(args) == 2 else os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        try:
            owner = marker.read_text().split("\n")[1].strip()
        except (OSError, IndexError):
            owner = ""
        if owner and session and owner != session:
            sys.exit("Another session's marker: left in place. If you are taking that build over, "
                     "run --start first.")
        marker.unlink(missing_ok=True)
        print("marker removed")
        return
    if len(args) not in (2, 3) or args[0] != "--start" or not (root / args[1]).is_file():
        sys.exit("usage: verify-gate.py --start <existing plan, from the project root> <session id>"
                 " | --stop [<session id>]   (run from the project root)")
    session = args[2] if len(args) == 3 else os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not session or session.startswith("$"):
        sys.exit("No session id here: no marker written, so nothing checks the end of a turn. "
                 "Apply the rule by hand.")
    try:
        other = root / marker.read_text().split("\n")[0].strip()
        busy = other.resolve() != (root / args[1]).resolve() and status_of(other.read_text()) in GATED
    except Exception:
        busy = False
    if busy:
        sys.exit(f"Another build is still open: {other}. Nothing changed. Ask the person which one "
                 "to carry on; to drop that one, set its status: back-to-align first.")
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(f"{args[1]}\n{session}\n")
    print(f"marker written for {args[1]}")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    if data.get("stop_hook_active"):
        return
    root, marker = find_marker(Path(data.get("cwd") or ".").resolve())
    if not marker:
        return
    try:
        lines = marker.read_text().split("\n")
        plan = root / lines[0].strip()
        owner = lines[1].strip() if len(lines) > 1 else ""
        if not owner or owner != data.get("session_id"):
            return
        text = plan.read_text()
    except Exception:
        return
    status = status_of(text)
    if status not in GATED:
        return
    if status == "implementing":
        # Only the tasks gate the build; the Verify boxes belong to the next step.
        text = re.split(r"^## Verify\b", text, flags=re.M)[0]
    open_items = [l.strip() for l in text.splitlines() if re.match(r"\s*- \[ \]", l)]
    if not open_items:
        return
    shown = "\n".join(open_items[:12])
    more = f"\n(+{len(open_items) - 12} more)" if len(open_items) > 12 else ""
    print(json.dumps({
        "decision": "block",
        "reason": (
            f"Build plan {lines[0].strip()} is '{status}' with open checks:\n{shown}{more}\n"
            "Run the next check, or if you need the person, say so plainly and stop. "
            "If the plan is wrong, set status: back-to-align and run this script with --stop."
        ),
    }))


if __name__ == "__main__":
    mark(sys.argv[1:]) if sys.argv[1:] else main()
