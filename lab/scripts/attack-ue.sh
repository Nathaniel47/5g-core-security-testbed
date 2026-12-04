#!/bin/bash
# Scripted attack phones (runs inside the attacker container, lab network only).
# Usage: attack-ue.sh <config> <first-imsi> <count> <tempo-ms> <hold-s> <total-s> <graceful 0|1> <ps-per-ue>
# Repeats cycles of: start <count> phones, hold <hold-s>, stop them, until <total-s> have passed.
# With ps-per-ue > 0, each phone also asks for that many extra PDU sessions in each cycle.
CFG="$1"; FIRST="$2"; N="$3"; TEMPO="$4"; HOLD="$5"; TOTAL="$6"; GRACE="$7"; PS="${8:-0}"
END=$(( $(date +%s) + TOTAL ))
while [ "$(date +%s)" -lt "$END" ]; do
  nr-ue -c "$CFG" -i "imsi-$FIRST" -n "$N" -t "$TEMPO" >/dev/null 2>&1 &
  PID=$!
  if [ "$PS" -gt 0 ]; then
    sleep $(( N * TEMPO / 1000 + 5 ))
    for node in $(nr-cli --dump); do
      for _ in $(seq 1 "$PS"); do
        [ "$(date +%s)" -ge "$END" ] && break 2
        nr-cli "$node" --exec "ps-establish IPv4 --sst 1 --dnn internet" >/dev/null 2>&1
        sleep 0.2
      done
    done
  fi
  LEFT=$(( END - $(date +%s) ))
  [ "$LEFT" -gt "$HOLD" ] && LEFT="$HOLD"
  [ "$LEFT" -gt 0 ] && sleep "$LEFT"
  if [ "$GRACE" = "1" ]; then
    for node in $(nr-cli --dump); do
      nr-cli "$node" --exec "deregister switch-off" >/dev/null 2>&1
    done
    sleep 3
  fi
  kill "$PID" 2>/dev/null
  wait "$PID" 2>/dev/null
  rm -rf /tmp/UERANSIM.proc-table/*
done
