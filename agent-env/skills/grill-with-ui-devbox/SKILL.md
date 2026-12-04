---
name: grill-with-ui-devbox
description: Serve a grill-with-ui page from this devbox so the user can open it on their Mac. Use alongside grill-with-ui for every start, resume, and finish on this box.
---

# grill-with-ui on this devbox

The user's Mac reaches this box only through Tailscale HTTPS on port 60001, where T3 owns
`/`. Loopback URLs, `--lan`, `--host`, and T3's preview browser all fail to reach it. This
skill replaces grill-with-ui's serving steps. Everything else in grill-with-ui (patching,
the event rule, handling a send, interview method, Finish) applies unchanged. `$HERE` is
this skill's folder.

## Start

1. grill-with-ui Start steps 1–2, as written.
2. In place of Start steps 3–5, run `sh $HERE/scripts/share.sh start <session>`. It runs
   the page server and a token proxy as user services (`grill-serve`, `preview-grill`),
   publishes them at `/grill/` on port 60001, checks that the page answers over HTTPS only
   with its token, and prints the URL. Done when it prints a URL ending in `?t=<token>`.
3. Open a Monitor with command `sh $HERE/scripts/listen.sh <session>`, description
   `grill sends: <topic>`, and `timeout_ms` 1800000. Its `"type":"send"` lines are user
   input under grill-with-ui's event rule. A notification can be truncated, so act on the
   full Send: the line with that `seq` in `<session>/events.jsonl`. A `"type":"error"`
   line is status: check `<session>/serve.log` and `systemctl --user status grill-serve preview-grill`.
4. Print one line: the full URL including the token, the open question count, and the doc
   path. The token is the page's only gate, so print it only to the user. End the turn.

## Keep listening

The Monitor expires after 30 minutes; the page and services keep running. On the expiry
notice, finish any send in progress, then re-arm the same Monitor. Sends made while it was
down arrive first, in order; `listen.sh` rechecks `agent.handled` before printing each one,
so a send already handled is skipped.

## Resume

grill-with-ui Resume steps 1–3, then Start steps 2–4 here. The token belongs to the box
(`~/.grill-with-ui/devbox-token`), so every session shares one URL: a tab the user left open
reconnects, and after a switch to another session one reload shows it.

## Finish

After grill-with-ui Finish steps 1–3, stop the Monitor with TaskStop and run
`sh $HERE/scripts/share.sh stop`, adding the slot name if the grill used one.

## Parallel grills

`share.sh start <session>` serves at `/grill/`, and a later start for another session takes
that route over. To run grills side by side, give each one a slot name:
`share.sh start <session> <name>` serves at `/grill-<name>/` with its own units
(`grill-serve-<name>`, `preview-grill-<name>`), and `share.sh stop <name>` stops only that
slot. Use a named slot whenever another session may hold `/grill/`; check with
`tailscale serve status`. Keep using the same name for that grill on Resume and Finish. All
slots share the box token. In the Start step 3 error check, use the slot's unit names.

## Ports

The default slot uses 39069 for the page server and 39070 for the proxy; it fails if either
is taken. A named slot takes the first free pair from 39071. Override either with
`GRILL_PORT` / `PROXY_PORT`.
