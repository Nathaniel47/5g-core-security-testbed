import dataclasses

import pytest

from testbed5g import config
from testbed5g.attacks.scenarios import (
    ATTACKS,
    SCENARIOS,
    UNKNOWN_FIRST,
    check_caps,
    command,
    get_attack,
)
from testbed5g.collect.capture import parse_attack_spec
from testbed5g.guard import assert_lab_target


def test_five_scenarios_two_intensities_each():
    assert len(SCENARIOS) == 5
    assert len(ATTACKS) == 10


@pytest.mark.parametrize("attack", ATTACKS.values(), ids=lambda a: f"{a.scenario}-{a.intensity}")
def test_every_defined_attack_is_within_caps(attack):
    check_caps(attack)


def test_high_is_stronger_than_low():
    for s in SCENARIOS:
        hi, lo = get_attack(s, "high"), get_attack(s, "low")
        assert hi.count * (1000 / hi.tempo_ms) >= lo.count * (1000 / lo.tempo_ms) or (
            hi.ps_per_ue > lo.ps_per_ue
        )


@pytest.mark.parametrize(
    "change",
    [
        {"count": config.MAX_UES_PER_ATTACK + 1},
        {"count": 0},
        {"total_s": config.MAX_ATTACK_SECONDS + 1},
        {"tempo_ms": 19},
        {"ps_per_ue": 16},
        {"hold_s": 1},
        {"config_file": "../../etc/passwd"},
    ],
)
def test_caps_refuse_oversized_attacks(change):
    base = get_attack("A1_registration_storm", "high")
    with pytest.raises(ValueError):
        check_caps(dataclasses.replace(base, **change))


def test_a3_uses_identities_outside_the_database():
    assert int(UNKNOWN_FIRST[-10:]) > config.N_SUBSCRIBERS


def test_attacks_run_in_the_attacker_container_and_target_lab_names():
    for a in ATTACKS.values():
        cmd = command(a)
        assert cmd[:4] == ["docker", "exec", "fivegtb-attacker-1", "/attack-ue.sh"]
        assert cmd[4].startswith("/state/")
    for name in ("attacker", "gnb", "amf"):
        assert_lab_target(name)


def test_unknown_attack_is_refused():
    with pytest.raises(ValueError):
        get_attack("A9_something", "high")


def test_parse_attack_spec():
    assert parse_attack_spec("A2_bad_credential_flood:low@600") == (
        "A2_bad_credential_flood",
        "low",
        600.0,
    )
    with pytest.raises(ValueError):
        parse_attack_spec("A2_bad_credential_flood:extreme@10")
