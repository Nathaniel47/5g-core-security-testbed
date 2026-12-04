"""Scenario A1: registration storm (minimal form; the full scenario set comes in Step 5).

Runs only inside the lab's traffic container, only against the lab gNB and AMF, with the
phone count and duration capped from config.
"""

import subprocess
import time

from testbed5g import config
from testbed5g.guard import assert_lab_network_internal, assert_lab_target


def registration_storm(
    n_ues: int = 60, seconds: int = 40, tempo_ms: int = 20
) -> tuple[float, float]:
    """Returns (start, end) wall-clock times of the storm."""
    n_ues = min(n_ues, config.MAX_UES_PER_ATTACK)
    seconds = min(seconds, config.MAX_ATTACK_SECONDS)
    assert_lab_network_internal()
    for target in ("gnb", "amf"):
        assert_lab_target(target)
    first = f"{config.MCC}{config.MNC}{101:010d}"  # phones 101.. are reserved for attacks
    start = time.time()
    subprocess.run(
        ["docker", "exec", "fivegtb-traffic-1", "/storm-ue.sh", first, str(n_ues), str(tempo_ms),
         str(seconds)],
        capture_output=True, check=False, timeout=seconds + 60,
    )  # fmt: skip
    return start, start + seconds
