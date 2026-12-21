#!/usr/bin/env bash
# Install shared T3 skills on macOS or Linux. Coder runs this from the checkout.
set -euo pipefail

main() {
  local script="$1" root="$HOME/.local/share/coder-dotfiles/skills" name dir path
  local skills=(babysit-pr review-replies ask-3 triage-pings review-council pulse)
  # Antigravity only scans .agents/skills at project scope. Use its global config for Gemini.
  local dirs=("${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" "$HOME/.agents/skills" "$HOME/.gemini/config/skills")

  # Check alternate skill roots too, so we never shadow an existing personal skill.
  for name in "${skills[@]}"; do
    for dir in "${dirs[@]}" "${CODEX_HOME:-$HOME/.codex}/skills" "$HOME/.gemini/antigravity-cli/skills"; do
      path="$dir/$name"
      if [[ -e "$path" || -L "$path" ]] && [[ ! -L "$path" || "$(readlink "$path")" != "$root/$name" ]]; then
        echo "Kept $path. An existing skill uses this name." >&2
        return 1
      fi
    done
  done

  mkdir -p "$root"
  tmp=$(mktemp -d "$root/.install.XXXXXX")
  trap 'rm -rf "$tmp"' EXIT
  for name in "${skills[@]}"; do
    if [[ -n "$script" ]]; then
      cp "$(dirname "$script")/skills/$name/SKILL.md" "$tmp/$name"
    else
      curl -fsSL "https://raw.githubusercontent.com/snitkdan-ph/coder-dotfiles/main/skills/$name/SKILL.md" -o "$tmp/$name"
    fi
    grep -qx "name: $name" "$tmp/$name" || { echo "Invalid $name skill" >&2; return 1; }
  done

  for name in "${skills[@]}"; do
    mkdir -p "$root/$name"
    chmod 644 "$tmp/$name"
    mv -f "$tmp/$name" "$root/$name/SKILL.md"
    for dir in "${dirs[@]}"; do
      mkdir -p "$dir"
      [[ -L "$dir/$name" ]] || ln -s "$root/$name" "$dir/$name"
      cmp "$dir/$name/SKILL.md" "$root/$name/SKILL.md"
    done
    echo "Installed $name for Claude, Codex and Gemini."
  done
}

# Inside a function Bash can report "main" as the source when piped.
main "${BASH_SOURCE[0]:-}"
