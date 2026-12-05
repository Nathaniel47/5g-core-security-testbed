import numpy as np
import pandas as pd
import pytest

from testbed5g.eval.metrics import (
    detection_delay_s,
    false_alarms_per_hour,
    pr_auc,
    recall_at_threshold,
    scored,
    threshold_for_far,
)
from testbed5g.models.baselines import RollingZScore, StaticThreshold
from testbed5g.models.detectors import DETECTORS
from testbed5g.models.features import feature_columns, to_matrix


def synthetic(n=300, attack_rows=10, seed=0):
    """Benign: Poisson counts and a correlated gauge. Attack: a burst of registrations and
    authentication failures, which are always zero in benign data."""
    rng = np.random.default_rng(seed)
    reg = rng.poisson(1.0, n).astype(float)
    df = pd.DataFrame(
        {
            "window_start": pd.date_range("2026-01-01", periods=n, freq="10s", tz="UTC"),
            "run_id": "r",
            "label": "benign",
            "split": "train",
            "intensity": "",
            "reg_req": reg,
            "auth_fail_mac": np.zeros(n),
            "ran_ue": reg * 2 + rng.normal(0, 0.2, n).clip(0),
            "pdu_req": reg * 2,
        }
    )
    atk = df.iloc[:attack_rows].copy()
    atk["reg_req"], atk["auth_fail_mac"], atk["label"] = 20.0, 15.0, "A2_bad_credential_flood"
    atk["window_start"] += pd.Timedelta(days=1)
    return df, atk


@pytest.mark.parametrize("cls", [c for c in DETECTORS if c.name != "isolation_forest"])
def test_detector_scores_attack_above_benign(cls):
    # IsolationForest is left out on purpose: a value far outside the training range only makes
    # a point slightly easier to isolate, so it separates this synthetic attack only weakly.
    benign, atk = synthetic()
    det = cls(seed=0).fit(benign)
    assert det.score(atk).mean() > np.quantile(det.score(benign), 0.95)


@pytest.mark.parametrize("cls", DETECTORS)
def test_detector_is_deterministic_for_a_seed(cls):
    benign, atk = synthetic()
    a = cls(seed=3).fit(benign).score(atk)
    b = cls(seed=3).fit(benign).score(atk)
    assert np.allclose(a, b)


def test_isolation_forest_scores_are_finite_and_ordered_on_the_attack():
    benign, atk = synthetic()
    det = DETECTORS[0](seed=0).fit(benign)
    s = det.score(atk)
    assert np.isfinite(s).all() and s.mean() > np.median(det.score(benign))


def test_detector_refuses_tiny_training_set():
    benign, _ = synthetic(n=300)
    with pytest.raises(ValueError):
        DETECTORS[0]().fit(benign.iloc[:5])


def test_to_matrix_handles_missing_and_negative_values():
    df = pd.DataFrame({"a": [1.0, -3.0, np.nan]})
    x = to_matrix(df, ["a", "b"])
    assert x.shape == (3, 2) and (x >= 0).all() and x[1, 0] == 0 and x[2, 0] == 0


def test_feature_columns_excludes_metadata():
    benign, _ = synthetic()
    assert feature_columns(benign) == ["reg_req", "auth_fail_mac", "ran_ue", "pdu_req"]


def test_static_threshold_scores_registrations():
    benign, atk = synthetic()
    s = StaticThreshold().fit(benign)
    assert s.score(atk).min() == 20.0


def test_rolling_zscore_uses_only_the_past():
    benign, atk = synthetic()
    both = pd.concat([benign, atk.assign(window_start=benign.window_start.iloc[-1]
                                         + pd.to_timedelta(np.arange(1, len(atk) + 1) * 10, "s"))],
                     ignore_index=True)  # fmt: skip
    z = RollingZScore().fit(benign).score(both)
    assert z[-len(atk) :].max() > 5 and z[:300].max() < 8
    # changing the future must not change earlier scores
    both2 = both.copy()
    both2.loc[both2.index[-5:], "reg_req"] = 500
    z2 = RollingZScore().score(both2)
    assert np.allclose(z[:-5], z2[:-5])


def test_pr_auc_perfect_and_nan():
    y = np.array([0, 0, 1, 1])
    assert pr_auc(y, np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert np.isnan(pr_auc(np.zeros(4), np.arange(4)))


def test_threshold_and_recall_and_false_alarms():
    benign = np.arange(100, dtype=float)
    thr = threshold_for_far(benign, 0.05)
    assert (benign > thr).mean() <= 0.05
    assert recall_at_threshold(np.array([1, 1, 0]), np.array([200, 1, 5]), thr) == 0.5
    assert false_alarms_per_hour(np.array([1, 5, 9, 9]), 4.0) == pytest.approx(270.0)


def test_detection_delay():
    starts = pd.Series(pd.date_range("2026-01-01", periods=5, freq="10s", tz="UTC"))
    y = np.array([0, 1, 1, 1, 0])
    assert detection_delay_s(starts, y, np.array([0, 1, 9, 9, 0]), 5) == 10.0
    assert np.isnan(detection_delay_s(starts, y, np.zeros(5), 5))


def test_scored_drops_boundary_and_embargo():
    df = pd.DataFrame(
        {"label": ["benign", "boundary", "benign"], "split": ["val", "val", "embargo"]}
    )
    assert len(scored(df)) == 1


def test_alert_thresholds_use_benign_val_scores_of_seed_zero():
    from testbed5g.models.train import alert_thresholds

    rng = np.random.default_rng(0)
    rows = pd.DataFrame(
        {
            "split": "val", "label": "benign", "seed": 0, "detector": "d",
            "score": rng.normal(size=1000),
        }
    )  # fmt: skip
    rows = pd.concat([rows, rows.assign(label="A1_registration_storm", score=99.0)])
    thr = alert_thresholds(rows, far=0.01)["d"]
    assert 2.0 < thr < 3.5


def test_exporter_scores_the_latest_window():
    from testbed5g.export.exporter import score_latest

    benign, atk = synthetic()
    models = [d(seed=0).fit(benign) for d in DETECTORS] + [StaticThreshold()]
    thr = {m.name: float(np.quantile(m.score(benign), 0.99)) for m in models}
    out = score_latest(pd.concat([benign, atk], ignore_index=True), models, thr)
    assert set(out) == {m.name for m in models}
    assert out["static_threshold"] == (20.0, True)
    assert out["pca_reconstruction"][1] is True
