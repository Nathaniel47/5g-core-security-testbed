"""The planned capture campaign: which runs, with which attacks, and which split each belongs to.

Usage: python -m testbed5g.collect.campaign        (captures every run that is still missing)
       python -m testbed5g.collect.campaign --list
"""

import json
import random
import sys
from pathlib import Path

from testbed5g import config
from testbed5g.attacks.scenarios import ATTACKS
from testbed5g.collect.capture import capture

ROOT = Path(__file__).resolve().parent.parent.parent
MIX_MINUTES = 15
ATTACK_OFFSETS_S = (240, 560)  # an attack lasts at most about 100 s, so they never overlap
BENIGN_RUNS = [("benign_01", 120, 1), ("benign_02", 60, 2)]  # split by time blocks inside each run
N_MIX_PER_ROLE = 5


def mixed_runs() -> list[dict]:
    """10 runs of 2 attacks each: every (attack, intensity) pair once in 'val' runs and once in
    'test' runs, in a seeded order. Thresholds are chosen on val runs, results come from test."""
    runs, n = [], 0
    for role in ("val", "test"):
        combos = sorted(ATTACKS)
        random.Random(config.SEED + (role == "test")).shuffle(combos)
        for i in range(N_MIX_PER_ROLE):
            n += 1
            pair = combos[2 * i : 2 * i + 2]
            runs.append(
                {
                    "run_id": f"mix_{n:02d}",
                    "minutes": MIX_MINUTES,
                    "seed": 100 + n,
                    "role": role,
                    "attacks": [
                        (sc, lvl, at) for (sc, lvl), at in zip(pair, ATTACK_OFFSETS_S, strict=True)
                    ],
                }
            )
    return runs


def all_runs() -> list[dict]:
    benign = [
        {"run_id": r, "minutes": m, "seed": s, "role": None, "attacks": []}
        for r, m, s in BENIGN_RUNS
    ]
    return benign + mixed_runs()


def role_of(run_id: str) -> str | None:
    """'val' or 'test' for a whole run, or None when the run is split by time blocks."""
    for r in all_runs():
        if r["run_id"] == run_id:
            return r["role"]
    return None


def main() -> None:
    runs = all_runs()
    if "--list" in sys.argv:
        print(json.dumps(runs, indent=1))
        return
    for r in runs:
        if (ROOT / "data" / "runs" / r["run_id"] / "windows.parquet").exists():
            print("skip", r["run_id"], "(already captured)")
            continue
        print("capture", r["run_id"], flush=True)
        out = capture(r["run_id"], r["minutes"], r["seed"], r["attacks"])
        meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
        if not meta["healthy_at_end"]:
            sys.exit(f"{r['run_id']}: lab unhealthy at the end: {meta['health_at_end']}")


if __name__ == "__main__":
    main()
