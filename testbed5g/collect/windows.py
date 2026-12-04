"""Cut a capture into fixed windows: metric deltas/means, event counts and a label per window."""

import numpy as np
import pandas as pd

from testbed5g import config
from testbed5g.collect.prom import FEATURES

EVENT_KINDS = [
    ("amf", "reg_complete"),
    ("amf", "reg_reject"),
    ("amf", "auth_fail"),
    ("amf", "unknown_sub"),
    ("udr", "unknown_sub"),
    ("amf", "new_ue"),
    ("amf", "dereg"),
    ("smf", "pdu_create"),
    ("smf", "pdu_release"),
    ("amf", "warning"),
    ("smf", "warning"),
    ("udr", "warning"),
    ("amf", "error"),
    ("smf", "error"),
]


def label_windows(
    starts: pd.DatetimeIndex, window: int, attacks: pd.DataFrame, boundary: int
) -> list[str]:
    """benign / <scenario> / boundary. A window is an attack window only if it lies wholly inside
    an attack interval; windows touching the zone `boundary` seconds around an interval's edges
    are 'boundary' and are left out of scoring."""
    labels = []
    b = pd.Timedelta(seconds=boundary)
    w = pd.Timedelta(seconds=window)
    for ws in starts:
        we = ws + w
        label = "benign"
        for a in attacks.itertuples():
            if ws >= a.start and we <= a.end:
                label = a.scenario
                break
            if we > a.start - b and ws < a.end + b:
                label = "boundary"
        labels.append(label)
    return labels


def build_windows(
    metrics: pd.DataFrame,
    events: pd.DataFrame,
    attacks: pd.DataFrame,
    start: pd.Timestamp,
    end: pd.Timestamp,
    run_id: str,
    window: int = config.WINDOW_SECONDS,
    boundary: int = config.BOUNDARY_SECONDS,
) -> pd.DataFrame:
    # Windows are aligned to multiples of `window` seconds so separate runs line up.
    first = start.ceil(f"{window}s")
    starts = pd.date_range(first, end - pd.Timedelta(seconds=window), freq=f"{window}s", tz="UTC")
    rows = pd.DataFrame({"window_start": starts})
    rows["run_id"] = run_id
    rows["label"] = label_windows(starts, window, attacks, boundary)
    m = metrics.sort_index().ffill()
    ends = starts + pd.Timedelta(seconds=window)
    for name, (_, kind) in FEATURES.items():
        col = m[name] if name in m else pd.Series(dtype=float)
        if kind == "counter":
            at_start = col.reindex(col.index.union(starts)).ffill().reindex(starts)
            at_end = col.reindex(col.index.union(ends)).ffill().reindex(ends)
            delta = at_end.to_numpy() - at_start.to_numpy()
            rows[name] = np.clip(np.nan_to_num(delta, nan=0.0), 0, None)  # restart -> 0
        else:
            vals = [
                col[(col.index >= s) & (col.index < e)].mean()
                for s, e in zip(starts, ends, strict=True)
            ]
            rows[name] = np.nan_to_num(np.array(vals, dtype=float), nan=0.0)
    for svc, kind in EVENT_KINDS:
        sub = events[(events.service == svc) & (events.kind == kind)] if len(events) else events
        counts = _count_in(
            sub["ts"] if len(sub) else pd.Series(dtype="datetime64[ns, UTC]"), starts, ends
        )
        rows[f"ev_{svc}_{kind}"] = counts
    amf = events[events.service == "amf"] if len(events) else events
    rows["distinct_ids_amf"] = [
        amf[(amf.ts >= s) & (amf.ts < e)]["ident"].nunique() if len(amf) else 0
        for s, e in zip(starts, ends, strict=True)
    ]
    return rows


def _count_in(ts: pd.Series, starts: pd.DatetimeIndex, ends: pd.DatetimeIndex) -> np.ndarray:
    arr = (
        np.sort(ts.to_numpy(dtype="datetime64[ns]")) if len(ts) else np.array([], "datetime64[ns]")
    )
    lo = np.searchsorted(arr, starts.tz_convert(None).to_numpy(dtype="datetime64[ns]"), "left")
    hi = np.searchsorted(arr, ends.tz_convert(None).to_numpy(dtype="datetime64[ns]"), "left")
    return hi - lo
