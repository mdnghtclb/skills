---
name: session-start
description: Brief the person at the start of a session from the reports in `_sessions/` - the open loops, what didn't work last time, the git state, the to-do list and a suggested next step. Use when they say "session start", "/session-start", "where were we", "catch me up", "what's the state of this project", or come back to a project after a break. Read-only; `session-report` writes the reports.
---

# Session start

Reads back what `session-report` wrote, and says where things stand before any work begins.

## Hard rules

- **This skill is read-only.** It never writes a file, never commits, pulls or pushes. The only
  thing it creates is a task list in the session.
- **Speak the person's language.**
- **Say what is missing** (no report, no git, no to-do list) rather than inventing continuity.
- **Stop after the briefing.** Don't start the work.

## Steps

Run each command on its own, as written: no loops, nothing chained.

1. **Work folder and project.**
   ```bash
   python3 -I "<this skill's folder>/../session-report/scripts/find-reports.py" --where
   ```
   It prints `root` (the folder that holds `_sessions/`) and `project` (a path from the root).
   `root none`: say « No `_sessions/` folder above here: no report yet. Run /session-report at the
   end of a session to start one. » The project is then the current folder: skip steps 3 and 4,
   go on with git and the docs.
2. **Where to look.** The reports are in `<root>/_sessions/`; the project folder is `<root>/<project>`.
3. **Reports.**
   ```bash
   python3 -I "<this skill's folder>/../session-report/scripts/find-reports.py" <project> --n 6
   ```
   Read the newest one or two in full, the older ones by their `## Open loops` and `## Next step`.
   A line marked `probably` matched on the folder's name only (a folder that moved): say so.
4. **Loops.** Keep this project's loops. A report may cover several projects: drop the others, with
   one line saying how many belong elsewhere. **Old loops come first**: any loop marked
   `(since DD/MM)` more than 7 days ago, and any loop an older report had that a later one neither
   carried, marked done nor moved (« dropped since <report date> »).
5. **Git**, when the project is in a repository, one command each:
   `git -C <project folder> branch --show-current`, `git -C <project folder> status -s`,
   `git -C <project folder> log --oneline -10`, `git -C <project folder> stash list`.
6. **Docs.** `AGENTS.md` / `CLAUDE.md` of the project folder.
7. **To do.** `TODO.md` or `backlog/` when there is one: titles of what is open, nothing more.

8. **Task list**: one task per open loop, with the task tool; with no task tool, skip this step.
9. **Your last message is the briefing itself**, written out in full in the shape below (with no task
   tool, add the loops as a plain list under it). Not a summary of it and not « briefing done »: the
   person sees only what you write. Then stop.

## Briefing

```markdown
## Session start — <folder>

**Old loops:** <loop, its age> (leave the block out when there is none)

**Last session:** <date> · <topic> (`_sessions/<file>`)
- <its open loops and next step>

**What didn't work (don't retry):** <that section of the report, as written; no block without it>

**Git:** branch `<x>`, <clean | N files changed | stash>. Recent: <one line>.

**To do:** <open titles>

**Suggested next step:** <one line, from the last Next step and the open loops>
```
