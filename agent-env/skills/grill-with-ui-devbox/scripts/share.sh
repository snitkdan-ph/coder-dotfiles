#!/bin/sh
# Serve a grill-with-ui session to the user's Mac through this box's Tailscale HTTPS
# listener (port 60001, the only port the Mac reaches). The page server and a token proxy
# run as user services, so they outlive the agent's monitor; the route sits at /grill/,
# beside T3 at /, in the shape Fleet's preview check accepts.
#
#   share.sh start <session> [name]   (re)start both services and the route, verify, print the URL
#   share.sh stop [name]              remove the route and stop both services
#
# With no name the page sits at /grill/ on ports 39069/39070, as before. A name gives a
# separate slot, so grills can run in parallel: route /grill-<name>/, units
# grill-serve-<name> and preview-grill-<name>, and the first free port pair from 39071.
set -eu

GWU=${GRILL_WITH_UI:-$HOME/.claude/skills/grill-with-ui}
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
NODE=$(command -v node)
fail() { echo "share.sh: $*" >&2; exit 1; }

port_free() { ! ss -Hltn "sport = :$1" | grep -q .; }

# slot <name>: set MOUNT, SERVE_UNIT and PROXY_UNIT for the default slot or a named one.
slot() {
  case $1 in
  "") MOUNT=/grill/; SERVE_UNIT=grill-serve; PROXY_UNIT=preview-grill ;;
  *[!a-z0-9-]* | -*) fail "slot name must be lowercase letters, digits and dashes: $1" ;;
  *) MOUNT=/grill-$1/; SERVE_UNIT=grill-serve-$1; PROXY_UNIT=preview-grill-$1 ;;
  esac
}

# Ports for the slot, chosen after its own services stop: fixed for the default slot,
# otherwise the first free pair from 39071 unless GRILL_PORT / PROXY_PORT are set.
pick_ports() {
  if [ "$MOUNT" = /grill/ ]; then
    GRILL_PORT=${GRILL_PORT:-39069}; PROXY_PORT=${PROXY_PORT:-39070}; return
  fi
  if [ -n "${GRILL_PORT:-}" ] && [ -n "${PROXY_PORT:-}" ]; then return; fi
  p=39071
  while [ $p -lt 39199 ]; do
    if port_free $p && port_free $((p + 1)); then GRILL_PORT=$p; PROXY_PORT=$((p + 1)); return; fi
    p=$((p + 2))
  done
  fail "no free port pair in 39071-39199; set GRILL_PORT / PROXY_PORT"
}

base_url() {
  host=$(tailscale status --json | jq -r '.Self.DNSName | rtrimstr(".")')
  echo "https://$host:60001$MOUNT"
}

route_ok() {
  tailscale serve status --json | jq -e --arg m "$MOUNT" --arg p "http://127.0.0.1:$PROXY_PORT" \
    '[.Web // {} | to_entries[] | select(.key | endswith(":60001")) | .value.Handlers[$m].Proxy] | index($p) != null' >/dev/null
}

stop_services() {
  systemctl --user stop "$PROXY_UNIT" "$SERVE_UNIT" 2>/dev/null || true
  systemctl --user reset-failed "$PROXY_UNIT" "$SERVE_UNIT" 2>/dev/null || true
}

case ${1:-} in
start)
  [ $# -eq 2 ] || [ $# -eq 3 ] || fail "usage: share.sh start <session> [name]"
  S=$2
  slot "${3:-}"
  [ -f "$S/state.json" ] || fail "no grill session at $S"
  [ -f "$GWU/server.mjs" ] || fail "grill-with-ui not found at $GWU (set GRILL_WITH_UI)"

  # One token for the box: one grill is shared at a time, so the same bookmark serves every
  # session and survives restarts. Delete the file to rotate it.
  TOKEN_FILE=${GRILL_HOME:-$HOME/.grill-with-ui}/devbox-token
  [ -s "$TOKEN_FILE" ] || (umask 077 && openssl rand -hex 16 >"$TOKEN_FILE")
  token=$(cat "$TOKEN_FILE")

  stop_services
  pick_ports
  for port in "$GRILL_PORT" "$PROXY_PORT"; do
    port_free "$port" || fail "port $port is in use; set GRILL_PORT / PROXY_PORT"
  done

  # Output to a file, not the journal: grill-with-ui then reports a listening agent only
  # while listen.sh's wait heartbeat is fresh, so the page's "No agent is listening" stays honest.
  systemd-run --user -q --unit="$SERVE_UNIT" -p "StandardOutput=append:$S/serve.log" -p "StandardError=append:$S/serve.log" \
    "$NODE" "$GWU/server.mjs" serve --session "$S" --port "$GRILL_PORT" >/dev/null
  systemd-run --user -q --unit="$PROXY_UNIT" "$NODE" "$HERE/proxy.mjs" "$PROXY_PORT" "$GRILL_PORT" "$token" "${MOUNT%/}" >/dev/null
  route_ok || sudo -n tailscale serve --bg --https=60001 --set-path="$MOUNT" "http://127.0.0.1:$PROXY_PORT" >/dev/null

  url="$(base_url)?t=$token"
  i=0
  until [ "$(curl -s -o /dev/null -w '%{http_code}' "$url")" = 200 ]; do
    i=$((i + 1)); [ $i -lt 40 ] || fail "page did not answer at $url; see $S/serve.log and journalctl --user -u $PROXY_UNIT"
    sleep 0.25
  done
  [ "$(curl -s -o /dev/null -w '%{http_code}' "$(base_url)")" = 403 ] || fail "the page answered without its token"
  echo "$url"
  ;;
stop)
  slot "${2:-}"
  sudo -n tailscale serve --https=60001 --set-path="$MOUNT" off >/dev/null 2>&1 || true
  stop_services
  echo "grill page unpublished"
  ;;
*)
  fail "usage: share.sh start <session> [name] | stop [name]"
  ;;
esac
