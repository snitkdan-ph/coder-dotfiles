#!/usr/bin/env bash
# Exercise both install paths without a network connection or real home directory.
set -euo pipefail

export repo="$(cd "$(dirname "$0")" && pwd)"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp/empty home"
unset CODEX_HOME CLAUDE_CONFIG_DIR
cd "$tmp"

cat > curl <<'SH'
#!/usr/bin/env bash
set -eu
if [[ $2 == https://raw.githubusercontent.com/snitkdan-ph/coder-dotfiles/main/agent-env/claude-rules/writing.md ]]; then
  cp "$repo/agent-env/claude-rules/writing.md" "$4"
  exit 0
fi
name=$(basename "$(dirname "$2")")
file=$(basename "$2")
[[ $2 == "https://raw.githubusercontent.com/snitkdan-ph/coder-dotfiles/main/skills/$name/$file" ]]
[[ $3 == -o ]]
if [[ $file == render.cjs && -f fail-download ]]; then exit 22; fi
cp "$repo/skills/$name/$file" "$4"
SH
chmod +x curl
export PATH="$tmp:$PATH"

check_install() {
  local name
  cmp "$repo/skills/pulse/render.cjs" "$HOME/.agents/skills/pulse/render.cjs"
  for name in babysit-pr review-replies ask-3 triage-pings review-council chief-of-staff coordinator spin-off pulse; do
    cmp "$repo/skills/$name/SKILL.md" "$HOME/.claude/skills/$name/SKILL.md"
    [[ "$HOME/.claude/skills/$name/SKILL.md" -ef "$HOME/.agents/skills/$name/SKILL.md" ]]
    [[ "$HOME/.claude/skills/$name/SKILL.md" -ef "$HOME/.gemini/config/skills/$name/SKILL.md" ]]
  done
}

# Bash reads the standalone installer from stdin outside the checkout.
bash < "$repo/install-pr-skills.sh"
check_install

# A failed final download must leave all previous versions in place.
touch fail-download
echo previous > "$HOME/.agents/skills/pulse/render.cjs"
echo previous > "$HOME/.agents/skills/babysit-pr/SKILL.md"
if bash < "$repo/install-pr-skills.sh"; then exit 1; fi
grep -qx previous "$HOME/.agents/skills/babysit-pr/SKILL.md"
grep -qx previous "$HOME/.agents/skills/pulse/render.cjs"
cmp "$repo/skills/review-replies/SKILL.md" "$HOME/.agents/skills/review-replies/SKILL.md"
cmp "$repo/skills/ask-3/SKILL.md" "$HOME/.agents/skills/ask-3/SKILL.md"
cmp "$repo/skills/triage-pings/SKILL.md" "$HOME/.agents/skills/triage-pings/SKILL.md"
cmp "$repo/skills/review-council/SKILL.md" "$HOME/.agents/skills/review-council/SKILL.md"
cmp "$repo/skills/pulse/SKILL.md" "$HOME/.agents/skills/pulse/SKILL.md"

# Upgrade a Markdown-only pulse installation.
rm "$HOME/.agents/skills/pulse/render.cjs"
bash "$repo/install-pr-skills.sh"
check_install

# Upgrade the original three skills offline, including on repeated starts.
for dir in .claude/skills .agents/skills .gemini/config/skills; do
  unlink "$HOME/$dir/triage-pings"
  unlink "$HOME/$dir/review-council"
  unlink "$HOME/$dir/pulse"
done
rm "$HOME/.local/share/coder-dotfiles/skills/"{triage-pings,review-council,pulse}/SKILL.md
rm "$HOME/.local/share/coder-dotfiles/skills/pulse/render.cjs"
unlink "$HOME/.gemini/config/skills/babysit-pr"
unlink "$HOME/.gemini/config/skills/review-replies"
bash "$repo/install-pr-skills.sh"
check_install
bash "$repo/install-pr-skills.sh"
check_install

# A scoped update keeps the live rule's symlink and unrelated skills.
live="$HOME/.claude/rules/writing.md"
source_rule="$repo/agent-env/claude-rules/writing.md"
mkdir -p "$HOME/.claude/rules" "$HOME/.codex"
ln -s "$HOME/checkout-rule" "$live"
ln -s "$live" "$HOME/.codex/AGENTS.md"
sed '/^# T3 roles/,$d' "$source_rule" | sed '$d' > "$HOME/checkout-rule"
echo previous > "$HOME/.agents/skills/pulse/SKILL.md"
bash -s -- --roles-only < "$repo/install-pr-skills.sh"
cmp "$source_rule" "$HOME/.codex/AGENTS.md"
bash "$repo/install-pr-skills.sh" --roles-only
cmp "$source_rule" "$HOME/.codex/AGENTS.md"
[[ -L "$live" && -L "$HOME/.codex/AGENTS.md" ]]
grep -qx previous "$HOME/.agents/skills/pulse/SKILL.md"
# Local instructions between writing and T3 must survive upgrades.
sed '/^# T3 roles/,$d' "$source_rule" > "$tmp/base"
printf '%s\n' '# Other instructions' '' 'Keep me.' '' >> "$tmp/base"
{
  cat "$tmp/base"
  printf '%s\n' '# T3 coordinators' '' 'When the user asks for a separate T3 worker thread, use the `spin-off` skill from the owning coordinator.'
} > "$live"
bash "$repo/install-pr-skills.sh" --roles-only
bash "$repo/install-pr-skills.sh" --roles-only
{ cat "$tmp/base"; sed -n '/^# T3 roles/,$p' "$source_rule"; } | cmp - "$live"
echo custom >> "$live"
echo previous > "$HOME/.agents/skills/coordinator/SKILL.md"
if bash "$repo/install-pr-skills.sh" --roles-only; then exit 1; fi
grep -qx custom "$live"
grep -qx previous "$HOME/.agents/skills/coordinator/SKILL.md"

# A conflict in any harness must leave the other harnesses untouched.
for name in ask-3 triage-pings review-council chief-of-staff coordinator spin-off pulse; do
  for dir in .agents/skills .claude/skills .gemini/config/skills .gemini/antigravity-cli/skills .codex/skills; do
    HOME=$(mktemp -d "$tmp/conflict.XXXXXX")
    mkdir -p "$HOME/$dir"
    ln -s elsewhere "$HOME/$dir/$name"
    if bash "$repo/install-pr-skills.sh"; then exit 1; fi
    [[ $(readlink "$HOME/$dir/$name") == elsewhere ]]
    [[ ! -e "$HOME/.claude/skills/babysit-pr" ]]
  done
done
