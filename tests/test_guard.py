import pytest

from testbed5g import config
from testbed5g.guard import (
    LabGuardError,
    assert_lab_target,
    check_network_info,
    resolve_lab_target,
)

ALLOWED = [
    "172.30.0.20",
    "172.30.0.20:38412",
    "http://172.30.0.20:9090/metrics",
    "amf",
    "AMF",
    "gnb",
    "172.30.0.16/28",
    "10.45.0.1",
    "10.45.0.0/16",
    "10.45.3.7",
]

REFUSED = [
    "8.8.8.8",
    "1.1.1.1:53",
    "https://example.com",
    "example.com",
    "localhost",
    "127.0.0.1",
    "192.168.1.1",
    "192.168.0.0/16",
    "172.30.0.1",
    "172.30.0.0/24",
    "172.30.0.0/30",
    "172.30.1.5",
    "172.31.0.20",
    "172.30.0.0/16",
    "0.0.0.0/0",
    "10.0.0.0/8",
    "10.46.0.1",
    "::1",
    "[::1]:80",
    "fe80::1",
    "",
    "   ",
    "172.30.0.20.evil.com",
    "amf.evil.com",
    "172.30.0.256",
]


@pytest.mark.parametrize("target", ALLOWED)
def test_allowed(target):
    assert assert_lab_target(target)


@pytest.mark.parametrize("target", REFUSED)
def test_refused(target):
    with pytest.raises(LabGuardError):
        assert_lab_target(target)


def test_non_string_refused():
    with pytest.raises(LabGuardError):
        assert_lab_target(None)  # type: ignore[arg-type]


def test_names_come_from_the_table_not_dns():
    assert resolve_lab_target("amf") == [config.LAB_HOSTS["amf"]]


def test_all_lab_hosts_are_inside_the_lab():
    for name in config.LAB_HOSTS:
        assert_lab_target(name)


GOOD_NET = [{"Internal": True, "IPAM": {"Config": [{"Subnet": config.LAB_SUBNET}]}}]


def test_network_check_accepts_internal_lab():
    check_network_info(GOOD_NET)


@pytest.mark.parametrize(
    "info",
    [
        [],
        [{"Internal": False, "IPAM": {"Config": [{"Subnet": config.LAB_SUBNET}]}}],
        [{"IPAM": {"Config": [{"Subnet": config.LAB_SUBNET}]}}],
        [{"Internal": True, "IPAM": {"Config": [{"Subnet": "172.18.0.0/16"}]}}],
        [{"Internal": True, "IPAM": {"Config": []}}],
        [{"Internal": True}],
    ],
)
def test_network_check_refuses_bad_networks(info):
    with pytest.raises(LabGuardError):
        check_network_info(info)
