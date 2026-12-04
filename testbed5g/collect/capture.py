"""Run one capture: play traffic (and optionally attacks), then collect metrics and logs.

Usage: python -m testbed5g.collect.capture <run_id> <minutes> [--seed N]
       [--attack SCENARIO:INTENSITY@SECONDS ...]
"""

import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pandas as pd

from testbed5g import config, health
from testbed5g.attacks.scenarios import get_attack, run_attack
from testbed5g.collect.logs import events_frame, parse_log
from testbed5g.collect.prom import fetch_metrics
from testbed5g.collect.windows import build_windows
from testbed5g.guard import assert_lab_network_internal
from testbed5g.lab import logs
from testbed5g.traffic.benign import make_schedule, run_schedule

ROOT = Path(__file__).resolve().parent.parent.parent
LOG_SERVICES = ["amf", "smf", "udr"]


def _image_digests() -> dict:
    out = subprocess.run(
        ["docker", "ps", "--filter", "name=fivegtb", "--format", "{{.Names}} {{.Image}}"],
        capture_output=True, text=True, check=False,
    ).stdout  # fmt: skip
    return dict(line.split(" ", 1) for line in out.splitlines() if " " in line)


def parse_attack_spec(spec: str) -> tuple[str, str, float]:
    """'A2_bad_credential_flood:low@600' -> (scenario, intensity, seconds after start)."""
    head, _, at = spec.partition("@")
    scenario, _, intensity = head.partition(":")
    get_attack(scenario, intensity)  # raises for unknown attacks
    return scenario, intensity, float(at)


def capture(run_id: str, minutes: float, seed: int, plan: list[tuple[str, str, float]]) -> Path:
    assert_lab_network_internal()
    health.assert_healthy()
    out = ROOT / "data" / "runs" / run_id
    raw = ROOT / "data" / "raw" / run_id
    out.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    duration = minutes * 60
    schedule = make_schedule(seed, duration)
    t0 = time.time()
    attacks: list[dict] = []
    done = threading.Event()

    def traffic():
        run_schedule(schedule, t0)

    def attacker():
        for scenario, intensity, at in sorted(plan, key=lambda p: p[2]):
            time.sleep(max(0, t0 + at - time.time()))
            attacks.append(run_attack(scenario, intensity))
        done.set()

    th = threading.Thread(target=traffic)
    th.start()
    if plan:
        threading.Thread(target=attacker, daemon=True).start()
    th.join()
    if plan:
        done.wait(timeout=config.MAX_ATTACK_SECONDS + 120)
    time.sleep(20)  # let the last switch-offs finish and logs flush
    t1 = time.time()
    end_healthy, end_report = health.check()

    metrics = fetch_metrics(t0 - 30, t1)
    events = []
    for svc in LOG_SERVICES:
        text = logs(svc, since=str(int(t0 - 30)), until=str(int(t1)))
        (raw / f"{svc}.log").write_text(text, encoding="utf-8", newline="\n")
        events += parse_log(svc, text)
    ev = events_frame(events)
    cols = ["start", "end", "scenario", "intensity", "count", "tempo_ms", "ps_per_ue"]
    labels = pd.DataFrame(attacks, columns=cols)
    for c in ("start", "end"):
        labels[c] = pd.to_datetime(labels[c], unit="s", utc=True)
    labels.to_csv(out / "labels.csv", index=False)
    windows = build_windows(
        metrics,
        ev,
        labels,
        pd.Timestamp(t0, unit="s", tz="UTC"),
        pd.Timestamp(t1, unit="s", tz="UTC"),
        run_id,
    )
    windows.to_parquet(out / "windows.parquet", index=False)
    (out / "meta.json").write_text(
        json.dumps(
            {
                "run_id": run_id, "seed": seed, "minutes": minutes,
                "start_utc": pd.Timestamp(t0, unit="s", tz="UTC").isoformat(),
                "end_utc": pd.Timestamp(t1, unit="s", tz="UTC").isoformat(),
                "window_seconds": config.WINDOW_SECONDS, "n_windows": len(windows),
                "n_arrivals": len(schedule), "attacks": len(attacks),
                "containers": _image_digests(),
                "healthy_at_end": end_healthy,
                "health_at_end": [x for x in end_report if x[:2] != "ok"],
            },
            indent=1,
        ),
        encoding="utf-8",
    )  # fmt: skip
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    ap.add_argument("minutes", type=float)
    ap.add_argument("--seed", type=int, default=config.SEED)
    ap.add_argument(
        "--attack", action="append", default=[], metavar="SCENARIO:INTENSITY@SECONDS"
    )
    ns = ap.parse_args()
    plan = [parse_attack_spec(a) for a in ns.attack]
    print("wrote", capture(ns.run_id, ns.minutes, ns.seed, plan), file=sys.stderr)
