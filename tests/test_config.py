import ipaddress

from testbed5g import config


def test_gateway_is_inside_lab_subnet():
    assert ipaddress.ip_address(config.LAB_GATEWAY) in ipaddress.ip_network(config.LAB_SUBNET)


def test_test_plmn_and_caps():
    assert (config.MCC, config.MNC) == ("999", "70")
    assert 0 < config.MAX_UES_PER_ATTACK <= config.N_SUBSCRIBERS
    assert config.WINDOW_SECONDS == 10


def test_secret_comes_from_env(monkeypatch):
    monkeypatch.setenv(config.GRAFANA_PASSWORD_ENV, "x")
    assert config.grafana_password() == "x"
