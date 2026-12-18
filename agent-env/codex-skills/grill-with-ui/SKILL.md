---
name: grill-with-ui
description: Run or resume a browser interview on this devbox. Use for "grill with ui", $grill-with-ui or /grill-with-ui.
---

# Grill with UI on a devbox

Read `~/.local/share/codex-grill-with-ui/SKILL.md` for the interview. Set these variables in each shell that needs them.

```sh
SKILL="$HOME/.local/share/codex-grill-with-ui"
share="$HOME/.claude/skills/grill-with-ui-devbox/scripts/share.sh"
```

Use the helper below for serving and shutdown. It runs the upstream server and publishes a private Tailscale link the user's Mac can open.

1. Follow Start steps 1 and 2 or Resume steps 1 through 3. Set `session` to the absolute session directory. Derive a stable slot for this session so concurrent interviews keep their own links.

   ```sh
   slot=$(printf '%s' "$session" | sha256sum | cut -c1-12)
   GRILL_WITH_UI="$SKILL" sh "$share" start "$session" "$slot"
   ```

2. Give only the user the full URL including its token, the open question count and the doc path. The helper already started the server. Skip the upstream server and browser launch commands.
3. Keep the turn active. Enter Wait mode at "Keep this loop active". Drain pending answers, then wait with `--after` set to the last acknowledged `agent.handled`. Poll the same process if it yields. On exit 3, wait again. After each answer, patch the state and continue listening.
4. On Finish, complete the exports and run `sh "$share" stop "$slot"` in place of killing the server by PID. Leave other slots alone.
