> The skills [Midnight Club](https://www.midnightclub.fr) built for its own work, and uses every day on client projects.

# Skills

Skills are folders of instructions and scripts that Claude loads when a task calls for them. They
teach the agent to do a job the same way every time: the way you would do it, written down once.

For more on skills:

- [What are skills?](https://support.claude.com/en/articles/12512176-what-are-skills)
- [Skills in Claude Code](https://code.claude.com/docs/en/skills)
- [The Agent Skills standard](https://agentskills.io)

## About this repository

We are Midnight Club, a small digital studio in the Basque Country. We build websites, apps and AI
workspaces, and we do most of that work alongside Claude.

Over time our own workspace grew a set of skills: the procedures we kept repeating, written down
so the agent follows them without being told twice. This repository is where we publish the ones
that have proven themselves on real projects. They are written for people who build their own
tools with an agent, developers or not.

Each skill lives in its own folder under [`skills/`](skills), with a `SKILL.md` holding the
instructions and whatever scripts it needs.

## Where the reports live

The two session skills keep their reports in a `_sessions/` folder, **never inside a code
repository**. Keep one folder per client or project for what is about the project (notes, documents,
briefs), with the code repository inside it. `_sessions/` sits at the top of the work folder that
holds them all, so one place covers every project:

```
work/                  <- _sessions/ is here
  _sessions/
  clients/acme/        <- notes, documents, briefs
    site/              <- the code repository
  personal/
```

Make that work folder a git repository with a private remote: your reports are then backed up and shared
between your machines. With a single repository and no folder around it, the folder just above the repository holds `_sessions/`.

## The skills

| Skill | What it does | When it runs |
|---|---|---|
| [**build**](skills/build) | Turns « build me a tool that… » into software that is tested and works. You agree on what to build, it plans with a check per task, builds in a second session, and verifies as you would use it. A hook stops the agent from saying « done » while a check is still open. | When you ask for something bigger than a small fix: a tool, a script, an automation, an app, a new screen. Or call it with `/mdnghtclb:build`. |
| [**session-report**](skills/session-report) | Writes what the session did into `_sessions/`: what worked, what didn't, decisions, open loops, next step. | At the end of a session: `/mdnghtclb:session-report`. |
| [**session-start**](skills/session-start) | Reads the reports back and briefs you: old loops, last session, git, to-do, suggested next step. | When you come back to a project: `/mdnghtclb:session-start`. |

More to come.

## Install

### Claude Code (terminal, desktop app, IDE)

```
/plugin marketplace add mdnghtclb/skills
/plugin install mdnghtclb@mdnghtclb
```

The hooks come with the plugin. They need `python3`, which macOS and Linux already
have. In the desktop app, once the marketplace is added, the plugin is under **+** → **Plugins**.

### By hand

Copy the folders you want from [`skills/`](skills) into `~/.claude/skills/` (for all your projects)
or into a project's `.claude/skills/`. `session-start` needs `session-report` beside it. Then add
the hooks you want to `~/.claude/settings.json` (`Stop` is build's check, `SessionStart` shows the
last session when one starts). The paths below are for skills installed in `~/.claude/skills/`: for a
project's `.claude/skills/`, point them there.

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|clear",
        "hooks": [
          {
            "type": "command",
            "command": "python3 -I \"$HOME/.claude/skills/session-start/hooks/quick-open.py\" || true",
            "timeout": 5
          }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 -I \"$HOME/.claude/skills/build/hooks/verify-gate.py\" || true"
          }
        ]
      }
    ]
  }
}
```

Without the hooks the skills still work: the agent applies build's rule itself, it just isn't
enforced, and you call `/session-start` to see where you were. The skills are written for Claude
Code; other agents can read `SKILL.md`, without the hooks.

## How build works

Four steps, in a loop: **align, plan, implement, verify**.

- **Align.** You say what you want. The agent asks what it cannot find in your project, one
  question at a time, each with its own suggestion. Anything a person will read gets its exact
  words written down. It ends on a short brief: what, for whom, what is left out, and what you will
  see when it works.
- **Plan.** Every task is written out in full, with a check that answers pass or fail. Each check
  is shown to fail before it counts.
- **Implement.** In a second session, on a smaller model, from the plan alone. A clean context for
  building, your strongest model kept for judgment.
- **Verify.** Every check again from a clean state, a walkthrough as the user, a review by a model
  that did not build it, and four questions if it goes online (secrets, access, limits, what was
  loosened). Anything off goes back to align, never to a patch on top.

You decide three things: what gets built, the plan, and the verdict.

## How session-report works

It writes one Markdown file per session and reads the previous ones first, so that an open loop is
done, carried with its date, or moved to your to-do list, never silently dropped.

**When to use it:** when you stop working, or before clearing a long conversation.

**What you see:** the file in `_sessions/`, and one line saying where it is.

## How session-start works

It only reads: the reports about the project you are in, git, the project's `AGENTS.md` or
`CLAUDE.md`, and `TODO.md` or `backlog/` if you have one.

**When to use it:** when you come back to a project.

**What you see:** a short briefing and a task list, then it waits for you. With the `SessionStart`
hook, every new or cleared session also opens on a few lines: the last session's date and topic,
what was done, what is open, what is next.

## The whole workspace

We use these inside a bigger system, the workspace we run all our work from (structure, a brain,
a team). We set it up for teams: https://www.midnightclub.fr

## Credits

The align, plan, implement, verify loop comes from the method of Kem from GlitchCatClub
([@kem_glitch](https://www.instagram.com/kem_glitch/)). The two sessions, the checks proven to
fail, and the end-of-turn hook are our take on it.

## License

[MIT](LICENSE). We use these every day, but your project is not ours: try them first on something
you can undo.
