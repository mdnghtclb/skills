#!/usr/bin/env python3
"""SessionStart hook: inject the last session report of the project the session was opened in.

No model call. Reads the event on stdin; prints nothing unless a person starts (or clears) a session
inside a work folder that has a `_sessions/` directory. Any error: exit 0, no output, the session starts as if there were no hook.
Prints hook JSON: `additionalContext` (the report's sections, for the model) and `systemMessage`
(a few lines the person sees at startup: last session, what was done, what is open, next step).
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

CAP = 4000
FULL = "Full briefing: /session-start"
CLOSING = ("Context from the quick-open hook: don't recite it; use it when asked where things stand. "
           "The full briefing is /session-start.")
NAMES = ("Open loops", "Next step", "What didn't work (don't retry)")


def finder():
    sys.dont_write_bytecode = True
    script = Path(__file__).resolve().parents[2] / "session-report" / "scripts" / "find-reports.py"
    spec = importlib.util.spec_from_file_location("find_reports", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def headings(lines):
    """(line number, level, title) of each heading outside code fences."""
    fenced = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        m = None if fenced else re.match(r"(#{1,6})\s+(.*)$", line)
        if m:
            yield i, len(m[1]), m[2].strip()


def section(text, name):
    """The newest `## name` or `### name` section, heading included. A report appended to (`## Update`)
    repeats them; one titled « added » or « replace the matching ones above » completes the one
    before, so that one is kept too."""
    lines = text.splitlines()
    heads = list(headings(lines))
    found = []
    for k, (start, level, title) in enumerate(heads):
        if level in (2, 3) and title.replace("’", "'").lower().startswith(name.lower()):
            end = next((i for i, lvl, _ in heads[k + 1:] if lvl <= level), len(lines))
            found.append((title, "\n".join(lines[start:end]).rstrip()))
    keep = []
    for title, body in reversed(found):
        keep.insert(0, body)
        if "added" not in title.lower() and "replace the matching ones above" not in title.lower():
            break
    return "\n\n".join(keep)


def leads(body, most=4, width=50):
    """The top-level bullets of a section, each cut to its bold lead or its first words."""
    items = []
    for line in body.splitlines():
        if not line.startswith(("- ", "* ")):
            continue
        text = line[2:].strip()
        bold = re.match(r"\*\*(.+?)\*\*", text)
        text = (bold[1] if bold else re.split(r"\s\(|[.;:]\s|\s—\s", text)[0]).strip().rstrip(".:")
        items.append(text if len(text) <= width else text[: width - 1].rstrip() + "…")
    more = [f"+{len(items) - most}"] if len(items) > most else []
    return " · ".join(items[:most] + more)


def first_step(body, width=140):
    """The first item of a Next step section, continuation lines joined."""
    lines = [l for l in body.splitlines() if not re.match(r"#{2,3}\s", l)]
    text = []
    for line in lines:
        if line.startswith(("- ", "* ")) and text:
            break
        if line.strip():
            text.append(line.strip().removeprefix("- ").removeprefix("* "))
        elif text:
            break
    text = " ".join(text)
    return text if len(text) <= width else text[: width - 1].rstrip() + "…"


def summary(folder, path, topic, text):
    """What the person sees at startup."""
    lines = [f"Last session in {folder}: {path.name[:10]} · {topic}"]
    for label, name in (("Worked on", "What was done"), ("Open", "Open loops")):
        items = leads(section(text, name))
        if items:
            lines.append(f"{label}: {items}")
    step = first_step(section(text, "Next step"))
    if step:
        lines.append(f"Next: {step}")
    return "\n".join(lines + [FULL])


def shown(path, root):
    return path.relative_to(root).as_posix()


def project(cwd, root):
    """The nearest folder, from cwd up, with its own AGENTS.md, CLAUDE.md or .git: the rule reports
    use for `folders:`. A `_` or `.` folder (`_docs/`, `.ai/`) never counts: its AGENTS.md is a manual,
    not a project. None below the work folder's root: the root."""
    for folder in (cwd, *cwd.parents):
        if folder == root:
            return "."
        parts = folder.relative_to(root).parts
        if not any(p.startswith(("_", ".")) for p in parts) and any(
                (folder / m).exists() for m in ("AGENTS.md", "CLAUDE.md", ".git")):
            return "/".join(parts)


def git_block(cwd, root):
    def git(*args):
        return subprocess.run(["git", "--no-optional-locks", "-C", str(cwd), *args],
                              capture_output=True, text=True, timeout=2, check=True).stdout

    try:
        top = Path(os.path.realpath(git("rev-parse", "--show-toplevel").strip()))
        changed = git("status", "-s").splitlines()
    except (OSError, subprocess.SubprocessError):
        return ""
    if not changed or (top != root and root not in top.parents):
        return ""
    more = ["…"] if len(changed) > 5 else []
    return "\n".join([f"Uncommitted in {shown(top, root)}: {len(changed)} files", *changed[:5], *more])


def context(event, env, today):
    """(text to inject, text to show the person), or None."""
    if event.get("source") not in ("startup", "clear"):
        return None
    entrypoint = env.get("CLAUDE_CODE_ENTRYPOINT", "")
    if not entrypoint or entrypoint.startswith("sdk"):  # `claude -p` and the SDKs: nobody is there
        return None
    reports = finder()
    cwd = Path(os.path.realpath(event["cwd"]))
    root = reports.find_root(cwd)
    if root is None:
        return None
    folder = project(cwd, root)

    found = [r for r in reports.find(folder, root, n=2) if r[0] == "prefix"]
    blocks, last = [], None
    if not found:
        blocks.append(f"No session report for {folder} yet.")
        message = f"{blocks[0]}\n{FULL}"
    else:
        _, path, topic = found[0]
        last = shown(path, root)
        topic = topic or path.stem[len("YYYY-MM-DD-session-"):]
        text = path.read_text(encoding="utf-8", errors="replace")
        message = summary(folder, path, topic, text)
        blocks.append(f"Last session report for {folder}: {last} ({path.name[:10]}, {topic}).")
        blocks += filter(None, (section(text, name) for name in NAMES))
        if len(found) > 1:
            _, before, _ = found[1]
            step = section(before.read_text(encoding="utf-8", errors="replace"), "Next step")
            step = "\n".join(l for l in step.splitlines() if not re.match(r"#{2,3}\s+Next step", l)).strip()
            if step and (today - date.fromisoformat(before.name[:10])).days < 7:
                blocks.append(f"Before that: {shown(before, root)} ({before.name[:10]}). Next step:\n{step}")
    blocks.append(git_block(cwd, root))

    body, tail = "\n\n".join(filter(None, blocks)), "\n\n" + CLOSING
    if len(body + tail) > CAP and last:
        marker = f"\n[cut: full report in {last}]"
        room = CAP - len(marker) - len(tail)
        body = body[: room + 1].rsplit("\n", 1)[0] + marker
    return body + tail, message


def main():
    try:
        out = context(json.load(sys.stdin), os.environ, date.today())
        if out:
            print(json.dumps({"systemMessage": out[1], "hookSpecificOutput": {
                "hookEventName": "SessionStart", "additionalContext": out[0]}}))
    except Exception:  # a hook never gets in the way of a session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
