"""Exercise the Quickintosh slide on an isolated, scale-1 Hyprland.

Load HyprGlass and Hyprimate from the same bundle with the default window
effects, a smooth static wallpaper (1760340810.jpg) and a shadowed top gap.
"""
import io
import json
import os
import re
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


def use_shell_slide():
    # Exercise the actual desktop curve. A generic slide with the same duration
    # cannot expose a spring-like overshoot of the moving workspace clip.
    source = Path(__file__).resolve().parents[1]/"modules/hyprland-lua/hyprland.lua"
    lines = source.read_text().splitlines()
    slide, = [line for line in lines if line.startswith("hl.animation(")
              and re.search(r'leaf\s*=\s*"workspaces"', line)]
    name = re.search(r'bezier\s*=\s*"([^"]+)"', slide).group(1)
    curve, = [line for line in lines if line.startswith(f'hl.curve("{name}"')]
    lua(curve + "\n" + slide)


def check_seam(frame, top, label):
    # The extra transform clips the client and shadow at the same column
    # inside the moving glass. One edge alone is normal at the pane border.
    def gradient(y):
        row = frame.crop((0, y, frame.width, y+1))
        delta = ImageChops.difference(row.crop((0, 0, row.width-1, 1)), row.crop((1, 0, row.width, 1)))
        r, g, b = delta.split()
        return ImageChops.lighter(b, ImageChops.lighter(r, g))

    shared = ImageChops.darker(gradient(top-3), gradient(top+110))
    peak = shared.getextrema()[1]
    if peak > 25:
        frame.save(out/f"seam-{label}.png")
        raise AssertionError(("shadow and client clipped together", label, shared.tobytes().index(peak)+1, peak))
    return peak


def edge(frame, desk):
    # A thin marker follows the client surface, independent of the glass shader.
    y = frame.height // 2
    r, g, b = frame.crop((0, y, frame.width, y+1)).split()
    other = b if desk == 1 else g
    mask = ImageChops.subtract(ImageChops.darker(r, other), g if desk == 1 else b)
    bounds = mask.point(lambda value: 255 if value > 150 else 0).getbbox()
    return bounds[2 if desk == 1 else 0] if bounds else None


plugins = {plugin["name"] for plugin in json.loads(ctl("-j", "plugin", "list"))}
assert {"hyprglass", "hyprimate"} <= plugins, plugins
assert json.loads(ctl("-j", "getoption", "plugin:hyprimate:window:movement:enabled"))["bool"]
use_shell_slide()
path = Path.home()/"panes.qml"
path.write_text("""import QtQuick
import Quickshell
ShellRoot {
    component Pane: FloatingWindow {
        required property color marker
        visible: true
        color: "#8c12131a"
        implicitWidth: 900
        implicitHeight: 650
        Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 64; color: marker }
    }
    Pane { title: "QI Pane A"; marker: "#ff00ff" }
    Pane { title: "QI Pane B"; marker: "#ffff00" }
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
    for desk, client in enumerate(sorted(clients, key=lambda w: w["title"]), 1):
        selector = json.dumps("address:" + client["address"])
        lua(f"hl.dispatch(hl.dsp.window.move({{workspace={desk},follow=false,window={selector}}}))")
    refs = {}
    for i in [1, 2]:
        focus(i)
        time.sleep(1.35)
        refs[i] = shot()
        refs[i].save(out/f"desk-{i}.png")
        check(refs[i], f"desk-{i}")
    tops = {w["at"][1] for w in json.loads(ctl("-j", "clients")) if w["title"].startswith("QI Pane")}
    assert len(tops) == 1 and min(tops) >= 3, ("expected aligned window shadows", tops)
    top = tops.pop()
    peak_seam = 0
    # Measure both directions until settled, including the final approach.
    for desk in (1, 2):
        target = edge(refs[desk], desk)
        assert target is not None, ("missing reference marker", desk)
        focus(desk)
        deadline = time.monotonic() + .75
        trace = []
        while time.monotonic() < deadline:
            frame = shot()
            label = f"slide-{desk}-{len(trace)}"
            check(frame, label)
            peak_seam = max(peak_seam, check_seam(frame, top, label))
            pos = edge(frame, desk)
            if pos is None:
                continue
            trace.append(pos)
            if (pos - target) * (1 if desk == 1 else -1) > 1:
                frame.save(out/f"overshoot-{desk}.png")
                raise AssertionError(("workspace passed its final edge", desk, target, trace))
        assert len(set(trace)) > 1 and abs(trace[-1] - target) <= 1, (desk, target, trace)
        assert all((b - a) * (1 if desk == 1 else -1) >= -1
                   for a, b in zip(trace, trace[1:])), ("workspace reversed", desk, trace)
        print("workspace", desk, "edge", trace, flush=True)
    print("Maximum shared edge contrast", peak_seam, flush=True)
    assert not json.loads(ctl("-j", "getoption", "plugin:hyprimate:window:movement:workspace_movement"))["bool"]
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
