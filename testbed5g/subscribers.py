"""Synthetic subscribers for the lab. Fake IMSIs in the test PLMN, seeded random keys."""

import json
import random
from pathlib import Path

from testbed5g import config


def make_subscribers(n: int = config.N_SUBSCRIBERS, seed: int = config.SEED) -> list[dict]:
    rng = random.Random(seed)
    subs = []
    for i in range(1, n + 1):
        subs.append(
            {
                "imsi": f"{config.MCC}{config.MNC}{i:010d}",
                "k": f"{rng.getrandbits(128):032x}",
                "opc": f"{rng.getrandbits(128):032x}",
            }
        )
    return subs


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


def write_seed_files(out_dir: Path, n: int = config.N_SUBSCRIBERS) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    subs = make_subscribers(n)
    with open(out_dir / "subscribers.jsonl", "w", encoding="utf-8") as f:
        for s in subs:
            f.write(json.dumps(to_open5gs_document(s)) + "\n")
    (out_dir / "ue_credentials.json").write_text(json.dumps(subs, indent=1), encoding="utf-8")


if __name__ == "__main__":
    write_seed_files(Path("lab/state"))
    print(f"wrote {config.N_SUBSCRIBERS} synthetic subscribers to lab/state/")
