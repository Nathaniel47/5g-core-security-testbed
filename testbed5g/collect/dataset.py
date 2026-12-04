"""Join capture runs into one dataset with time-blocked splits (never shuffled windows).

Usage: python -m testbed5g.collect.dataset
"""

import hashlib
import json
from pathlib import Path

import pandas as pd

from testbed5g import config
from testbed5g.collect.campaign import role_of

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


def add_intensity(w: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """Column 'intensity' (high/low) for attack windows, empty for the rest, from labels.csv."""
    w = w.copy()
    w["intensity"] = ""
    if labels.empty or "intensity" not in labels:
        return w
    start = pd.to_datetime(w["window_start"], utc=True)
    for _, a in labels.iterrows():
        inside = (
            (w["label"] == a["scenario"])
            & (start >= pd.Timestamp(a["start"]))
            & (start < pd.Timestamp(a["end"]))
        )
        w.loc[inside, "intensity"] = a["intensity"]
    return w


def build_dataset(runs_dir: Path = ROOT / "data" / "runs") -> pd.DataFrame:
    frames = []
    for run in sorted(p for p in runs_dir.iterdir() if (p / "windows.parquet").exists()):
        w = pd.read_parquet(run / "windows.parquet").sort_values("window_start")
        w = drop_lab_down(w).reset_index(drop=True)
        labels_file = run / "labels.csv"
        labels = pd.read_csv(labels_file) if labels_file.stat().st_size > 20 else pd.DataFrame()
        w = add_intensity(w, labels)
        role = role_of(run.name)
        w["split"] = role if role else assign_split(len(w))
        frames.append(w)
    return pd.concat(frames, ignore_index=True)


DATASET_VERSION = "v1"


def manifest(ds: pd.DataFrame, parquet: Path) -> dict:
    """Identity of the dataset: version, content hash, runs and counts per split and label."""
    return {
        "version": DATASET_VERSION,
        "sha256": hashlib.sha256(parquet.read_bytes()).hexdigest(),
        "n_windows": len(ds),
        "window_seconds": config.WINDOW_SECONDS,
        "runs": sorted(ds.run_id.unique()),
        "split_counts": ds.groupby("split").size().to_dict(),
        "label_counts": ds.groupby("label").size().to_dict(),
    }


def main() -> None:
    ds = build_dataset()
    ds.to_parquet(ROOT / "data" / "dataset.parquet", index=False)
    summary = {
        "seed": config.SEED,
        "rule": f"runs without attacks, time-ordered: first {TRAIN:.0%} train, next {VAL:.0%} val, "
        f"rest test, {EMBARGO_WINDOWS} windows embargoed before each block edge; mixed runs "
        "(mix_*) go whole into val or test, as listed in collect/campaign.py",
        "counts": ds.groupby(["run_id", "split", "label"])
        .size()
        .rename("n")
        .reset_index()
        .to_dict("records"),
    }
    (ROOT / "data" / "splits.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    (ROOT / "data" / "dataset_manifest.json").write_text(
        json.dumps(manifest(ds, ROOT / "data" / "dataset.parquet"), indent=1), encoding="utf-8"
    )
    print(f"{len(ds)} windows from {ds.run_id.nunique()} runs")


if __name__ == "__main__":
    main()
