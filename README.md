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

## The skills

| Skill | What it does | When it runs |
|---|---|---|
| [**build**](skills/build) | Turns « build me a tool that… » into software that is tested and works. You agree on what to build, it plans with a check per task, builds in a second session, and verifies as you would use it. A hook stops the agent from saying « done » while a check is still open. | When you ask for something bigger than a small fix: a tool, a script, an automation, an app, a new screen. Or call it with `/mdnghtclb:build`. |

More to come.

## Install

### Claude Code (terminal, desktop app, IDE)

```
/plugin marketplace add mdnghtclb/skills
/plugin install mdnghtclb@mdnghtclb
```

The end-of-turn check comes with the plugin. It needs `python3`, which macOS and Linux already
have. In the desktop app, once the marketplace is added, the plugin is under **+** → **Plugins**.

### By hand

Copy [`skills/build`](skills/build) into `~/.claude/skills/build` (for all your projects) or into a
project's `.claude/skills/build`. Then add the check to `~/.claude/settings.json`:

```json
{
  "hooks": {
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

Without the hook the skill still works: the agent applies the rule itself, it just isn't enforced.
The skill is written for Claude Code; other agents can read `SKILL.md`, without the check.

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

## The whole workspace

These skills come from a larger system: an AI workspace where your notes, your projects and your
agent's skills live in plain files that you own. We set it up for freelancers and teams.
[See how we work with AI](https://www.midnightclub.fr/en/ai-augmentation).

## Credits

The align, plan, implement, verify loop comes from the method of Kem from GlitchCatClub
([@kem_glitch](https://www.instagram.com/kem_glitch/)). The two sessions, the checks proven to
fail, and the end-of-turn hook are our take on it.

## License

[MIT](LICENSE). We use these every day, but your project is not ours: try them first on something
you can undo.
