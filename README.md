# coder-dotfiles

Personal setup for PostHog Coder devboxes, focused on the `billing` repo. Coder clones this repo and runs `install.sh` on every workspace start.

Registered once with `hogli devbox:setup --configure-dotfiles`. Borrows the bubblewrap, tmux and shell-block ideas from [sortafreel/coder-dotfiles](https://github.com/sortafreel/coder-dotfiles).

## What it does

- Registers `gh` as git's HTTPS credential helper so clone/fetch/push never prompt (uses the `GH_TOKEN` Coder secret)
- Configures automatic SSH commit/tag signing from the public `POSTHOG_GIT_SIGNING_KEY` Coder secret. The private key never leaves the Mac: it lives in Secretive's Secure Enclave and reaches the box through SSH agent forwarding. `ssh-sign.sh` finds a live forwarded agent even if T3 retained a socket from an earlier connection. An allowed-signers file is written alongside so `git log --show-signature` verifies your own commits on the box.
- Warns in the dotfiles log when the `CLAUDE_CODE_OAUTH_TOKEN` secret contains whitespace (a pasted token that wrapped once broke every Claude call), and has login shells export a stripped copy so Claude keeps working until the secret is fixed
- Managed block in `~/.bash_aliases` (rewritten every start): the token guard above, adoption of the newest live forwarded SSH agent socket when the shell has none (T3 Code's remote server and tmux spawn shells without `SSH_AUTH_SOCK`), a Ghostty `TERM` fix, and the `gcmm` / `gpp` aliases
- Managed block in `~/.tmux.conf`: `mouse on` and a 50000-line scrollback, for agents that run inside tmux (a running tmux server needs `tmux source ~/.tmux.conf` once)
- Symlinks `.vimrc` to `~/.vimrc` (syntax highlighting on by default)
- `bootstrap-billing.sh` (backgrounded): installs `uv`, clones `PostHog/billing` to `~/billing`, runs `uv sync --dev`, starts the `db` and `redis` containers from `docker-compose.dev.yml`
- `install-tools.sh` (backgrounded and locked against concurrent runs): installs the latest Node 24 release, the latest Codex release from npm, and the latest native Claude Code release on every workspace start. Existing installations are updated too. Node downloads are checked against the official SHA-256 manifest.
- `install-mcp.sh` (run by `install-tools.sh` once Claude is on PATH): registers the PostHog (`https://mcp.posthog.com/mcp`) and Grafana MCP servers with Claude Code at user scope, so they show up in every project on the box. Grafana is two servers, `grafana` (prod-us) and `grafana-eu` (prod-eu), both run through `~/.local/bin/mcp-grafana-tailscale` (from `mcp-grafana-tailscale.sh`), which starts `grafana/mcp-grafana` in Docker against `http://grafana-prod-<region>` over Tailscale with `--disable-write`. Don't use `grafana.prod-<region>.posthog.dev`: it's behind Cognito and redirects every service-account request. The `GRAFANA_TOKEN_US`/`GRAFANA_TOKEN_EU` secrets are written to `~/.config/grafana/token-<region>` (mode 600) on every start, so rotating a secret and restarting the box is enough. Without the PostHog key the server is registered for OAuth and needs `claude mcp login posthog` once per box. The Grafana image is pulled up front, and `-t stdio` is passed explicitly: the image defaults to SSE on :8000, and either a cold pull or the wrong transport makes Claude give up after 30s.
- `install-bubblewrap.sh` (backgrounded, passwordless sudo + apt): installs bubblewrap and activates its AppArmor profile so the Codex CLI sandbox works. Without it Codex warns on every run and falls back to a bundled bubblewrap; Ubuntu 24.04 ships neither the package nor an active profile. Skipped once `bwrap --dev-bind / / true` passes.
- `install-agent-env.sh` (run by `install-tools.sh` after Claude and Codex): everything T3 and the agents need beyond the CLIs, so a new box comes up like the old hand-built ones:
  - The [orchestration devbox kit](https://github.com/Silthus/orchestration-devbox-kit), pinned in `~/dev/orchestration-kit`. Its scripts install Bun, the login-shell session environment and the Tailscale subnet-route guard (cron, every 5 minutes). The [devbox installer](install-devbox-skills.py) keeps the kit's rules and only its `code-review` skill for Claude and Codex. It removes old links only when they still point to the corresponding kit skills.
  - Tailscale from its apt repo, with `tailscaled` enabled
  - T3 Code nightly as the `t3code` user service on `127.0.0.1:3773` with lingering, published at `https://<box>.<tailnet>.ts.net:60001` once Tailscale is logged in (the kit's `t3-headless.sh`, skipped when its `doctor` passes)
  - `~/dev/design-project` (a `PostHog/billing` clone) registered as the T3 project, with orchestration issues going to `snitkdan-ph/billing-design-issues`
  - The Antigravity CLI (`agy`) and the `~/.local/share/agy-t3/agy` shim T3 uses for Pay As You Go. On a box where T3 has never run, T3's settings are seeded to use the shim
  - [grill-with-ui](https://github.com/jasonku09/grill-with-ui) at a pinned commit. [Codex](agent-env/codex-skills/grill-with-ui/SKILL.md) runs the upstream copy in `~/.local/share/codex-grill-with-ui` and waits for browser answers. Claude keeps [its patch](agent-env/patches/grill-with-ui.patch). Both use the [private Tailscale helper](agent-env/skills/grill-with-ui-devbox/scripts/share.sh).
  - `teach` from `snitkdan-ph/learning` and the three ReviewHog skills billing's AGENTS.md asks for, re-fetched from `PostHog/posthog` master on every start
  - [Shared T3 skills](#t3-skills-on-macos-and-linux) for Claude, Codex and Gemini (Antigravity) in every T3 project.
  - The user's [writing skill](agent-env/skills/writing/SKILL.md) replaces the kit's `writing-voice`, `unslop`, `leaving-pr-comments` and `writing-for-agents`. Startup removes their links and links the skill into `~/.agents/skills` for Codex. `~/.codex/AGENTS.md` and Antigravity's `~/.gemini/GEMINI.md` link to the [writing rule](agent-env/claude-rules/writing.md) unless the box already has its own global rules. The Mac links `~/.claude/skills/writing` and `~/.claude/rules/writing.md` to this checkout, so edit them here and push
  - Claude rules from `agent-env/claude-rules/`, `skipDangerousModePermissionPrompt` merged into `~/.claude/settings.json`, and the daily `t3-autoupdate.timer` (11:00 UTC) that updates T3 nightly and `agy`
  - The daily `billing-cleanup.timer` (10:00 UTC). [billing-cleanup](agent-env/billing-cleanup) drops `test_*` databases on `billing-db-1` that nothing has used for 3 days, and removes `.mypy_cache` folders under `~/dev` and `~/.t3/worktrees` that are 7 days old. Its first run on a server drops nothing and puts the `test_*` databases already there on the box's keep list, `~/.config/billing-cleanup/keep.txt`. Add any others to keep, including any used as a template, and delete names it may drop. A `test_*` line keeps every database on that box. Preview with `billing-cleanup --dry-run`, and read past runs with `journalctl --user -u billing-cleanup`
  - Files under `agent-env/` belong to this repo and are rewritten on every start; edit them here, not on a box. Anything else that already exists is kept and noted in the log.
- `apt-wait.sh`: on a fresh box the template installs the Wiz sensor with apt during startup, and `apt-get update` fails at once on a held lists lock (it ignores `DPkg::Lock::Timeout` there). Both apt users here wait for the locks to be free, then retry.

Logs: `~/.coder-dotfiles-billing.log`, `~/.coder-dotfiles-tools.log` (includes the agent environment), `~/.coder-dotfiles-bubblewrap.log`. Tool installation runs in the background; on a fresh provision (about 10 minutes), wait for `agent environment ready` before connecting T3. A failed download is reported in the log and retried on the next start; rerun `bash ~/.config/coderv2/dotfiles/install-tools.sh` to retry immediately.

## Where things live

| Location | Purpose |
| --- | --- |
| This repository, cloned to `~/.config/coderv2/dotfiles` | Personal startup scripts and Vim configuration |
| `~/.local/bin` | Node/npm/npx, Codex, Claude, uv and the Git signing helper on the SSH PATH |
| `~/.local/opt/node-v24.*` | Verified Node installations |
| `~/.local/opt/codex-cli` | npm-managed Codex installation |
| `~/.local/share/claude/versions` | Claude's native installations |
| `~/.gitconfig` | GitHub HTTPS credential helper and automatic signing configuration |
| `~/.codex/auth.json` | This box's own Codex login, from `codex login --device-auth` |
| `~/.claude.json` | Claude Code user config, including the MCP servers registered by `install-mcp.sh` (mode 600; holds copies of the MCP credentials) |
| `~/billing` | Billing checkout and `.venv`; its `.env` is separate |
| `~/dev/orchestration-kit` | Pinned source of the devbox scripts, agent rules and `code-review` |
| `~/.local/share/coder-dotfiles/devbox` | Installed rules, `code-review` and `teach` with references to retired skills removed. Startup regenerates these from the source checkouts. |
| `~/dev/design-project` | Billing clone registered as T3's project |
| `~/dev/grill-with-ui`, `~/learning` | Sources of the `grill-with-ui` and `teach` skills |
| `~/.t3`, `~/.config/systemd/user/t3*` | T3 runtime, its user service and the daily updater |
| `~/posthog` | Template-provided PostHog checkout and Docker stack |

The shared `posthog-linux` template owns the base machine, code-server, AgentAPI, hostname/Git identity setup, and the PostHog Docker startup. Those are not defined here. Billing's PostgreSQL and Redis containers are separate from the PostHog containers; the larger stack is useful for frontend integration work but is not required for Billing backend work.

## Secrets (Coder user secrets, set from the Mac)

| Secret | Lands as | Purpose |
| --- | --- | --- |
| `GH_TOKEN` | env var | `gh` auth and HTTPS git pushes (`gh auth setup-git`) |
| `POSTHOG_GIT_SIGNING_KEY` | env var | Public half of the Secretive signing key; pushed by `hogli devbox:setup --configure-git-signing` from `git config user.signingkey` |
| `CLAUDE_CODE_OAUTH_TOKEN` | env var | Claude Code auth; from `claude setup-token` via `hogli devbox:setup --configure-claude` |
| `POSTHOG_API_KEY` | env var (Codex); copied into `~/.claude.json` (Claude) | PostHog MCP auth for both agents; a personal API key created with the **MCP Server** preset (`phx_...`). Claude falls back to OAuth (`claude mcp login posthog` per box) when unset |
| `GRAFANA_TOKEN_US`, `GRAFANA_TOKEN_EU` | env var; written to `~/.config/grafana/token-<region>` | Grafana MCP auth for both agents (prod-us / prod-eu service account tokens; Viewer is enough, both run read-only). Set from the Mac Keychain: `security find-generic-password -s grafana-service-account-token-us -w > f && hogli devbox:secret:set GRAFANA_TOKEN_US --file f && rm f` |
| `SLACK_MCP_TOKEN` | env var | Slack MCP for Codex; from an approved Slack app with MCP access |

Codex has no secret. Each box signs in once with `codex login --device-auth` (see below).

This public repository contains no tokens or private keys.

## Commit signing over a forwarded agent

The Mac's `~/.ssh/config` must forward the **Secretive** agent to Coder hosts, since that agent holds the signing key GitHub knows about. `hogli devbox:setup` writes `ForwardAgent yes` plus an `IdentityAgent` into its managed `Host coder.*` block, but ssh keeps the first value it sees, so any earlier `Host *` block with a different `IdentityAgent` (for example 1Password) wins. Put this above `Host *`:

```
Host coder.* *.coder coder.dev.posthog.dev
  IdentityAgent ~/Library/Containers/com.maxgoedjen.Secretive.SecretAgent/Data/socket.ssh
```

`hogli devbox:doctor` confirms the agent it forwards holds the key (`Commit signing agent: SHA256:... via ...`). Keep a T3 SSH connection or `ssh -A` session open when signing; Secretive shows a notification per signature.

## Creating PRs from T3

Open `~/billing` in the remote environment. Normal `git commit` signs automatically, `git push` authenticates through `gh`, and `gh pr create` creates the PR. Git signs the commits, not the PR object. The signing public key must be registered with GitHub as a signing key and the commit email must be verified on that account.

## MCPs across devboxes (Codex and Claude)

Claude Code: `install-tools.sh` runs `install-mcp.sh` after installing Claude. It registers `posthog`, `grafana` and `grafana-eu` at Claude's user scope (`~/.claude.json`) with `claude mcp add-json` and pre-pulls the Grafana image. Claude has no env-var indirection for HTTP headers, so the PostHog key is copied into `~/.claude.json` (mode 600). The Grafana entries hold no secrets; the wrapper reads the token files. Retry by hand with `bash ~/.config/coderv2/dotfiles/install-mcp.sh && claude mcp list`.

Codex: `install-tools.sh` runs `install-mcps.py` after installing Codex. It adds a managed
block to `~/.codex/config.toml`, preserves other settings, and keeps an initial
backup at `~/.codex/config.toml.before-coder-mcps`. Existing definitions with the
same names outside the managed block cause an error instead of being overwritten.

GitHub is not in this list. T3's service doesn't inherit the `GH_TOKEN` Coder secret, so a
Codex `github` entry failed to start in every T3 thread. Instead, each box's T3 has an
environment-level `github` server (Settings, Tools) with an `Authorization: Bearer <token>`
header marked Secret, which T3 passes to every agent. T3 shows that server as "needs sign-in"
because it holds no OAuth token of its own; the header still works.

| MCP | Authentication on each box |
| --- | --- |
| PostHog | T3 sign-in on each box, or `POSTHOG_API_KEY` for standalone Codex |
| Slack | `SLACK_MCP_TOKEN` Coder secret from an approved Slack app with MCP access and the required user scopes |
| Grafana | `GRAFANA_TOKEN_US` and `GRAFANA_TOKEN_EU` Coder secrets (token files; the server is enabled once one exists) |
| Granola | Browser OAuth through `codex mcp login granola` on each box |
| Stripe | Browser OAuth through `codex mcp login stripe` on each box (hosted server at `https://mcp.stripe.com`) |

From the Mac's authenticated PostHog checkout, set missing secrets with the
hidden interactive prompts:

```bash
hogli devbox:secret:set POSTHOG_API_KEY
hogli devbox:secret:set SLACK_MCP_TOKEN
hogli devbox:secret:set GRAFANA_TOKEN_US
hogli devbox:secret:set GRAFANA_TOKEN_EU
```

These are per-user secrets. Restart your workspaces to inject them and run the
updated dotfiles. Each box must be configured to use this repository. The setup
does not modify other users' boxes or the shared Coder template. Restart the
Codex/T3 session after configuration changes. To retry only MCP configuration:

```bash
python3 ~/.config/coderv2/dotfiles/install-mcps.py
codex mcp list
```

Without `POSTHOG_API_KEY`, the installer omits PostHog because a disabled entry
would hide T3’s signed-in server from Codex. Slack stays disabled without
`SLACK_MCP_TOKEN`. Token values are never written into the generated
config. The Codex host process must also inherit those variables at runtime.
Granola and Stripe are registered for OAuth; registration alone does not authenticate them.
Do not distribute a shared copy of rotating OAuth refresh credentials to boxes.

Grafana runs the official `grafana/mcp-grafana:latest` Docker image with
`--disable-write` through the same `mcp-grafana-tailscale` wrapper as Claude
(`grafana` for prod-us, `grafana-eu` for prod-eu). Docker and Tailscale must be
up on the box; the Claude installer pre-pulls the image.

Slack's official MCP requires a registered app; an arbitrary Slack token is not
enough. Granola MCP supports browser OAuth or enterprise-managed authorization,
not API keys. Provisioning their definitions cannot bypass these requirements.

Sources: [Codex MCP](https://learn.chatgpt.com/docs/extend/mcp),
[PostHog MCP](https://posthog.com/docs/model-context-protocol),
[GitHub Codex setup](https://github.com/github/github-mcp-server/blob/main/docs/installation-guides/install-codex.md),
[Slack MCP](https://docs.slack.dev/ai/slack-mcp-server/),
[Granola MCP](https://docs.granola.ai/help-center/sharing/integrations/mcp),
[Grafana MCP](https://github.com/grafana/mcp-grafana).

## Other manual setup on a new box

- Tailscale: run `sudo tailscale up --operator=$USER --accept-routes=false` once and open the login link, then restart the box (or rerun `install-tools.sh`) so T3 gets published on :60001. Then pair T3 on the Mac: on the box `t3 pair --tailscale --tailscale-serve-port 60001 --ttl 30m --label Desktop`, and paste the link into T3's Settings → Connections → Add environment
- Antigravity: run `agy` once and sign in (business account, Pay As You Go, project `posthog`, region `us`)
- `~/billing/.env` from the 1Password item "Local billing environment vars", then `source .env && ./billy migrate && ./billy start`
- Codex: run `codex login --device-auth` once per box and approve the code at the URL it prints. Don't copy `auth.json` from the Mac or another box. Codex refresh tokens are single-use, so whichever machine refreshes first logs the others out (a 401 on every request). This is why the old `CODEX_AUTH_JSON` file secret is disabled. Check with a real call (`codex exec --skip-git-repo-check "reply with exactly: ok"`), since `codex login status` only checks that the file exists.
- MCP servers for Codex and Claude come from the secrets in the section above; a box started before they existed shows Claude's `posthog` as needing auth (`claude mcp login posthog` works meanwhile) and `grafana` failing to start (missing token file). Check with `codex mcp list` and `claude mcp list`.
- Claude uses `CLAUDE_CODE_OAUTH_TOKEN`; GitHub uses `GH_TOKEN`. Renew expired credentials in Coder secrets (`hogli devbox:secret:set`), then restart the box: secrets only land at workspace start. Verify Claude with a real call (`claude -p "reply with exactly: ok"`), since a set env var proves nothing.

## Verify a box in one shot

```bash
hogli devbox:exec -n <label> -- bash -lc '
gh api user --jq .login
git config --global --get user.signingkey | cut -c1-40
bwrap --dev-bind / / true && echo bwrap ok
codex exec --skip-git-repo-check "reply with exactly: ok" 2>/dev/null
cd ~/billing && claude -p "reply with exactly: ok"
claude mcp list
tail -1 ~/.coder-dotfiles-tools.log ~/.coder-dotfiles-billing.log ~/.coder-dotfiles-bubblewrap.log'
```

<a id="pr-skills-on-macos-and-linux"></a>

## T3 skills on macOS and Linux

Coder runs the [installer](install-pr-skills.sh) at startup. On other machines, run this to install or update the shared skills.

```sh
curl -fsSL https://raw.githubusercontent.com/snitkdan-ph/coder-dotfiles/main/install-pr-skills.sh | bash
```

From a local checkout, `bash install-pr-skills.sh` works offline. Claude, Codex and Gemini link to the same files in `~/.local/share/coder-dotfiles/skills`. Gemini reads the links in `~/.gemini/config/skills`. The installer stops if another skill already uses one of these names.

In T3, select a skill alongside your request.

- [`$ask-3`](skills/ask-3/SKILL.md) checks the facts, asks three questions with recommendations in one round, then uses your answers to continue the task.
- [`$spin-off`](skills/spin-off/SKILL.md) starts or reuses a separate T3 thread from its coordinator. It checks the launch sender and requests a completion notice. Pulse needs launch-sender support to include standalone workers in the coordinator’s status.
- [`$pulse`](skills/pulse/SKILL.md) checks T3 across linked boxes on demand. Your Turn lists what you can act on, even in idle threads. The Rest covers ongoing work, outside dependencies and results. Expand a workstream for context. Continue in its owner thread using the numbered T3 links below the card. Each workstream keeps the same Pal across reports. Finished work starts collapsed and appears once per conversation, starting with the last 24 hours. The [renderer](skills/pulse/render.cjs) uses Node.js without extra packages. If Node or T3 HTML tools are unavailable, the skill replies in text.
- [`$babysit-pr`](skills/babysit-pr/SKILL.md) follows CI and review feedback on the current PR or one you link. Add "watch only" for updates without changes. Marking ready and merging each need an explicit request.
- [`$review-replies`](skills/review-replies/SKILL.md) drafts one reply at a time. Edit, skip or approve the current draft with "post".
- [`$triage-pings`](skills/triage-pings/SKILL.md) checks Slack, GitHub and T3 on demand for new and missed asks, hands each result to its coordinator and settles the Triage thread after verifying delivery.
- [`$review-council`](skills/review-council/SKILL.md) gives Gemini 4 Neon, Opus 5.6 and Fable 5.2 the same change for independent review, all at High effort. The calling agent verifies their findings and ranks them in one report, from blockers to nits.

## Rules

- Keep `install.sh` idempotent: it runs on every start
- No secrets in this repo (it is public); secrets go in `hogli devbox:secret:set` / `coder secret create`
- Anything slow or network-bound gets backgrounded from `install.sh` so workspace start isn't blocked
