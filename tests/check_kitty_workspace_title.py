"""Exercise two tiled Kitty clients in a private 1920x1080 Hyprland with the
Quickintosh slide, HyprGlass, Hyprimate and the terminal decoration loaded.
Run inside the private compositor harness, never in the desktop session.
"""
import io
import json
import os
from pathlib import Path
import subprocess as sp
import time

from PIL import Image


def slide_test(out, scale, count=50):
    runtime = Path(os.environ["XDG_RUNTIME_DIR"]).resolve()
    assert runtime.is_relative_to("/tmp") and Path.home().is_relative_to("/tmp")
    assert os.environ["QUICKINTOSH_TEST_PRIVATE_HYPRLAND"] == os.environ["HYPRLAND_INSTANCE_SIGNATURE"]
    assert os.environ["QUICKINTOSH_TEST_PRIVATE_WAYLAND"] == os.environ["WAYLAND_DISPLAY"]

    def ctl(*args):
        return sp.check_output(["hyprctl", *args], text=True, timeout=8).strip()

    def focus(desk):
        assert ctl("eval", f"hl.dispatch(hl.dsp.focus({{workspace={desk}}}))") == "ok"

    def capture():
        data = sp.check_output(["grim", "-g", f"0,0 {round(1920/scale)}x90",
                                "-t", "ppm", "-"], timeout=8)
        return Image.open(io.BytesIO(data)).convert("RGB")

    monitor, = json.loads(ctl("-j", "monitors"))
    assert monitor["scale"] == scale and monitor["width"] == 1920
    clients = [c for c in json.loads(ctl("-j", "clients")) if c["class"] == "kitty"]
    assert len(clients) == 2 and all(c["workspace"]["id"] == 1 for c in clients)
    top = clients[0]["at"][1] - 30
    assert all(c["at"][1] == top + 30 and not c["floating"] for c in clients)
    frames = moving = 0
    saved = set()
    for i in range(count):
        light = (i // 10) % 2
        if i % 10 == 0:
            assert ctl("quickintosh:terminal", *f"1 30 1 100 13 1 1 1 {light}".split()) == "ok 2 true 30"
            time.sleep(.45)
            capture().save(out / f"base-{light}.png")
        focus(2 - i % 2)
        # Reverse some slides before they finish. Others run to completion.
        rapid = i % 10 in (4, 5, 6, 7)
        start = time.monotonic()
        for j in range(2 if rapid else 6):
            frame = capture()
            frames += 1
            s = frame.height / 90
            y = round((top + 15) * s)
            body = round((top + 43) * s)
            # Each flat client has a navy cast and the backdrop is neutral.
            # Detect missing plates and detached fragments across the width.
            pixels = frame.load()
            missing = detached = visible = longest = 0
            for x in range(0, frame.width, 3):
                r, g, b = pixels[x, body]
                client = b - r >= 3 and r >= 19
                visible += client
                plate = max(pixels[x, y - round(8*s)][0], pixels[x, y + round(8*s)][0]) >= (150 if light else 28)
                missing = missing + 3 if client and not plate else 0
                detached = detached + 3 if plate and not client else 0
                longest = max(longest, missing, detached)
            if longest > 8 * s:
                frame.save(out / f"mismatch-{i}-{j}.png")
                raise AssertionError((i, j, scale, light, longest))
            if 65 < visible < frame.width / 3 - 65:
                moving += 1
                if (i % 2, light) not in saved:
                    frame.save(out / f"slide-{i%2}-{light}.png")
                    saved.add((i % 2, light))
            if time.monotonic()-start > (.12 if rapid else .43):
                break
        if not rapid:
            time.sleep(max(.01, .49-(time.monotonic()-start)))
        if i % 10 == 9:
            print(scale, i+1, frames, moving, flush=True)
    assert moving and len(saved) == 4, (moving, saved)
    print("PASS", scale, count, frames, moving, flush=True)


def start_clients():
    """Two navy terminals side by side over a neutral backdrop."""
    return [sp.Popen(["kitty", "--config", "NONE", "-o", "background=#202840", "-o", "background_opacity=1",
                      "-o", "linux_display_server=wayland", "sh", "-c", "printf '\\033[?25l'; exec sleep 600"]) for _ in range(2)]


if __name__ == "__main__":
    clients = start_clients()
    try:
        until, before = time.monotonic() + 20, None
        while True:
            now = [(c["at"], c["size"]) for c in json.loads(sp.check_output(["hyprctl", "-j", "clients"]))]
            if len(now) == 2 and now == before:
                break
            assert time.monotonic() < until, "The two terminals never settled"
            before = now
            time.sleep(.5)
        sp.run(["hyprctl", "dismissnotify", "-1"], check=True, capture_output=True)
        time.sleep(.5)
        slide_test(Path(os.environ["QUICKINTOSH_REVIEW_DIR"]), float(os.environ.get("QI_SCALE", 1)))
    finally:
        for client in clients:
            client.terminate()
