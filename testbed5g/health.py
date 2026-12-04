"""Health check for the lab: is every container running, is the gNB attached, is Prometheus
scraping? The parsers take recorded text so they are tested without Docker.

Usage: python -m testbed5g.health      (exit code 1 if anything is unhealthy)
"""

import json
import subprocess
import sys
from dataclasses import dataclass

import requests

from testbed5g import config

# Every container the lab starts, by compose service name.
EXPECTED = ["mongodb", "nrf", "scp", "udr", "udm", "ausf", "pcf", "nssf", "amf", "smf", "upf",
            "gnb", "traffic", "attacker", "prometheus"]  # fmt: skip
SCRAPED = ["amf", "smf", "upf", "pcf"]  # jobs in lab/prometheus.yml
INSPECT_FORMAT = (
    "{{.Name}}|{{.State.Status}}|{{.RestartCount}}|{{.State.OOMKilled}}|{{.State.ExitCode}}"
)


@dataclass
class Container:
    service: str
    state: str
    restarts: int
    oom_killed: bool
    exit_code: int


def parse_inspect(text: str) -> dict[str, Container]:
    """Parse lines made with INSPECT_FORMAT, e.g. `fivegtb-gnb-1|running|0|false|0`."""
    out = {}
    for line in text.splitlines():
        parts = line.strip().lstrip("/").split("|")
        if len(parts) != 5 or not parts[0].startswith("fivegtb-"):
            continue
        service = parts[0].removeprefix("fivegtb-").rsplit("-", 1)[0]
        restarts, oom, code = int(parts[2]), parts[3] == "true", int(parts[4])
        out[service] = Container(service, parts[1], restarts, oom, code)
    return out


def parse_scalar(body: str) -> float | None:
    """Value of a Prometheus instant query that returns one series; None if it is empty."""
    result = json.loads(body)["data"]["result"]
    return float(result[0]["value"][1]) if result else None


def parse_up(body: str) -> dict[str, bool]:
    """Scrape health per job from the result of the query `up`."""
    return {
        r["metric"]["job"]: r["value"][1] == "1" for r in json.loads(body)["data"]["result"]
    }


def evaluate(
    containers: dict[str, Container], gnb_attached: float | None, up: dict[str, bool]
) -> tuple[bool, list[str]]:
    """Return (healthy, human-readable lines). Restarts are reported but are not a failure."""
    lines, healthy = [], True
    for svc in EXPECTED:
        c = containers.get(svc)
        if c is None:
            lines.append(f"FAIL {svc}: container missing")
            healthy = False
        elif c.state != "running":
            lines.append(f"FAIL {svc}: {c.state} (exit code {c.exit_code}, oom={c.oom_killed})")
            healthy = False
        else:
            note = f" (restarted {c.restarts}x)" if c.restarts else ""
            lines.append(f"ok   {svc}{note}")
    if not gnb_attached:
        lines.append("FAIL gNB is not attached to the AMF (sum(gnb) is 0 or missing)")
        healthy = False
    else:
        lines.append(f"ok   gNB attached ({gnb_attached:g})")
    for job in SCRAPED:
        if not up.get(job):
            lines.append(f"FAIL prometheus is not scraping {job}")
            healthy = False
    return healthy, lines


def _docker_inspect() -> str:
    ids = subprocess.run(
        ["docker", "ps", "-aq", "--filter", "name=fivegtb"],
        capture_output=True, text=True, check=False,
    ).stdout.split()  # fmt: skip
    if not ids:
        return ""
    return subprocess.run(
        ["docker", "inspect", "-f", INSPECT_FORMAT, *ids],
        capture_output=True, text=True, check=False,
    ).stdout  # fmt: skip


def _query(expr: str) -> str:
    r = requests.get(
        f"{config.PROMETHEUS_URL}/api/v1/query", params={"query": expr}, timeout=10
    )
    r.raise_for_status()
    return r.text


def check() -> tuple[bool, list[str]]:
    containers = parse_inspect(_docker_inspect())
    try:
        gnb, up = parse_scalar(_query("sum(gnb)")), parse_up(_query("up"))
    except (requests.RequestException, KeyError, ValueError) as e:
        gnb, up = None, {}
        extra = [f"FAIL prometheus unreachable at {config.PROMETHEUS_URL}: {type(e).__name__}"]
        healthy, lines = evaluate(containers, gnb, up)
        return False, lines + extra
    return evaluate(containers, gnb, up)


def assert_healthy() -> None:
    healthy, lines = check()
    if not healthy:
        raise RuntimeError("lab is not healthy:\n" + "\n".join(x for x in lines if x[:2] != "ok"))


if __name__ == "__main__":
    ok, report = check()
    print("\n".join(report))
    print("HEALTHY" if ok else "UNHEALTHY")
    sys.exit(0 if ok else 1)
