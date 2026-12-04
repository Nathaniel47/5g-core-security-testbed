import pytest

from testbed5g import config
from testbed5g.ues import check_start_args, imsi, parse_nodes


def test_imsi_uses_test_plmn():
    assert imsi(1) == "999700000000001"
    assert imsi(200) == "999700000000200"


@pytest.mark.parametrize("n", [0, 201, -3])
def test_imsi_out_of_range(n):
    with pytest.raises(ValueError):
        imsi(n)


@pytest.mark.parametrize(
    "first,count,tempo",
    [
        (1, 0, 150),
        (1, config.MAX_UES_PER_ATTACK + 1, 150),
        (150, 100, 150),
        (1, 10, 5),
        (0, 5, 150),
    ],
)
def test_start_args_refused(first, count, tempo):
    with pytest.raises(ValueError):
        check_start_args(first, count, tempo)


def test_start_args_allowed():
    check_start_args(1, 100, 20)
    check_start_args(101, 100, 150)


def test_parse_nodes():
    dump = "imsi-999700000000001\nimsi-999700000000002\n\nsome warning\n"
    assert parse_nodes(dump) == ["imsi-999700000000001", "imsi-999700000000002"]


def test_compose_sets_limits_and_restart_policy():
    import yaml

    from testbed5g.lab import ROOT

    c = yaml.safe_load((ROOT / "lab" / "docker-compose.yml").read_text())["services"]
    for name, svc in c.items():
        assert "mem_limit" in svc and "cpus" in svc, name
    assert c["amf"]["restart"].startswith("on-failure")
    assert c["gnb"]["restart"].startswith("on-failure")
    assert "ports" not in c["amf"] and c["prometheus"]["ports"] == ["127.0.0.1:9091:9090"]
