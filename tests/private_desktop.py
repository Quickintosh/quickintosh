"""Run one test inside the sandbox built by run.py.

Starts a private session bus and, with --desktop, a headless Sway holding the
bundled Hyprland. Refuses to start where the user's own session is reachable.
"""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

CONFIG = Path("/tmp/qi/hyprland.lua")
OUTPUT = Path("/out")
# Tests recognise a private compositor by this prefix.
SIGNATURE = "quickintosh-test"
HYPRLAND = """hl.monitor({output="",mode="@SIZE@@60",position="0x0",scale=1})
hl.config({
    general={border_size=0},
    animations={enabled=@ANIMATED@},
    decoration={dim_special=0},
    misc={disable_hyprland_logo=true,disable_splash_rendering=true,disable_xdg_env_checks=true},
    xwayland={enabled=@XWAYLAND@},
})
if hl.plugin.hyprglass then hl.plugin.hyprglass.config({enabled=true,layers={enabled=true}}) end
"""


def refuse_live_session():
    """The sandbox must hide every socket, device and process of the real session."""
    with open("/proc/net/unix") as sockets:
        reachable = sockets.readlines()[1:]
    found = [str(path) for directory in ("/run", "/tmp") for path in Path(directory).rglob("*") if path.is_socket()]
    found += [str(path) for path in Path("/dev").rglob("*") if re.match(r"(card|event|uinput|hidraw|tty\d)", path.name)]
    found += [name for name in ("WAYLAND_DISPLAY", "DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE", "SWAYSOCK") if name in os.environ]
    interfaces = [name for name in os.listdir("/sys/class/net") if name != "lo"] if Path("/sys/class/net").exists() else []
    processes = [name for name in os.listdir("/proc") if name.isdigit()]
    if reachable or found or interfaces or len(processes) > 3:
        sys.exit(f"The sandbox is not isolated: {reachable} {found} {interfaces} {processes}")


def eventually(check, process, message):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and process.poll() is None:
        if value := check():
            return value
        time.sleep(.05)
    sys.exit(f"{message}; see {process.args[0]} in the test's output directory")


def start(command, log, **environment):
    with (OUTPUT / log).open("w") as output:
        return subprocess.Popen(command, env={**os.environ, **environment}, stdin=subprocess.DEVNULL,
                                stdout=output, stderr=output, start_new_session=True)


def start_desktop(test):
    """Return the variables of a program running in the private Hyprland."""
    text = Path(test).read_text()
    # Several tests recognise a private runtime directory by one of these prefixes.
    runtime = Path("/tmp/qcalc-test" if "/tmp/qcalc-" in text else "/tmp/qi-i-test")
    runtime.mkdir(mode=0o700)
    CONFIG.parent.mkdir()
    # tests/fixtures/private_pointer.c counts on 1920x1080; a few tests name another size in their description.
    size = (re.search(r"private (\d+x\d+) (?:logical display|compositor)", text) or [0, "1920x1080"])[1]
    # The desktop's own rules for its windows; the rest of its configuration would start services.
    rules = re.findall(r"^\s*(hl\.window_rule\(\{name=.*\}\))$", Path("modules/hyprland-lua/hyprland.lua").read_text(), re.M)
    CONFIG.write_text("\n".join((HYPRLAND.replace("@SIZE@", size).replace("@XWAYLAND@", str("Xwayland" in text).lower())
                                 .replace("@ANIMATED@", str("hyprimate" in text.lower() or "hl.animation(" in text).lower()), *rules, "")))
    sway = Path("/tmp/qi/sway.conf")
    sway.write_text(f"output * mode {size}\ndefault_border none\nxwayland disable\nseat seat0 fallback true\n")
    private = {"XDG_RUNTIME_DIR": str(runtime)}

    def displays():
        return {path.name for path in runtime.glob("wayland-*") if path.is_socket()}

    outer = start(["sway", "-c", str(sway)], "sway.log", **private, LD_PRELOAD=os.environ["QI_PARENT_SHIM"],
                  WLR_BACKENDS="headless", WLR_RENDERER="gles2", WLR_LIBINPUT_NO_DEVICES="1",
                  WLR_RENDER_DRM_DEVICE="/dev/dri/renderD128")
    parent = eventually(displays, outer, "Sway did not start")
    inner = start(["Hyprland", "--config", str(CONFIG)], "hyprland.log", **private, WAYLAND_DISPLAY=next(iter(parent)),
                  AQ_DRM_DEVICES="/dev/dri/renderD128", AQ_NO_KMS_REQUIRE="1",
                  HYPRLAND_NO_RT="1", HYPRLAND_NO_SD_NOTIFY="1")
    private["WAYLAND_DISPLAY"] = next(iter(eventually(lambda: displays() - parent, inner, "Hyprland did not start")))
    control = eventually(lambda: next(runtime.glob("hypr/*/.socket.sock"), None), inner, "Hyprland has no control socket")
    (runtime / "hypr" / SIGNATURE).symlink_to(control.parent.name)
    private["HYPRLAND_INSTANCE_SIGNATURE"] = SIGNATURE
    if "sway-ipc" in text and "hyprctl" not in text:  # The test controls Sway, so it has to be Sway's client.
        private["WAYLAND_DISPLAY"] = next(iter(parent))
    if not re.search(r"plugin['\"], ?['\"]load", text):  # Otherwise the test loads its own.
        for name, library in json.loads(os.environ["QI_PLUGINS"]).items():
            if name in text.lower() or name.replace("-", ":", 1) in text:
                subprocess.run(["hyprctl", "plugin", "load", library], env={**os.environ, **private}, check=True)
        subprocess.run(["hyprctl", "reload"], env={**os.environ, **private}, check=True)
    # Without a keyboard nothing gets the focus, and Hyprland only sends keys that some keyboard has.
    start(["wtype", "-k", "f", "-k", "F", "-k", "Return", "-k", "Escape", "-s", "3600000"], "keyboard.log", **private)
    if "QATEST" in text:
        # These tests capture this output by name: it has to be the one with the windows.
        subprocess.run(["hyprctl", "output", "create", "headless", "QATEST"], env={**os.environ, **private}, check=True)
        with CONFIG.open("a") as config:
            config.write('hl.monitor({output="QATEST",mode="1280x720@60",position="0x0",scale=1})\nhl.monitor({output="WAYLAND-1",disabled=true})\n')
        for command in (["reload"], ["dismissnotify"]):
            subprocess.run(["hyprctl", *command], env={**os.environ, **private}, check=True)
    return private


def run(command, environment):
    """Run a test; when its parser names required options, answer with the sandbox's values."""
    values = json.loads(os.environ["QI_ARGUMENTS"])
    process = subprocess.run(command, env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    asked = re.search(r"error: the following arguments are required: (.*)", process.stderr)
    if process.returncode == 2 and asked:
        names = asked[1].split(", ")
        if unknown := [name for name in names if name not in values]:
            sys.exit(f"tests/run.py has no value for {', '.join(unknown)}")
        command += [part for name in names for part in ([name] if name.startswith("-") else []) + [values[name]]]
        return subprocess.run(command, env=environment, stdin=subprocess.DEVNULL).returncode
    sys.stdout.write(process.stdout)
    sys.stderr.write(process.stderr)
    return process.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--desktop", action="store_true")
    parser.add_argument("--inside", action="store_true", help="the test itself is a client of the private Hyprland")
    parser.add_argument("command", nargs="+")
    options = parser.parse_args()
    refuse_live_session()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))

    bus = Path(os.environ["XDG_RUNTIME_DIR"]) / "bus"
    os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus}"
    daemon = start(["dbus-daemon", "--session", "--nofork", f"--address=unix:path={bus}"], "bus.log")
    eventually(bus.exists, daemon, "The private bus did not start")
    environment = dict(os.environ)
    Path.home().joinpath(".config/quickintosh").mkdir(parents=True)
    if options.desktop:
        private = start_desktop(next(part for part in options.command if Path(part).is_file()))
        # Files in which some tests look for the directory of a compiled helper or plugin.
        for name, directory in {"qi-private-pointer-path": "/helpers", "qi-finder-rename.path": "/bundle/finder-theme",
                                "qi-geometry-shelf-path": "/bundle/geometry", "qi-maximize-plugin.path": "/bundle/geometry"}.items():
            Path("/tmp", name).write_text(directory + "\n")
        environment |= {"QUICKINTOSH_TEST_PRIVATE_RUNTIME": private["XDG_RUNTIME_DIR"],
                        "QUICKINTOSH_TEST_PRIVATE_WAYLAND": private["WAYLAND_DISPLAY"],
                        "QUICKINTOSH_TEST_PRIVATE_HYPRLAND": private["HYPRLAND_INSTANCE_SIGNATURE"],
                        "QUICKINTOSH_TEST_CONFIG": str(CONFIG), "QUICKINTOSH_REVIEW_DIR": str(OUTPUT / "test"),
                        "QT_QPA_PLATFORM": "wayland"}
        Path("/tmp/qi/environment.json").write_text(json.dumps({**environment, **private}))
        if options.inside:
            environment |= {**private, "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent",
                            "XDG_CONFIG_HOME": "/tmp/home/.config"}
    # The sandbox is a process namespace: leaving it ends the bus, the compositors and anything the test forgot.
    sys.exit(run(options.command, environment))


if __name__ == "__main__":
    main()
