"""find-reports.py and quick-open.py, run on a throwaway work folder.

  python3 -m unittest discover tests

FIND_REPORTS and QUICK_OPEN point the tests at other copies (to see a broken one fail). A copy of
quick-open.py loads the find-reports.py of its own tree.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / "skills"
FIND = Path(os.environ.get("FIND_REPORTS") or SKILLS / "session-report/scripts/find-reports.py")
HOOK = Path(os.environ.get("QUICK_OPEN") or SKILLS / "session-start/hooks/quick-open.py")
FOLDER = "clients/acme/site"
CLOSING = ("Context from the quick-open hook: don't recite it; use it when asked where things stand. "
           "The full briefing is /session-start.")
BODY = """## What was done
- secret detail

## Open loops
- call Acme

## Next step
Send the quote.

## What didn't work (don't retry)
- the old API — 404"""


def day(ago):
    return (date.today() - timedelta(days=ago)).isoformat()


def git(root, *args, when=None):
    env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when) if when else None
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t",
                    "-c", "commit.gpgsign=false", *args], check=True, env=env, capture_output=True)


class Work(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(os.path.realpath(temp.name)) / "work"
        (self.root / "_sessions").mkdir(parents=True)
        (self.root / FOLDER).mkdir(parents=True)
        git(self.root / FOLDER, "init", "-q")
        (self.root / "_docs").mkdir()
        (self.root / "_docs/AGENTS.md").write_text("manual")

    def report(self, ago, topic, body=BODY, folders=f"folders:\n  - {FOLDER}"):
        path = self.root / f"_sessions/{day(ago)}-session-{topic}.md"
        path.write_text(f"---\ndate: {day(ago)}\ntopic: {topic}\n{folders}\n---\n\n{body}\n")
        return path


class FindReports(Work):
    def find(self, folder, *args, cwd=None):
        return subprocess.run([sys.executable, "-I", str(FIND), folder, *args], cwd=cwd or self.root,
                              capture_output=True, text=True, timeout=10)

    def topics(self, folder, *args, **kwargs):
        done = self.find(folder, *args, **kwargs)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return [line.split("\t")[::2] for line in done.stdout.splitlines()]

    def test_find_prefix(self):
        self.report(1, "site")
        self.report(2, "other", folders="folders:\n  - clients/acme-bis")
        self.assertEqual(self.topics("clients/acme"), [["prefix", "site"]])
        self.assertEqual(self.find("clients/acme").stdout,
                         f"prefix\t_sessions/{day(1)}-session-site.md\tsite\n")

    def test_find_probably_only_without_prefix(self):
        self.report(1, "moved", folders="folders:\n  - old/site")
        self.assertEqual(self.topics(FOLDER), [["probably", "moved"]])
        self.report(2, "here")
        self.assertEqual(self.topics(FOLDER), [["prefix", "here"]])

    def test_find_absolute_folder(self):
        self.report(1, "site")
        self.assertEqual(self.topics(str(self.root / FOLDER)), [["prefix", "site"]])
        self.assertEqual(self.topics(str(self.root)), [["prefix", "site"]])

    def test_find_probably_last_segment_only(self):
        self.report(1, "deeper", folders="folders:\n  - archive/acme/site")
        self.assertEqual(self.topics("clients/acme"), [])

    def test_find_inherit_at_the_root_takes_root_reports_only(self):
        self.report(1, "beta", folders="folders:\n  - clients/beta")
        self.report(2, "root", folders="folders:\n  - .\n  - clients/acme")
        self.assertEqual(self.topics(".", "--inherit"), [["prefix", "root"]])
        self.assertEqual(self.topics(str(self.root), "--inherit", "--n", "1"), [["prefix", "root"]])
        self.assertEqual(self.topics("clients/beta", "--inherit"), [["prefix", "beta"]])
        skill = (SKILLS / "session-report/SKILL.md").read_text()
        self.assertIn("<folder> --n 2 --inherit", skill)

    def test_find_one_line_folders(self):
        self.report(1, "line", folders=f"folders: {FOLDER}")
        self.report(2, "empty", folders="folders: # none yet")
        self.assertEqual(self.topics(FOLDER), [["prefix", "line"]])

    def test_find_dot_matches_all(self):
        self.report(1, "a")
        self.report(2, "b", folders="folders: [.]")
        self.assertEqual(self.topics("."), [["prefix", "a"], ["prefix", "b"]])
        self.assertEqual(self.topics(".", "--n", "1"), [["prefix", "a"]])

    def test_find_inline_and_block_folders(self):
        self.report(1, "inline", folders=f'folders: [perso, "{FOLDER}/"]')
        self.report(2, "block", folders=f"folders:\n- perso\n- {FOLDER}  # the site")
        self.report(3, "spaces", folders="folders:\n  - clients/Big Co")
        self.assertEqual(self.topics(FOLDER), [["prefix", "inline"], ["prefix", "block"]])
        self.assertEqual(self.topics("clients/Big Co"), [["prefix", "spaces"]])

    def test_find_same_day_order_by_first_commit(self):
        git(self.root, "init", "-q")
        for name, when in [("zz-first", "2026-01-01T09:00:00"), ("aa-second", "2026-01-01T10:00:00")]:
            path = self.report(1, name)
            git(self.root, "add", str(path))
            git(self.root, "commit", "-qm", name, when=when)
        os.utime(self.root / f"_sessions/{day(1)}-session-zz-first.md")
        self.assertEqual([t for _, t in self.topics(FOLDER)], ["aa-second", "zz-first"])

    def test_find_same_day_order_by_file_time(self):
        for name, at in [("zz-first", 1000), ("aa-second", 2000)]:
            os.utime(self.report(1, name), (at, at))
        self.assertEqual([t for _, t in self.topics(FOLDER)], ["aa-second", "zz-first"])

    def test_find_root_by_walking_up_or_flag(self):
        self.report(1, "a")
        self.assertEqual(self.topics(FOLDER, cwd=self.root / FOLDER), [["prefix", "a"]])
        self.assertEqual(self.topics(FOLDER, "--root", str(self.root), cwd=self.root.parent), [["prefix", "a"]])

    def test_find_without_sessions_folder(self):
        done = self.find(".", cwd=self.root.parent)
        self.assertEqual((done.returncode, done.stdout), (2, ""))
        self.assertIn(f"no _sessions/ folder above {self.root.parent}", done.stderr)

    def test_find_skips_broken_report(self):
        (self.root / f"_sessions/{day(0)}-session-none.md").write_text("no front matter")
        (self.root / f"_sessions/{day(0)}-session-bytes.md").write_bytes(b"\xff\xfe---\nfolders: [\n")
        self.report(1, "good")
        self.assertEqual(self.topics("."), [["prefix", "good"]])


class Where(Work):
    def run_script(self, *args, cwd=None):
        done = subprocess.run([sys.executable, "-I", str(FIND), *args], cwd=cwd or self.root,
                              capture_output=True, text=True, timeout=10)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout.rstrip("\n")

    def suggest(self, path):
        home = self.root.parent / "home"
        (home / path).mkdir(parents=True, exist_ok=True)
        out = self.run_script("--suggest-root", "--cwd", str(home / path), "--home", str(home))
        return Path(out).relative_to(home).as_posix()

    def test_suggest_highest_folder_below_home(self):
        self.assertEqual(self.suggest("work/clients/acme/site"), "work")

    def test_suggest_one_deeper_in_documents_desktop_downloads(self):
        for name in ("Documents", "Desktop", "Downloads"):
            self.assertEqual(self.suggest(f"{name}/projects/acme/site"), f"{name}/projects")

    def test_suggest_one_deeper_in_icloud(self):
        drive = "Library/Mobile Documents/com~apple~CloudDocs"
        self.assertEqual(self.suggest(f"{drive}/work/x"), f"{drive}/work")

    def test_suggest_home_itself(self):
        self.assertEqual(self.suggest("."), ".")

    def home(self, cwd, *repos):
        """The suggestion, from `cwd` in a throwaway home where `repos` are git repositories."""
        home = self.root.parent / "home"
        for path in (cwd, *(f"{r}/.git" for r in repos)):
            (home / path).mkdir(parents=True, exist_ok=True)
        out = self.run_script("--suggest-root", "--cwd", str(home / cwd), "--home", str(home))
        return Path(out).relative_to(home).as_posix()

    def test_suggest_never_the_repo_directly_in_home(self):
        self.assertEqual(self.home("site/src", "site"), ".")

    def test_suggest_never_the_repo_in_documents(self):
        self.assertEqual(self.home("Documents/site", "Documents/site"), "Documents")

    def test_suggest_keeps_a_git_work_folder_with_projects_inside(self):
        self.assertEqual(self.home("work/clients/acme/site", "work", "work/clients/acme/site"), "work")
        self.assertEqual(self.home("work", "work"), "work")

    def test_suggest_outside_home_goes_above_the_repo(self):
        repo = self.root.parent / "volume/code/site"
        (repo / ".git").mkdir(parents=True)
        (repo / "src").mkdir()
        out = self.run_script("--suggest-root", "--cwd", str(repo / "src"), "--home", str(self.root.parent / "home"))
        self.assertEqual(Path(out), repo.parent)

    def check(self, folder, cwd):
        return subprocess.run([sys.executable, "-I", str(FIND), "--check-root", str(folder), "--cwd", str(cwd)],
                              capture_output=True, text=True, timeout=10).returncode

    def test_check_root_above(self):
        self.assertEqual(self.check(self.root, self.root / FOLDER), 0)

    def test_check_root_equal(self):
        self.assertEqual(self.check(f"{self.root}/", self.root), 0)

    def test_check_root_sibling(self):
        self.assertEqual(self.check(self.root / "_docs", self.root / FOLDER), 3)
        self.assertEqual(self.check(self.root / FOLDER, self.root), 3)

    def test_check_root_folder_elsewhere(self):
        self.assertEqual(self.check("~/notes", self.root / FOLDER), 3)

    def test_where(self):
        self.assertEqual(self.run_script("--where", cwd=self.root / FOLDER),
                         f"root\t{self.root}\nproject\t{FOLDER}")
        self.assertEqual(self.run_script("--where", str(self.root / "_docs")), f"root\t{self.root}\nproject\t.")
        self.assertEqual(self.run_script("--where", cwd=self.root.parent), "root\tnone")

    def test_where_skips_only_the_folder_s_own_underscore(self):
        old = self.root / "_archive/oldsite"
        (old / "notes").mkdir(parents=True)
        (old / "CLAUDE.md").write_text("x")
        self.assertEqual(self.run_script("--where", str(old / "notes")).split("\n")[1], "project\t_archive/oldsite")

    def test_skills_ask_for_no_shell_loop(self):
        for name in ("session-report", "session-start"):
            text = (SKILLS / name / "SKILL.md").read_text()
            for block in text.split("```")[1::2]:
                if block.startswith("bash"):
                    self.assertEqual(len(block.strip().splitlines()), 2, block)
                    for word in (";", "&&", "while ", "for "):
                        self.assertNotIn(word, block)
            self.assertIn("--where", text)


class QuickOpen(Work):
    def hook(self, source="startup", cwd=None, entrypoint="cli", stdin=None):
        env = dict(os.environ, CLAUDE_CODE_ENTRYPOINT=entrypoint)
        event = stdin or json.dumps({"source": source, "cwd": str(cwd or self.root / FOLDER)})
        done = subprocess.run([sys.executable, "-I", str(HOOK)], input=event, env=env,
                              capture_output=True, text=True, timeout=10)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return json.loads(done.stdout) if done.stdout else None

    def injected(self, **kwargs):
        out = self.hook(**kwargs)
        if not out:
            return ""
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")
        return out["hookSpecificOutput"]["additionalContext"]

    def message(self, **kwargs):
        return self.hook(**kwargs)["systemMessage"]

    def test_quick_report_found(self):
        self.report(1, "quote")
        self.assertEqual(self.injected(), (
            f"Last session report for {FOLDER}: _sessions/{day(1)}-session-quote.md ({day(1)}, quote).\n\n"
            "## Open loops\n- call Acme\n\n## Next step\nSend the quote.\n\n"
            f"## What didn't work (don't retry)\n- the old API — 404\n\n{CLOSING}"))

    def test_quick_message(self):
        self.report(1, "quote")
        self.assertEqual(self.message(), (
            f"Last session in {FOLDER}: {day(1)} · quote\nWorked on: secret detail\nOpen: call Acme\n"
            "Next: Send the quote.\nFull briefing: /session-start"))

    def test_quick_no_report(self):
        (self.root / FOLDER / "new.txt").write_text("x")
        self.assertEqual(self.message(), f"No session report for {FOLDER} yet.\nFull briefing: /session-start")
        self.assertIn(f"Uncommitted in {FOLDER}: 1 files\n?? new.txt", self.injected())

    def test_quick_dirty_repo_first_five(self):
        for i in range(7):
            (self.root / FOLDER / f"f{i}.txt").write_text("x")
        out = self.injected()
        self.assertIn("?? f4.txt\n…", out)
        self.assertNotIn("f5.txt", out)

    def test_quick_silent(self):
        self.report(1, "quote")
        self.assertTrue(self.injected(source="clear"))
        for kwargs in [{"source": "resume"}, {"source": "compact"}, {"entrypoint": ""},
                       {"entrypoint": "sdk-py"}, {"entrypoint": "sdk-cli"}, {"cwd": self.root.parent}]:
            with self.subTest(kwargs=kwargs):
                self.assertIsNone(self.hook(**kwargs))

    def test_quick_system_folder_is_not_a_project(self):
        self.report(1, "quote", folders="folders: [.]")
        self.assertIn("Last session report for .: ", self.injected(cwd=self.root / "_docs"))
        (self.root / FOLDER / "_docs").mkdir()
        (self.root / FOLDER / "_docs/CLAUDE.md").write_text("x")
        self.assertIn(f"No session report for {FOLDER} yet.", self.injected(cwd=self.root / FOLDER / "_docs"))

    def test_quick_underscore_parent_keeps_its_own_project(self):
        self.report(1, "beta", folders="folders: [.]")
        old = self.root / "_archive/oldsite"
        old.mkdir(parents=True)
        (old / "CLAUDE.md").write_text("x")
        self.assertIn("No session report for _archive/oldsite yet.", self.injected(cwd=old))

    def test_quick_cap(self):
        name = self.report(1, "big", "## Open loops\n" + "- a line of thirty characters\n" * 400).name
        out = self.injected()
        self.assertLessEqual(len(out), 4000)
        self.assertTrue(out.endswith(f"[cut: full report in _sessions/{name}]\n\n{CLOSING}"))

    def test_quick_update_sections(self):
        self.report(1, "long", BODY + "\n\n## Update 20:00\n\n### Next step\nInvoice instead.\n\n"
                                      "### Open loops (added)\n- and the logo")
        out = self.injected()
        self.assertIn("Invoice instead.", out)
        self.assertNotIn("Send the quote.", out)
        self.assertLess(out.index("- call Acme"), out.index("- and the logo"))

    def test_quick_previous_next_step_under_a_week(self):
        self.report(1, "new")
        older = self.report(6, "older", "## Next step\nBook the room.")
        self.assertIn(f"Before that: _sessions/{older.name} ({day(6)}). Next step:\nBook the room.", self.injected())
        older.unlink()
        self.report(7, "old", "## Next step\nBook the room.")
        self.assertNotIn("Before that", self.injected())

    def test_quick_never_raises(self):
        for stdin in ["not json", '{"source": "startup"}', "[]"]:
            with self.subTest(stdin=stdin):
                self.assertIsNone(self.hook(stdin=stdin))


if __name__ == "__main__":
    unittest.main()
