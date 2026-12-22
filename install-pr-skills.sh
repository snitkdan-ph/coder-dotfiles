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
  local skills=(babysit-pr review-replies ask-3 triage-pings review-council chief-of-staff coordinator spin-off pulse)
  local rule="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/rules/writing.md"
  local codex="${CODEX_HOME:-$HOME/.codex}/AGENTS.md"
  local roles_only=false
  if [[ ${2:-} == --roles-only ]]; then
    roles_only=true
    skills=(chief-of-staff coordinator spin-off)
  elif [[ -n ${2:-} ]]; then
    echo "Usage: install-pr-skills.sh [--roles-only]" >&2
    return 1
  fi
  # Antigravity only scans .agents/skills at project scope. Use its global config for Gemini.
  local dirs=("${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" "$HOME/.agents/skills" "$HOME/.gemini/config/skills")

  # Check alternate skill roots too, so we never shadow an existing personal skill.
  for name in "${skills[@]}"; do
    if [[ -L "$root/$name" ]]; then
      echo "Kept $root/$name. Expected a managed directory." >&2
      return 1
    fi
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

  if $roles_only; then
    # The global rule can be a symlink into a separate checkout on macOS.
    # Update only known versions, preserving both links and local writing edits.
    if [[ -n "$script" ]]; then
      cp "$(dirname "$script")/agent-env/claude-rules/writing.md" "$tmp/rule"
    else
      curl -fsSL https://raw.githubusercontent.com/snitkdan-ph/coder-dotfiles/main/agent-env/claude-rules/writing.md -o "$tmp/rule"
    fi
    grep -qx '# T3 roles' "$tmp/rule" || return 1
    # Keep extra sections before the T3 rule. Refuse edits inside it.
    sed '/^# T3 roles/,$d' "$tmp/rule" | sed '$d' > "$tmp/original"
    local lines
    lines=$(awk 'END {print NR}' "$tmp/original")
    if [[ ! "$codex" -ef "$rule" ]] || ! head -n "$lines" "$rule" | cmp -s - "$tmp/original"; then
      echo "Expected the shared Claude and Codex rule at $rule. Kept local rules and skills." >&2
      return 1
    fi
    sed -n '/^# T3 roles/,$p' "$tmp/rule" > "$tmp/current"
    printf '%s\n' '# T3 coordinators' '' 'When the user asks for a separate T3 worker thread, use the `spin-off` skill from the owning coordinator.' > "$tmp/previous"
    sed -n '/^# T3 /,$p' "$rule" > "$tmp/live"
    if cmp -s "$tmp/live" "$tmp/previous" || cmp -s "$tmp/live" "$tmp/current"; then
      sed '/^# T3 /,$d' "$rule" > "$tmp/rule"
      cat "$tmp/current" >> "$tmp/rule"
    elif ! cmp -s "$rule" "$tmp/original"; then
      echo "Expected the shared Claude and Codex rule at $rule. Kept local rules and skills." >&2
      return 1
    fi
  else
    stage "$script" pulse/render.cjs "$tmp/render.cjs"
    grep -qx 'module.exports = render' "$tmp/render.cjs" || { echo "Invalid pulse renderer" >&2; return 1; }
  fi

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
  if $roles_only; then
    if ! cmp -s "$tmp/rule" "$rule"; then
      cat "$tmp/rule" > "$rule"
    fi
    cmp "$tmp/rule" "$codex"
  fi
}

# Inside a function Bash can report "main" as the source when piped.
main "${BASH_SOURCE[0]:-}" "$@"
