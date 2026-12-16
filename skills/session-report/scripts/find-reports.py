#!/usr/bin/env python3
"""Find the session reports about a folder of the work folder, newest first.

  find-reports.py <folder> [--n N] [--root PATH] [--inherit]
  find-reports.py --where [PATH]
  find-reports.py --suggest-root [--cwd PATH] [--home PATH]
  find-reports.py --check-root PATH [--cwd PATH]

<folder> is a path from the root (`.` for everything), or an absolute one. The root is --root, else the nearest folder,
from the current one up, that holds a `_sessions/` directory. Prints one line per report:
match kind, path from the root, topic, separated by tabs. `prefix`: the report's `folders:` lists
this folder or one under it. `probably`: only when there is no prefix match, a listed path holds the
folder's last name. `--inherit` (loops to carry over): for `.`, only the reports that list `.`,
not every project's. `--where` prints the root and the project of PATH (default: the current folder).
`--suggest-root` prints where to create the first `_sessions/`; `--check-root` exits 0 when PATH is the
current folder or above it, else 3. quick-open.py loads find(),
find_root() and project() from this file.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

REPORT = re.compile(r"^\d{4}-\d{2}-\d{2}-session-.*\.md$")


def find_root(cwd):
    """The nearest folder, from cwd up, that holds `_sessions/`, or None."""
    cwd = Path(os.path.realpath(cwd))
    return next((f for f in (cwd, *cwd.parents) if (f / "_sessions").is_dir()), None)


def project(cwd, root):
    """The nearest folder, from cwd up, with its own AGENTS.md, CLAUDE.md or .git, as a path from the
    root. A folder whose own name starts with `_` or `.` (`_docs/`, `.ai/`) never counts: its
    AGENTS.md is a manual, not a project. None below the root: the root."""
    for folder in (cwd, *cwd.parents):
        if folder == root:
            break
        if not folder.name.startswith(("_", ".")) and any(
                (folder / m).exists() for m in ("AGENTS.md", "CLAUDE.md", ".git")):
            return folder.relative_to(root).as_posix()
    return "."


def holds_projects(folder, depth=4):
    """Is there a project folder (its own AGENTS.md, CLAUDE.md or .git) somewhere inside?"""
    try:
        inside = [f for f in folder.iterdir() if f.is_dir() and not f.is_symlink()
                  and not f.name.startswith(("_", ".")) and f.name != "node_modules"]
    except OSError:
        return False
    return any(any((f / m).exists() for m in ("AGENTS.md", "CLAUDE.md", ".git"))
               or (depth > 1 and holds_projects(f, depth - 1)) for f in inside)


def suggest_root(cwd, home):
    """The highest folder strictly below home on the way up from cwd. Documents, Desktop, Downloads
    and the cloud drives under Library/Mobile Documents are not work folders: one level deeper.
    Never the code repository itself: the folder above it, unless projects live inside it."""
    cwd, home = Path(os.path.realpath(cwd)), Path(os.path.realpath(home))
    repo = next((f for f in (cwd, *cwd.parents) if (f / ".git").exists()), None)
    if home in cwd.parents:
        parts = cwd.relative_to(home).parts
        depth = 1
        if parts[0] in ("Documents", "Desktop", "Downloads"):
            depth = 2
        elif parts[:2] == ("Library", "Mobile Documents"):
            depth = 4
        folder = home.joinpath(*parts[:depth])
    else:
        folder = repo or cwd
    if folder == repo and not holds_projects(folder):
        return folder.parent
    return folder


def contains(folder, cwd):
    """Is `folder` the current folder or above it?"""
    folder, cwd = Path(os.path.realpath(Path(folder).expanduser())), Path(os.path.realpath(cwd))
    return folder == cwd or folder in cwd.parents


def relative(folder, root):
    """`folder` as a path from the root; an absolute one is made relative."""
    folder = clean(folder)
    path = Path(folder).expanduser()
    if path.is_absolute():
        path, root = Path(os.path.realpath(path)), Path(os.path.realpath(root))
        if path == root or root in path.parents:
            return path.relative_to(root).as_posix()
    return folder or "."


def split_items(text):
    """Split an inline list on the commas that are not inside parentheses."""
    return re.split(r",(?![^()]*\))", text.strip().strip("[]"))


def clean(item):
    """`"clients/acme/" # note` -> `clients/acme`. Folder names may hold spaces."""
    item = re.sub(r"\s+#.*$", "", item.strip()).strip().strip("\"'`")
    return item.removeprefix("./").rstrip("/")


def front(text):
    """(folders, topic) read line by line, the front matter is hand-written. None without one."""
    folders, topic, listing = [], "", False
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key = re.match(r"([A-Za-z_]+):(.*)$", line)
        if key:
            listing = False
            if key[1] == "topic":
                topic = key[2].strip().strip("\"'")
            elif key[1] == "folders":
                rest = key[2].strip()
                if rest.startswith("["):
                    folders += split_items(rest[: rest.rfind("]") + 1] or rest)
                elif rest and not rest.startswith("#"):
                    folders.append(rest)
                else:
                    listing = True
            continue
        item = re.match(r"\s*-\s+(.*)$", line)
        if listing and item:
            folders.append(item[1])
    return [c for c in map(clean, folders) if c], topic


def added_times(root):
    """File name -> when git first saw it: orders the reports of one day."""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "log", "--diff-filter=A", "--format=@%at", "--name-only",
             "--", "_sessions"],
            capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    times, at = {}, 0
    for line in out.splitlines():
        if line.startswith("@"):
            at = int(line[1:])
        elif line:
            times[os.path.basename(line)] = at  # newest commit first: the oldest wins
    return times


def reports(root):
    """Every report, newest first: date in the name, then first commit, else file time."""
    found = [p for p in (root / "_sessions").glob("*-session-*.md") if REPORT.match(p.name)]
    times = added_times(root)

    def age(p):
        return p.name[:10], times.get(p.name) or p.stat().st_mtime, p.name

    return sorted(found, key=age, reverse=True)


def under(entry, folder):
    return folder == "." or entry == folder or entry.startswith(folder + "/")


def find(folder, root, n=None, inherit=False):
    """[(kind, path, topic)] newest first. kind is `prefix`, or `probably` when nothing else is."""
    folder = relative(folder, root)
    last = folder.split("/")[-1]
    exact, loose = [], []
    for path in reports(Path(root)):
        try:
            head = front(path.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
        if head is None:
            continue
        folders, topic = head
        if folder == "." and inherit:
            matched = "." in folders
        else:
            matched = folder == "." or any(under(e, folder) for e in folders)
        if matched:
            exact.append(("prefix", path, topic))
            if n and len(exact) == n:
                break
        elif any(e.split("/")[-1] == last for e in folders):
            loose.append(("probably", path, topic))
    return (exact or loose)[:n]


def option(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def main(args):
    if args[:1] == ["--suggest-root"]:
        print(suggest_root(option(args, "--cwd", os.getcwd()), option(args, "--home", Path.home())))
        return 0
    if args[:1] == ["--check-root"] and len(args) > 1:
        return 0 if contains(args[1], option(args, "--cwd", os.getcwd())) else 3
    if args[:1] == ["--where"]:
        path = Path(os.path.realpath(Path(args[1] if len(args) > 1 else ".").expanduser()))
        root = find_root(path)
        print(f"root\t{root or 'none'}")
        if root:
            print(f"project\t{project(path, root)}")
        return 0
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    n = int(args[args.index("--n") + 1]) if "--n" in args else None
    root = Path(args[args.index("--root") + 1]) if "--root" in args else find_root(os.getcwd())
    if root is None or not (root / "_sessions").is_dir():
        print(f"no _sessions/ folder above {root or os.getcwd()}", file=sys.stderr)
        return 2
    for kind, path, topic in find(args[0], root, n=n, inherit="--inherit" in args):
        print(f"{kind}\t{path.relative_to(root).as_posix()}\t{topic}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
