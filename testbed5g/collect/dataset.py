"""Join capture runs into one dataset with time-blocked splits (never shuffled windows).

Usage: python -m testbed5g.collect.dataset
"""

import json
from pathlib import Path

import pandas as pd

from testbed5g import config

ROOT = Path(__file__).resolve().parent.parent.parent
TRAIN, VAL = 0.6, 0.2  # the rest is test
EMBARGO_WINDOWS = 6  # windows dropped between blocks so neighbours do not leak across the split


def assign_split(n: int) -> list[str]:
    """Blocked split of n time-ordered windows: train, then val, then test, with embargo gaps."""
    a, b = int(n * TRAIN), int(n * (TRAIN + VAL))
    out = []
    for i in range(n):
        if i < a - EMBARGO_WINDOWS:
            out.append("train")
        elif i < a:
            out.append("embargo")
        elif i < b - EMBARGO_WINDOWS:
            out.append("val")
        elif i < b:
            out.append("embargo")
        else:
            out.append("test")
    return out


def drop_lab_down(w: pd.DataFrame) -> pd.DataFrame:
    """Windows with no gNB attached mean the lab was down (e.g. Docker stopped), not 'quiet'."""
    return w[w["gnb_count"] > 0]


def build_dataset(runs_dir: Path = ROOT / "data" / "runs") -> pd.DataFrame:
    frames = []
    for run in sorted(p for p in runs_dir.iterdir() if (p / "windows.parquet").exists()):
        w = pd.read_parquet(run / "windows.parquet").sort_values("window_start")
        w = drop_lab_down(w).reset_index(drop=True)
        w["split"] = assign_split(len(w))
        frames.append(w)
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    ds = build_dataset()
    ds.to_parquet(ROOT / "data" / "dataset.parquet", index=False)
    summary = {
        "seed": config.SEED,
        "rule": f"per run, time-ordered: first {TRAIN:.0%} train, next {VAL:.0%} val, rest test; "
        f"{EMBARGO_WINDOWS} windows embargoed before each block edge",
        "counts": ds.groupby(["run_id", "split", "label"])
        .size()
        .rename("n")
        .reset_index()
        .to_dict("records"),
    }
    (ROOT / "data" / "splits.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(f"{len(ds)} windows from {ds.run_id.nunique()} runs")


if __name__ == "__main__":
    main()
