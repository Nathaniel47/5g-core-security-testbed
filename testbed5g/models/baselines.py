"""The two simple baselines a detector has to beat. Neither is trained on anything."""

import numpy as np
import pandas as pd

ROLL_WINDOWS = 30  # 5 minutes of 10 s windows


class StaticThreshold:
    """Score = registration requests in the window. A threshold on it is the 'alert if more than
    N registrations per 10 s' rule an operator would write first."""

    name = "static_threshold"

    def fit(self, benign: pd.DataFrame) -> "StaticThreshold":
        return self

    def score(self, df: pd.DataFrame) -> np.ndarray:
        return df["reg_req"].fillna(0).to_numpy(dtype=float)


class RollingZScore:
    """Largest z-score over all features, each compared with the previous 5 minutes of the same
    run (never the future). The spread has a floor of 1 so a feature that is flat for a while
    does not blow up on a single count."""

    name = "rolling_zscore"

    def fit(self, benign: pd.DataFrame) -> "RollingZScore":
        return self

    def score(self, df: pd.DataFrame) -> np.ndarray:
        from testbed5g.models.features import feature_columns

        out = pd.Series(0.0, index=df.index)
        for _, run in df.sort_values("window_start").groupby("run_id", sort=False):
            x = run[feature_columns(run)].astype(float)
            past = x.shift(1).rolling(ROLL_WINDOWS, min_periods=6)
            z = (x - past.mean()) / past.std().clip(lower=1.0)
            out.loc[run.index] = z.max(axis=1).fillna(0.0)
        return out.reindex(df.index).to_numpy()
