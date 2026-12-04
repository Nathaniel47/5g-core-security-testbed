"""Fit every detector on benign training windows, score the val and test windows, save the scores
and the seed-0 models. Usage: python -m testbed5g.models.train"""

import json
from pathlib import Path

import joblib
import pandas as pd

from testbed5g.eval.metrics import threshold_for_far
from testbed5g.models.baselines import RollingZScore, StaticThreshold
from testbed5g.models.detectors import DETECTORS

ROOT = Path(__file__).resolve().parent.parent.parent
SEEDS = (0, 1, 2)
KEEP = ["window_start", "run_id", "split", "label", "intensity"]


def train_and_score(ds: pd.DataFrame, seeds=SEEDS) -> tuple[pd.DataFrame, dict]:
    """Returns (long table of scores per detector and seed, fitted seed-0 models by name)."""
    train = ds[(ds.split == "train") & (ds.label == "benign")]
    evaluate = ds[ds.split.isin(["val", "test"])]
    rows, models = [], {}
    for cls in DETECTORS:
        for seed in seeds:
            det = cls(seed=seed).fit(train)
            if seed == seeds[0]:
                models[det.name] = det
            scores = det.score(evaluate)
            rows.append(evaluate[KEEP].assign(detector=det.name, seed=seed, score=scores))
    for base in (StaticThreshold(), RollingZScore()):
        base.fit(train)
        rows.append(evaluate[KEEP].assign(detector=base.name, seed=0, score=base.score(evaluate)))
    return pd.concat(rows, ignore_index=True), models


def alert_thresholds(scores: pd.DataFrame, far: float = 0.01) -> dict[str, float]:
    """Live alert level of each detector: the score that 1% of benign validation windows exceed
    (seed 0). A simple operating point for the dashboard; the evaluation (Step 6) chooses
    thresholds with leave-one-attack-out instead."""
    val = scores[(scores.split == "val") & (scores.label == "benign") & (scores.seed == 0)]
    return {
        name: threshold_for_far(g["score"].to_numpy(), far) for name, g in val.groupby("detector")
    }


def main() -> None:
    ds = pd.read_parquet(ROOT / "data" / "dataset.parquet")
    scores, models = train_and_score(ds)
    out = ROOT / "results"
    scores.to_parquet(out / "scores.parquet", index=False)
    (out / "models").mkdir(exist_ok=True)
    for name, m in models.items():
        joblib.dump(m, out / "models" / f"{name}.joblib")
    (out / "models" / "thresholds.json").write_text(
        json.dumps(alert_thresholds(scores), indent=1), encoding="utf-8"
    )
    n_train = int(((ds.split == "train") & (ds.label == "benign")).sum())
    (out / "models" / "train_info.json").write_text(
        json.dumps({"n_train_windows": n_train, "seeds": list(SEEDS)}, indent=1), encoding="utf-8"
    )
    print(f"trained on {n_train} benign windows; wrote {len(scores)} scores")


if __name__ == "__main__":
    main()
