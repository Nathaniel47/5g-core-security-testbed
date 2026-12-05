"""Record docs/demo.gif from the local Streamlit demo (needs Edge, `pip install playwright pillow`).
Usage: python tools/record_demo_gif.py"""

import io
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PORT = 8601
URL = f"http://127.0.0.1:{PORT}"


def main() -> None:
    srv = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "dashboard/app.py", "--server.port", str(PORT),
         "--server.headless", "true"],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )  # fmt: skip
    frames: list[tuple[Image.Image, int]] = []
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(URL, timeout=1)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as p:
            b = p.chromium.launch(channel="msedge", headless=True)
            page = b.new_page(viewport={"width": 1000, "height": 1300})
            page.goto(URL)
            page.get_by_role("button", name="Normal traffic").wait_for(timeout=60000)

            def settle() -> None:
                time.sleep(0.6)
                page.wait_for_function(
                    "!document.querySelector('[data-testid=stStatusWidget]') && "
                    "[...document.querySelectorAll('[data-testid=stImage] img')]"
                    ".every(i => i.complete && i.naturalWidth > 0) && "
                    "document.querySelectorAll('[data-testid=stImage] img').length > 0",
                    timeout=30000,
                )
                time.sleep(0.4)

            def snap(ms: int) -> None:
                settle()
                img = Image.open(
                    io.BytesIO(
                        page.screenshot(clip={"x": 0, "y": 40, "width": 1000, "height": 1240})
                    )
                ).convert("RGB")
                frames.append((img.resize((700, 868)), ms))  # fmt: skip

            def pick(name: str) -> None:
                page.get_by_role("button", name=name).click()
                snap(900)

            def replay(start_key: str, steps: list[int]) -> None:
                thumb = page.get_by_role("slider").first
                thumb.focus()
                page.keyboard.press("Home")
                settle()
                for _ in range(steps[0]):
                    page.keyboard.press("ArrowRight")
                    time.sleep(0.15)
                snap(700)
                for k in steps[1:]:
                    for _ in range(k):
                        page.keyboard.press("ArrowRight")
                        time.sleep(0.15)
                    snap(700)
                page.keyboard.press("End")
                snap(2200)

            pick("Normal traffic")
            pick("A2 bad-credential flood")
            replay("A2", [6, 5, 4, 4, 4, 4])
            pick("A3 unknown-subscriber flood")
            replay("A3", [8, 6, 5, 5])
            pick("A5 PDU-session flood")
            b.close()
    finally:
        srv.terminate()
    out = ROOT / "docs" / "demo.gif"
    frames[0][0].save(out, save_all=True, append_images=[f for f, _ in frames[1:]], loop=0,
                      duration=[d for _, d in frames], optimize=True)  # fmt: skip
    print(out, len(frames), out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
