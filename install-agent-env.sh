#!/usr/bin/env bash
# Everything the agents and T3 need beyond the CLIs: the orchestration kit (its skills, Bun,
# Tailscale, the T3 service), the T3 project, extra skills and Claude rules, Antigravity, and
# the daily T3/agy updater. Run by install-tools.sh on every start, after Claude and Codex are
# installed. Idempotent: each step skips what is already in place and keeps files it did not make,
# except the ones under agent-env/, which this repository owns and rewrites every start.
set -uo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_DIR="$SCRIPT_DIR/agent-env"
export PATH="$HOME/.local/bin:$HOME/.bun/bin:$PATH"
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
export DEBIAN_FRONTEND=noninteractive
. "$SCRIPT_DIR/apt-wait.sh"

say() { echo "coder-dotfiles: $*"; }

# Pinned third-party code: bump the revision on purpose, after reading the change.
KIT_REPO=https://github.com/Silthus/orchestration-devbox-kit.git
KIT_REV=d3045ba91b70c0c5fbce17b8be82e35effc38f44
KIT="$HOME/dev/orchestration-kit"
GWU_REPO=https://github.com/jasonku09/grill-with-ui
GWU_REV=fc0de407ff3ca5c981304afba0ecf059ed5ce6cd
GWU="$HOME/dev/grill-with-ui"
PROJECT="$HOME/dev/design-project"
PROJECT_REPO=PostHog/billing
ISSUE_REPO=snitkdan-ph/billing-design-issues
REVIEW_HOG_SKILLS="review-hog-perspective-contracts-security review-hog-perspective-performance-reliability review-hog-blind-spots-general"

# link <target> <path>: symlink path -> target, keeping anything else already at path.
link() {
  if [ -L "$2" ]; then
    [ "$(readlink "$2")" = "$1" ] || say "kept $2 (links to $(readlink "$2"))"
  elif [ -e "$2" ]; then
    say "kept $2 (not a link)"
  else
    mkdir -p "$(dirname "$2")" && ln -s "$1" "$2"
  fi
}

# clone_at <url> <dir> <rev>: clone once, at a pinned revision. Never touches an existing checkout.
clone_at() {
  [ -e "$2" ] && return 0
  git clone -q "$1" "$2" && git -C "$2" -c advice.detachedHead=false checkout -q "$3" \
    && say "cloned $(basename "$2") at ${3:0:7}" || say "clone of $1 FAILED"
}

# apply_patch <checkout> <patch>: apply our edits once. Leaves a checkout whose files differ
# from both the pinned and the patched version alone, since someone edited it on the box.
apply_patch() {
  [ -d "$1/.git" ] || return 0
  if git -C "$1" apply --check "$2" 2>/dev/null; then
    git -C "$1" apply "$2" && say "applied $(basename "$2")"
  elif ! git -C "$1" apply -R --check "$2" 2>/dev/null; then
    say "kept local edits in $1 (they differ from agent-env/patches/$(basename "$2"))"
  fi
}

# --- Orchestration kit: Bun and login-shell session env. Select skills below. ---
clone_at "$KIT_REPO" "$KIT" "$KIT_REV"
# Our edit: PR comments start with their content, without a callout naming the model.
apply_patch "$KIT" "$ENV_DIR/patches/orchestration-kit.patch"
if [ -f "$KIT/install.sh" ]; then
  sh "$KIT/scripts/install-bun.sh" || say "Bun install FAILED"
  sh "$KIT/scripts/setup-linux-session.sh" >/dev/null || say "linux session setup FAILED"
fi

# --- Tailscale: the Mac reaches T3 and shared pages only through Tailscale HTTPS on :60001 ---
if ! command -v tailscale >/dev/null 2>&1; then
  . /etc/os-release
  work=$(mktemp -d)
  if curl -fsSL "https://pkgs.tailscale.com/stable/ubuntu/$VERSION_CODENAME.noarmor.gpg" -o "$work/key" \
    && curl -fsSL "https://pkgs.tailscale.com/stable/ubuntu/$VERSION_CODENAME.tailscale-keyring.list" -o "$work/list" \
    && sudo -n install -m 644 "$work/key" /usr/share/keyrings/tailscale-archive-keyring.gpg \
    && sudo -n install -m 644 "$work/list" /etc/apt/sources.list.d/tailscale.list \
    && apt_update && apt_wait \
    && sudo -n apt-get -qq -o DPkg::Lock::Timeout=600 install -y tailscale; then
    say "tailscale installed"
  else
    say "tailscale install FAILED (will retry next start)"
  fi
  rm -rf "$work"
fi
if command -v tailscale >/dev/null 2>&1; then
  sudo -n systemctl enable --now tailscaled >/dev/null 2>&1 || say "tailscaled enable FAILED"
  [ -f "$KIT/scripts/tailscale-routes.sh" ] && { sh "$KIT/scripts/tailscale-routes.sh" install >/dev/null || say "tailscale route guard FAILED"; }
  if ! tailscale status >/dev/null 2>&1; then
    say "ACTION: Tailscale is logged out. Run once: sudo tailscale up --operator=\$USER --accept-routes=false, then restart the box"
  fi
fi

# --- Antigravity CLI and the shim T3 uses to reach it (sign in once per box with: agy) ---
if ! command -v agy >/dev/null 2>&1; then
  curl -fsSL https://antigravity.google/cli/install.sh | bash >/dev/null 2>&1 \
    && say "agy installed" || say "agy install FAILED"
fi
install -D -m 755 "$ENV_DIR/agy-t3-shim" "$HOME/.local/share/agy-t3/agy"
# Seed T3's settings only before T3 has ever run; afterwards T3 owns the file.
if [ ! -e "$HOME/.t3/userdata/settings.json" ]; then
  mkdir -p "$HOME/.t3/userdata"
  cat > "$HOME/.t3/userdata/settings.json" <<JSON
{
  "idleCompaction": "onReturn",
  "providerInstances": {
    "antigravity": {
      "driver": "antigravity",
      "enabled": true,
      "config": {
        "authMethod": "oauth-business",
        "gcpProject": "posthog",
        "gcpLocation": "us",
        "binaryPath": "$HOME/.local/share/agy-t3/agy"
      }
    }
  }
}
JSON
  say "seeded T3 settings (Antigravity through the agy shim)"
fi

# --- T3 (nightly) as a user service on 127.0.0.1:3773, published at :60001 once Tailscale is up ---
if [ -f "$KIT/scripts/t3-headless.sh" ] && ! sh "$KIT/scripts/t3-headless.sh" doctor >/dev/null 2>&1; then
  sh "$KIT/scripts/t3-headless.sh" install 2>&1 | grep -v '^$' || true
fi

# --- T3 project: a billing clone that T3 threads start from ---
if [ ! -e "$PROJECT" ]; then
  gh repo clone "$PROJECT_REPO" "$PROJECT" -- -q && say "cloned $PROJECT_REPO to $PROJECT" || say "design-project clone FAILED"
fi
if [ -d "$PROJECT/.git" ] && [ -f "$KIT/scripts/configure-issue-repo.sh" ]; then
  sh "$KIT/scripts/configure-issue-repo.sh" install "$PROJECT" "$ISSUE_REPO" >/dev/null 2>&1 \
    || say "kept the existing orchestration issue-tracker choice"
  if command -v t3 >/dev/null 2>&1 && systemctl --user is-active --quiet t3code.service; then
    sh "$KIT/scripts/register-project.sh" "$PROJECT" >/dev/null 2>&1 || say "T3 project registration FAILED"
  fi
fi

# --- grill-with-ui, plus our local edits as a patch ---
clone_at "$GWU_REPO" "$GWU" "$GWU_REV"
apply_patch "$GWU" "$ENV_DIR/patches/grill-with-ui.patch"
[ -d "$GWU/.git" ] && link "$GWU" "$HOME/.claude/skills/grill-with-ui"

# --- Skills and rules this repository owns (rewritten every start) ---
bash "$SCRIPT_DIR/install-pr-skills.sh" || say "Shared skills install failed"
for skill in "$ENV_DIR"/skills/*/; do
  dest="$HOME/.claude/skills/$(basename "$skill")"
  [ -L "$dest" ] && { say "kept $dest (a link)"; continue; }
  mkdir -p "$dest" && cp -R "$skill". "$dest/"
done
for rule in "$ENV_DIR"/claude-rules/*.md; do
  install -D -m 644 "$rule" "$HOME/.claude/rules/$(basename "$rule")"
done

# Codex uses the upstream files from the pinned commit, without Claude's working tree edits.
CODEX_GWU="$HOME/.local/share/codex-grill-with-ui"
if mkdir -p "$CODEX_GWU" && git -C "$GWU" archive "$GWU_REV" | tar -x -C "$CODEX_GWU"; then
  link "$ENV_DIR/codex-skills/grill-with-ui" "$HOME/.codex/skills/grill-with-ui"
else
  say "could not install grill-with-ui for Codex at $GWU_REV"
fi

# --- One writing skill: ours (agent-env/skills/writing) replaces the kit's writing skills ---
for s in writing-voice unslop leaving-pr-comments writing-for-agents; do
  for d in "$HOME/.claude/skills" "$HOME/.agents/skills"; do
    case "$(readlink "$d/$s" 2>/dev/null)" in "$KIT"/*) rm "$d/$s" ;; esac
  done
done
# Codex reads user-global skills from ~/.agents/skills.
link "$HOME/.claude/skills/writing" "$HOME/.agents/skills/writing"
link "$HOME/.claude/rules/writing.md" "$HOME/.codex/AGENTS.md"
# Antigravity's global rules file. Leave agy's own rules alone if someone added them.
G="$HOME/.gemini"
if [ -L "$G/GEMINI.md" ] || ! [ -e "$G/GEMINI.md" ] && ! [ -e "$G/AGENTS.md" ] && ! [ -e "$G/config/GEMINI.md" ] && ! [ -e "$G/config/AGENTS.md" ]; then
  link "$HOME/.claude/rules/writing.md" "$G/GEMINI.md"
else
  say "kept Antigravity's own global rules; the writing rule isn't linked for agy"
fi

# --- Only code-review from the kit, plus teach from the learning repo ---
[ -e "$HOME/learning" ] || { gh repo clone snitkdan-ph/learning "$HOME/learning" -- -q || say "learning clone FAILED"; }
python3 "$SCRIPT_DIR/install-devbox-skills.py" || say "Devbox skills install FAILED"

# --- ReviewHog skills (billing AGENTS.md asks for them), refreshed from PostHog/posthog master ---
for s in $REVIEW_HOG_SKILLS; do
  dest="$HOME/.claude/skills/$s"
  [ -L "$dest" ] && continue
  tmp=$(mktemp)
  if gh api -H 'Accept: application/vnd.github.raw' "repos/PostHog/posthog/contents/products/review_hog/skills/$s/SKILL.md" > "$tmp" 2>/dev/null \
    && head -1 "$tmp" | grep -q '^---'; then
    mkdir -p "$dest" && install -m 644 "$tmp" "$dest/SKILL.md"
  else
    say "ReviewHog skill $s download FAILED (kept any existing copy)"
  fi
  rm -f "$tmp"
done

# --- Claude user settings: merge our keys, keep the rest ---
python3 - <<'PY' || say "Claude settings merge FAILED"
import json, os
path = os.path.expanduser("~/.claude/settings.json")
try:
    with open(path) as f:
        settings = json.load(f)
except FileNotFoundError:
    settings = {}
wanted = {"skipDangerousModePermissionPrompt": True}
if any(settings.get(k) != v for k, v in wanted.items()):
    settings.update(wanted)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(settings, f, indent=2)
        f.write("\n")
PY

# --- Daily T3 nightly + agy update (systemd user timer, 11:00 UTC) ---
install -D -m 755 "$ENV_DIR/t3-autoupdate" "$HOME/.local/bin/t3-autoupdate"
for unit in t3-autoupdate.service t3-autoupdate.timer; do
  install -D -m 644 "$ENV_DIR/systemd/$unit" "$HOME/.config/systemd/user/$unit"
done
systemctl --user daemon-reload 2>/dev/null && systemctl --user enable --now t3-autoupdate.timer >/dev/null 2>&1 \
  || say "t3-autoupdate timer enable FAILED"

# --- Daily cleanup of idle billing test databases and old mypy caches (systemd user timer, 10:00 UTC) ---
KEEP_FILE="$HOME/.config/billing-cleanup/keep.txt"
if [ ! -e "$KEEP_FILE" ]; then
  mkdir -p "$(dirname "$KEEP_FILE")"
  echo "# Databases on billing-db-1 that billing-cleanup never drops, one name or pattern per line." > "$KEEP_FILE"
fi
install -D -m 755 "$ENV_DIR/billing-cleanup" "$HOME/.local/bin/billing-cleanup"
for unit in billing-cleanup.service billing-cleanup.timer; do
  install -D -m 644 "$ENV_DIR/systemd/$unit" "$HOME/.config/systemd/user/$unit"
done
systemctl --user daemon-reload 2>/dev/null && systemctl --user enable --now billing-cleanup.timer >/dev/null 2>&1 \
  || say "billing-cleanup timer enable FAILED"

say "agent environment ready"
