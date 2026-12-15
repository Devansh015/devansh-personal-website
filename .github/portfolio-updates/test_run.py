"""Exercise the calendar guards and commit/push transaction using local remotes."""

from datetime import datetime
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import run as updates


def at(value):
    return datetime.fromisoformat(value)


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.state = {"timezone": "America/Toronto", "first_date": "2026-12-06", "scheduled_hour": 12, "completed": []}

    def test_no_early_update_and_today_at_noon(self):
        for moment in ["2026-12-05T16:00:00-05:00", "2026-12-06T11:59:59-05:00"]:
            self.assertIsNone(updates.due_day(self.state, at(moment)))
        self.assertEqual(updates.due_day(self.state, at("2026-12-06T12:00:00-05:00")), 1)

    def test_same_day_retry_cannot_advance_and_utc_is_converted(self):
        self.state["completed"] = [{"day": 1, "eastern_date": "2026-12-06"}]
        self.assertIsNone(updates.due_day(self.state, at("2026-12-07T02:00:00+00:00")))
        self.assertEqual(updates.due_day(self.state, at("2026-12-07T17:00:00+00:00")), 2)

    def test_failed_days_do_not_skip_tasks(self):
        self.assertEqual(updates.due_day(self.state, at("2026-12-10T12:00:00-05:00")), 1)
        self.state["completed"] = [{"day": 1, "eastern_date": "2026-12-10"}]
        self.assertIsNone(updates.due_day(self.state, at("2026-12-10T12:00:00-05:00")))
        self.assertEqual(updates.due_day(self.state, at("2026-12-11T12:00:00-05:00")), 2)

    def test_delayed_scheduled_run_can_apply_an_overdue_task_before_noon(self):
        # Replay the ledger and actual starts of the silently skipped runs.
        self.state["completed"] = [
            {"day": 1, "eastern_date": "2026-12-06"},
            {"day": 2, "eastern_date": "2026-12-08"},
        ]
        for moment in ["2026-12-10T06:44:17+00:00", "2026-12-15T13:15:45+00:00"]:
            with self.subTest(moment=moment):
                self.assertEqual(updates.due_day(self.state, at(moment)), 3)
        self.state["completed"].append({"day": 3, "eastern_date": "2026-12-15"})
        self.assertIsNone(updates.due_day(self.state, at("2026-12-15T20:30:00+00:00")))
        self.assertEqual(updates.due_day(self.state, at("2026-12-16T06:00:00+00:00")), 4)

    def test_eastern_daylight_saving_time(self):
        self.state["first_date"] = "2027-07-01"
        self.assertIsNone(updates.due_day(self.state, at("2027-07-01T15:59:59+00:00")))
        self.assertEqual(updates.due_day(self.state, at("2027-07-01T16:00:00+00:00")), 1)

    def test_all_done_and_naive_clocks(self):
        self.state["completed"] = [{"day": n} for n in range(1, 5)]
        self.assertIsNone(updates.due_day(self.state, at("2026-12-11T12:00:00-05:00")))
        with self.assertRaises(ValueError):
            updates.due_day(self.state, datetime(2026, 12, 6, 12))


class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "site"
        self.remote = Path(self.temp.name) / "remote.git"
        self.root.mkdir()
        tracked = updates.command("git", "ls-tree", "-r", "--name-only", "HEAD", capture=True).splitlines()
        for name in tracked:
            source = updates.ROOT / name
            if source.is_file() and not name.startswith(".github/"):
                target = self.root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
        shutil.copytree(updates.ROOT / ".github", self.root / ".github",
                        ignore=shutil.ignore_patterns("__pycache__"))
        # Tests always start before Day 1, even when running on later daily commits.
        original_files = updates.command("git", "log", "--format=%H", "--", str(updates.STATE_PATH), capture=True).splitlines()
        if original_files:
            initial = original_files[-1]
            for name in tracked:
                if name.startswith(("app/", "docs/", "public/")):
                    result = subprocess.run(["git", "show", f"{initial}:{name}"], cwd=updates.ROOT,
                                            capture_output=True, check=False)
                    if result.returncode == 0:
                        target = self.root / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(result.stdout)
            # Deleted Easter egg files are no longer in HEAD's tree on Day 4.
            for name in ["app/Interstellar.tsx", "docs/interstellar-assets.md",
                         "public/images/interstellar/gargantua.webp", "public/images/interstellar/endurance.webp"]:
                result = subprocess.run(["git", "show", f"{initial}:{name}"], cwd=updates.ROOT, capture_output=True, check=True)
                target = self.root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(result.stdout)
        state_path = self.root / updates.STATE_PATH
        state = json.loads(state_path.read_text())
        state["completed"] = []
        state_path.write_text(json.dumps(state, indent=2) + "\n")
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Portfolio test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("add", ".")
        self.git("commit", "-m", "Initial fixture")
        subprocess.run(["git", "init", "--bare", "-b", "main", str(self.remote)], check=True, capture_output=True)
        self.git("remote", "add", "origin", str(self.remote))
        self.git("push", "-u", "origin", "main")
        self.initial = self.git("rev-parse", "HEAD")
        self.real_command = updates.command

    def git(self, *args):
        result = subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True)
        return result.stdout.strip()

    def remote_state(self):
        data = subprocess.run(["git", "--git-dir", str(self.remote), "show", f"main:{updates.STATE_PATH}"],
                              check=True, capture_output=True, text=True)
        return json.loads(data.stdout)

    def fake_npm(self, *args, **kwargs):
        if args[0] == "npm":
            return None
        return self.real_command(*args, **kwargs)

    def test_four_days_are_separate_and_duplicates_are_noops(self):
        original_resume = (self.root / "public/Devansh_JainResume.pdf").read_bytes()
        with patch.object(updates, "command", side_effect=self.fake_npm), patch.object(updates, "disable_workflow") as disable:
            for day in range(1, 5):
                moment = at(f"2026-12-{day + 5:02d}T12:00:00-05:00")
                updates.run(self.root, clock=lambda: moment)
                self.assertEqual(len(self.remote_state()["completed"]), day)
                head = self.git("rev-parse", "HEAD")
                updates.run(self.root, clock=lambda: moment)
                self.assertEqual(self.git("rev-parse", "HEAD"), head)
                if day == 1:
                    page = (self.root / "app/page.tsx").read_text()
                    self.assertIn("Fourth-year Computer Science student", page)
                    self.assertIn("Currently a Research Assistant", page)
                    self.assertIn("my third year of school", (self.root / "app/blog/posts.ts").read_text())
                if day < 3:
                    self.assertEqual((self.root / "public/Devansh_JainResume.pdf").read_bytes(), original_resume)
                if day >= 2:
                    self.assertIn("Currently a Cloud and DevOps Engineer Intern at TD.", (self.root / "app/page.tsx").read_text())
                    self.assertIn('position: "Research Assistant"', (self.root / "app/experience/page.tsx").read_text())
                if day == 3:
                    self.assertEqual(len(updates.verify_resume(self.root, self.remote_state())), 2)
                if day < 4:
                    self.assertTrue((self.root / "app/Interstellar.tsx").exists())
                    disable.assert_not_called()
            self.assertEqual(self.git("rev-list", "--count", f"{self.initial}..HEAD"), "4")
            self.assertFalse((self.root / "app/Interstellar.tsx").exists())
            self.assertIn(".dark-starfield", (self.root / "app/globals.css").read_text())
            self.assertNotIn("interstellar", (self.root / "app/globals.css").read_text())
            self.assertEqual(disable.call_count, 2)  # Day 4, plus the completed rerun.

    def test_failed_build_does_not_commit_or_advance_remote(self):
        def fail_build(*args, **kwargs):
            if args[:3] == ("npm", "run", "build"):
                raise subprocess.CalledProcessError(1, args)
            return self.fake_npm(*args, **kwargs)
        with patch.object(updates, "command", side_effect=fail_build):
            with self.assertRaises(subprocess.CalledProcessError):
                updates.run(self.root, clock=lambda: at("2026-12-06T12:00:00-05:00"))
        self.assertEqual(self.git("rev-parse", "HEAD"), self.initial)
        self.assertEqual(self.remote_state()["completed"], [])

    def test_failed_push_does_not_advance_remote(self):
        def fail_push(*args, **kwargs):
            if args[:2] == ("git", "push"):
                raise subprocess.CalledProcessError(1, args)
            return self.fake_npm(*args, **kwargs)
        with patch.object(updates, "command", side_effect=fail_push):
            with self.assertRaises(subprocess.CalledProcessError):
                updates.run(self.root, clock=lambda: at("2026-12-06T12:00:00-05:00"))
        self.assertEqual(self.remote_state()["completed"], [])

    def test_uncommitted_work_is_preserved(self):
        (self.root / "README.md").write_text("Work in progress\n")
        with self.assertRaisesRegex(ValueError, "clean checkout"):
            updates.run(self.root, clock=lambda: at("2026-12-06T12:00:00-05:00"))
        self.assertEqual((self.root / "README.md").read_text(), "Work in progress\n")


if __name__ == "__main__":
    unittest.main()
