import numpy as np
import pandas as pd

from testbed5g.eval import evaluate as ev


def _scores():
    rng = np.random.default_rng(0)
    rows = []
    for split in ("val", "test"):
        for i in range(200):
            rows.append((split, "r", "benign", i, rng.normal(0, 1)))
        for k, att in enumerate(ev.ATTACKS):
            for i in range(6):
                rows.append((split, "r", att, 1000 + 100 * k + i, rng.normal(5, 1)))
    d = pd.DataFrame(rows, columns=["split", "run_id", "label", "t", "score"])
    d["window_start"] = pd.Timestamp("2026-01-01", tz="UTC") + pd.to_timedelta(d.t * 10, "s")
    d["intensity"] = ""
    return d


def test_best_f1_respects_false_alarm_budget():
    rng = np.random.default_rng(1)
    y = np.r_[np.zeros(500), np.ones(10)].astype(int)
    s = np.r_[rng.normal(0, 1, 500), rng.normal(0.5, 1, 10)]
    thr = ev.best_f1_threshold(y, s, far=0.01)
    assert (s[y == 0] > thr).mean() <= 0.011


def test_loao_threshold_ignores_held_out_attack():
    d = _scores()
    val = d[d.split == "val"].copy()
    held = ev.ATTACKS[0]
    base = ev.loao_threshold(val, held)
    val.loc[val.label == held, "score"] = -100.0  # changing the held-out attack changes nothing
    assert ev.loao_threshold(val, held) == base


def test_separable_attack_is_found_without_false_alarms():
    d = _scores()
    r = ev.evaluate_one(d, ev.ATTACKS[0])
    assert r["pr_auc"] > 0.99 and r["recall"] == 1.0
    assert r["delay_s"] == 0.0 and r["detected_intervals"] == r["intervals"] == 1


def test_attack_blocks_split_at_gaps():
    g = pd.DataFrame(
        {
            "run_id": "r",
            "label": ["A", "A", "benign", "A"],
            "window_start": pd.date_range("2026-01-01", periods=4, freq="10s"),
        }  # fmt: skip
    )
    assert [len(b) for b in ev.attack_blocks(g, "A")] == [2, 1]
