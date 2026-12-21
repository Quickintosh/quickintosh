"""Exercise moving translucent panes on an isolated Hyprland with HyprGlass."""
import io
import json
import os
from pathlib import Path
import subprocess as sp
import time
from PIL import Image, ImageChops, ImageStat

runtime = Path(os.environ["XDG_RUNTIME_DIR"]).resolve()
assert runtime.is_relative_to("/tmp") and Path.home().is_relative_to("/tmp")
assert os.environ["QUICKINTOSH_TEST_PRIVATE_HYPRLAND"] == os.environ["HYPRLAND_INSTANCE_SIGNATURE"]
assert os.environ["QUICKINTOSH_TEST_PRIVATE_WAYLAND"] == os.environ["WAYLAND_DISPLAY"]
out = Path(os.environ["QUICKINTOSH_REVIEW_DIR"])
rounds = int(os.environ.get("QI_SWITCH_COUNT", "100"))


def ctl(*args):
    return sp.check_output(["hyprctl", *args], text=True, timeout=7).strip()


def lua(code):
    result = ctl("eval", code)
    assert "error" not in result.lower(), result


def shot():
    return Image.open(io.BytesIO(sp.check_output(["grim", "-t", "ppm", "-"], timeout=6))).convert("RGB")


def check(frame, label):
    red, green, blue = frame.split()
    excess = ImageChops.subtract(green, ImageChops.lighter(red, blue))
    green_pixels = sum(excess.histogram()[64:])
    if green_pixels > frame.width * frame.height * .0005:
        frame.save(out/f"green-{label}.png")
        raise AssertionError((label, "unexpected green pixels", green_pixels))


def focus(index):
    lua(f"hl.dispatch(hl.dsp.focus({{workspace={index}}}))")


def stats():
    return json.loads(ctl("-j", "hyprglass", "stats"))["monitors"][0]


path = Path.home()/"panes.qml"
path.write_text("""import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow { visible:true; title:"QI Pane A"; color:"#33000000"; implicitWidth:900; implicitHeight:650 }
    FloatingWindow { visible:true; title:"QI Pane B"; color:"#33000000"; implicitWidth:900; implicitHeight:650 }
}""")
with (out/"panes.log").open("w") as log:
    process = sp.Popen([os.environ["QUICKINTOSH_TEST_QS"], "-p", path], stdout=log, stderr=log)
try:
    for _ in range(80):
        clients = [w for w in json.loads(ctl("-j", "clients")) if w["title"].startswith("QI Pane")]
        if len(clients) == 2:
            break
        time.sleep(.1)
    assert len(clients) == 2, clients
    for desk, client in enumerate(clients, 1):
        selector = json.dumps("address:" + client["address"])
        lua(f"hl.dispatch(hl.dsp.window.move({{workspace={desk},follow=false,window={selector}}}))")
    refs = {}
    for i in [1, 2]:
        focus(i)
        time.sleep(1.35)
        refs[i] = shot()
        refs[i].save(out/f"desk-{i}.png")
        check(refs[i], f"desk-{i}")
    ctl("hyprglass", "stats", "reset")
    start = time.monotonic()
    errors = []
    for n in range(rounds):
        desk = 1+n%2
        focus(desk)
        time.sleep(.03)
        mid = shot()
        check(mid, f"moving-{n}")
        if n in (0, 1, rounds-1):
            mid.save(out/f"moving-{n}.png")
        time.sleep(.92)
        frame = shot()
        check(frame, n)
        diff = ImageChops.difference(frame, refs[desk])
        # Compare the whole pane, including both vertical margins. Ignore the pointer.
        score = max(max(ImageStat.Stat(diff.crop((x, 30, x+16, frame.height-30))).mean)
                    for x in range(16, frame.width-31, 16))
        errors.append(round(score, 3))
        if score > 4 and sum(v>4 for v in errors) <= 3:
            frame.save(out/f"stale-{n}.png")
        if n % 10 == 0:
            print(n+1, "switches, max strip difference", max(errors), flush=True)
    summary = dict(switches=rounds, seconds=round(time.monotonic()-start, 3),
                   maxDifference=max(errors), meanDifference=sum(errors)/rounds, stats=stats())
    (out/"switches.json").write_text(json.dumps(summary, indent=2))
    assert summary["stats"]["windowGlassDraws"] > 0
    assert max(errors) <= 4, summary
    print("PASS", rounds, "switches")
finally:
    process.terminate()
    process.wait(timeout=5)
