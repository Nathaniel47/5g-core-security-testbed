"""Start, stop and reset the lab. Usage: python -m testbed5g.lab up|down|reset"""

import subprocess
import sys
import time
from pathlib import Path

from testbed5g import config, health
from testbed5g.guard import assert_lab_network_internal
from testbed5g.subscribers import write_seed_files

ROOT = Path(__file__).resolve().parent.parent
COMPOSE = ["docker", "compose", "-f", str(ROOT / "lab" / "docker-compose.yml")]
STATE = ROOT / "lab" / "state"


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=kw.pop("check", True), **kw)


def container(service: str) -> str:
    return f"fivegtb-{service}-1"


def docker_exec(service: str, args: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    return run(["docker", "exec", container(service), *args], timeout=timeout, check=False)


def _wait_for(check, what: str, timeout: float = 90, step: float = 2) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if check():
            return
        time.sleep(step)
    raise TimeoutError(f"timed out waiting for {what}")


PRIME_BATCH = 25  # 100 phones at once crashed the simulated gNB (segfault)


def up() -> None:
    write_seed_files(STATE)
    run([*COMPOSE, "up", "-d", "mongodb"])
    assert_lab_network_internal()
    _wait_for(
        lambda: (
            docker_exec("mongodb", ["mongosh", "--quiet", "--eval", "db.runCommand({ping:1}).ok"])
            .stdout.strip()
            .endswith("1")
        ),
        "MongoDB",
    )
    data = (STATE / "subscribers.jsonl").read_text(encoding="utf-8")
    subprocess.run(
        ["docker", "exec", "-i", container("mongodb"), "mongoimport", "--quiet", "--db", "open5gs",
         "--collection", "subscribers", "--drop"],
        input=data, text=True, check=True, capture_output=True,
    )  # fmt: skip
    run([*COMPOSE, "up", "-d"])
    assert_lab_network_internal()
    _wait_for(lambda: "NG Setup procedure is successful" in logs("gnb"), "the gNB to attach")
    prime()
    health.assert_healthy()
    print("lab is up; Prometheus on", config.PROMETHEUS_URL)


def prime() -> None:
    """Register every synthetic phone once so the database's sequence numbers are in sync.

    Without this the first registration of each phone logs a resync failure and later ones do
    not, so benign traffic would look different in a fresh lab than in a used one."""
    for first in range(1, 201, PRIME_BATCH):
        subprocess.run(
            ["docker", "exec", container("traffic"), "/storm-ue.sh",
             f"{config.MCC}{config.MNC}{first:010d}", str(PRIME_BATCH), "150", "8"],
            capture_output=True, check=False, timeout=120,
        )  # fmt: skip
        time.sleep(3)
        if "Segmentation fault" in logs("gnb"):
            raise RuntimeError("the gNB crashed while priming; see DECISIONS.md (gNB crash)")
    time.sleep(15)


def logs(service: str, since: str | None = None, until: str | None = None) -> str:
    cmd = ["docker", "logs", "-t", container(service)]
    if since:
        cmd += ["--since", since]
    if until:
        cmd += ["--until", until]
    r = run(cmd, check=False)
    return r.stdout + r.stderr


def down(volumes: bool = False) -> None:
    run([*COMPOSE, "down", *(["-v"] if volumes else [])])


def reset() -> None:
    down(volumes=True)
    up()


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    {"up": up, "down": down, "reset": reset}.get(action, lambda: sys.exit(__doc__))()
