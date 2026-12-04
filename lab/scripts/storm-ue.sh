#!/bin/bash
# Registration storm (scenario A1, minimal form): N phones register at once, then all switch off.
# Usage: storm-ue.sh <first-imsi> <count> <tempo-ms> <seconds>   (runs inside the traffic container)
FIRST="$1"; N="$2"; TEMPO="$3"; SECS="$4"
nr-ue -c /state/ue.yaml -i "imsi-$FIRST" -n "$N" -t "$TEMPO" >/dev/null 2>&1 &
PID=$!
sleep "$SECS"
for node in $(nr-cli --dump); do
  nr-cli "$node" --exec "deregister switch-off" >/dev/null 2>&1
done
sleep 3
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null
