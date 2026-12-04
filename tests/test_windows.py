import numpy as np
import pandas as pd

from testbed5g.collect.logs import Event, events_frame
from testbed5g.collect.prom import FEATURES
from testbed5g.collect.windows import build_windows, label_windows

T0 = pd.Timestamp("2026-12-04T10:00:00Z")


def metrics_frame(seconds=120, step=5):
    idx = pd.date_range(T0, periods=seconds // step + 1, freq=f"{step}s")
    df = pd.DataFrame(0.0, index=idx, columns=list(FEATURES))
    df["reg_req"] = np.arange(len(idx)) * 2.0  # 2 registrations per 5 s sample
    df["ran_ue"] = 4.0
    return df


def test_counter_delta_and_gauge_mean():
    w = build_windows(
        metrics_frame(), events_frame([]), pd.DataFrame(columns=["start", "end", "scenario"]),
        T0, T0 + pd.Timedelta(seconds=120), "r1",
    )  # fmt: skip
    assert len(w) == 12
    assert (w["reg_req"] == 4.0).all()  # 2 per 5 s over a 10 s window
    assert (w["ran_ue"] == 4.0).all()
    assert (w["label"] == "benign").all()


def test_counter_reset_is_clipped_to_zero():
    m = metrics_frame()
    m.iloc[10:, m.columns.get_loc("reg_req")] = 0.0  # NF restarted
    w = build_windows(
        m, events_frame([]), pd.DataFrame(columns=["start", "end", "scenario"]),
        T0, T0 + pd.Timedelta(seconds=120), "r1",
    )  # fmt: skip
    assert (w["reg_req"] >= 0).all()


def test_event_counts_and_distinct_ids():
    evs = [
        Event(T0 + pd.Timedelta(seconds=s), "amf", "reg_complete", f"imsi-{i}", None)
        for s, i in [(1, 1), (2, 1), (3, 2), (12, 3)]
    ]
    w = build_windows(
        metrics_frame(), events_frame(evs), pd.DataFrame(columns=["start", "end", "scenario"]),
        T0, T0 + pd.Timedelta(seconds=120), "r1",
    )  # fmt: skip
    assert list(w["ev_amf_reg_complete"][:3]) == [3, 1, 0]
    assert list(w["distinct_ids_amf"][:3]) == [2, 1, 0]


def test_labels_inside_boundary_and_benign():
    starts = pd.date_range(T0, periods=12, freq="10s")
    attacks = pd.DataFrame(
        {"start": [T0 + pd.Timedelta(seconds=50)], "end": [T0 + pd.Timedelta(seconds=70)],
         "scenario": ["A1"]}
    )  # fmt: skip
    labels = label_windows(starts, 10, attacks, 10)
    # windows 0-30 s benign, 30-50 s boundary (within 10 s before the start), 50-70 s attack,
    # 70-80 s boundary (10 s after the end), the rest benign
    assert labels[:3] == ["benign"] * 3
    assert labels[4] == "boundary" and labels[5] == "A1" and labels[6] == "A1"
    assert labels[7] == "boundary" and labels[8] == "benign" and labels[-1] == "benign"
