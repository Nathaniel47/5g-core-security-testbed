"""One place for the lab address range, test identity ranges, seeds and secret names."""

import os

LAB_NETWORK_NAME = "fivegtb_lab"
LAB_SUBNET = "172.30.0.0/24"
LAB_GATEWAY = "172.30.0.1"

# Fixed container addresses; the guard resolves lab names from this table only, never from DNS.
LAB_HOSTS = {
    "mongodb": "172.30.0.10",
    "nrf": "172.30.0.11",
    "scp": "172.30.0.12",
    "udr": "172.30.0.13",
    "udm": "172.30.0.14",
    "ausf": "172.30.0.15",
    "pcf": "172.30.0.16",
    "nssf": "172.30.0.17",
    "amf": "172.30.0.20",
    "smf": "172.30.0.21",
    "upf": "172.30.0.22",
    "gnb": "172.30.0.30",
    "traffic": "172.30.0.40",
    "attacker": "172.30.0.41",
    "prometheus": "172.30.0.50",
}
# Addresses the UPF hands to simulated phones; reachable only through the lab's UPF.
LAB_UE_SUBNET = "10.45.0.0/16"
PROMETHEUS_URL = "http://127.0.0.1:9091"

# Test PLMN reserved for testing; IMSIs below are fake.
MCC = "999"
MNC = "70"
N_SUBSCRIBERS = 200

SEED = 20261203
WINDOW_SECONDS = 10
BOUNDARY_SECONDS = 10

# Hard caps so a scripted attack cannot grow without limit.
MAX_UES_PER_ATTACK = 100
MAX_ATTACK_SECONDS = 120

GRAFANA_PASSWORD_ENV = "FIVEGTB_GRAFANA_ADMIN_PASSWORD"


def grafana_password() -> str:
    return os.environ.get(GRAFANA_PASSWORD_ENV, "")
