"""The five scripted attacks (A1 to A5), run only inside the lab's attacker container.

Every call passes the guard, the attacker's size and time are capped from config and from the
limits below, and the returned start/end times become the ground-truth labels.

Usage (for a quick manual try):
    python -m testbed5g.attacks.scenarios A2_bad_credential_flood low
"""

import subprocess
import sys
import time
from dataclasses import dataclass

from testbed5g import config
from testbed5g.guard import assert_lab_network_internal, assert_lab_target

ATTACKER = "fivegtb-attacker-1"
MIN_TEMPO_MS = 20  # the simulated gNB crashed at 12 ms
MAX_PS_PER_UE = 15  # UERANSIM allows at most 15 PDU sessions per phone
MIN_HOLD_S = 3
ATTACK_POOL_FIRST = 101  # phones 101..200 are reserved for attacks; 1..100 are benign


@dataclass(frozen=True)
class Attack:
    scenario: str
    intensity: str
    config_file: str  # in /state of the attacker container
    first_imsi: str
    count: int
    tempo_ms: int
    hold_s: int  # how long one cycle of phones stays up
    total_s: int
    graceful: bool  # switch phones off properly at the end of each cycle
    ps_per_ue: int = 0  # extra PDU sessions requested per phone and cycle


def _imsi(index: int) -> str:
    return f"{config.MCC}{config.MNC}{index:010d}"


# Subscribers that are NOT in the database (the seeded ones are 1..200).
UNKNOWN_FIRST = _imsi(9_000_001)
KNOWN_ATTACK_FIRST = _imsi(ATTACK_POOL_FIRST)

ATTACKS: dict[tuple[str, str], Attack] = {
    # A1: many phones register at once, then leave.
    ("A1_registration_storm", "high"): Attack(
        "A1_registration_storm", "high", "ue.yaml", KNOWN_ATTACK_FIRST, 60, 20, 40, 40, True
    ),
    ("A1_registration_storm", "low"): Attack(
        "A1_registration_storm", "low", "ue.yaml", KNOWN_ATTACK_FIRST, 15, 400, 60, 60, True
    ),
    # A2: valid subscribers with a wrong key, so authentication keeps failing.
    ("A2_bad_credential_flood", "high"): Attack(
        "A2_bad_credential_flood",
        "high",
        "ue_bad_key.yaml",
        KNOWN_ATTACK_FIRST,
        40,
        50,
        10,
        60,
        False,
    ),
    ("A2_bad_credential_flood", "low"): Attack(
        "A2_bad_credential_flood",
        "low",
        "ue_bad_key.yaml",
        KNOWN_ATTACK_FIRST,
        8,
        500,
        15,
        90,
        False,
    ),
    # A3: identities the core has never heard of.
    ("A3_unknown_subscriber_flood", "high"): Attack(
        "A3_unknown_subscriber_flood", "high", "ue.yaml", UNKNOWN_FIRST, 40, 50, 10, 60, False
    ),
    ("A3_unknown_subscriber_flood", "low"): Attack(
        "A3_unknown_subscriber_flood", "low", "ue.yaml", UNKNOWN_FIRST, 8, 500, 15, 90, False
    ),
    # A4: attach, detach, attach again, quickly.
    ("A4_register_churn", "high"): Attack(
        "A4_register_churn", "high", "ue.yaml", KNOWN_ATTACK_FIRST, 10, 100, 4, 60, True
    ),
    ("A4_register_churn", "low"): Attack(
        "A4_register_churn", "low", "ue.yaml", KNOWN_ATTACK_FIRST, 3, 300, 8, 90, True
    ),
    # A5: few phones, many PDU sessions each.
    ("A5_pdu_session_flood", "high"): Attack(
        "A5_pdu_session_flood", "high", "ue.yaml", KNOWN_ATTACK_FIRST, 5, 200, 30, 60, True, 10
    ),
    ("A5_pdu_session_flood", "low"): Attack(
        "A5_pdu_session_flood", "low", "ue.yaml", KNOWN_ATTACK_FIRST, 2, 300, 30, 90, True, 4
    ),
}
SCENARIOS = sorted({s for s, _ in ATTACKS})


def check_caps(a: Attack) -> None:
    """Refuse any attack that exceeds the hard limits, whoever built it."""
    if not 1 <= a.count <= config.MAX_UES_PER_ATTACK:
        raise ValueError(f"{a.scenario}: count {a.count} outside 1..{config.MAX_UES_PER_ATTACK}")
    if not MIN_HOLD_S <= a.hold_s <= a.total_s <= config.MAX_ATTACK_SECONDS:
        raise ValueError(f"{a.scenario}: hold/total seconds outside the allowed range")
    if a.tempo_ms < MIN_TEMPO_MS:
        raise ValueError(f"{a.scenario}: tempo {a.tempo_ms} ms below {MIN_TEMPO_MS} ms")
    if not 0 <= a.ps_per_ue <= MAX_PS_PER_UE:
        raise ValueError(f"{a.scenario}: {a.ps_per_ue} sessions per phone is too many")
    if a.config_file not in ("ue.yaml", "ue_bad_key.yaml"):
        raise ValueError(f"{a.scenario}: unknown config {a.config_file}")


def get_attack(scenario: str, intensity: str) -> Attack:
    try:
        return ATTACKS[(scenario, intensity)]
    except KeyError:
        raise ValueError(f"unknown attack {scenario!r} / {intensity!r}") from None


def command(a: Attack) -> list[str]:
    return [
        "docker", "exec", ATTACKER, "/attack-ue.sh", f"/state/{a.config_file}", a.first_imsi,
        str(a.count), str(a.tempo_ms), str(a.hold_s), str(a.total_s), "1" if a.graceful else "0",
        str(a.ps_per_ue),
    ]  # fmt: skip


def run_attack(scenario: str, intensity: str) -> dict:
    """Run one attack to completion and return its label row."""
    a = get_attack(scenario, intensity)
    check_caps(a)
    assert_lab_network_internal()
    for target in ("attacker", "gnb", "amf"):
        assert_lab_target(target)
    start = time.time()
    subprocess.run(command(a), capture_output=True, check=False, timeout=a.total_s + 90)
    return {
        "start": start, "end": time.time(), "scenario": a.scenario, "intensity": a.intensity,
        "count": a.count, "tempo_ms": a.tempo_ms, "ps_per_ue": a.ps_per_ue,
    }  # fmt: skip


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(run_attack(sys.argv[1], sys.argv[2]))
