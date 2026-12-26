"""Run python3 -m unittest test_billing_cleanup. The database tests start their own Postgres container."""

import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).parent / "agent-env/billing-cleanup"
DAY = 86400


class Case(unittest.TestCase):
    container = "billing-cleanup-no-such-container"

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="billing cleanup ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.keep = self.home / ".config/billing-cleanup/keep.txt"
        self.keep.parent.mkdir(parents=True)
        self.keep.write_text("# kept by hand\ntest_keep_*\n")
        self.state = self.home / ".local/state/billing-cleanup/databases.json"

    def command(self, *args):
        return [str(SCRIPT), "--container", self.container, *args]

    def run_job(self, *args, code=0):
        done = subprocess.run(
            self.command(*args), env={**os.environ, "HOME": str(self.home)}, capture_output=True, text=True
        )
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout


class CacheTest(Case):
    def cache(self, worktree, days=8, extra=None):
        folder = self.home / worktree
        (folder / ".git").mkdir(parents=True)
        cache = folder / ".mypy_cache"
        (cache / "3.11").mkdir(parents=True)
        (cache / "3.11/a.data.json").write_text("x" * 5000)
        if extra:
            (cache / extra).write_text("mine")
        self.age(cache, days)
        return cache

    def age(self, cache, days):
        when = time.time() - days * DAY
        for path in [*cache.rglob("*"), cache]:
            os.utime(path, (when, when))

    def test_removes_only_old_caches(self):
        old = self.cache("dev/old")
        nested = self.cache(".t3/worktrees/project/thread")
        recent = self.cache("dev/recent", days=6)
        one_new_file = self.cache("dev/one-new-file")
        os.utime(one_new_file / "3.11/a.data.json")
        elsewhere = self.cache("other/place")
        strange = self.cache("dev/strange", extra="notes.txt")
        dry = self.run_job("--dry-run")
        self.assertIn(f"would remove {old}", dry)
        self.assertTrue(old.exists())
        output = self.run_job()
        self.assertIn(f"removed {old}", output)
        self.assertFalse(old.exists() or nested.exists())
        self.assertTrue(all(path.exists() for path in (recent, one_new_file, elsewhere, strange)))
        self.assertTrue((self.home / "dev/old/.git").exists())

    def test_leaves_symlinks_alone(self):
        target = self.cache("other/real")
        (self.home / "dev/linked").mkdir(parents=True)
        (self.home / "dev/linked/.mypy_cache").symlink_to(target)
        (self.home / "dev/linked-folder").symlink_to(self.home / "other")
        inside = self.cache("dev/links-inside")
        (inside / "3.11/out").symlink_to(self.home / "other")
        os.utime(inside / "3.11/out", (0, 0), follow_symlinks=False)
        self.age(inside / "3.11", 8)
        os.utime(inside, (0, 0))
        self.run_job()
        self.assertTrue((target / "3.11/a.data.json").exists())
        self.assertTrue((self.home / "dev/linked/.mypy_cache").is_symlink())
        self.assertFalse(inside.exists())

    def test_leaves_worktrees_with_a_process(self):
        by_folder = self.cache("dev/app")
        by_argument = self.cache("dev/named")
        similar_name = self.cache("dev/app-2")
        (self.home / "dev/app/src").mkdir()
        quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        processes = [
            subprocess.Popen(["sleep", "60"], cwd=self.home / "dev/app/src"),
            subprocess.Popen(["tail", "-f", "/dev/null", str(self.home / "dev/named/.git")], **quiet),
        ]
        try:
            self.run_job()
        finally:
            for process in processes:
                process.kill()
                process.wait()
        self.assertTrue(by_folder.exists() and by_argument.exists())
        self.assertFalse(similar_name.exists())
        self.run_job()
        self.assertFalse(by_folder.exists() or by_argument.exists())


class DatabaseTest(Case):
    container = f"billing-cleanup-test-{os.getpid()}"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        env = ["-e", "POSTGRES_USER=posthog_billing", "-e", "POSTGRES_PASSWORD=x"]
        start = ["docker", "run", "--rm", "-d", "--name", cls.container, "--tmpfs", "/var/lib/postgresql/data", *env]
        subprocess.run([*start, "postgres:11-alpine"], check=True, stdout=subprocess.DEVNULL)
        cls.addClassCleanup(subprocess.run, ["docker", "rm", "-f", cls.container], stdout=subprocess.DEVNULL)
        for _ in range(60):
            # The image restarts Postgres once during setup, and only the final server listens on TCP.
            if subprocess.run(["docker", "exec", cls.container, "pg_isready", "-qh", "127.0.0.1"]).returncode == 0:
                return
            time.sleep(0.5)
        raise RuntimeError("Postgres did not start")

    def sql(self, statement, database="postgres"):
        command = ["docker", "exec", "-i", self.container, "psql", "-XqAt", "-v", "ON_ERROR_STOP=1"]
        command += ["-U", "posthog_billing", "-d", database]
        return subprocess.run(command, input=statement, check=True, capture_output=True, text=True).stdout.strip()

    def names(self):
        return set(self.sql("select datname from pg_database where datname not in ('postgres')").split())

    def oid(self, name):
        return self.sql(f"select oid from pg_database where datname = '{name}'")

    def create(self, name):
        self.sql(f'drop database if exists "{name}"')
        self.sql(f'create database "{name}"')
        self.addCleanup(self.sql, f'drop database if exists "{name}"')
        self.sql("create table t (id int); insert into t values (1)", name)
        time.sleep(0.6)  # Postgres reports a session's counters at most every half second.

    def age_files(self, *names, days=4):
        self.sql("checkpoint")
        when = time.strftime("%Y%m%d%H%M", time.gmtime(time.time() - days * DAY))
        for name in names:
            folder = f"/var/lib/postgresql/data/base/{self.oid(name)}"
            script = f"find {folder} -type f -exec touch -t {when} {{}} +"
            subprocess.run(["docker", "exec", "-e", "TZ=UTC", self.container, "sh", "-c", script], check=True)

    def age_state(self, days=4):
        state = json.loads(self.state.read_text())
        self.state.write_text(
            json.dumps({oid: [counters, since - days * DAY] for oid, (counters, since) in state.items()})
        )

    def idle(self, *names):
        """Make these databases look unused for 4 days."""
        for name in names:
            self.create(name)
        self.age_files(*names)
        self.run_job()
        self.age_state()

    def test_drops_only_idle_test_databases(self):
        self.idle(
            "test_idle", "test_keep_me", "contest_idle", "test_odd.name", "test_read", "test_written", "test_connected"
        )
        self.assertIn("test_idle", self.names())  # The first run has no history, so it only records.
        self.sql("select * from t", "test_read")
        self.sql("begin; insert into t values (2); rollback", "test_written")
        self.create("test_new")
        self.age_files("test_read", "test_written", "test_new")
        client = ["docker", "exec", self.container, "psql", "-U", "posthog_billing", "-d"]
        self.assertIn("would drop test_idle", self.run_job("--dry-run"))
        self.assertIn("test_idle", self.names())
        self.keep.write_text("test_keep_*\ntest_connected\n")  # Kept ones may stay connected without blocking the job.
        session = subprocess.Popen([*client, "test_connected", "-c", "select pg_sleep(4)"], stdout=subprocess.DEVNULL)
        time.sleep(0.5)
        output = self.run_job()
        self.assertIsNone(session.poll())
        session.wait()
        self.assertIn("dropped test_idle", output)
        left = {
            "test_keep_me",
            "contest_idle",
            "test_odd.name",
            "test_read",
            "test_written",
            "test_connected",
            "test_new",
        }
        self.assertEqual(self.names() - {"posthog_billing", "template0", "template1"}, left)

    def test_recent_writes_count_even_if_the_counters_do_not_move(self):
        self.idle("test_ddl")
        self.sql("create table later (id int)", "test_ddl")
        self.sql("checkpoint")
        self.assertNotIn("dropped", self.run_job())
        self.assertIn("test_ddl", self.names())

    def test_waits_for_tests_then_sees_the_database_was_used(self):
        self.idle("test_idle", "test_reused")
        self.create("test_running")
        script = "select pg_sleep(5)"
        client = ["docker", "exec", self.container, "psql", "-U", "posthog_billing", "-d", "test_running", "-c", script]
        session = subprocess.Popen(client, stdout=subprocess.DEVNULL)
        time.sleep(0.5)
        env = {**os.environ, "HOME": str(self.home)}
        job = subprocess.Popen(self.command(), env=env, stdout=subprocess.PIPE, text=True)
        time.sleep(2.5)
        self.assertIn("test_idle", self.names())
        self.sql("select * from t", "test_reused")
        self.sql("select * from t", "test_idle")
        self.assertIsNone(session.poll())
        output, _ = job.communicate(timeout=60)
        self.assertIn("kept test_idle: used since the check", output)
        self.assertLessEqual({"test_idle", "test_reused", "test_running"}, self.names())

    def test_a_database_recreated_under_the_same_name_is_safe(self):
        self.idle("test_idle")
        old = self.oid("test_idle")
        self.create("test_idle")
        self.assertNotEqual(self.oid("test_idle"), old)
        self.assertNotIn("dropped", self.run_job())
        # The same swap at the last moment, after every check has passed.
        job = {"__name__": "job", "__file__": str(SCRIPT)}
        exec(compile(SCRIPT.read_text(), str(SCRIPT), "exec"), job)
        with self.assertRaisesRegex(RuntimeError, "division by zero"):
            job["drop"](job["Postgres"](self.container), old, "test_idle")
        self.assertIn("test_idle", self.names())
        self.assertNotIn(f"test_dropping_{old}", self.names())

    def test_a_connected_database_cannot_be_dropped(self):
        self.create("test_busy")
        client = ["docker", "exec", self.container, "psql", "-U", "posthog_billing", "-d", "test_busy", "-c"]
        session = subprocess.Popen([*client, "select pg_sleep(8)"], stdout=subprocess.DEVNULL)
        time.sleep(0.5)
        job = {"__name__": "job", "__file__": str(SCRIPT)}
        exec(compile(SCRIPT.read_text(), str(SCRIPT), "exec"), job)
        with self.assertRaisesRegex(RuntimeError, "being accessed by other users"):
            job["drop"](job["Postgres"](self.container), self.oid("test_busy"), "test_busy")
        session.wait()
        self.assertIn("test_busy", self.names())

    def test_finishes_a_drop_that_was_cut_off(self):
        self.idle("test_idle")
        leftover = f"test_dropping_{self.oid('test_idle')}"
        self.addCleanup(self.sql, f"drop database if exists {leftover}")
        self.sql(f"alter database test_idle rename to {leftover}")
        self.assertIn(f"dropped {leftover}", self.run_job())
        self.assertNotIn(leftover, self.names())

    def test_reports_failure_when_docker_or_its_history_is_unreadable(self):
        self.idle("test_idle")
        with patch.dict(os.environ, DOCKER_HOST="unix:///nonexistent.sock"):
            self.assertIn("databases: failed", self.run_job(code=1))
        self.state.write_text("not json")
        self.assertIn("databases: failed", self.run_job(code=1))
        self.assertIn("test_idle", self.names())

    def test_gives_up_when_tests_never_stop(self):
        self.idle("test_idle")
        self.create("test_running")
        client = ["docker", "exec", self.container, "psql", "-U", "posthog_billing", "-d", "test_running", "-c"]
        session = subprocess.Popen([*client, "select pg_sleep(5)"], stdout=subprocess.DEVNULL)
        time.sleep(0.5)
        job = {"__name__": "job", "__file__": str(SCRIPT)}
        exec(compile(SCRIPT.read_text(), str(SCRIPT), "exec"), job)
        self.assertFalse(job["wait_for_tests"](job["Postgres"](self.container), [], time.time() - 1))
        self.assertTrue(job["wait_for_tests"](job["Postgres"](self.container), ["test_run*"], time.time() - 1))
        session.wait()

    def test_no_keep_list_means_no_drops(self):
        self.idle("test_idle")
        self.keep.unlink()
        self.assertIn("keep.txt is missing", self.run_job(code=1))
        self.assertIn("test_idle", self.names())


if __name__ == "__main__":
    unittest.main()
