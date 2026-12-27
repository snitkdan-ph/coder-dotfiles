"""Run python3 -m unittest test_billing_cleanup. The database tests start their own Postgres container."""

import fcntl
import json
import os
import shutil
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


    def load_job(self):
        """The script's functions, with its paths inside the temporary home."""
        job = {"__name__": "job", "__file__": str(SCRIPT)}
        with patch.dict(os.environ, HOME=str(self.home)):
            exec(compile(SCRIPT.read_text(), str(SCRIPT), "exec"), job)
        return job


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

    def test_keeps_a_cache_it_cannot_read_in_full(self):
        cache = self.cache("dev/locked")
        (cache / "3.11/private").mkdir()
        self.age(cache, 8)
        (cache / "3.11/private").chmod(0)
        self.addCleanup((cache / "3.11/private").chmod, 0o700)
        self.assertIn(f"kept {cache}", self.run_job())
        self.assertTrue((cache / "3.11/a.data.json").exists())

    def test_skips_databases_without_docker(self):
        programs = self.home / "bin"
        programs.mkdir()
        for name in ("env", "python3"):
            (programs / name).symlink_to(shutil.which(name))
        with patch.dict(os.environ, PATH=str(programs)):
            self.assertIn("databases: skipped, Docker isn't installed", self.run_job())

    def test_a_second_run_stops_while_one_is_going(self):
        old = self.cache("dev/old")
        self.state.parent.mkdir(parents=True)
        with open(self.state.with_suffix(".lock"), "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertIn("another run is still going", self.run_job(code=1))
            self.assertIn(f"would remove {old}", self.run_job("--dry-run"))
        self.assertTrue(old.exists())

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

    def test_sees_an_open_file(self):
        cache = self.cache("dev/open")
        reader = "import os, time; f = open('3.11/a.data.json'); os.chdir('/'); print(1, flush=True); time.sleep(60)"
        process = subprocess.Popen(["python3", "-c", reader], cwd=cache, stdout=subprocess.PIPE)
        process.stdout.readline()
        try:
            self.assertIn("a process is using", self.run_job())
        finally:
            process.kill()
            process.communicate()
        self.assertTrue(cache.exists())

    def test_sees_a_process_through_a_symlinked_folder(self):
        cache = self.cache("disk/worktrees/project")
        (self.home / ".t3").symlink_to(self.home / "disk")
        process = subprocess.Popen(["sleep", "60"], cwd=cache.parent)
        try:
            self.assertIn("a process is using", self.run_job())
        finally:
            process.kill()
            process.wait()
        self.assertTrue(cache.exists())

    def test_skips_a_symlinked_root(self):
        cache = self.cache("other/real")
        (self.home / "dev").symlink_to(self.home / "other")
        self.assertIn("it's a symlink", self.run_job())
        self.assertTrue(cache.exists())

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
        # Without the vacuum, the first read of a new table also writes to its file.
        self.sql("create table t (id int); insert into t values (1); vacuum freeze", name)
        time.sleep(0.6)  # Postgres reports a session's counters at most every half second.

    def age_files(self, *names, days=4):
        self.sql("checkpoint")
        when = time.strftime("%Y%m%d%H%M", time.gmtime(time.time() - days * DAY))
        for name in names:
            folder = f"/var/lib/postgresql/data/base/{self.oid(name)}"
            script = f"find {folder} -type f -exec touch -t {when} {{}} +"
            subprocess.run(["docker", "exec", "-e", "TZ=UTC", self.container, "sh", "-c", script], check=True)

    def age_state(self, days=4, box_was_off=False):
        state = json.loads(self.state.read_text())
        state["databases"] = {oid: [used, since - days * DAY] for oid, (used, since) in state["databases"].items()}
        if box_was_off:
            state["ran"] -= days * DAY
        self.state.write_text(json.dumps(state))

    def idle(self, *names):
        """Make these databases look unused for 4 days, on a server the job already knows."""
        self.run_job()
        for name in names:
            self.create(name)
        self.idle_since_now(*names)

    def idle_since_now(self, *names):
        self.state.unlink(missing_ok=True)
        listed = self.keep.read_text()
        self.run_job()  # The first run on a server adds these to the keep list.
        self.keep.write_text(listed)
        self.run_job()
        self.age_files(*names)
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
        self.sql("alter table t rename column id to number", "test_ddl")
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
        session.wait()
        self.assertIn("kept test_idle: used since the check", output)
        self.assertLessEqual({"test_idle", "test_reused", "test_running"}, self.names())

    def test_a_database_recreated_under_the_same_name_is_safe(self):
        self.idle("test_idle")
        old = self.oid("test_idle")
        self.create("test_idle")
        self.assertNotEqual(self.oid("test_idle"), old)
        self.assertNotIn("dropped", self.run_job())
        # The same swap at the last moment, after every check has passed.
        job = self.load_job()
        with self.assertRaisesRegex(RuntimeError, "division by zero"):
            job["drop"](job["Postgres"](self.container), old, "test_idle", "", "")
        self.assertIn("test_idle", self.names())
        self.assertNotIn(f"test_dropping_{old}", self.names())

    def test_a_connected_database_cannot_be_dropped(self):
        self.create("test_busy")
        client = ["docker", "exec", self.container, "psql", "-U", "posthog_billing", "-d", "test_busy", "-c"]
        session = subprocess.Popen([*client, "select pg_sleep(8)"], stdout=subprocess.DEVNULL)
        time.sleep(0.5)
        job = self.load_job()
        with self.assertRaisesRegex(RuntimeError, "being accessed by other users"):
            job["drop"](job["Postgres"](self.container), self.oid("test_busy"), "test_busy", "", "")
        session.wait()
        self.assertIn("test_busy", self.names())

    def test_a_database_used_just_before_the_drop_keeps_its_name(self):
        self.create("test_idle")
        job = self.load_job()
        postgres = job["Postgres"](self.container)
        used = job["usage"](postgres, "test_idle")
        [[oid, _, _, written]] = job["test_databases"](postgres, self.oid("test_idle"))
        self.sql("select * from t", "test_idle")
        with self.assertRaisesRegex(RuntimeError, "used since the check"):
            job["drop"](postgres, oid, "test_idle", used, written)
        self.assertIn("test_idle", self.names())

    def test_reads_that_skip_the_scan_counters_count_as_use(self):
        reads = {
            "test_sequence": "select last_value from s",
            "test_sample": "select * from t tablesample system (100)",
            "test_row": "select * from t where ctid = '(0,1)'",
        }
        for name in reads:
            self.create(name)
            self.sql("create sequence s", name)
        self.idle_since_now(*reads)
        for name, read in reads.items():
            self.sql(read, name)
        time.sleep(0.6)
        self.age_files(*reads)
        self.assertNotIn("dropped", self.run_job())

    def test_a_statistics_reset_does_not_hide_use(self):
        self.idle("test_idle")
        self.sql("select pg_stat_reset()", "test_idle")
        self.sql("select * from t", "test_idle")  # One read, so the count is back to what the job last saw.
        time.sleep(0.6)
        self.assertNotIn("dropped", self.run_job())

    def test_restores_the_name_after_a_drop_that_was_cut_off(self):
        self.idle("test_idle", "test_taken", "test_listed")
        job = self.load_job()
        cut_off = {}
        for name in ("test_idle", "test_taken", "test_listed"):
            cut_off[name] = f"test_dropping_{self.oid(name)}"
            self.addCleanup(self.sql, f"drop database if exists {cut_off[name]}")
            job["rename"](job["Postgres"](self.container), self.oid(name), name, cut_off[name], f"'{name}'")
        self.create("test_taken")
        self.keep.write_text(cut_off["test_listed"] + "\n")
        output = self.run_job()
        self.assertIn(f"kept {cut_off['test_taken']}, which was test_taken", output)
        self.assertNotIn("dropped", output)  # A restored database gets its 3 days again.
        self.assertLessEqual({"test_idle", "test_taken", cut_off["test_taken"], cut_off["test_listed"]}, self.names())
        self.age_state()
        self.assertIn("dropped test_idle", self.run_job())
        self.assertLessEqual({cut_off["test_taken"], cut_off["test_listed"]}, self.names())

    def test_keeps_a_database_with_a_comment(self):
        self.idle("test_idle", "test_noted")
        self.sql("comment on database test_noted is 'demo for Friday'")
        self.assertIn("dropped test_idle", self.run_job())
        self.assertIn("test_noted", self.names())

    def test_keeps_a_database_that_gets_a_comment_during_the_run(self):
        self.idle("test_idle")
        job = self.load_job()
        note = "comment on database test_idle is 'demo for Friday'"
        job["wait_for_tests"] = lambda *_: self.sql(note) == ""
        job["clean_databases"](self.container, False)
        self.assertIn("test_idle", self.names())
        described = "select shobj_description(oid, 'pg_database') from pg_database where datname = 'test_idle'"
        self.assertEqual(self.sql(described), "demo for Friday")

    def test_an_unreadable_keep_list_during_a_drop_restores_the_name(self):
        self.idle("test_idle")
        job = self.load_job()
        job["wait_for_tests"] = lambda *_: self.keep.write_bytes(b"\xff\n")
        with self.assertRaises(ValueError):
            job["clean_databases"](self.container, False)
        self.assertIn("test_idle", self.names())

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
        job = self.load_job()
        self.assertFalse(job["wait_for_tests"](job["Postgres"](self.container), [], time.time() - 1))
        self.assertTrue(job["wait_for_tests"](job["Postgres"](self.container), ["test_run*"], time.time() - 1))
        session.wait()

    def test_keeps_what_was_there_before_the_job(self):
        self.keep.unlink()
        self.create("test_set_up_by_hand")
        self.create("test_template")
        self.sql("alter database test_template is_template true allow_connections false")
        self.addCleanup(self.sql, "alter database test_template is_template false")
        self.assertIn("would keep test_set_up_by_hand", self.run_job("--dry-run"))
        self.assertFalse(self.keep.exists() or self.state.exists())
        self.assertIn("kept test_set_up_by_hand", self.run_job())
        self.assertLessEqual({"test_set_up_by_hand", "test_template"}, set(self.keep.read_text().splitlines()))
        self.idle("test_later")
        self.assertIn("dropped test_later", self.run_job())
        self.assertIn("test_set_up_by_hand", self.names())

    def test_a_new_server_starts_over_and_adds_to_the_keep_list(self):
        self.keep.write_text("# mine\ntest_keep_*")  # No newline at the end.
        self.idle("test_idle", "test_keep_me")
        state = json.loads(self.state.read_text())
        self.state.write_text(json.dumps({**state, "server": "another server"}))
        self.assertNotIn("dropped", self.run_job())
        lines = self.keep.read_text().splitlines()
        self.assertEqual(lines[:2], ["# mine", "test_keep_*"])
        self.assertIn("test_idle", lines)
        self.assertNotIn("test_keep_me", lines)

    def test_keeps_databases_when_the_usage_counters_are_off(self):
        self.idle("test_idle")
        self.addCleanup(self.sql, "select pg_reload_conf()")
        self.addCleanup(self.sql, "alter system reset track_counts")
        self.sql("alter system set track_counts = off")
        self.sql("select pg_reload_conf()")
        time.sleep(0.5)
        self.assertIn("kept test_idle: Postgres isn't updating its usage counters", self.run_job())
        self.assertIn("test_idle", self.names())

    def test_reads_comments_after_a_name_in_the_keep_list(self):
        self.idle("test_mine")
        self.keep.write_text("test_mine  # demo data\n", "utf-8-sig")  # Some editors put a byte-order mark first.
        self.assertNotIn("dropped", self.run_job())
        self.assertIn("test_mine", self.names())

    def test_a_keep_list_line_it_cannot_match_means_no_drops(self):
        self.idle("test_mine")
        for line in ("test_mine, test_other", "^test_mine$", '"test_mine"'):
            self.keep.write_text(f"{line}\n")
            self.assertIn("isn't one name or pattern", self.run_job(code=1))
        self.keep.write_text("")
        self.assertIn("is empty", self.run_job(code=1))
        self.assertIn("test_mine", self.names())

    def test_a_crash_does_not_hide_use(self):
        postgres, usage = self.load_job()["Postgres"](self.container), self.load_job()["usage"]
        self.create("test_idle")
        self.sql("select pg_stat_reset()", "test_idle")
        time.sleep(0.6)
        before = usage(postgres, "test_idle")
        self.assertEqual(before, usage(postgres, "test_idle"))
        self.sql("select pg_stat_reset_shared('bgwriter')")  # A crash resets this at once, and the other on first use.
        time.sleep(0.6)
        self.assertNotEqual(before, usage(postgres, "test_idle"))

    def test_days_the_box_was_off_do_not_count(self):
        self.idle("test_idle")
        self.age_state(box_was_off=True)
        self.assertNotIn("dropped", self.run_job())
        self.age_state()
        self.assertIn("dropped test_idle", self.run_job())

    def test_a_run_that_gives_up_keeps_its_history(self):
        self.idle("test_idle")
        before = json.loads(self.state.read_text())["databases"]
        job = self.load_job()
        job["wait_for_tests"] = lambda *_: False
        with self.assertRaisesRegex(RuntimeError, "tests were still running"):
            job["clean_databases"](self.container, False)
        self.assertEqual(json.loads(self.state.read_text())["databases"], before)
        self.assertIn("test_idle", self.names())

    def test_a_name_listed_during_the_drop_is_kept(self):
        self.idle("test_idle")
        job = self.load_job()
        read = job["test_databases"]

        def list_it_after_the_rename(postgres, oid=""):
            if f"test_dropping_{oid}" in self.names():
                self.keep.write_text("test_idle\n")
            return read(postgres, oid)

        job["test_databases"] = list_it_after_the_rename
        job["clean_databases"](self.container, False)
        self.assertIn("test_idle", self.names())

    def test_no_keep_list_means_no_drops(self):
        self.idle("test_idle")
        self.keep.unlink()
        self.assertIn("keep.txt is missing", self.run_job(code=1))
        self.assertIn("test_idle", self.names())


if __name__ == "__main__":
    unittest.main()
