"""Which columns the detectors see, and how they are scaled."""

import numpy as np
import pandas as pd

META = ["window_start", "run_id", "label", "split", "intensity"]
# Constant in benign data on purpose: they are what attacks like A2 and A3 change.
# Kept as they are; the scaler gives a zero-variance column a scale of 1.


def feature_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in META]


def to_matrix(df: pd.DataFrame, columns: list[str]) -> np.ndarray:
    """Counts and gauges are heavy-tailed, so take log(1 + x) before scaling. Missing columns
    (an older dataset) become zeros; negative values (counter resets) become zero."""
    x = df.reindex(columns=columns).fillna(0.0).to_numpy(dtype=float)
    return np.log1p(np.clip(x, 0.0, None))
