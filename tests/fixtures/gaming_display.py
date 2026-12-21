#!/usr/bin/env python3
"""Two display responses, with changes confined to a disposable test HOME."""
import json
import os
from pathlib import Path
import re
import sys

home = Path.home()
assert home == home.resolve() == Path.cwd()
assert home.parent in (Path("/tmp"), Path("/dev/shm"))
assert re.fullmatch(r"qi-review-gaming-[A-Za-z0-9]{8}", home.name)
assert os.environ.get("WLR_BACKENDS") == "headless" and os.environ.get("QUICKINTOSH_ISOLATED") == "1"
assert os.environ.get("XDG_RUNTIME_DIR") == str(home / "run")
assert os.environ.get("WAYLAND_DISPLAY") == "wayland-1"
assert not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
path = home / "console-test-mode"
sizes = ["3840x2160@60.00", "2560x1440@60.00", "2560x1440@120.00",
         "1920x1080@60.00", "1920x1080@120.00", "1280x720@60.00"]
mode = path.read_text() if path.is_file() else "1920x1080@120.00"
if sys.argv[1:] in (["monitors", "all", "-j"], ["monitors", "-j"]):
    width, rest = mode.split("x")
    height, hz = rest.split("@")
    print(json.dumps([dict(name="HEADLESS-1", width=int(width), height=int(height), focused=True,
                           x=0, y=0, scale=1, refreshRate=float(hz), availableModes=[s+"Hz" for s in sizes]),
                      dict(name="Desk-2", width=1024, height=768, x=3840, y=0, scale=1, refreshRate=60,
                           availableModes=["1024x768@60.00Hz"])]))
elif len(sys.argv) == 3 and sys.argv[1] == "eval" and sys.argv[2].startswith("hl.monitor("):
    match = re.fullmatch(r'hl\.monitor\(\{output="HEADLESS-1",mode="(\d+x\d+@\d+\.\d{2})0?",'
                         r'position="0x0",scale=1\.0,transform=0,vrr=0,bitdepth=8,cm="auto",mirror=""\}\)', sys.argv[2])
    if not match or match[1] not in sizes:
        (home / "display-rejected").touch()
        raise SystemExit(1)
    path.write_text(match[1])
    with (home / "modes.log").open("a") as out:
        print(match[1], file=out)
    print("ok")
elif sys.argv[1:] == ["cursorpos", "-j"]:
    print('{"x":0,"y":0}')
elif "clients" in sys.argv:
    print("[]")
else:
    print("{}")
