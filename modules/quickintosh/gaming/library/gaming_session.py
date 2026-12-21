"""QuickGaming session lifetime. No polling, desktop automation or persisted options."""
import json
import os
from pathlib import Path
import re
import secrets
import signal
import socket
import struct
import sys


ADDRESS = re.compile(r"0x[0-9a-f]{1,16}")
APP = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._+-]{0,199}")
# A launcher, web browser or runtime is never a proxy for the selected game.
SHARED = {"steam", "steamwebhelper", "heroic", "com.heroicgameslauncher.hgl", "lutris",
          "net.lutris.lutris", "epicgameslauncher", "com.epicgames.launcher", "bottles",
          "com.usebottles.bottles", "faugus-launcher", "wine", "wine64", "gamescope",
          "explorer.exe", "wineboot.exe", "wineserver", "flatpak", "services.exe", "com.valvesoftware.steam",
          "epic-games-launcher", "epicgameslauncher.exe", "io.github.faugus.faugus-launcher",
          "firefox", "org.mozilla.firefox", "google-chrome", "chromium", "chromium-browser", "brave-browser",
          "org.quickshell", "org.quickintosh.quickgaming", "org.quickintosh.settings", "kitty", "alacritty",
          "foot", "xterm", "python", "python3", "java", "javaw.exe", "steam.exe", "steamwebhelper.exe",
          "steamwebhelper.sh", "steam-runtime-launcher-interface", "steam.sh", "hl2_launcher.exe",
          "discord", "discordcanary", "com.discordapp.discord", "msedge", "msedge.exe", "chrome.exe",
          "firefox.exe", "org.chromium.chromium", "com.google.chrome", "com.brave.browser", "brave.exe",
          "com.microsoft.edge", "org.mozilla.firefoxdeveloperedition", "google-chrome-stable", "vivaldi-stable",
          "org.gnome.nautilus", "org.kde.dolphin", "thunar", "org.kde.konsole", "org.wezfurlong.wezterm"}


def compositor():
    base = Path(os.environ["XDG_RUNTIME_DIR"])
    signature = os.environ["HYPRLAND_INSTANCE_SIGNATURE"]
    if not base.is_absolute() or not re.fullmatch("[A-Za-z0-9_-]{1,140}", signature):
        raise ValueError("Invalid session")
    parent = base/"hypr"/signature
    for folder in (base, parent):
        if folder.is_symlink() or folder.stat().st_uid != os.getuid():
            raise ValueError("Invalid session")
    return parent/".socket.sock"


def send(connection, message):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(3)
        client.connect(str(connection))
        _, owner, _ = struct.unpack("3i", client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if owner != os.getuid():
            raise ValueError("Unexpected compositor")
        client.sendall(("quickgaming " + message).encode("ascii"))
        return client.recv(1024).strip() == b"ok"


def steam_window_classes(appid):
    # Proton can publish the installed executable instead of steam_app_N.
    # Use only the matching installation's file, never a display title or art ID.
    from app_catalog import AppCatalog
    catalog = AppCatalog()
    catalog._steam({})
    folder = catalog.steam_local.get(appid, {}).get("installation")
    if not folder:
        return []
    directory = Path(folder)
    name = directory.name
    if not APP.fullmatch(name) or len(name) < 4 or name.casefold() in SHARED:
        return []
    executable = directory / (name + ".exe")
    if executable.is_symlink() or not executable.is_file() or executable.name.lower() in SHARED:
        return []
    return [executable.name.lower()]


def launch_command(request, token):
    steam = request.get("uid", "")
    direct = request.get("streaming") is True or (isinstance(steam, str) and steam.startswith(("manual:", "emulator:")))
    if request.get("streaming") is True:
        steam = ""
    steam = steam[6:] if isinstance(steam, str) and re.fullmatch(r"steam:[1-9][0-9]{0,19}", steam) else "-"
    items = request.get("applications", [])
    if not isinstance(items, list):
        raise ValueError("Invalid applications")
    apps = []
    for value in items:
        if not isinstance(value, str) or not APP.fullmatch(value):
            continue
        value = value.lower().removesuffix(".desktop")
        if value in SHARED or steam != "-" and value != "steam_app_"+steam and not request.get("custom"):
            continue
        if value and value not in apps:
            apps.append(value)
    if steam != "-" and not request.get("custom"):
        for key in ["steam_app_" + steam, *steam_window_classes(steam)]:
            if key not in apps:
                apps.append(key)
    # A desktop class can be shared by processes that the user never
    # launched. Supervised games must always inherit the private key.
    # When the player supplied an app ID, require both signals. Under
    # Gamescope we see the outer compositor, not the game's app ID.
    mode = ["--tracked"] if direct else []
    if direct and apps and request.get("custom") is True and request.get("nested") is not True:
        mode.append("--expect")
    if request.get("media") is True:
        mode.append("--media")
    return " ".join(["launch", token, steam, *mode, *apps[:12]])


def boost():
    """A transient D-Bus hold releases even on a crash or profile override."""
    try:
        from jeepney import DBusAddress, new_method_call, message_bus, DBusErrorResponse
        from jeepney.io.blocking import open_dbus_connection
        from jeepney.wrappers import unwrap_msg
    except ImportError:
        return None
    try:
        bus = open_dbus_connection(bus="SYSTEM")
    except (OSError, ValueError, RuntimeError, DBusErrorResponse):
        return None
    for name in ("org.freedesktop.UPower.PowerProfiles", "net.hadess.PowerProfiles"):
        try:
            owner, = unwrap_msg(bus.send_and_get_reply(message_bus.GetNameOwner(name), timeout=1))
            address = DBusAddress("/" + name.replace(".", "/"), owner, name)
            call = new_method_call(address, "HoldProfile", "sss", ("performance", "QuickGaming", "org.quickintosh.QuickGaming"))
            cookie, = unwrap_msg(bus.send_and_get_reply(call, timeout=1))
            if type(cookie) is int:
                return bus
        except (OSError, ValueError, RuntimeError, DBusErrorResponse):
            continue
    bus.close()
    return None


def output(**message):
    print(json.dumps(message), flush=True)


def entry_command(output_name, address=None, pid=None):
    if not re.fullmatch(r"[a-zA-Z0-9_.:+-]{1,150}", output_name):
        raise ValueError("Unknown monitor")
    if address is None and pid is None:
        return f"enter {os.getppid()} {output_name}"
    if (not isinstance(address, str) or not ADDRESS.fullmatch(address) or not int(address, 16)
            or not re.fullmatch(r"[1-9][0-9]{0,9}", str(pid)) or not 1 < int(pid) <= 2147483647):
        raise ValueError("Invalid game window")
    # A distinct verb is important. An older compositor must reject the
    # request instead of ignoring extra arguments and switching workspaces.
    return f"attach {os.getppid()} {output_name} {address} {pid}"


def run(output_name, address=None, pid=None):
    entry = entry_command(output_name, address, pid)
    connection = compositor()
    if not send(connection, entry):
        raise RuntimeError("Missing compositor feature or focus changed")
    power = None
    try:
        output(ready=True, attached=address or "")
        power = boost()
        output(boost=bool(power))
        while raw := sys.stdin.buffer.readline(8193):
            if len(raw) > 8192 or not raw.endswith(b"\n"):
                raise ValueError("Invalid session request")
            request = json.loads(raw)
            if not isinstance(request, dict):
                raise ValueError("Invalid session request")
            action = request.get("action")
            if action == "leave":
                break
            if action == "launch":
                token = secrets.token_hex(16)
                ok = send(connection, launch_command(request, token))
                output(launch=token if ok else "")
            elif action == "reset":
                if not send(connection, "reset"):
                    break
                output(reset=True)
            elif action == "remember":
                target = request.get("address")
                pid = request.get("pid")
                if (not isinstance(target, str) or not ADDRESS.fullmatch(target) or not int(target, 16)
                        or type(pid) is not int or not 1 < pid <= 2147483647):
                    raise ValueError("Invalid background game")
                output(remembered=target, ok=send(connection, f"remember {target} {pid}"))
            elif action in ("store", "restore", "close", "select", "focus") and ADDRESS.fullmatch(str(request.get("address", ""))):
                ok = send(connection, action + " " + request["address"])
                if action == "select":
                    output(selected=ok)
                else:
                    output(switch=action, address=request["address"], ok=ok)
            else:
                raise ValueError("Unexpected operation")
    finally:
        try:
            if power:
                power.close()
        finally:
            send(connection, "leave")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        if len(sys.argv) not in (2, 4):
            raise ValueError("Invalid arguments")
        run(*sys.argv[1:])
    except (ValueError, OSError, KeyError, IndexError, RecursionError, RuntimeError, TypeError):
        sys.exit(1)
