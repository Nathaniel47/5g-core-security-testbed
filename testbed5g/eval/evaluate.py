"""Evaluate every detector on the held-out test runs from the saved scores.

Per attack X: PR-AUC (benign test windows vs X windows), and recall, false alarms per hour and
detection delay at a threshold chosen WITHOUT looking at X (leave-one-attack-out): the threshold
maximises F1 on validation windows (benign plus every attack except X) while at most 1% of
validation benign windows alarm.
Also a benign-only operating point: the score 1% of validation benign windows exceed.
Usage: python -m testbed5g.eval.evaluate   (needs `python -m testbed5g.models.train` first)
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from testbed5g.eval.metrics import (
    WINDOW_S,
    detection_delay_s,
    false_alarms_per_hour,
    pr_auc,
    recall_at_threshold,
    scored,
    threshold_for_far,
)

ROOT = Path(__file__).resolve().parent.parent.parent
ATTACKS = [
    "A1_registration_storm",
    "A2_bad_credential_flood",
    "A3_unknown_subscriber_flood",
    "A4_register_churn",
    "A5_pdu_session_flood",
]
FAR = 0.01


def best_f1_threshold(y: np.ndarray, score: np.ndarray, far: float = FAR) -> float:
    """Threshold with the highest F1 among those where at most `far` of the benign windows alarm
    (an operator's false-alarm budget); alarm means score > threshold. Without the budget, F1
    on a rare attack often prefers alarming on nearly every window."""
    floor = threshold_for_far(score[y == 0], far)
    best, best_f1 = float(score.max()), -1.0
    for thr in np.unique(score[score >= floor]):
        pred = score > thr
        tp = float((pred & (y == 1)).sum())
        denom = 2 * tp + float((pred & (y == 0)).sum()) + float((~pred & (y == 1)).sum())
        f1 = 2 * tp / denom if denom else 0.0
        if f1 > best_f1:
            best, best_f1 = float(thr), f1
    return best


def loao_threshold(val: pd.DataFrame, held_out: str) -> float:
    use = val[(val.label == "benign") | (val.label.isin(ATTACKS) & (val.label != held_out))]
    return best_f1_threshold((use.label != "benign").to_numpy().astype(int), use.score.to_numpy())


def attack_blocks(test_one: pd.DataFrame, attack: str) -> list[pd.DataFrame]:
    """Contiguous runs of `attack` windows inside each capture run, in time order."""
    blocks = []
    for _, g in test_one.sort_values("window_start").groupby("run_id"):
        flag = (g.label == attack).to_numpy()
        gid = np.cumsum(np.r_[True, flag[1:] != flag[:-1]])
        for k in np.unique(gid[flag]):
            blocks.append(g[gid == k])
    return blocks


def evaluate_one(sc: pd.DataFrame, attack: str) -> dict:
    """`sc`: scores of one detector and seed, val+test, boundary/embargo already removed."""
    val, test = sc[sc.split == "val"], sc[sc.split == "test"]
    t_benign = test[test.label == "benign"]
    t_att = test[test.label == attack]
    both = pd.concat([t_benign, t_att])
    y = (both.label == attack).to_numpy().astype(int)
    thr = loao_threshold(val, attack)
    thr_b = threshold_for_far(val[val.label == "benign"].score.to_numpy(), FAR)
    delays = [
        detection_delay_s(b.window_start.reset_index(drop=True), np.ones(len(b)),
                          b.score.to_numpy(), thr)
        for b in attack_blocks(test, attack)
    ]  # fmt: skip
    seen = [d for d in delays if not np.isnan(d)]
    return {
        "attack": attack,
        "attack_share": float(y.mean()),
        "pr_auc": pr_auc(y, both.score.to_numpy()),
        "threshold": thr,
        "recall": recall_at_threshold(y, both.score.to_numpy(), thr),
        "false_alarms_per_h": false_alarms_per_hour(t_benign.score.to_numpy(), thr),
        "recall_far1": recall_at_threshold(y, both.score.to_numpy(), thr_b),
        "detected_intervals": len(seen),
        "intervals": len(delays),
        "delay_s": float(np.mean(seen)) if seen else float("nan"),
    }


def evaluate(scores: pd.DataFrame) -> pd.DataFrame:
    scores = scored(scores)
    rows = []
    for (det, seed), sc in scores.groupby(["detector", "seed"]):
        for attack in ATTACKS:
            rows.append({"detector": det, "seed": seed, **evaluate_one(sc, attack)})
    return pd.DataFrame(rows)


def summarise(per_seed: pd.DataFrame) -> pd.DataFrame:
    """Mean and standard deviation over seeds (baselines have one seed, so spread is 0)."""
    cols = ["pr_auc", "recall", "false_alarms_per_h", "recall_far1", "delay_s"]
    g = per_seed.groupby(["detector", "attack"])
    out = g[cols].mean().add_suffix("_mean").join(g[cols].std(ddof=0).add_suffix("_std"))
    out["attack_share"] = g["attack_share"].first()
    out["detected"] = g["detected_intervals"].mean()
    out["intervals"] = g["intervals"].first()
    return out.reset_index()


def recall_by_intensity(scores: pd.DataFrame) -> pd.DataFrame:
    """Recall at the leave-one-attack-out threshold, split by high and low intensity (seed 0)."""
    scores = scored(scores)
    rows = []
    for det, sc in scores[scores.seed == 0].groupby("detector"):
        val = sc[sc.split == "val"]
        test = sc[(sc.split == "test")]
        for attack in ATTACKS:
            thr = loao_threshold(val, attack)
            for inten, g in test[test.label == attack].groupby("intensity"):
                recall = float((g.score > thr).mean())
                rows.append({"detector": det, "attack": attack, "intensity": inten,
                             "windows": len(g), "recall": recall})  # fmt: skip
    return pd.DataFrame(rows)


def main() -> None:
    res = ROOT / "results"
    scores = pd.read_parquet(res / "scores.parquet")
    per_seed = evaluate(scores)
    per_seed.to_csv(res / "eval_per_seed.csv", index=False)
    summary = summarise(per_seed)
    summary.to_csv(res / "eval_summary.csv", index=False)
    recall_by_intensity(scores).to_csv(res / "eval_by_intensity.csv", index=False)
    (res / "eval_info.json").write_text(
        json.dumps({"far_operating_point": FAR, "window_s": WINDOW_S, "attacks": ATTACKS},
                   indent=1),
        encoding="utf-8",
    )  # fmt: skip
    print(summary.round(2).to_string())


if __name__ == "__main__":
    main()
