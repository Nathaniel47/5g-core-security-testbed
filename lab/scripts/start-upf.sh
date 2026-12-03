#!/bin/bash
# Same job as the image's entrypoint for the UPF, minus the `sysctl -w` calls, which fail in a
# container (read-only /proc/sys). The sysctls are set in docker-compose instead.
set -e
ip tuntap add name ogstun mode tun 2>/dev/null || true
ip addr replace "$IPV4_TUN_ADDR" dev ogstun
ip -6 addr replace "$IPV6_TUN_ADDR" dev ogstun 2>/dev/null || true
ip link set ogstun up
exec /opt/open5gs/bin/open5gs-upfd -c /opt/open5gs/etc/open5gs/upf.yaml
