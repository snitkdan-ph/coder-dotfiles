#!/usr/bin/env bash
# Install shared T3 skills on macOS or Linux. Coder runs this from the checkout.
set -euo pipefail

stage() {
  local script="$1" file="$2" destination="$3"
  if [[ -n "$script" ]]; then
    cp "$(dirname "$script")/skills/$file" "$destination"
  else
    curl -fsSL "https://raw.githubusercontent.com/snitkdan-ph/coder-dotfiles/main/skills/$file" -o "$destination"
  fi
  chmod 644 "$destination"
}

main() {
  local script="$1" root="$HOME/.local/share/coder-dotfiles/skills" name dir path
  local skills=(babysit-pr review-replies ask-3 triage-pings review-council spin-off pulse)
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
    stage "$script" "$name/SKILL.md" "$tmp/$name"
    grep -qx "name: $name" "$tmp/$name" || { echo "Invalid $name skill" >&2; return 1; }
  done

  stage "$script" pulse/render.cjs "$tmp/render.cjs"
  grep -qx 'module.exports = render' "$tmp/render.cjs" || { echo "Invalid pulse renderer" >&2; return 1; }

  for name in "${skills[@]}"; do
    mkdir -p "$root/$name"
    if [[ "$name" == pulse ]]; then
      mv -f "$tmp/render.cjs" "$root/pulse/render.cjs"
    fi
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
