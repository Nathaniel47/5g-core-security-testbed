"""Live anomaly scores for the Grafana panel.

Every 10 s it builds the latest complete window from the running lab (Prometheus on the loopback
plus `docker logs`), scores it with the saved detectors and serves the result as Prometheus
gauges on 127.0.0.1:9100. It only reads; it never sends traffic into the lab.

Usage: python -m testbed5g.export.exporter     (needs `python -m testbed5g.models.train` first)
"""

import json
import time
from pathlib import Path

import joblib
import pandas as pd
from prometheus_client import Gauge, start_http_server

from testbed5g import config
from testbed5g.collect.capture import LOG_SERVICES
from testbed5g.collect.logs import events_frame, parse_log
from testbed5g.collect.prom import fetch_metrics
from testbed5g.collect.windows import build_windows
from testbed5g.lab import logs
from testbed5g.models.baselines import RollingZScore, StaticThreshold

ROOT = Path(__file__).resolve().parent.parent.parent
MODELS = ROOT / "results" / "models"
PORT = 9100
LAG_S = 15  # leave time for the last log lines of a window to arrive
HISTORY_S = 360  # the rolling z-score baseline needs a few minutes of context


def load_models() -> tuple[list, dict]:
    models = [joblib.load(p) for p in sorted(MODELS.glob("*.joblib"))]
    models += [StaticThreshold(), RollingZScore()]
    thresholds = json.loads((MODELS / "thresholds.json").read_text(encoding="utf-8"))
    return models, thresholds


def score_latest(windows: pd.DataFrame, models: list, thresholds: dict) -> dict:
    """Score the newest row of `windows`; returns name -> (score, alert)."""
    last = windows.sort_values("window_start")
    out = {}
    for m in models:
        score = float(m.score(last)[-1])
        out[m.name] = (score, score > thresholds[m.name])
    return out


def recent_windows(now: float) -> pd.DataFrame:
    end = int(now - LAG_S) // config.WINDOW_SECONDS * config.WINDOW_SECONDS
    t0 = end - HISTORY_S
    metrics = fetch_metrics(t0 - 30, end)
    events = []
    for svc in LOG_SERVICES:
        events += parse_log(svc, logs(svc, since=str(int(t0 - 30)), until=str(int(end))))
    return build_windows(
        metrics,
        events_frame(events),
        pd.DataFrame(columns=["start", "end", "scenario"]),
        pd.Timestamp(t0, unit="s", tz="UTC"),
        pd.Timestamp(end, unit="s", tz="UTC"),
        "live",
    )


def main() -> None:
    models, thresholds = load_models()
    score_g = Gauge("fivegtb_anomaly_score", "Detector score of the latest window", ["detector"])
    alert_g = Gauge("fivegtb_anomaly_alert", "1 if the score is above its threshold", ["detector"])
    thr_g = Gauge("fivegtb_anomaly_threshold", "Alert threshold of each detector", ["detector"])
    start_http_server(PORT, addr="0.0.0.0")  # noqa: S104  (needed so the Prometheus container can reach it)
    print(f"serving scores on port {PORT}")
    while True:
        try:
            for name, (score, alert) in score_latest(
                recent_windows(time.time()), models, thresholds
            ).items():
                score_g.labels(name).set(score)
                alert_g.labels(name).set(1.0 if alert else 0.0)
                thr_g.labels(name).set(thresholds[name])
        except Exception as e:  # keep serving; show the problem on the console
            print("scoring failed:", type(e).__name__, e)
        time.sleep(config.WINDOW_SECONDS)


if __name__ == "__main__":
    main()
