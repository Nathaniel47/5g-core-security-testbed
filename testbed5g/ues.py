"""Start, list and stop simulated phones in the lab's traffic container.

Usage: python -m testbed5g.ues start <first 1-200> <count> [tempo_ms] | list | stop
"""

import sys

from testbed5g import config
from testbed5g.guard import assert_lab_network_internal, assert_lab_target
from testbed5g.lab import docker_exec


def imsi(index: int) -> str:
    if not 1 <= index <= config.N_SUBSCRIBERS:
        raise ValueError(f"phone number must be 1..{config.N_SUBSCRIBERS}, got {index}")
    return f"{config.MCC}{config.MNC}{index:010d}"


def check_start_args(first: int, count: int, tempo_ms: int) -> None:
    imsi(first)
    if not 1 <= count <= config.MAX_UES_PER_ATTACK:
        raise ValueError(f"count must be 1..{config.MAX_UES_PER_ATTACK}, got {count}")
    if first + count - 1 > config.N_SUBSCRIBERS:
        raise ValueError("phones would run past the last subscriber")
    if tempo_ms < 20:
        raise ValueError("tempo below 20 ms is refused (it crashes the simulated gNB)")


def parse_nodes(dump: str) -> list[str]:
    """Names of the running phones from `nr-cli --dump` (one per line)."""
    return [line.strip() for line in dump.splitlines() if line.strip().startswith("imsi-")]


def start(first: int, count: int, tempo_ms: int = 150) -> str:
    check_start_args(first, count, tempo_ms)
    assert_lab_network_internal()
    assert_lab_target("traffic")
    r = docker_exec("traffic", ["/ues.sh", "start", imsi(first), str(count), str(tempo_ms)])
    return r.stdout.strip() or r.stderr.strip()


def listing() -> list[str]:
    return parse_nodes(docker_exec("traffic", ["/ues.sh", "list"]).stdout)


def stop() -> str:
    assert_lab_network_internal()
    r = docker_exec("traffic", ["/ues.sh", "stop"], timeout=180)
    return r.stdout.strip() or r.stderr.strip()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["start"] and len(a) >= 3:
        print(start(int(a[1]), int(a[2]), int(a[3]) if len(a) > 3 else 150))
    elif a == ["list"]:
        print("\n".join(listing()) or "no phones running")
    elif a == ["stop"]:
        print(stop())
    else:
        sys.exit(__doc__)
