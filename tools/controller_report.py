"""Read the manager's initial snapshot without changing its route or subscribing to input."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import stat
import struct
import sys


def sanitize(snapshot):
    if snapshot.get("version") != 1 or snapshot.get("type") != "snapshot":
        raise ValueError("Unsupported protocol")
    devices = []
    for device in snapshot["devices"]:
        family = device.get("family")
        transport = device.get("connection")
        safe = {
            "family": family if family in ("PlayStation", "Nintendo", "Xbox", "Steam", "Arcade", "Joystick", "Wheel") else "Generic",
            "connection": transport if transport in ("USB", "Bluetooth", "Wireless", "Wired") else "unknown",
            "buttons": len(device.get("buttons", [])),
            "axes": len(device.get("axes", [])),
        }
        for key in ("rumble", "triggerRumble", "led", "playerLed", "reversibleRGB", "reversiblePlayer", "gyro",
                    "accelerometer", "virtual", "steam", "charging", "composite", "mapped", "conflict",
                    "rumbleAccepted", "triggerAccepted", "ledAccepted", "motion", "accelerometerActive", "standard"):
            safe[key] = device.get(key) is True
        for key in ("battery", "touchpads", "threshold"):
            value = device.get(key)
            if type(value) is int and 0 <= value <= 100:
                safe[key] = value
        protocol = device.get("protocol")
        if protocol in ("evdev", "hidraw", "SDL Virtual"):
            safe["protocol"] = protocol
        for key, maximum in (("rawButtons",128), ("rawAxes",32), ("hats",8)):
            count = device.get(key)
            if type(count) is int and 0 <= count <= maximum:
                safe[key] = count
        devices.append(safe)
    route = snapshot.get("route")
    stats = {key: snapshot[key] for key in ("permissions", "duplicates", "sdl")
             if type(snapshot.get(key)) is int and 0 <= snapshot[key] <= 9999999}
    stats.update({key: snapshot.get(key) is True for key in ("monitor", "profileStorage", "sessionVerified", "sessionWatcher")})
    return {**stats, "version": 1, "ready": snapshot.get("ready") is True,
            "route": route if route in ("observe", "test", "navigate", "shortcuts", "suspended", "direct", "managed", "overlay") else "unknown",
            "devices": devices}


@contextmanager
def connect_manager():
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    info = runtime.lstat()
    if (not runtime.is_absolute() or not stat.S_ISDIR(info.st_mode) or
            info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise PermissionError()
    display = os.getenv("WAYLAND_DISPLAY", "headless").split("/")[-1]
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(2)
        client.connect(str(runtime/("qi-pads-"+display)))
        credentials = client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
        if struct.unpack("iII", credentials)[1] != os.getuid():
            raise PermissionError()
        with client.makefile("rwb", buffering=0) as stream:
            yield stream


def report():
    with connect_manager() as stream:
        line = stream.readline(524288)
        if not line.endswith(b"\n"):
            raise ValueError()
        return sanitize(json.loads(line))


if __name__ == "__main__":
    try:
        print(json.dumps(report(), indent=2))
    except (OSError, KeyError, ValueError, TypeError, AttributeError, RecursionError):
        sys.exit("Controller manager unavailable or invalid snapshot")
