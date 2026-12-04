#!/bin/sh
# Monitor command for a devbox grill: print each Send as one JSON line, starting after the
# last send the agent acknowledged (agent.handled), so re-arming also replays anything sent
# while no monitor ran. agent.handled is re-read before each print, so a send handled after
# this listener started is skipped rather than replayed. grill-with-ui's `wait` writes the
# heartbeat the page reads.
#   listen.sh <session>
set -u
GWU=${GRILL_WITH_UI:-$HOME/.claude/skills/grill-with-ui}
S=$1
after=$(jq -r '.agent.handled // 0' "$S/state.json")
while :; do
  out=$(node "$GWU/server.mjs" wait --session "$S" --after "$after" --timeout 300)
  rc=$?
  if [ $rc -eq 0 ]; then
    seq=$(printf '%s' "$out" | jq -r '.seq')
    handled=$(jq -r '.agent.handled // 0' "$S/state.json" 2>/dev/null) || handled=0
    # Print unless the send is known handled; a failed comparison prints it.
    if ! [ "$seq" -le "${handled:-0}" ] 2>/dev/null; then
      printf '%s\n' "$out"
    fi
    after=$seq
  elif [ $rc -ne 3 ]; then
    printf '{"type":"error","source":"listen.sh","exit":%s}\n' "$rc"
    sleep 10
  fi
done
