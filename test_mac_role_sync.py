"""Run python3 -m unittest test_mac_role_sync in the dotfiles checkout."""

import plistlib
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import mac_role_sync as app


class RoleSyncTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.remote).decode().strip()

    def publish(self):
        self.git("add", ".")
        self.git("-c", "user.name=test", "-c", "user.email=t@example.com", "commit", "-qm", "update")
        return self.git("rev-parse", "HEAD")

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="roles test ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.remote = self.home / "upstream"
        self.remote.mkdir()
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        for path in [app.RULE, *(f"skills/{name}/SKILL.md" for name in app.NAMES)]:
            target = self.remote / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(Path(__file__).parent / path, target)
        self.current = self.publish()
        base = self.home / ".local/share/coder-dotfiles"
        state = base / "role-sync"
        state.mkdir(parents=True)
        overrides = patch.multiple(
            app,
            HOME=self.home,
            BASE=base,
            STATE=state,
            REMOTE=str(self.remote),
            INITIAL=self.current,
            SCRIPT=state / "sync.py",
            PLIST=self.home / "job.plist",
        )
        overrides.start()
        self.addCleanup(overrides.stop)
        self.rule = self.home / "checkout" / app.RULE
        self.rule.parent.mkdir(parents=True)
        self.rule.write_bytes((self.remote / app.RULE).read_bytes().split(b"\n# T3 roles")[0])
        for alias in (".claude/rules/writing.md", ".codex/AGENTS.md", ".gemini/GEMINI.md"):
            path = self.home / alias
            path.parent.mkdir(parents=True)
            path.symlink_to(self.rule)

    def test_new_mac_then_hourly_update(self):
        self.assertEqual(app.sync(), self.current)
        self.assertEqual(self.rule.read_bytes(), (self.remote / app.RULE).read_bytes())
        skill = app.BASE / "skills/spin-off/SKILL.md"
        stamp = skill.stat().st_ino
        app.sync()
        self.assertEqual(skill.stat().st_ino, stamp)
        self.rule.write_text(self.rule.read_text().replace("# T3 roles", "# Local\n\nKeep.\n\n# T3 roles"))
        upstream = self.remote / app.RULE
        upstream.write_text(upstream.read_text().replace("# Writing", "# New writing") + "New role detail.\n")
        for name in app.NAMES:
            with (self.remote / "skills" / name / "SKILL.md").open("a") as f:
                f.write("New detail.\n")
        (self.remote / "other").write_text("unrelated")
        rev = self.publish()
        self.assertEqual(app.sync(), rev)
        for catalog in app.CATALOGS:
            for name in app.NAMES:
                linked = self.home / catalog / name / "SKILL.md"
                self.assertEqual(
                    linked.read_bytes(), (self.remote / "skills" / name / "SKILL.md").read_bytes()
                )
        self.assertIn("# Local", self.rule.read_text())
        self.assertTrue(self.rule.read_text().startswith("# Writing\n"))
        self.assertTrue(self.rule.read_text().endswith("New role detail.\n"))
        self.assertFalse((app.BASE / "other").exists())
        self.assertTrue((self.home / ".codex/AGENTS.md").is_symlink())

    def test_local_edits_stop_the_whole_update(self):
        app.sync()
        first = app.BASE / "skills/chief-of-staff/SKILL.md"
        old = first.read_bytes()
        (self.remote / "skills/chief-of-staff/SKILL.md").write_bytes(old + b"New detail.\n")
        self.publish()
        for path in (self.rule, app.BASE / "skills/spin-off/SKILL.md"):
            previous = path.read_bytes()
            path.write_bytes(previous + b"My edit.\n")
            with self.assertRaises(ValueError):
                app.sync()
            self.assertEqual(first.read_bytes(), old)
            self.assertEqual(path.read_bytes(), previous + b"My edit.\n")
            path.write_bytes(previous)

    def test_other_catalog_and_missing_rule_are_safe(self):
        occupied = self.home / ".codex/skills/spin-off"
        occupied.mkdir(parents=True)
        with self.assertRaises(ValueError):
            app.sync()
        self.assertFalse((app.BASE / "skills").exists())
        occupied.rmdir()
        (self.home / ".codex/AGENTS.md").unlink()
        with self.assertRaises(FileNotFoundError):
            app.sync()

    def test_invalid_data_then_offline_preserves_last_version(self):
        app.sync()
        (self.remote / "skills/coordinator/SKILL.md").write_text("bad data")
        self.publish()
        with self.assertRaises(ValueError):
            app.sync()
        with patch.object(app, "REMOTE", str(self.home / "offline")):
            with self.assertRaises(subprocess.CalledProcessError):
                app.sync()
        self.assertEqual(app.git("rev-parse", "refs/heads/installed").decode().strip(), self.current)
        self.assertNotEqual((app.BASE / "skills/coordinator/SKILL.md").read_text(), "bad data")

    def test_existing_manual_install(self):
        self.rule.write_bytes((self.remote / app.RULE).read_bytes())
        for name in app.NAMES:
            target = app.BASE / "skills" / name / "SKILL.md"
            target.parent.mkdir(parents=True)
            target.write_bytes((self.remote / "skills" / name / "SKILL.md").read_bytes())
        self.assertEqual(app.sync(), self.current)
        self.assertEqual(self.rule.read_bytes().count(b"# T3 roles"), 1)

    def test_login_job_and_uninstall(self):
        with (
            patch.object(app.sys, "platform", "darwin"),
            patch.object(app, "sync", return_value=self.current),
            patch.object(app.subprocess, "run") as run,
        ):
            run.return_value.returncode = 0
            app.main("install")
            job = plistlib.loads(app.PLIST.read_bytes())
            self.assertEqual(job["StartInterval"], 3600)
            self.assertTrue(job["RunAtLoad"])
            self.assertEqual(job["ProgramArguments"], [app.sys.executable, str(app.SCRIPT), "sync"])
            self.assertEqual(app.SCRIPT.read_bytes(), Path(app.__file__).read_bytes())
            run.assert_any_call(["/bin/launchctl", "bootstrap", app.DOMAIN, str(app.PLIST)], check=True)
            run.return_value.returncode = 0
            app.main("uninstall")
            run.assert_called_with(["/bin/launchctl", "bootout", f"{app.DOMAIN}/{app.LABEL}"], check=True)
            self.assertFalse(app.PLIST.exists())
            self.assertTrue(app.SCRIPT.exists())
