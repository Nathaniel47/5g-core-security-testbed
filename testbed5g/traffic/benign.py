"""Benign traffic: a seeded schedule of simulated phones that register, ping and switch off."""

import random
import subprocess
import time
from dataclasses import dataclass

from testbed5g import config
from testbed5g.guard import assert_lab_network_internal, assert_lab_target

# Phones 1..100 are the everyday users; 101..200 are kept for attack scenarios.
BENIGN_POOL = (1, 100)
LOAD_PER_MIN = {"quiet": 3.0, "normal": 8.0, "busy": 15.0}
PHASE_SECONDS = 600
SETTLE_SECONDS = 10  # a phone stays "taken" this long after its online time (switch-off, cleanup)


@dataclass(frozen=True)
class Arrival:
    offset_s: float
    imsi: str
    online_s: int
    pings: int
    load: str


def imsi_for(index: int) -> str:
    return f"{config.MCC}{config.MNC}{index:010d}"


def make_schedule(
    seed: int, duration_s: float, max_concurrent: int = 25, pool: tuple[int, int] = BENIGN_POOL
) -> list[Arrival]:
    rng = random.Random(seed)
    arrivals: list[Arrival] = []
    busy_until: dict[int, float] = {}
    t = 0.0
    phase_end, load = 0.0, "normal"
    while t < duration_s:
        if t >= phase_end:
            load = rng.choice(list(LOAD_PER_MIN))
            phase_end = t + PHASE_SECONDS
        t += rng.expovariate(LOAD_PER_MIN[load] / 60.0)
        if t >= duration_s:
            break
        free = [i for i in range(pool[0], pool[1] + 1) if busy_until.get(i, 0.0) <= t]
        active = len(range(pool[0], pool[1] + 1)) - len(free)
        if not free or active >= max_concurrent:
            continue
        idx = rng.choice(free)
        online = int(min(180, max(12, rng.lognormvariate(3.6, 0.5))))  # median about 37 s
        busy_until[idx] = t + online + SETTLE_SECONDS
        arrivals.append(Arrival(round(t, 2), imsi_for(idx), online, rng.randint(1, 4), load))
    return arrivals


def run_schedule(schedule: list[Arrival], t_start: float | None = None) -> list[dict]:
    """Play the schedule in real time. Returns what was launched, with wall-clock times."""
    assert_lab_network_internal()
    for target in ("gnb", "amf", "10.45.0.1"):  # everything a benign phone talks to
        assert_lab_target(target)
    t0 = t_start or time.time()
    launched = []
    for a in schedule:
        delay = t0 + a.offset_s - time.time()
        if delay > 0:
            time.sleep(delay)
        subprocess.run(
            ["docker", "exec", "-d", "fivegtb-traffic-1", "/benign-ue.sh", a.imsi,
             str(a.online_s), str(a.pings)],
            capture_output=True, check=False, timeout=30,
        )  # fmt: skip
        launched.append({"wall_time": time.time(), **a.__dict__})
    return launched
