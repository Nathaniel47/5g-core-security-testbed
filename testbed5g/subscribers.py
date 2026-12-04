"""Synthetic subscribers for the lab. Fake IMSIs in the test PLMN, seeded random keys."""

import json
import random
from pathlib import Path

from testbed5g import config


def make_subscribers(n: int = config.N_SUBSCRIBERS, seed: int = config.SEED) -> list[dict]:
    """All subscribers share one seeded key pair so UERANSIM can start many phones from a single
    config (`nr-ue -n`). The key is random and synthetic; it protects nothing real."""
    rng = random.Random(seed)
    k, opc = f"{rng.getrandbits(128):032x}", f"{rng.getrandbits(128):032x}"
    return [
        {"imsi": f"{config.MCC}{config.MNC}{i:010d}", "k": k, "opc": opc} for i in range(1, n + 1)
    ]


def to_open5gs_document(sub: dict) -> dict:
    """Document shape of Open5GS's `subscribers` collection (schema_version 1)."""
    return {
        "schema_version": 1,
        "imsi": sub["imsi"],
        "msisdn": [],
        "imeisv": [],
        "mme_host": [],
        "mm_realm": [],
        "purge_flag": [],
        "slice": [
            {
                "sst": 1,
                "default_indicator": True,
                "session": [
                    {
                        "name": "internet",
                        "type": 3,
                        "qos": {
                            "index": 9,
                            "arp": {
                                "priority_level": 8,
                                "pre_emption_capability": 1,
                                "pre_emption_vulnerability": 1,
                            },
                        },
                        "ambr": {
                            "downlink": {"value": 1, "unit": 3},
                            "uplink": {"value": 1, "unit": 3},
                        },
                    }
                ],
            }
        ],
        "security": {"k": sub["k"], "amf": "8000", "op": None, "opc": sub["opc"]},
        "ambr": {"downlink": {"value": 1, "unit": 3}, "uplink": {"value": 1, "unit": 3}},
        "access_restriction_data": 32,
        "network_access_mode": 0,
        "subscriber_status": 0,
        "operator_determined_barring": 0,
        "subscribed_rau_tau_timer": 12,
    }


UE_TEMPLATE = """supi: 'imsi-{imsi}'
mcc: '{mcc}'
mnc: '{mnc}'
key: '{k}'
op: '{opc}'
opType: 'OPC'
amf: '8000'
imei: '356938035643803'
imeiSv: '4370816125816151'
gnbSearchList:
  - {gnb}
uacAic: {{mps: false, mcs: false}}
uacAcc: {{normalClass: 0, class11: false, class12: false, class13: false, class14: false,
  class15: false}}
sessions:
  - {{type: 'IPv4', apn: 'internet', slice: {{sst: 1}}}}
configured-nssai:
  - {{sst: 1}}
default-nssai:
  - {{sst: 1}}
integrity: {{IA1: true, IA2: true, IA3: true}}
ciphering: {{EA1: true, EA2: true, EA3: true}}
integrityMaxRate: {{uplink: 'full', downlink: 'full'}}
"""


def ue_config(sub: dict, bad_key: bool = False) -> str:
    """UERANSIM config for one subscriber; `bad_key` flips the key so authentication fails."""
    k = sub["k"]
    if bad_key:
        k = f"{(int(k, 16) ^ ((1 << 128) - 1)):032x}"
    return UE_TEMPLATE.format(
        imsi=sub["imsi"],
        mcc=config.MCC,
        mnc=config.MNC,
        k=k,
        opc=sub["opc"],
        gnb=config.LAB_HOSTS["gnb"],
    )


def write_seed_files(out_dir: Path, n: int = config.N_SUBSCRIBERS) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    subs = make_subscribers(n)
    (out_dir / "ue.yaml").write_text(ue_config(subs[0]), encoding="utf-8", newline="\n")
    (out_dir / "ue_bad_key.yaml").write_text(
        ue_config(subs[0], bad_key=True), encoding="utf-8", newline="\n"
    )
    with open(out_dir / "subscribers.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for s in subs:
            f.write(json.dumps(to_open5gs_document(s)) + "\n")


if __name__ == "__main__":
    write_seed_files(Path("lab/state"))
    print(f"wrote {config.N_SUBSCRIBERS} synthetic subscribers to lab/state/")
