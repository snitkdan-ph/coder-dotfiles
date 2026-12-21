#!/usr/bin/env bash
# Exercise a fresh install and a repeat upgrade without a network or a real home.
set -euo pipefail
repo="$(cd "$(dirname "$0")" && pwd)"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/test home"
kit="$HOME/dev/orchestration-kit/home/.agents"
teach="$HOME/learning/skills/teach"
claude="$HOME/.claude/skills"
agents="$HOME/.agents/skills"
mkdir -p "$kit/skills/"{code-review,how,why} "$teach"
echo 'Keep the selected issue repository.' > "$kit/AGENTS.md"
echo 'If missing, tell the user to run `/setup-matt-pocock-skills`.' > "$kit/skills/code-review/SKILL.md"
echo 'Teach' > "$teach/SKILL.md"
printf '%s\n' '- **Code location**: see ~/.claude/skills/how/SKILL.md' '  for details.' '- Next section' > "$teach/adapters.md"

run_install() {
  python3 "$repo/install-devbox-skills.py"
  for catalog in "$claude" "$agents"; do
    [[ ! -L "$catalog/how" ]]
    grep -q 'which tracker' "$catalog/code-review/SKILL.md"
  done
  cmp "$kit/AGENTS.md" "$HOME/.agents/AGENTS.md"
  cmp "$teach/SKILL.md" "$claude/teach/SKILL.md"
  grep -q 'runtime flow' "$claude/teach/adapters.md"
  grep -q 'Next section' "$claude/teach/adapters.md"
  grep -q '/skills/how' "$teach/adapters.md"
}

run_install
[[ ! -L "$claude/why" && ! -L "$agents/why" ]]
for catalog in "$claude" "$agents"; do
  ln -s "$kit/skills/how" "$catalog/how"
  ln -sfn "$kit/skills/code-review" "$catalog/code-review"
done
ln -sfn "$teach" "$claude/teach"
ln -s elsewhere "$claude/why"
mkdir "$agents/why" "$claude/review-hog-blind-spots-general"
run_install
run_install
[[ $(readlink "$claude/why") == elsewhere ]]
[[ -d "$agents/why" && -d "$claude/review-hog-blind-spots-general" ]]
