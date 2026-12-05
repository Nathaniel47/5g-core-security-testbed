"""Record docs/lab.gif: Grafana during a short capture with one attack, on a running lab.
Needs the lab up and healthy, the exporter running, Edge, `pip install playwright pillow`.
It starts Grafana with a throwaway password that exists only in this process.
Usage: python tools/record_lab_gif.py"""

import io
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
MINUTES, ATTACK_AT = 8, 200
SHOT_EVERY = 8  # seconds
URL = "http://127.0.0.1:3000/d/fivegtb-lab/5g-core-lab?orgId=1&from=now-8m&to=now&refresh=5s&kiosk"


def main() -> None:
    pw = secrets.token_urlsafe(16)
    env = {**os.environ, "FIVEGTB_GRAFANA_ADMIN_PASSWORD": pw}
    subprocess.run(
        ["docker", "compose", "-f", str(ROOT / "lab" / "docker-compose.yml"), "--profile",
         "grafana", "up", "-d", "grafana"],
        env=env, check=True,
    )  # fmt: skip
    time.sleep(25)
    cap = subprocess.Popen(
        [sys.executable, "-m", "testbed5g.collect.capture", "demo_02", str(MINUTES), "--seed", "7",
         "--attack", f"A2_bad_credential_flood:high@{ATTACK_AT}"],
        cwd=ROOT,
    )  # fmt: skip
    frames = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 1280, "height": 1150})
        page.goto("http://127.0.0.1:3000/login")
        page.fill("input[name=user]", "admin")
        page.fill("input[name=password]", pw)
        page.keyboard.press("Enter")
        page.wait_for_url("**/?orgId=1*", timeout=30000)
        page.goto(URL)
        t0 = time.time()
        while cap.poll() is None:
            time.sleep(SHOT_EVERY)
            img = Image.open(io.BytesIO(page.screenshot())).convert("RGB")
            frames.append((time.time() - t0, img.resize((960, 862))))
        b.close()
    out = ROOT / "docs" / "lab.gif"
    keep = [f for t, f in frames if t >= 60]  # skip the first minute of an empty graph
    keep[0].save(out, save_all=True, append_images=keep[1:], loop=0, duration=500, optimize=True)
    for t, f in frames:
        f.save(Path(os.environ.get("FRAMES_DIR", ROOT / "lab_frames")) / f"{int(t):04d}.png")
    print(out, len(keep), out.stat().st_size // 1024, "KB; capture exit", cap.returncode)


if __name__ == "__main__":
    main()
