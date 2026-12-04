"""Pure helpers for the demo: pick a stretch of a saved test run and turn scores into alarms.
Nothing here talks to Docker or the network; it reads the saved result files only."""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ATTACKS = {
    "A1_registration_storm": "A1 registration storm",
    "A2_bad_credential_flood": "A2 bad-credential flood",
    "A3_unknown_subscriber_flood": "A3 unknown-subscriber flood",
    "A4_register_churn": "A4 register/deregister churn",
    "A5_pdu_session_flood": "A5 PDU-session flood",
}
DETECTORS = ["static_threshold", "rolling_zscore", "isolation_forest", "one_class_svm",
             "pca_reconstruction"]  # fmt: skip
COUNTERS = ["reg_req", "auth_req", "pdu_req", "ev_amf_unknown_sub", "ev_amf_auth_fail"]
CONTEXT = 12  # windows (2 minutes) shown before and after the attack
BENIGN_RUN, BENIGN_WINDOWS = "benign_02", 90


def load(root: Path = ROOT) -> dict:
    res = root / "results"
    scores = pd.read_parquet(res / "scores.parquet")
    data = pd.read_parquet(root / "data" / "dataset.parquet")
    return {
        "scores": scores[(scores.seed == 0) & (scores.split == "test")],
        "data": data,
        "thresholds": json.loads((res / "models" / "thresholds.json").read_text()),
        "summary": pd.read_csv(res / "eval_summary.csv"),
    }


def pick_stretch(scores: pd.DataFrame, data: pd.DataFrame, example: str) -> pd.DataFrame:
    """Windows of one detector-independent stretch: scores per detector (wide) plus counters.
    `example` is "benign" or an attack name; an attack uses the first test run that has it."""
    if example == "benign":
        run = data[(data.run_id == BENIGN_RUN) & (data.split == "test")].sort_values("window_start")
        rows = run.head(BENIGN_WINDOWS)
    else:
        runs = data[(data.label == example) & (data.split == "test")].sort_values("window_start")
        if runs.empty:
            raise ValueError(f"no test windows for {example}")
        run_id = runs.run_id.iloc[0]
        run = data[data.run_id == run_id].sort_values("window_start").reset_index(drop=True)
        hit = run.index[run.label == example]
        rows = run.iloc[max(hit.min() - CONTEXT, 0) : hit.max() + CONTEXT + 1]
    wide = scores.pivot_table(
        index=["run_id", "window_start"], columns="detector", values="score"
    ).reset_index()
    keep = ["run_id", "window_start", "label", *COUNTERS]
    out = rows[keep].merge(wide, on=["run_id", "window_start"], how="left")
    out["attack"] = out.label == example if example != "benign" else False
    return out.reset_index(drop=True)


def alarms(stretch: pd.DataFrame, thresholds: dict) -> pd.DataFrame:
    """True where a detector's score is above its alert level."""
    return pd.DataFrame({d: stretch[d] > thresholds[d] for d in DETECTORS if d in stretch})


def first_alarm_delay(stretch: pd.DataFrame, flags: pd.DataFrame, detector: str) -> float | None:
    """Seconds from the first attack window to the first alarm inside the attack; None if missed."""
    idx = stretch.index[stretch.attack]
    if len(idx) == 0:
        return None
    hit = idx[flags.loc[idx, detector].to_numpy()]
    if len(hit) == 0:
        return None
    t0 = stretch.window_start[idx[0]]
    return float((stretch.window_start[hit[0]] - t0).total_seconds())
