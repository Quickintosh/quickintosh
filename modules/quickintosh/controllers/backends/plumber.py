"""Opt-in guard for one already managed gamepad. Never start or reconfigure the daemon."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import select
import signal
import sys
import time
import uuid

import yaml
from jeepney import DBusAddress, MatchRule, Properties, message_bus, new_method_call, DBusErrorResponse
from jeepney.wrappers import unwrap_msg
from jeepney.io.blocking import open_dbus_connection


SERVICE = "org.shadowblip.InputPlumber"
ROOT = "/org/shadowblip/InputPlumber"
COMPOSITE = "org.shadowblip.Input.CompositeDevice"
GAMEPAD = ("South", "East", "West", "North", "Select", "Guide", "Start", "LeftStick", "RightStick",
           "LeftBumper", "RightBumper", "DPadUp", "DPadDown", "DPadLeft", "DPadRight",
           "QuickAccess", "RightPaddle1", "LeftPaddle1", "RightPaddle2", "LeftPaddle2")
AXES = ("LeftStick", "RightStick")
KEYS = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") + ("Enter", "Tab", "Space", "Backspace", "Esc",
         "Left", "Right", "Up", "Down", "LeftShift", "LeftCtrl", "LeftAlt")
MODIFIERS = ("LeftShift", "LeftCtrl", "LeftAlt")
MOUSE = ("Left", "Right", "Middle", "Extra1", "Extra2")
DIRECTIONS = ("up", "down", "left", "right")
# DBus ActOn and Context are West and North respectively. Option is Start.
# Keep distinct edges, including a Quick Access press held alongside Start.
EVENTS = {"ui_accept": 0, "ui_back": 1, "ui_action": 2, "ui_context": 3, "ui_option": 6, "ui_select": 4,
          "ui_guide": 5, "ui_quick": 15, "ui_l3": 7, "ui_r3": 8, "ui_l1": 9, "ui_r1": 10, "ui_up": 11,
          "ui_osk": 119, "ui_screenshot": 116,
          "ui_down": 12, "ui_left": 13, "ui_right": 14, "ui_l2": 101, "ui_r2": 102}


class Unavailable(Exception):
    """Only stable, non-sensitive codes cross the process boundary."""


def event(source):
    if source.startswith("button:") and source[7:] in GAMEPAD and source[7:] != "Guide":
        return {"gamepad": {"button": source[7:]}}, "Gamepad:Button:"+source[7:]
    if source.startswith("axis:") and source[5:] in AXES:
        return {"gamepad": {"axis": {"name": source[5:]}}}, "Gamepad:Axis:"+source[5:]
    if source in ("trigger:LeftTrigger", "trigger:RightTrigger"):
        return {"gamepad": {"trigger": {"name": source[8:]}}}, "Gamepad:Trigger:"+source[8:]
    raise ValueError("Invalid source")


def translate(source, target):
    if not isinstance(source, str) or not isinstance(target, str) or len(target) > 96:
        raise ValueError("Invalid mapping")
    origin, required = event(source)
    outputs, capabilities = [], set()
    kind, _, name = target.partition(":")
    if target == "off":
        pass
    elif kind in ("button", "axis", "trigger"):
        output, cap = event(target)
        if source.startswith("axis:") != (kind == "axis"):
            raise ValueError("Invalid dimensions")
        outputs.append(output)
        capabilities.add(cap)
    elif target == "cursor" and source.startswith("axis:"):
        outputs.append({"mouse": {"motion": {"speed_pps": 800}}})
        capabilities.add("Mouse:Motion")
    elif source.startswith("axis:"):
        raise ValueError("Axis requires a two-dimensional output")
    elif kind == "direction" and name in DIRECTIONS:
        outputs.append({"gamepad": {"axis": {"name": "LeftStick", "direction": name}}})
        capabilities.add("Gamepad:Axis:LeftStick")
    elif kind == "key":
        keys = name.split("+")
        if len(keys) > 3 or len(set(keys)) != len(keys) or any(k not in MODIFIERS for k in keys[:-1]):
            raise ValueError("Invalid combination")
        for key in keys:
            if key not in KEYS:
                raise ValueError("Unknown key")
            outputs.append({"keyboard": "Key"+key})
            capabilities.add("Keyboard:Key"+key)
    elif kind == "mouse" and name in MOUSE:
        outputs.append({"mouse": {"button": name}})
        capabilities.add("Mouse:Button:"+name)
    elif kind == "wheel" and name in ("up", "down"):
        outputs.append({"mouse": {"wheel": {"direction": name}}})
        capabilities.add("Mouse:Wheel")
    elif kind == "move" and name in DIRECTIONS:
        outputs.append({"mouse": {"motion": {"direction": name, "speed_pps": 600}}})
        capabilities.add("Mouse:Motion")
    else:
        raise ValueError("Unsupported output")
    return {"name": source, "source_event": origin, "target_events": outputs}, required, capabilities


def rules(mapping):
    if not isinstance(mapping, dict) or len(mapping) > 23:
        raise ValueError("Invalid mapping list")
    return [translate(source, target) for source, target in mapping.items()]


def compile_profile(mapping, available, targets):
    entries = []
    if "Gamepad:Button:Guide" not in available:
        raise Unavailable("guide")
    for row, required, outputs in rules(mapping):
        if required not in available or outputs - targets:
            raise Unavailable("capability")
        entries.append(row)
    return {"version": 1, "kind": "DeviceProfile", "name": "Quickintosh "+uuid.uuid4().hex,
            "mapping": entries}


class LimitedLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent) or self.peek_event().anchor:
            raise Unavailable("profile")
        return super().compose_node(parent, index)


def decode_profile(text):
    if not isinstance(text, str) or len(text.encode()) > 131072:
        raise Unavailable("profile")
    data = yaml.load(text, Loader=LimitedLoader)
    if (not isinstance(data, dict) or data.get("version") != 1 or data.get("kind") != "DeviceProfile"
            or not isinstance(data.get("mapping"), list) or not isinstance(data.get("name"), str)
            or "target_devices" in data):
        raise Unavailable("profile")
    return data


def hidden_source(node):
    # Read provider-owned state only. Quickintosh never changes access to these nodes.
    if not re.fullmatch("/dev/input/event[0-9]{1,5}", node):
        return False
    original = Path(node)
    link = Path("/dev/inputplumber/by-hidden") / original.name
    moved = Path("/dev/inputplumber/sources") / original.name
    if not original.exists():
        return moved.is_char_device() and not os.access(moved, os.R_OK)
    return (original.is_char_device() and not os.access(original, os.R_OK)
            and link.is_symlink() and link.resolve() == original)


class Device:
    def __init__(self, connection, check_hidden=None):
        self.bus = connection
        self.check_hidden = check_hidden or hidden_source
        self.owner = self.rpc(message_bus.GetNameOwner(SERVICE))[0]
        self.manager = DBusAddress(ROOT+"/Manager", self.owner, "org.shadowblip.InputManager")
        order = self.get("GamepadOrder", self.manager)
        if len(order) != 1 or not re.fullmatch(ROOT+"/CompositeDevice[0-9]+", order[0]):
            raise Unavailable("ambiguous")
        self.address = DBusAddress(order[0], self.owner, COMPOSITE)
        self.identity = self.get("PersistentId")
        if not self.identity or self.get("InterceptMode") != 0:
            raise Unavailable("busy")
        paths = self.get("DbusDevices")
        if len(paths) != 1 or not re.fullmatch(ROOT+"/devices/target/dbus[0-9]+", paths[0]):
            raise Unavailable("ambiguous")
        self.endpoint = paths[0]
        self.sources = self.get("SourceDevicePaths")
        self.targets = self.get("TargetDevices")
        if not self.exclusive() or not self.targets:
            raise Unavailable("shared")
        self.original_text = self.call("GetProfileYaml")[0]
        self.original = decode_profile(self.original_text)
        if self.original["name"].startswith("Quickintosh "):
            raise Unavailable("busy")
        self.profile = None
        self.active = False
        self.pressed = set()
        self.changed = False
        self.intercepted = False

    def rpc(self, message):
        return unwrap_msg(self.bus.send_and_get_reply(message, timeout=1.5))

    def call(self, name, text=None):
        return self.rpc(new_method_call(self.address, name, "s" if text is not None else None,
                                        (text,) if text is not None else ()))

    def get(self, name, obj=None):
        return self.rpc(Properties(obj or self.address).get(name))[0][1]

    def mode(self, number):
        self.rpc(Properties(self.address).set("InterceptMode", "u", number))
        if self.get("InterceptMode") != number:
            raise Unavailable("interception")

    def exclusive(self):
        if not self.sources or len(self.sources) > 4:
            return False
        for node in self.sources:
            if not self.check_hidden(node):
                return False
            source = DBusAddress(ROOT+"/devices/source/"+Path(node).name, self.owner,
                                 "org.shadowblip.Input.Source.EventDevice")
            if self.get("DeviceClass", source) != "joystick" or self.get("DevicePath", source) != node:
                return False
        return True

    def same(self):
        return (self.rpc(message_bus.GetNameOwner(SERVICE))[0] == self.owner
                and self.get("PersistentId") == self.identity and self.get("SourceDevicePaths") == self.sources
                and self.get("TargetDevices") == self.targets and self.get("DbusDevices") == [self.endpoint])

    def verify(self):
        if (not self.same() or not self.exclusive() or self.get("GamepadOrder", self.manager) != [self.address.object_path]
                or self.get("ProfileName") != self.profile["name"]):
            raise Unavailable("changed")
        return self.get("InterceptMode")

    def load(self, text, expected):
        self.call("LoadProfileFromYaml", text)
        # The daemon updates the D-Bus interface asynchronously.
        for _ in range(30):
            if decode_profile(self.call("GetProfileYaml")[0]) == expected:
                return
            time.sleep(.02)
        raise Unavailable("profile")

    def begin(self, mapping):
        self.profile = compile_profile(mapping, set(self.get("Capabilities")), set(self.get("TargetCapabilities")))
        if (not self.same() or self.get("InterceptMode") != 0
                or self.call("GetProfileYaml")[0] != self.original_text):
            raise Unavailable("changed")
        self.changed = True
        self.load(json.dumps(self.profile), self.profile)
        if self.verify() != 0:
            raise Unavailable("busy")
        self.intercepted = True
        self.mode(1)

    def restore(self):
        if not self.changed:
            return
        if (self.rpc(message_bus.GetNameOwner(SERVICE))[0] != self.owner
                or self.get("PersistentId") != self.identity):
            raise Unavailable("changed")
        current = decode_profile(self.call("GetProfileYaml")[0])
        if current not in (self.profile, self.original):
            raise Unavailable("changed")
        # A profile reload and an interception change are independent. A
        # daemon can restore the original profile while still holding input.
        mode = self.get("InterceptMode")
        if mode and not (self.intercepted and mode in (1, 2)):
            raise Unavailable("changed")
        if mode:
            self.mode(0)
        if current != self.original:
            if decode_profile(self.call("GetProfileYaml")[0]) != self.profile:
                raise Unavailable("changed")
            self.load(self.original_text, self.original)
        if self.get("InterceptMode") != 0:
            raise Unavailable("interception")
        self.intercepted = False
        self.changed = False
        self.active = False
        self.pressed.clear()

    def overlay(self, enabled):
        mode = self.verify()
        if mode not in (1, 2):
            raise Unavailable("changed")
        if enabled and mode == 1:
            self.mode(2)
        if not enabled and mode == 2:
            self.mode(1)
        self.pressed.clear()
        self.active = enabled

    def event(self, name, value):
        code = EVENTS.get(name)
        if code is None:
            return None
        if value < .3:
            self.pressed.discard(code)
            return {"button": code, "down": False} if self.active else None
        if value < .6 or code in self.pressed:
            return None
        if not self.active:
            if code != 5 or self.verify() != 2:
                return None
            self.overlay(True)
            self.pressed.add(code)
            return {"overlay": True}
        if self.verify() != 2:
            raise Unavailable("changed")
        self.pressed.add(code)
        return {"button": code, "down": True}


def output(data):
    print(json.dumps(data), flush=True)


def read_control():
    line = sys.stdin.buffer.raw.readline(8193)
    if not line:
        return None
    if len(line) > 8192 or not line.endswith(b"\n"):
        raise ValueError()
    return json.loads(line)


def guard(device, mapping):
    rule = MatchRule(type="signal", sender=device.owner, path=device.endpoint,
                     interface="org.shadowblip.Input.DBusDevice", member="InputEvent")
    device.rpc(message_bus.AddMatch(rule))
    with device.bus.filter(rule, bufsize=1024) as events:
        announced = False
        try:
            device.begin(mapping)
            output({"managed": True})
            announced = True
            verify_at = time.monotonic()+1
            while True:
                sockets, _, _ = select.select([device.bus.sock, sys.stdin], [], [], 0 if events else .4)
                if sys.stdin in sockets:
                    command = read_control()
                    if command is None or command == {"stop": True}:
                        return
                    if not isinstance(command, dict) or set(command) != {"overlay"} or type(command["overlay"]) is not bool:
                        raise ValueError()
                    device.overlay(command["overlay"])
                    output({"overlay": device.active})
                while True:
                    try:
                        device.bus.recv_messages(timeout=0)
                    except TimeoutError:
                        break
                if len(events) == events.maxlen:
                    raise Unavailable("overrun")
                while events:
                    event = device.event(*events.popleft().body)
                    if event:
                        output(event)
                if time.monotonic() >= verify_at:
                    mode = device.verify()
                    if mode not in (1, 2) or device.active and mode != 2:
                        raise Unavailable("changed")
                    if mode == 2 and not device.active:
                        device.overlay(True)
                        output({"overlay": True})
                    verify_at = time.monotonic()+1
        finally:
            device.restore()
            if announced:
                output({"restored": True})


def run():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    with open_dbus_connection("SYSTEM") as connection:
        device = Device(connection)
        if sys.argv[1:] == ["--probe"]:
            output({"ready": True})
        elif sys.argv[1:] == ["--guard"]:
            guard(device, read_control())
        else:
            raise ValueError()


if __name__ == "__main__":
    try:
        run()
    except Unavailable as exc:
        output({"error": str(exc)})
        sys.exit(1)
    except (DBusErrorResponse, OSError, TypeError, KeyError, ValueError, RecursionError, yaml.YAMLError, EOFError):
        output({"error": "unavailable"})
        sys.exit(1)
