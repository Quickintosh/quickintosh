"""Transfer Quickintosh controller settings without device identities or executable actions."""
import argparse
import json
import re
import sys

from controller_report import connect_manager


DEFAULT = dict(version=2, threshold=58, swap=False, invert=False, west=2, north=3,
               calibration=dict(center=[0]*6, reach=[1]*6, inner=0, outer=0, gain=100,
                                radial=False, exponential=False, right=False))
BASE = {"version", "threshold", "swap", "invert"}
TIMING = {"doubleTapMs": (150, 650), "holdMs": (300, 1600)}
ALTERNATIVES = {"sequential", "doubleForHold"}
OPTIONAL = TIMING.keys() | ALTERNATIVES
EXTRA = dict(bindings={}, vibration=60, haptic=False, repeatDelay=380, repeatRate=95, sticky=False,
             motionSettings=dict(bias=[0, 0, 0], gain=100, invert=False, mode="off", hold=-1, touch="off"),
             lighting=dict(color="#007aff", brightness=50, mode="system"))


def compact(item):
    return json.dumps(item, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()


def numeric(value, low, high, integral=True):
    return (type(value) is int or not integral and type(value) is float) and low <= value <= high


def _curve(response):
    if (not isinstance(response, dict) or set(response) != {
            "inner", "outer", "gain", "noise", "radial", "invertX", "invertY", "exponential", "custom", "points"}
            or not numeric(response["inner"], 0, 40) or not numeric(response["outer"], 0, 30)
            or not numeric(response["noise"], 0, 10) or not numeric(response["gain"], 50, 200)
            or any(type(response[k]) is not bool for k in ("radial", "exponential", "invertX", "invertY", "custom"))):
        return False
    points = response["points"]
    return (isinstance(points, list) and len(points) == 3
            and all(numeric(v, 0, 100) for v in points) and points == sorted(points))


def _bindings(bindings):
    if not isinstance(bindings, dict) or len(bindings) > 32:
        return False
    for source, rule in bindings.items():
        if (source not in {str(n) for n in range(32)} or not isinstance(rule, dict) or not rule
                or set(rule) - {"tap", "hold", "double", "layer", "with", "chord"}
                or ("with" in rule) != ("chord" in rule)):
            return False
        for action, code in rule.items():
            if action == "with":
                if not numeric(code, 0, 31) or code == int(source):
                    return False
            elif not (numeric(code, -1, 25) or numeric(code, 101, 120)) or (code == 103 and action != "tap"):
                return False
    return True


def _motion_options(motion):
    if not isinstance(motion, dict):
        return False
    options = {"touchGain", "scroll", "invertX", "gestures"}
    if set(motion) - options != set(EXTRA["motionSettings"]):
        return False
    gestures = motion.get("gestures", {})
    return (numeric(motion.get("touchGain", 100), 10, 300)
            and type(motion.get("scroll", True)) is bool and type(motion.get("invertX", False)) is bool
            and isinstance(gestures, dict)
            and not set(gestures) - {"tap", "left", "right", "up", "down", "two"}
            and all(numeric(code, -1, 14) or numeric(code, 101, 102) or numeric(code, 114, 120)
                    for code in gestures.values()))


def validate(profile):
    if not isinstance(profile, dict) or not numeric(profile.get("version"), 1, 3):
        raise ValueError("Invalid version")
    if profile["version"] == 3:
        name = profile.get("name")
        values = profile.get("values")
        if (set(profile) != {"version", "name", "values"} or not isinstance(name, str)
                or not name.isprintable() or not name.strip() or len(name.encode("utf-16-le")) > 120
                or not isinstance(values, dict) or set(values) - OPTIONAL != (set(DEFAULT)-{"version"}) | set(EXTRA)
                or any(type(values[key]) is not bool for key in ALTERNATIVES if key in values)
                or any(not numeric(values[key], *limits) for key, limits in TIMING.items() if key in values)
                or not _bindings(values["bindings"]) or not numeric(values["vibration"], 0, 100)
                or not numeric(values["repeatDelay"], 180, 1200) or not numeric(values["repeatRate"], 40, 500)
                or type(values["sticky"]) is not bool or type(values["haptic"]) is not bool):
            raise ValueError("Invalid profile")
        validate({k: values[k] for k in DEFAULT if k != "version"} | {"version": 2})
        motion = values["motionSettings"]
        light = values["lighting"]
        if (not _motion_options(motion)
                or not isinstance(motion["bias"], list) or len(motion["bias"]) != 3
                or not all(numeric(v, -3, 3, False) for v in motion["bias"])
                or not numeric(motion["hold"], -1, 31) or not numeric(motion["gain"], 1, 400)
                or type(motion["invert"]) is not bool or motion["mode"] not in ("off", "cursor", "stick")
                or motion["touch"] not in ("off", "cursor", "gestures")
                or not isinstance(light, dict) or set(light) - {"indicators", "lowBattery"} != set(EXTRA["lighting"])
                or type(light.get("indicators", False)) is not bool or type(light.get("lowBattery", False)) is not bool
                or light["mode"] not in ("system", "color", "accent", "player", "battery", "off")
                or not isinstance(light["color"], str) or not re.fullmatch("#[a-fA-F0-9]{6}", light["color"])
                or not numeric(light["brightness"], 0, 100) or len(compact(profile)) > 7800):
            raise ValueError("Invalid feedback or motion settings")
        return profile
    expected = BASE if profile["version"] == 1 else set(DEFAULT)
    if (set(profile) != expected or not numeric(profile["threshold"], 25, 90)
            or type(profile["swap"]) is not bool or type(profile["invert"]) is not bool):
        raise ValueError("Invalid navigation profile")
    if profile["version"] == 1:
        return profile
    for key in ("west", "north"):
        if type(profile[key]) is not int or profile[key] not in (-1, 2, 3, 6, 9, 10):
            raise ValueError("Invalid action")
    cal = profile["calibration"]
    if (not isinstance(cal, dict) or set(cal)-{"tuning"} != set(DEFAULT["calibration"])
            or not numeric(cal["inner"], 0, 40) or not numeric(cal["outer"], 0, 30)
            or not numeric(cal["gain"], 50, 200)
            or any(type(cal[key]) is not bool for key in ("radial", "exponential", "right"))):
        raise ValueError("Invalid calibration")
    for key, low, high in [("center", -.3, .3), ("reach", .45, 1.3)]:
        values = cal[key]
        if not isinstance(values, list) or len(values) != 6 or not all(numeric(v, low, high, False) for v in values):
            raise ValueError("Invalid axis calibration")
    if "tuning" in cal:
        curves = cal["tuning"]
        if not isinstance(curves, list) or len(curves) != 4 or not all(_curve(c) for c in curves):
            raise ValueError("Invalid response curve")
    return profile


def upgrade(profile, name):
    if validate(profile)["version"] == 3:
        return profile
    values = {**DEFAULT, **EXTRA, **profile}
    values.pop("version")
    return validate({"version": 3, "name": name, "values": values})


def extract(device, full=False, name="Quickintosh"):
    keys = set(DEFAULT) if "calibration" in device else BASE
    if full:
        return validate({"version": 3, "name": name,
                         "values": {key: device[key] for key in (keys-{"version"}) | set(EXTRA) | (OPTIONAL & device.keys())}})
    return validate({"version": 2 if "calibration" in device else 1,
                     **{key: device[key] for key in keys-{"version"}}})


def transfer(player, profile=None, full=False, name="Quickintosh"):
    if profile is not None:
        validate(profile)
    with connect_manager() as stream:
        def receive():
            line = stream.readline(524288)
            if not line.endswith(b"\n"):
                raise ValueError()
            message = json.loads(line)
            if message.get("version") != 1 or message.get("type") in ("busy", "diagnostics"):
                raise ValueError()
            return message

        snapshot = receive()
        if snapshot.get("type") != "snapshot":
            raise ValueError()
        device = next(d for d in snapshot["devices"] if d["player"] == player)
        if profile is None:
            return extract(device, full, name)
        if snapshot["route"] != "observe":
            raise RuntimeError("Close the gaming panels before importing.")
        stream.write(b'{"version":1,"type":"route","route":"test"}\n')
        granted = receive()
        if granted.get("type") != "routingChanged" or granted.get("route") != "test":
            raise RuntimeError("Navigation is busy.")
        values = profile["values"] if profile["version"] == 3 else {k: v for k, v in profile.items() if k != "version"}
        command = {**values, "version": 1, "type": "profile", "id": device["id"]}
        stream.write(compact(command)+b"\n")
        for _ in range(32):
            message = receive()
            if message["type"] == "profileChanged" and message["changed"] == device["id"]:
                updated = next(d for d in message["devices"] if d["id"] == device["id"])
                if not all(updated[key] == values[key] for key in values):
                    break
                # A second import can connect before Qt has delivered the
                # disconnect. Return only once this client released the route.
                stream.write(b'{"version":1,"type":"route","route":"observe"}\n')
                for _ in range(32):
                    event = receive()
                    if event["type"] == "routingChanged" and event.get("route") == "observe":
                        return profile
                break
        raise ValueError()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["export", "import", "reset"])
    parser.add_argument("player", type=int)
    parser.add_argument("--navigation-only", action="store_true", help="Use the legacy v2 subset")
    parser.add_argument("--name", default="Quickintosh")
    args = parser.parse_args()
    try:
        profile = None
        if args.action == "import":
            data = sys.stdin.buffer.read(8193)
            if len(data) > 8192:
                raise ValueError()
            profile = json.loads(data)
        if args.action == "reset":
            profile = DEFAULT if args.navigation_only else upgrade(DEFAULT, args.name)
        sys.stdout.buffer.write(compact(transfer(args.player, profile, not args.navigation_only, args.name))+b"\n")
    except RuntimeError as error:
        sys.exit(str(error))
    except (OSError, KeyError, ValueError, TypeError, AttributeError, RecursionError, StopIteration):
        sys.exit("Invalid profile, unavailable player or controller manager")
