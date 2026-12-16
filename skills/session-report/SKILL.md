---
name: session-report
description: Write a report of this session into `_sessions/` at the root of the person's work folder, so the next session knows what was done, what worked, what failed and what is still open. Use when they say "log session", "session report", "save this session", "/session-report", "end of session", "snapshot this session", or ask to record what happened in this conversation.
---

# Session report

Records this session in a file that the next one reads back (`session-start`, and the quick-open
hook). The reports sit in `_sessions/` at the root of the person's **work folder**, the one that
holds their projects:

```
work/                  <- root: _sessions/ lives here
  _sessions/
  clients/acme/
    site/              <- code repo: nothing from this skill goes in here
  personal/
```

## Hard rules

- **Speak the person's language**, in the report and in what you say. The front matter keys and the
  `##` section headings stay in English, exactly as below: scripts read them.
- **One file per session.** Run again in the same session, rewrite the sections of that same file
  so that it reads as one up-to-date report. Append nothing.
- **Never edit another session's report.**
- **Never create `_sessions/` inside a code repository.**
- **Write the file, nothing else.** What the person versions or backs up is theirs to do.
- **Run each command below on its own**, as written: no loops, nothing chained.

## Finding the work folder

```bash
python3 -I "<this skill's folder>/scripts/find-reports.py" --where
```

It prints `root` (the nearest folder, from here up, that holds `_sessions/`) and `project`.

`root none`: this is the first run. Get the folder to suggest:

```bash
python3 -I "<this skill's folder>/scripts/find-reports.py" --suggest-root
```

Then ask these words and nothing else (in their language), with that folder:

> Where is your work folder, the one that holds all your projects? I suggest <folder>. I'll create a
> `_sessions/` folder there for the reports.

Wait for the answer, then check the folder they give:

```bash
python3 -I "<this skill's folder>/scripts/find-reports.py" --check-root "<their folder>"
```

Exit code 3: create nothing, say these words (in their language) and check the next answer the same way:

> That folder doesn't contain this project, so the reports wouldn't be found. Which folder holds it?

Exit code 0: create `_sessions/` in that folder.

## File

`_sessions/YYYY-MM-DD-session-<topic>.md`, with today's date and a short kebab-case topic
(`checkout-bug`, `homepage-copy`). Already taken by another session: add `-2`, `-3`.

```yaml
---
date: 2026-05-10
topic: checkout-bug
folders:
  - clients/acme/site
status: shipped        # or in-progress, blocked, exploratory
---
```

**`folders:` says which projects the session was about.** The folder the session was opened in, plus
every folder where it changed files. Each is counted at its **project**: the nearest folder that has
its own `AGENTS.md`, `CLAUDE.md` or `.git`, where a folder whose own name starts with `_` or `.`
never counts. `--where` gives it, one folder per command:

```bash
python3 -I "<this skill's folder>/scripts/find-reports.py" --where <folder>
```

Paths start from the root (`clients/acme/site`), the root itself is `.`. Paths only, one per line,
no notes. The report itself does not count.

## Sections

Short and factual, not a transcript. Leave out a section that has nothing in it.

```markdown
## What was done
- Concrete changes and decisions, with file paths and references. (What happened.)

## What worked (and how we know)
- <what> — <the proof: command output, test, what the person saw>. (What can be relied on.)

## What didn't work (don't retry)
- <what was tried> — <why it failed>. (So the next session doesn't try it again.)

## Decisions
- The choice, what else was considered and why not. (So it isn't reopened.)

## Open loops
- What is left to do or check. A loop from an earlier report keeps its date: (since DD/MM).

## Next step
One line: what should happen next. (Where the next session starts.)
```

## Inherited loops

A loop that only the previous report knows about disappears the day a newer report is written. So,
before writing: for each folder in `folders:`, run

```bash
python3 -I "<this skill's folder>/scripts/find-reports.py" <folder> --n 2 --inherit
```

and read the `## Open loops` of the newest earlier report (not this session's own file). Every loop
there is either done or carried:

- **done**: under `## What was done`, with the proof;
- **carried**: under `## Open loops` of this report, keeping its `(since DD/MM)`.

Never drop one silently.

## Confirm

One line, the matching one (in their language):

- « Logged in `_sessions/<file>`. »
- run again in the same session: « Updated `_sessions/<file>`. »
