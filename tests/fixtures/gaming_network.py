"""Minimal BlueZ and NetworkManager test endpoints, only on a disposable D-Bus."""
import os
import pwd
from pathlib import Path
import re
from gi.repository import Gio, GLib

home = Path.home()
assert home.resolve() == home == Path.cwd()
assert home.parent in (Path("/tmp"), Path("/dev/shm"))
assert re.fullmatch("qi-review-gaming-[A-Za-z0-9]{8}", home.name)
assert os.getenv("QUICKINTOSH_ISOLATED") == "1" and os.getenv("WLR_BACKENDS") == "headless"
assert os.getenv("XDG_RUNTIME_DIR") == str(home/"run")
assert os.environ["DBUS_SYSTEM_BUS_ADDRESS"] == "unix:path="+str(home/"radio-bus")
assert (home/"radio-bus").is_socket()

nm = "org.freedesktop.NetworkManager"
base = "/org/freedesktop/NetworkManager"
device = base + "/Devices/1"
profile = base + "/Settings/7"
other = base + "/Settings/8"
checkpoint = base + "/Checkpoint/1"
old = base + "/ActiveConnection/1"
active = base + "/ActiveConnection/2"
hotspot = base + "/AccessPoint/1"
lounge = base + "/AccessPoint/2"
bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
station = {"current": old, "point": hotspot, "state": 0}
registrations = []


def output(call, signature="", *args):
    call.return_value(GLib.Variant("("+signature+")", args))


def method(conn, sender, path, interface, name, params, call):
    try:
        args = params.unpack()
        with open("network.actions", "a") as log:
            log.write(name+"\n")
        if name == "GetDevices":
            return output(call, "ao", [device])
        if name == "GetAllAccessPoints":
            return output(call, "ao", [hotspot, lounge])
        if name == "CheckConnectivity":
            assert station["current"] == old and station["point"] == hotspot
            return output(call, "u", 4)
        if name == "GetSettings":
            assert path == profile and not (home/"forgotten").exists()
            owner = pwd.getpwuid(os.getuid()).pw_name
            data = {"connection": {
                "type": GLib.Variant("s", "802-11-wireless"),
                "id": GLib.Variant("s", "Casa"),
                "uuid": GLib.Variant("s", "00000000-0000-4000-8000-000000000007"),
                "permissions": GLib.Variant("as", ["user:" + owner + ":"]),
                "autoconnect": GLib.Variant("b", not (home/"manual").exists()),
                "metered": GLib.Variant("i", int((home/"limited").exists()))},
                "802-11-wireless": {"ssid": GLib.Variant("ay", b"Casa")},
                "802-11-wireless-security": {"key-mgmt": GLib.Variant("s", "wpa-psk")}}
            return output(call, "a{sa{sv}}", data)
        if name == "Delete":
            assert path == profile and station["current"] == active
            assert (home/"limited").exists() and (home/"manual").exists()
            (home/"forgotten").touch()
            return output(call)
        if name == "CheckpointCreate":
            assert args == ([device], 40, 0) and station["current"] == old
            return output(call, "o", checkpoint)
        if name == "AddAndActivateConnection2":
            settings, radio, point, options = args
            assert radio == device and point == lounge
            assert settings["802-11-wireless"]["ssid"] == list("Sala".encode())
            assert settings["connection"]["autoconnect"] is False
            assert settings["connection"]["permissions"][0].startswith("user:")
            assert options == {"persist": "volatile"}
            assert settings["802-11-wireless-security"]["key-mgmt"] == "wpa-psk"
            password = settings["802-11-wireless-security"]["psk"]
            assert len(password) >= 8
            station.update(current=active, point=lounge, state=2 if password == "aaaaaaaa" else 4)
            return output(call, "ooa{sv}", other, active, {})
        if name == "DeactivateConnection":
            assert args == (active,)
            station.update(current="/", point="/", state=4)
            return output(call)
        if name == "CheckpointRollback":
            assert args == (checkpoint,)
            station.update(current=old, point=hotspot, state=0)
            return output(call, "a{su}", {device: 0})
        if name == "CheckpointDestroy":
            assert args == (checkpoint,) and station["current"] == active and station["state"] == 2
            (home/"connected").touch()
            return output(call)
        raise AssertionError
    except Exception:
        # No credential or raw D-Bus parameters on any output path.
        (home/"network.rejected").touch()
        call.return_dbus_error(nm+".Failed", "Unexpected operation")


def serve(path, interface, methods, props, handler=method):
    text = '<node><interface name="'+interface+'">'
    for name, (inputs, outputs) in methods.items():
        text += '<method name="'+name+'">'
        for direction, items in (("in", inputs), ("out", outputs)):
            for arg in items:
                text += f'<arg direction="{direction}" type="{arg}"/>'
        text += '</method>'
    for name, (kind, _) in props.items():
        text += f'<property name="{name}" type="{kind}" access="read"/>'
    text += '</interface></node>'

    def get_prop(conn, sender, obj, iface, name):
        sig, value = props[name]
        return GLib.Variant(sig, value() if callable(value) else value)

    info = Gio.DBusNodeInfo.new_for_xml(text).interfaces[0]
    registrations.append(bus.register_object(path, info, handler, get_prop, None))


serve(base, nm, {
    "GetDevices": ([], ["ao"]),
    "CheckConnectivity": ([], ["u"]),
    "CheckpointCreate": (["ao", "u", "u"], ["o"]),
    "CheckpointRollback": (["o"], ["a{su}"]),
    "CheckpointDestroy": (["o"], []),
    "AddAndActivateConnection2": (["a{sa{sv}}", "o", "o", "a{sv}"], ["o", "o", "a{sv}"]),
    "DeactivateConnection": (["o"], []),
}, {"WirelessEnabled": ("b", True), "ConnectivityCheckEnabled": ("b", True),
    "ActiveConnections": ("ao", lambda: [station["current"]])})
serve(profile, nm+".Settings.Connection", {"GetSettings": ([], ["a{sa{sv}}"]), "Delete": ([], [])},
      {"Unsaved": ("b", False), "Flags": ("u", 0)})
serve(old, nm+".Connection.Active", {}, {"Connection": ("o", profile)})
serve(device, nm+".Device", {}, {
    "DeviceType": ("u", 2), "Managed": ("b", True),
    "Ip4Connectivity": ("u", 2), "Ip6Connectivity": ("u", 1),
    "ActiveConnection": ("o", lambda: station["current"]),
    "AvailableConnections": ("ao", lambda: [] if (home/"forgotten").exists() else [profile])})
serve(device, nm+".Device.Wireless", {"GetAllAccessPoints": ([], ["ao"])},
      {"ActiveAccessPoint": ("o", lambda: station["point"])})
for num, name, addr in [(hotspot, "Casa", "01"), (lounge, "Sala", "02")]:
    serve(num, nm+".AccessPoint", {}, {
        "HwAddress": ("s", "02:00:00:00:00:"+addr), "Ssid": ("ay", name.encode()), "Mode": ("u", 2),
        "Flags": ("u", 1), "RsnFlags": ("u", 0x100), "WpaFlags": ("u", 0)})
serve(active, nm+".Connection.Active", {}, {"State": ("u", lambda: station["state"]), "Connection": ("o", other)})
reply = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                      "RequestName", GLib.Variant("(su)", (nm, 0)), None,
                      Gio.DBusCallFlags.NONE, 2000, None)
assert reply.unpack() == (1,)
# A private adapter, one remembered controller and one unpaired headset.
# No calls leave this bus. BlueZ reports actual changes via PropertiesChanged.
blue = "org.bluez"
manager = "org.freedesktop.DBus.ObjectManager"
adapter = "/org/bluez/hci0"
pad = adapter + "/dev_02_00_00_00_10_01"
phones = adapter + "/dev_02_00_00_00_10_02"
radio = {adapter: {blue+".Adapter1": {
    "Address": ("s", "02:00:00:00:10:00"), "Name": ("s", "Console"), "Alias": ("s", "Console"),
    "Powered": ("b", True), "Discovering": ("b", False), "Pairable": ("b", True),
    "PairableTimeout": ("u", 0), "DiscoverableTimeout": ("u", 0), "Discoverable": ("b", False)}}}
join = "joinSearch" in os.environ.get("QI_SURFACES", "").split()
for path, name, paired in ((pad, "DualSense", not join), (phones, "Studio", False)):
    radio[path] = {blue+".Device1": {
        "Adapter": ("o", adapter), "Address": ("s", path.split("dev_")[1].replace("_", ":")),
        "Name": ("s", name), "Alias": ("s", name), "Icon": ("s", "input-gaming" if path == pad else "audio-headset"),
        "Connected": ("b", paired), "Paired": ("b", paired), "Bonded": ("b", paired),
        "Blocked": ("b", False), "Trusted": ("b", paired), "WakeAllowed": ("b", False)},
        blue+".Battery1": {"Percentage": ("y", 84 if paired else 45)}}


def signal(path, interface, key, value):
    props = radio[path][interface]
    kind = props[key][0]
    props[key] = (kind, value)
    bus.emit_signal(None, path, "org.freedesktop.DBus.Properties", "PropertiesChanged",
                    GLib.Variant("(sa{sv}as)", (interface, {key: GLib.Variant(kind, value)}, [])))


def bluetooth(conn, sender, path, interface, name, params, call):
    if name == "GetManagedObjects":
        return output(call, "a{oa{sa{sv}}}", {
            obj: {key: {k: GLib.Variant(*v) for k, v in data.items()} for key, data in interfaces.items()}
            for obj, interfaces in radio.items()})
    with open("blue.actions", "a") as log:
        log.write(name+" "+path+"\n")
    if path == adapter and name in ("StartDiscovery", "StopDiscovery"):
        signal(path, interface, "Discovering", name == "StartDiscovery")
    elif path == adapter and name == "RemoveDevice" and params.unpack() == (phones,) and phones in radio:
        signal(phones, blue+".Device1", "Connected", False)
        signal(phones, blue+".Device1", "Paired", False)
        bus.emit_signal(None, "/", manager, "InterfacesRemoved",
                        GLib.Variant("(oas)", (phones, list(radio.pop(phones)))))
    elif path == (pad if join else phones) and name == "Pair":
        signal(path, interface, "Bonded", True)
        signal(path, interface, "Paired", True)
    elif path == (pad if join else phones) and name in ("Connect", "Disconnect"):
        signal(path, interface, "Connected", name == "Connect")
    else:
        (home/"blue.rejected").touch()
        return call.return_dbus_error(blue+".Error.Failed", "Unexpected operation")
    output(call)


serve("/", manager, {"GetManagedObjects": ([], ["a{oa{sa{sv}}}"])}, {}, bluetooth)
for path, interfaces in radio.items():
    for iface, props in interfaces.items():
        names = ("StartDiscovery", "StopDiscovery") if path == adapter else (
            ("Pair", "Connect", "Disconnect") if iface.endswith("Device1") else ())
        methods = {name: ([], []) for name in names}
        if path == adapter:
            methods["RemoveDevice"] = (["o"], [])
        serve(path, iface, methods, props, bluetooth)
reply = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                      "RequestName", GLib.Variant("(su)", (blue, 0)), None,
                      Gio.DBusCallFlags.NONE, 2000, None)
assert reply.unpack() == (1,)
(home/"radio-ready").touch()
GLib.MainLoop().run()
