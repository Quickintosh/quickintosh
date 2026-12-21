"""One explicit Wi-Fi operation over NetworkManager's system bus.

Input is a single JSON object on a private pipe. Never log the payload, D-Bus
exception text or connection dictionaries. New profiles are per-user and start
in memory. Activation never rewrites an existing profile. Separate explicit
actions can manage one saved, private profile after rechecking its identity.
"""
import hashlib
import json
import os
import pwd
import re
import subprocess
import sys
import time

NM = "org.freedesktop.NetworkManager"
BASE = "/org/freedesktop/NetworkManager"
DEVICE = NM + ".Device"
RADIO = DEVICE + ".Wireless"
AP = NM + ".AccessPoint"
PROFILE = NM + ".Settings.Connection"
ACTIVE = NM + ".Connection.Active"
PROPS = "org.freedesktop.DBus.Properties"
SSID = "802-11-wireless"
SECURITY = SSID + "-security"


class NetworkError(Exception):
    """A fixed message key. Never includes an SSID, password or address."""


def validate_text(value, limit):
    if not isinstance(value, str) or not value or len(value.encode("utf-8")) > limit:
        raise NetworkError("invalid")
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise NetworkError("invalid")
    return value


def protection(point):
    flags = point.get("WpaFlags", 0) | point.get("RsnFlags", 0)
    if flags & (0x200 | 0x2000):
        return "enterprise"
    if flags & 0x400:
        return "sae"
    if flags & 0x100:
        return "wpa-psk"
    if flags & (0x800 | 0x1000):
        return "owe"
    if flags or point.get("Flags", 0) & 1:
        return "unsupported"
    return "open"


def credentials(mode, password):
    if not isinstance(password, str):
        raise NetworkError("password")
    if mode in ("open", "owe"):
        if password:
            raise NetworkError("changed")
        return
    if mode not in ("wpa-psk", "sae"):
        raise NetworkError("unsupported")
    if not password or any(ord(c) < 32 or ord(c) == 127 for c in password):
        raise NetworkError("password")
    if mode == "wpa-psk" and not (8 <= len(password.encode()) <= 63 or
                                 re.fullmatch(r"[0-9a-fA-F]{64}", password)):
        raise NetworkError("password")
    if len(password.encode()) > 256:
        raise NetworkError("password")


def connection_settings(name, mode, password, hidden, remember):
    from gi.repository import GLib
    var = GLib.Variant
    user = pwd.getpwuid(os.getuid()).pw_name
    if not user or ":" in user:
        raise NetworkError("permission")
    credentials(mode, password)
    values = {
        "connection": {
            "type": var("s", SSID), "id": var("s", name),
            "permissions": var("as", ["user:" + user + ":"]),
            "autoconnect": var("b", remember),
        },
        SSID: {"ssid": var("ay", name.encode()), "mode": var("s", "infrastructure"),
               "hidden": var("b", hidden)},
    }
    if mode != "open":
        values[SECURITY] = {"key-mgmt": var("s", mode)}
        if password:
            values[SECURITY]["psk"] = var("s", password)
    return values


class Network:
    def __init__(self):
        from gi.repository import Gio
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

    def call(self, path, interface, method, signature=None, values=()):
        from gi.repository import Gio, GLib
        args = GLib.Variant(signature, values) if signature else None
        try:
            return self.bus.call_sync(NM, path, interface, method, args, None,
                                      Gio.DBusCallFlags.NO_AUTO_START,
                                      16000 if method == "CheckConnectivity" else 3500, None).unpack()
        except GLib.Error as ex:
            name = Gio.DBusError.get_remote_error(ex) or ""
            if name.endswith(("PermissionDenied", "NotAuthorized", "AccessDenied")):
                raise NetworkError("permission") from None
            raise NetworkError("unavailable") from None

    def get(self, path, interface, key):
        return self.call(path, PROPS, "Get", "(ss)", (interface, key))[0]

    def radios(self):
        for path in self.call(BASE, NM, "GetDevices")[0]:
            if self.get(path, DEVICE, "DeviceType") == 2 and self.get(path, DEVICE, "Managed"):
                yield path

    def locate(self, name, address):
        if not isinstance(address, str) or not re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", address):
            raise NetworkError("changed")
        for device in self.radios():
            for path in self.call(device, RADIO, "GetAllAccessPoints")[0]:
                try:
                    if self.get(path, AP, "HwAddress").lower() != address.lower():
                        continue
                    point = self.call(path, PROPS, "GetAll", "(s)", (AP,))[0]
                except NetworkError:
                    continue  # An access point can disappear during discovery.
                if bytes(point["Ssid"]) == name.encode() and point.get("Mode") == 2:
                    return device, path, protection(point)
        raise NetworkError("changed")

    def lookup(self, device, name, mode):
        matches = []
        for path in self.get(device, DEVICE, "AvailableConnections"):
            # An unreadable candidate is not proof of a unique match.
            settings = self.call(path, PROFILE, "GetSettings")[0]
            profile = settings.get(SSID, {})
            if bytes(profile.get("ssid", [])) != name.encode():
                continue
            secure = settings.get(SECURITY)
            auth = secure.get("key-mgmt", "") if secure is not None else "open"
            if auth == mode or (mode == "enterprise" and auth in ("wpa-eap", "wpa-eap-suite-b-192")):
                matches.append((path, settings))
        if len(matches) > 1:
            raise NetworkError("ambiguous")
        if not matches:
            raise NetworkError("missing")
        return matches[0]

    def saved(self, device, name, mode):
        return self.lookup(device, name, mode)[0]

    def check(self, device, point):
        if self.get(device, RADIO, "ActiveAccessPoint") != point:
            raise NetworkError("changed")
        current = self.get(device, DEVICE, "ActiveConnection")
        if current == "/":
            raise NetworkError("changed")
        if not self.get(BASE, NM, "ConnectivityCheckEnabled"):
            return {"connectivity": "unknown"}
        # The returned number describes the whole machine, possibly Ethernet
        # or a VPN. Only display the per-device results for the selected AP.
        self.call(BASE, NM, "CheckConnectivity")
        states = {self.get(device, DEVICE, key) for key in ("Ip4Connectivity", "Ip6Connectivity")}
        if (self.get(device, RADIO, "ActiveAccessPoint") != point or
                self.get(device, DEVICE, "ActiveConnection") != current):
            raise NetworkError("changed")
        for value, label in ((4, "full"), (2, "portal"), (3, "limited"), (1, "none")):
            if value in states:
                return {"connectivity": label}
        return {"connectivity": "unknown"}

    def details(self, device, point, name, mode):
        active = self.get(device, RADIO, "ActiveAccessPoint") == point
        status = {"active": active}
        try:
            path, settings = self.lookup(device, name, mode)
        except NetworkError as ex:
            if str(ex) != "missing":
                raise
            return status, None
        status["known"] = True
        data = settings.get("connection", {})
        owner = pwd.getpwuid(os.getuid()).pw_name
        identity = data.get("uuid", "")
        if (mode not in ("open", "owe", "wpa-psk", "sae") or data.get("type") != SSID or
                not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", identity) or
                data.get("permissions") != ["user:" + owner + ":"] or data.get("read-only") or
                settings[SSID].get("mode", "infrastructure") != "infrastructure" or
                "802-1x" in settings or self.get(path, PROFILE, "Unsaved") or self.get(path, PROFILE, "Flags")):
            return status, None
        # A second adapter can have the same SSID or even the same profile.
        # Its active connection must not be removed from this details page.
        current = self.get(device, DEVICE, "ActiveConnection")
        users = [p for p in self.get(BASE, NM, "ActiveConnections") if self.get(p, ACTIVE, "Connection") == path]
        if users != ([current] if active else []):
            return status, None
        auto = data.get("autoconnect", True)
        meter = data.get("metered", 0)
        if type(auto) is not bool or type(meter) is not int or meter not in (0, 1, 2):
            return status, None
        # Bind the confirmation to the exact profile, AP, device and visible
        # settings. No SSID, path or UUID needs to cross back into the UI.
        revision = [device, point, mode, path, identity, active, current, auto, meter, data.get("id")]
        stamp = hashlib.sha256(json.dumps(revision).encode()).hexdigest()
        status.update(stamp=stamp, auto=auto, metered=meter)
        return status, path

    @staticmethod
    def modify(path, key, value):
        # Use a property edit, not replacement of a settings dictionary.
        # GetSettings omits secrets. Never fetch them or pass them to nmcli.
        if key == "auto" and type(value) is bool:
            option, argument = "connection.autoconnect", "yes" if value else "no"
        elif key == "metered" and type(value) is int and value in (0, 1, 2):
            option, argument = "connection.metered", ("unknown", "yes", "no")[value]
        else:
            raise NetworkError("invalid")
        try:
            result = subprocess.run(
                ["nmcli", "--wait", "5", "connection", "modify", "path", path, option, argument],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=7)
        except (OSError, subprocess.TimeoutExpired):
            raise NetworkError("unavailable") from None
        if result.returncode != 0:
            raise NetworkError("notUpdated")

    def run(self, request):
        op = request.get("op")
        if op not in ("details", "check", "change", "forget"):
            return self.join(request)
        name = validate_text(request.get("name"), 32)
        device, point, mode = self.locate(name, request.get("address"))
        if mode != request.get("mode"):
            raise NetworkError("changed")
        if op == "check":
            return self.check(device, point)
        status, path = self.details(device, point, name, mode)
        if op == "details":
            return status
        if not path or status["stamp"] != request.get("stamp"):
            raise NetworkError("changed")
        if op == "forget":
            if request.get("confirmed") is not True:
                raise NetworkError("invalid")
            self.call(path, PROFILE, "Delete")
            return {"forgotten": True}
        key, value = request.get("key"), request.get("value")
        self.modify(path, key, value)
        updated, target = self.details(device, point, name, mode)
        if target != path or updated.get(key) != value:
            raise NetworkError("notUpdated")
        return updated

    def wait(self, active):
        deadline = time.monotonic() + 26
        while time.monotonic() < deadline:
            state = self.get(active, ACTIVE, "State")
            if state == 2:
                return
            if state in (3, 4):
                break
            time.sleep(.28)
        raise NetworkError("failed")

    def join(self, request):
        name = validate_text(request.get("name"), 32)
        operation = request.get("op")
        if operation not in ("saved", "join", "hidden"):
            raise NetworkError("invalid")
        if operation == "hidden":
            mode = request.get("mode")
            if mode not in ("open", "wpa-psk", "sae"):
                raise NetworkError("unsupported")
            device, point = next(self.radios(), ""), "/"
            if not device:
                raise NetworkError("unavailable")
        else:
            device, point, mode = self.locate(name, request.get("address"))
            if point == self.get(device, RADIO, "ActiveAccessPoint"):
                return {"connected": True}
        remember = request.get("remember") is True
        saved = operation == "saved"
        if operation != "hidden" and mode != request.get("mode"):
            raise NetworkError("changed")
        if saved:
            existing = self.saved(device, name, mode)
        else:
            if mode in ("unsupported", "enterprise"):
                raise NetworkError("unsupported")
            settings = connection_settings(name, mode, request.get("password", ""),
                                           operation == "hidden", remember)
        previous = self.get(device, DEVICE, "ActiveConnection")
        # Confirm the link the player saw before typing the password. A roam
        # within a network is safe. Never replace an unexpected active SSID.
        if previous != "/":
            old = self.get(device, RADIO, "ActiveAccessPoint")
            expected = request.get("previous")
            if not expected or old == "/" or bytes(self.get(old, AP, "Ssid")) != expected.encode():
                raise NetworkError("changed")
        checkpoint = None
        if previous != "/":
            # A timeout also covers loss of the shell mid-switch. A policy
            # refusal leaves the old link in place, without a privileged retry.
            checkpoint, = self.call(BASE, NM, "CheckpointCreate", "(aouu)", ([device], 40, 0))
        profile = None
        active = None
        try:
            if saved:
                active, = self.call(BASE, NM, "ActivateConnection", "(ooo)", (existing, device, point))
            else:
                from gi.repository import GLib
                options = {"persist": GLib.Variant("s", "memory" if remember else "volatile")}
                profile, active, _ = self.call(BASE, NM, "AddAndActivateConnection2",
                                              "(a{sa{sv}}ooa{sv})", (settings, device, point, options))
            self.wait(active)
            if self.get(device, DEVICE, "ActiveConnection") != active:
                raise NetworkError("changed")
            if checkpoint:
                self.call(BASE, NM, "CheckpointDestroy", "(o)", (checkpoint,))
        except NetworkError:
            if active:
                try:
                    self.call(BASE, NM, "DeactivateConnection", "(o)", (active,))
                except NetworkError:
                    pass
            if checkpoint:
                try:
                    self.call(BASE, NM, "CheckpointRollback", "(o)", (checkpoint,))
                except NetworkError:
                    pass  # Its expiry is a second, independent rollback.
            if profile and remember:
                try:
                    self.call(profile, PROFILE, "Delete")
                except NetworkError:
                    pass
            raise
        if remember and profile:
            try:
                self.call(profile, PROFILE, "Save")
            except NetworkError:
                return {"connected": True, "warning": "unsaved"}
        return {"connected": True}


def main():
    try:
        raw = sys.stdin.buffer.readline(8193)
        if len(raw) > 8192:
            raise NetworkError("invalid")
        request = json.loads(raw)
        if not isinstance(request, dict):
            raise NetworkError("invalid")
        result = Network().run(request)
    except NetworkError as ex:
        result = {"error": str(ex)}
    except Exception:
        result = {"error": "unavailable"}
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
