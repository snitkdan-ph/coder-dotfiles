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
name=$(basename "$(dirname "$2")")
[[ $2 == "https://raw.githubusercontent.com/snitkdan-ph/coder-dotfiles/main/skills/$name/SKILL.md" ]]
[[ $3 == -o ]]
if [[ $name == review-replies && -f fail-download ]]; then exit 22; fi
cp "$repo/skills/$name/SKILL.md" "$4"
SH
chmod +x curl
export PATH="$tmp:$PATH"

check_install() {
  local name
  for name in babysit-pr review-replies; do
    cmp "$repo/skills/$name/SKILL.md" "$HOME/.claude/skills/$name/SKILL.md"
    [[ "$HOME/.claude/skills/$name/SKILL.md" -ef "$HOME/.agents/skills/$name/SKILL.md" ]]
    [[ "$HOME/.claude/skills/$name/SKILL.md" -ef "$HOME/.gemini/config/skills/$name/SKILL.md" ]]
  done
}

# Bash reads the standalone installer from stdin outside the checkout.
bash < "$repo/install-pr-skills.sh"
check_install

# A failed second download must leave both previous versions in place.
touch fail-download
echo previous > "$HOME/.agents/skills/babysit-pr/SKILL.md"
if bash < "$repo/install-pr-skills.sh"; then exit 1; fi
grep -qx previous "$HOME/.agents/skills/babysit-pr/SKILL.md"
cmp "$repo/skills/review-replies/SKILL.md" "$HOME/.agents/skills/review-replies/SKILL.md"

# Upgrade an existing Claude and Codex install offline, including on repeated starts.
unlink "$HOME/.gemini/config/skills/babysit-pr"
unlink "$HOME/.gemini/config/skills/review-replies"
bash "$repo/install-pr-skills.sh"
check_install
bash "$repo/install-pr-skills.sh"
check_install

# A conflict in any harness must leave the other harnesses untouched.
for dir in .agents/skills .gemini/config/skills .gemini/antigravity-cli/skills; do
  HOME=$(mktemp -d "$tmp/conflict.XXXXXX")
  mkdir -p "$HOME/$dir"
  ln -s elsewhere "$HOME/$dir/review-replies"
  if bash "$repo/install-pr-skills.sh"; then exit 1; fi
  [[ $(readlink "$HOME/$dir/review-replies") == elsewhere ]]
  [[ ! -e "$HOME/.claude" ]]
done
