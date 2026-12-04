#!/bin/bash
# Start, list or stop simulated phones (runs inside the traffic container).
# Usage: ues.sh start <first-imsi> <count> <tempo-ms> | ues.sh list | ues.sh stop
case "$1" in
  start)
    nohup nr-ue -c /state/ue.yaml -i "imsi-$2" -n "$3" -t "$4" >/dev/null 2>&1 &
    echo "started $3 phones from imsi-$2" ;;
  list)
    nr-cli --dump ;;
  stop)
    for node in $(nr-cli --dump); do
      nr-cli "$node" --exec "deregister switch-off" >/dev/null 2>&1
    done
    sleep 3
    pkill nr-ue
    sleep 1
    rm -rf /tmp/UERANSIM.proc-table/*   # killed phones leave their node files behind
    echo "stopped" ;;
  *) echo "usage: ues.sh start|list|stop" >&2; exit 2 ;;
esac
