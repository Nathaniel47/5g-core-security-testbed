#!/bin/bash
# One simulated phone: register, open a data session, ping the UPF a few times, switch off.
# Usage: benign-ue.sh <imsi> <seconds-online> <pings>   (runs inside the traffic container)
IMSI="$1"; ONLINE="$2"; PINGS="$3"
LOG=$(mktemp)
nr-ue -c /state/ue.yaml -i "imsi-$IMSI" >"$LOG" 2>&1 &
PID=$!
for _ in $(seq 1 20); do
  grep -q "is up" "$LOG" && break
  sleep 0.5
done
IP=$(grep -o "uesimtun[0-9]*, [0-9.]*" "$LOG" | head -1 | cut -d' ' -f2)
IFACE=$(grep -o "uesimtun[0-9]*" "$LOG" | head -1)
if [ -n "$IFACE" ]; then
  GAP=$(( ONLINE / (PINGS + 1) ))
  for _ in $(seq 1 "$PINGS"); do
    sleep "$GAP"
    ping -c 2 -W 1 -I "$IFACE" 10.45.0.1 >/dev/null 2>&1
  done
else
  sleep "$ONLINE"
fi
nr-cli "imsi-$IMSI" --exec "deregister switch-off" >/dev/null 2>&1
sleep 2
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null
rm -f "$LOG"
