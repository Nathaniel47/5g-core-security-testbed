"""Metrics for window-level anomaly scores. Boundary and embargo windows are never scored."""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

WINDOW_S = 10


def scored(df: pd.DataFrame) -> pd.DataFrame:
    return df[~df["label"].eq("boundary") & ~df["split"].eq("embargo")]


def pr_auc(y_true: np.ndarray, score: np.ndarray) -> float:
    """Area under the precision-recall curve (average precision). Chance level is the attack
    share, so it is reported next to the share, not alone."""
    if y_true.sum() == 0:
        return float("nan")
    return float(average_precision_score(y_true, score))


def threshold_for_far(benign_scores: np.ndarray, far: float) -> float:
    """Smallest threshold with at most `far` of the benign windows above it."""
    if len(benign_scores) == 0:
        raise ValueError("no benign scores to set a threshold from")
    return float(np.quantile(benign_scores, 1.0 - far, method="higher"))


def recall_at_threshold(y_true: np.ndarray, score: np.ndarray, thr: float) -> float:
    pos = y_true.astype(bool)
    return float((score[pos] > thr).mean()) if pos.any() else float("nan")


def false_alarms_per_hour(score: np.ndarray, thr: float, n_windows: int | None = None) -> float:
    """Benign windows above the threshold, scaled to one hour of benign traffic."""
    n = len(score) if n_windows is None else n_windows
    return float((score > thr).sum() / (n * WINDOW_S / 3600)) if n else float("nan")


def detection_delay_s(
    window_starts: pd.Series, y_true: np.ndarray, score: np.ndarray, thr: float
) -> float:
    """Seconds from the first attack window of an attack interval to the first alarm in it;
    NaN if the interval is never detected. `window_starts` and the arrays are one interval."""
    pos = np.flatnonzero(y_true.astype(bool))
    if len(pos) == 0:
        return float("nan")
    hit = np.flatnonzero(score[pos] > thr)
    if len(hit) == 0:
        return float("nan")
    t0 = pd.Timestamp(window_starts.iloc[pos[0]])
    return float((pd.Timestamp(window_starts.iloc[pos[hit[0]]]) - t0).total_seconds())
