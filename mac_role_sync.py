"""Run with Python 3.9+ on macOS. Commands: install, sync, status, uninstall.

Install once from a downloaded copy. Only Markdown from the public main branch
is synced. Reinstall explicitly to upgrade this program. Uninstall stops future
updates and keeps the installed skills, rules and last successful revision.
"""

import fcntl
import os
import plistlib
import re
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

LABEL = "com.github.snitkdan-ph.coder-dotfiles.t3-roles"
REMOTE = "https://github.com/snitkdan-ph/coder-dotfiles.git"
NAMES = ("chief-of-staff", "coordinator", "spin-off")
CATALOGS = (".agents/skills", ".claude/skills", ".gemini/config/skills")
RULE = "agent-env/claude-rules/writing.md"
INITIAL = "3ec958d550a95d708b2cdde0fde172f4be34d43c"
LEGACY = b"# T3 coordinators\n\nWhen the user asks for a separate T3 worker thread, use the `spin-off` skill from the owning coordinator.\n"
HOME = Path.home()
BASE = HOME / ".local/share/coder-dotfiles"
STATE = BASE / "role-sync"
SCRIPT = STATE / "sync.py"
PLIST = HOME / "Library/LaunchAgents" / (LABEL + ".plist")
DOMAIN = f"gui/{os.getuid()}"


def write(path, data):
    if path.is_symlink():
        raise ValueError(f"Unexpected link at {path}")
    if path.exists() and path.read_bytes() == data:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        staged = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            if path.exists():
                staged.chmod(stat.S_IMODE(path.stat().st_mode))
            staged.replace(path)
        finally:
            staged.unlink(missing_ok=True)


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.check_output(
        ["/usr/bin/git", "--git-dir", str(STATE / "upstream.git"), *args],
        cwd=STATE,
        timeout=90,
        stderr=subprocess.PIPE,
        env={**env, "GIT_TERMINAL_PROMPT": "0"},
    )


def read_blob(rev, path):
    data = git("show", f"{rev}:{path}")
    data.decode("utf-8")
    return data


def role_block(rev):
    data = read_blob(rev, RULE)
    start = b"# T3 roles\n"
    if data.count(start) != 1:
        raise ValueError("Expected one T3 roles section")
    block = start + data.split(start)[1]
    if b"\n# " in block or not all(name.encode() in block for name in NAMES):
        raise ValueError("Unexpected T3 roles section")
    return block


def merged_rule(live, previous, desired, first):
    sections = re.split(rb"(?m)(?=^# T3 )", live)
    if len(sections) == 1 and first and live.startswith(b"# Writing\n"):
        return live + (b"\n" if live.endswith(b"\n") else b"\n\n") + desired
    allowed = (previous, desired, LEGACY) if first else (previous, desired)
    if len(sections) == 2 and sections[1] in allowed:
        return sections[0] + desired
    raise ValueError("Local T3 instructions changed. Kept all files.")


def sync():
    # Fetch independently of the user's checkout. The live rule may link into it.
    if not (STATE / "upstream.git" / "HEAD").exists():
        git("init", "--bare", "--quiet", "upstream.git")
    git("fetch", "--quiet", "--no-tags", "--no-recurse-submodules", REMOTE, "refs/heads/main")
    rev = git("rev-parse", "FETCH_HEAD").decode().strip()
    first = not git("branch", "--list", "installed")
    previous = INITIAL if first else "refs/heads/installed"

    rule = (HOME / ".claude/rules/writing.md").resolve(strict=True)
    for alias in (HOME / ".codex/AGENTS.md", HOME / ".gemini/GEMINI.md"):
        if alias.resolve(strict=True) != rule:
            raise ValueError(f"Expected the shared global rule at {alias}")
    original = rule.read_bytes()
    desired = merged_rule(original, role_block(previous), role_block(rev), first)

    files = {}
    links = {}
    for name in NAMES:
        source = f"skills/{name}/SKILL.md"
        content = read_blob(rev, source)
        if not content.startswith(f"---\nname: {name}\n".encode()) or b"\n---\n" not in content[4:]:
            raise ValueError(f"Invalid skill at {source}")
        directory = BASE / "skills" / name
        target = directory / "SKILL.md"
        if directory.is_symlink() or target.is_symlink():
            raise ValueError(f"Unexpected managed link at {target}")
        if target.exists() and target.read_bytes() not in (content, read_blob(previous, source)):
            raise ValueError(f"Local edits at {target}. Kept all files.")
        files[target] = content
        for root in (*CATALOGS, ".codex/skills", ".gemini/antigravity-cli/skills"):
            link = HOME / root / name
            if link.exists() or link.is_symlink():
                if not link.is_symlink() or link.resolve() != directory.resolve():
                    raise ValueError(f"Existing skill at {link}. Kept all files.")
            elif root in CATALOGS:
                links[link] = directory

    # Check every conflict before updating the first file. Never rewrite unchanged files.
    for target, data in files.items():
        write(target, data)
    for link, directory in links.items():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(directory, target_is_directory=True)
    if rule.read_bytes() != original:
        raise ValueError("Global instructions changed during sync")
    write(rule, desired)
    if rule.read_bytes() != desired:
        raise ValueError("Verification failed for shared instructions")
    for root in CATALOGS:
        for target, data in files.items():
            if (HOME / root / target.parent.name / "SKILL.md").read_bytes() != data:
                raise ValueError(f"Verification failed for {target} in {root}")
    git("update-ref", "refs/heads/installed", rev)
    return rev


def job():
    return plistlib.dumps(
        {
            "Label": LABEL,
            "ProgramArguments": [sys.executable, str(SCRIPT), "sync"],
            "RunAtLoad": True,
            "StartInterval": 3600,
            "ProcessType": "Background",
        }
    )


def loaded():
    return (
        subprocess.run(["/bin/launchctl", "print", f"{DOMAIN}/{LABEL}"], capture_output=True).returncode == 0
    )


def unload():
    if PLIST.is_symlink() or (PLIST.exists() and plistlib.loads(PLIST.read_bytes()).get("Label") != LABEL):
        raise ValueError(f"Unexpected job at {PLIST}")
    if loaded():
        subprocess.run(["/bin/launchctl", "bootout", f"{DOMAIN}/{LABEL}"], check=True)


def main(command):
    if sys.platform != "darwin":
        raise SystemExit("Run this on the Mac.")
    status = STATE / "status.txt"
    if command == "status":
        print(status.read_text().strip() if status.exists() else "No checks recorded.")
        print("Login job loaded." if loaded() else "Login job not loaded.")
        return
    if command == "uninstall":
        unload()
        PLIST.unlink(missing_ok=True)
        print("Automatic updates stopped. Installed skills and rules kept.")
        return
    if command not in ("sync", "install"):
        raise SystemExit(__doc__)
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        timestamp = datetime.now(timezone.utc).isoformat()
        try:
            rev = sync()
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            write(status, f"{timestamp} Sync failed. {exc}\n".encode())
            raise
        write(status, f"{timestamp} Verified T3 roles at {rev}\n".encode())
    if command == "install":
        unload()
        write(SCRIPT, Path(__file__).read_bytes())
        write(PLIST, job())
        subprocess.run(["/bin/launchctl", "bootstrap", DOMAIN, str(PLIST)], check=True)
        if not loaded():
            raise SystemExit("Role files synced, but launchd did not load the login job.")
        print("Installed T3 role sync at login and hourly.")
    print(status.read_text().strip())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) == 2 else "help")
