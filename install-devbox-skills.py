"""Install selected devbox skills without running the kit's all-skills installer."""

import re
from pathlib import Path
from tempfile import NamedTemporaryFile

HOME = Path.home()
KIT = HOME / "dev/orchestration-kit/home/.agents"
TEACH = HOME / "learning/skills/teach"
MANAGED = HOME / ".local/share/coder-dotfiles/devbox"
CLAUDE = HOME / ".claude/skills"
CATALOGS = (CLAUDE, HOME / ".agents/skills")

# Limit upgrades to known old links. Someone may have installed a different
# skill under the same name or added their own links into the kit.
RETIRED = """
agent-browser batch-grill-me codebase-design domain-modeling grill-with-docs
grilling handoff how implement improve-codebase-architecture merge-risk
orchestration-wayfinder principle-encode-lessons-in-structure prototype
qa-swarm research setup-matt-pocock-skills share-preview show-me-your-work
t3-kickoff tdd to-spec to-tickets triage wayfinder why
""".split()


def link(path: Path, target: Path, previous: Path | None = None) -> None:
    if path.is_symlink():
        if path.readlink() == target:
            return
        if path.readlink() != previous:
            print(f"Kept existing link {path}")
            return
        path.unlink()
    elif path.exists():
        print(f"Kept existing {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(target)


def write_managed(path: Path, content: str) -> None:
    if path.is_symlink():
        raise SystemExit(f"Kept existing link {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() == content:
        return
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        tmp.write(content)
    Path(tmp.name).replace(path)


def install_skill(source: Path, edited: str, content: str, catalogs: tuple[Path, ...]) -> None:
    # Only the file with a stale reference needs a local copy. Keep the
    # remaining files linked so changes to learning materials stay visible.
    dest = MANAGED / source.name
    write_managed(dest / edited, content)
    for item in source.iterdir():
        if item.name != edited:
            link(dest / item.name, item)
    for catalog in catalogs:
        link(catalog / source.name, dest, previous=source)


def main() -> None:
    rules = HOME / ".claude/rules"
    for directory in (*CATALOGS, rules, MANAGED, MANAGED / "teach", MANAGED / "code-review"):
        if directory.resolve() != directory:
            raise SystemExit(f"Refusing to modify a linked directory at {directory}")

    if (KIT / "AGENTS.md").is_file():
        instructions = (KIT / "AGENTS.md").read_text()
        instructions = instructions.replace(
            "Start with `wayfinder` to chart the destination, decisions, dependencies,\n"
            "and unresolved questions. Use `setup-matt-pocock-skills` to configure the\n"
            "tracker only when none is configured. Preserve the wizard's selected issue",
            "Chart the destination, decisions, dependencies and unresolved questions.\nPreserve the selected issue",
        ).replace(
            "Use `orchestration-wayfinder` when asked to drive the map. Read its runtime\n"
            "addendum and enforce its worker deadlines before dispatching.\n",
            "",
        )
        write_managed(MANAGED / "AGENTS.md", instructions)
        for path in (HOME / ".agents/AGENTS.md", rules / "orchestration.md"):
            link(path, MANAGED / "AGENTS.md", previous=KIT / "AGENTS.md")

    review = KIT / "skills/code-review"
    if (review / "SKILL.md").is_file():
        content = (review / "SKILL.md").read_text().replace(
            "tell the user to run `/setup-matt-pocock-skills`.",
            "ask which tracker to use if you need to look up an issue.",
        )
        install_skill(review, "SKILL.md", content, CATALOGS)

    if (TEACH / "SKILL.md").is_file() and (TEACH / "adapters.md").is_file():
        content = re.sub(
            r"^- \*\*Code location\*\*: [^\n]*/skills/how/SKILL\.md[^\n]*(?:\n  [^\n]*)*",
            "- For a **code location**, trace the runtime flow from the entry point. Identify key concepts,\n"
            "  where the code lives and any pitfalls. Cite the source for each claim.",
            (TEACH / "adapters.md").read_text(),
            flags=re.MULTILINE,
        )
        install_skill(TEACH, "adapters.md", content, (CLAUDE,))

    for catalog in CATALOGS:
        for name in RETIRED:
            path = catalog / name
            if path.is_symlink() and path.readlink() == KIT / "skills" / name:
                path.unlink()


if __name__ == "__main__":
    main()
