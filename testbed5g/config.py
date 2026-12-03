"""One place for the lab address range, test identity ranges, seeds and secret names."""

import os

LAB_NETWORK_NAME = "fivegtb_lab"
LAB_SUBNET = "172.30.0.0/24"
LAB_GATEWAY = "172.30.0.1"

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
