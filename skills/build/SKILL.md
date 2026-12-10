---
name: build
description: Build something the person wants made (a tool, a script, an automation, an app, a site or a change to one), in four steps - agree on it, plan it with a check per task, build it in a second session, verify it. Use when they say "I want a tool that…", "build me…", "can you make…", "/build", the same in any language, or ask for anything bigger than a small fix (several files, a new screen, something that will run on its own or that other people will use). Not for a one-line fix, a text edit or a setting.
---

# Build

**Language first.** These instructions are in English; what the person reads is in their language.
Every sentence they can see, hand-off steps included, and above all the short notes you write
before and between actions (« Looking at… »), where English slips in.

Four steps in a loop: **align, plan, implement, verify**. A failed verify goes back to align,
never to a patch on top: a wrong result means what was agreed or planned was wrong.

The person is often not a developer: no jargon. They decide three things: what gets built (end of
align), the plan (end of plan), the verdict (end of verify). Find everything else in the project.

Quoted lines below are said whole, closing question included, in the person's language. Detail
goes before or after the line, never inside it.

## Two sessions

| | **Coord session** | **Build session** |
|---|---|---|
| Does | Align and plan with the person, writes the plan, hands off, then follows | Implement and verify, from the plan file alone |
| Model | the higher one they have | the smaller one: Sonnet by default |
| Touches | the plan file, and the folder the work will live in | what gets built, and its tests |
| Name | `<Project> coord` | `<Project> build` |

Why two: a clean build context, the higher model for judgment. Propose the names (`/rename <name>`).

- **Both sessions are opened on the same folder**: the project's root.
- **The plan file is the link between them.** The build writes its questions under `## Questions`,
  numbered, each with a recommended answer and what it blocks, and shows them on screen too. When
  the person comes back to the coord, it rereads the plan and the changes, checks what the build
  claims against the real files, and turns the questions into short decisions, which the person
  gives in the build window. If sessions can message each other here, use that too.
- **Anything that goes live or cannot be undone** (publishing, sending, deleting, paying): the
  person says yes in the window that will do it. A yes relayed by another session does not count.

## Where the plan lives

- `.scratch/build/<slug>/PLAN.md` at the project's root. Add `.scratch/` to the project's
  `.gitignore` if it is not there.
- **The marker**: `.scratch/build/ACTIVE` at the project's root (the plan's path from that root,
  then the build session's id), written when the build starts, removed at `done` or
  `back-to-align`. From the project's root, run exactly as written, nothing chained:
  `python3 "${CLAUDE_SKILL_DIR}/hooks/verify-gate.py" --start <plan path> ${CLAUDE_SESSION_ID}`
  `python3 "${CLAUDE_SKILL_DIR}/hooks/verify-gate.py" --stop ${CLAUDE_SESSION_ID}`
- Never `cd` away from the project's root in a build: for a sub-folder use `git -C`,
  `npm --prefix`, or `( cd <folder> && … )` in brackets.
- One build at a time: `--start` refuses a second. Ask which to keep; set the other `back-to-align` first.

## 1. Align

Open with: « We'll start by agreeing on what we build. I'll ask you a few questions, one at a time,
with my suggestion each time. »

1. **Start from the concrete thing they want**, never from questions about who they are.
2. Answer from the project before asking (its `CLAUDE.md` or `AGENTS.md`, README, docs, code).
3. Ask what is left, **one short question at a time**, as « I suggest X, because Y »: a yes is enough.
4. Find **one reference** if there is one: something of theirs, or an existing tool that does it
   well. If buying or using something that exists beats building, say so now.
5. Anything a person will see or read (a screen, a message, an email) gets a **screens and states
   table** in the plan: one row per screen and state (first view, after the action, empty,
   error), with the exact words. Show it in the conversation (they will not open a file to approve
   it); the build copies it word for word.
6. Write the **brief** at the top of the plan: what, for whom, what is left out, the reference,
   and **done means**, written as what they will see (« you drop a folder in, the photos are
   renamed by date, nothing is lost »), not as how it is made.

Show it, then ask: « Here is what we're building, for whom, what we leave out, and how we'll see
that it works. Shall we go? » No plan before the yes.

## 2. Plan

Look before writing: where it goes (a new folder or repository if it needs one: create it and say
where), what exists to copy, current documentation for anything that changes with versions, known
traps.

- **Write each task out in full** (files, rule, exact words): the smaller model follows what is
  written, not what is pointed at.
- **Every task has its own check**: a command or a scripted step that answers pass or fail. Add a
  walkthrough as the user, and the awkward cases (empty, wrong input, run twice).
- **Prove each check can fail**: feed it the wrong input or run it before the work exists, see it
  fail, then mark `proved red: yes`.
- Work on copies when the task touches their real files, and plan how to undo it.
- **Where it is delivered**, written in the brief with the reason:
  - a project with its own repository that is live (a site, an app): a branch and a pull request.
    The person merges it, after seeing the preview link if there is one. You never merge.
  - everything else: `main`.

Then: « The plan is ready: <N> steps, each with its check. Shall we start building? »

## Hand-off

On their yes, set `status: implementing` and give the build session this one line, with the real
plan path, in their language:

> Implement <plan path> with the build skill, step 3. The coord session is <Project> coord.

No backticks, double quotes or `$` inside the line: a terminal command would swallow them.

- **In the Claude app**, a session cannot open another one. Say: « The building happens in another,
  lighter session. 1. Open a new session on this same folder. 2. Choose Sonnet in the model menu.
  3. Paste this line: « <line> ». Answer its questions in its window. If you hesitate, come back
  here: I reread the plan and help you decide. »
- **In a terminal**: give the command to run in a new window, with the project's full path:
  `cd "<project folder>" && claude --model sonnet -n "<Project> build" "<hand-off line>"`
- Optional, if a tool that opens terminal windows is already in use: open that window yourself.
  Another runtime or a single model: a new session, same line. Staying here: say it costs a heavier
  context, then step 3.

## 3. Implement

- **First, every time a session starts or carries on this build** (a new window, after `/clear`,
  after a resume): write the marker (« Where the plan lives »). A new session has a new id, and
  without this the check is silently off. Where there is no id, `--start` says so: check by hand.
- Tick a task (`- [x]`) only when its check passed **in this session**, and write the one-line
  result under it.
- The plan missed something real: stop, set `status: back-to-align`, remove the marker, say what
  was missed. No new design invented along the way.
- Words a person will read come from the table. A missing one is a question with a proposed line.
- A check failing twice on the same task: raise the effort one level, then the model.
- Need the person: write the question under `## Questions`, say plainly that you are waiting, and
  stop.

## 4. Verify

Set `status: verifying`.

1. Run **every** check again, from a clean state.
2. **Walk through it as the person will**, every state in the table. Save the screenshots or
   outputs in the plan's folder, under `captures/`.
3. **Fresh eyes**: a sub-agent on the higher model that did not build it (or a new session on it)
   reads the changes against the brief and lists what does not match. The builder never grades
   their own work, and asking « are you sure? » is not a review.
4. **Reachable online?** Answer from the code, naming the file that proves each: is any key or
   secret visible to a visitor? does every page or address check who is calling (try it logged
   out)? is there a limit where someone could hammer it or run up a bill? what was switched off or
   loosened along the way? Not online: tick the box and write « not online ». Any other box that
   does not apply is ticked the same way, with the reason.
5. The verdict, in a few lines, **starting with the line below that applies**.
   - All green: « It's built and verified: <what works>. The captures are in <folder>. Do you
     approve? » On their yes: `status: done`, remove the marker, commit (and the pull request is
     theirs to merge).
   - Anything off: « Something doesn't fit: <what>. We go back to the definition rather than
     patching. » Set `status: back-to-align`, remove the marker, note what was learned under
     `## Log`, and restart at step 1.

## Plan file

Keep the headings and the `status:` values as written: the check reads them.

```markdown
---
status: aligning   # aligning | planning | implementing | verifying | done | back-to-align
started: YYYY-MM-DD
---

# <What we build>

## Brief
- Build:
- For:
- Not building:
- Reference:
- Done means:
- Delivery: branch + pull request | main (why)
## Screens and copy
| Screen | State | Words (exact) | Controls show |
|---|---|---|---|
## Map
- Where it goes, what to copy, traps:
## Tasks
- [ ] 1. <task> — check: <command or step> — proved red: no

## Verify
- [ ] All checks re-run from clean
- [ ] Walkthrough as the user
- [ ] Fresh-eyes review
- [ ] Online questions answered (not online: tick it, write « not online »)
## Questions
## Log
```

## The check at the end of a turn

`hooks/verify-gate.py`, a `Stop` hook (Claude Code), sends the build session back once, with the
list, while a task is open (`implementing`) or any box is (`verifying`). Never another session,
never twice in a row. Installed with the plugin, it is already on; installed by hand, see the
README. Without the hook, apply the rule by hand.

**Success signal**: the person sees what « done means » described, and each check passed.
