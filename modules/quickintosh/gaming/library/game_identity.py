"""Match observed game windows without persisting process data or launching them."""
import os
from pathlib import Path
import re

from gaming_session import SHARED

STEAM = re.compile(r"steam_app_([1-9][0-9]{0,19})")
# Generic runtimes can host many different games. They are never enough on
# their own, but a game-specific class or Steam ID can disambiguate them.
HOSTS = {"gamescope", "wine", "wine64", "java", "javaw.exe", "python", "python3"}
IGNORED = SHARED - HOSTS
WRAPPERS = SHARED | {"sh", "bash", "env", "zsh", "qs", "quickshell", "pwsh", "node",
                     "sleep", "true", "false", "nohup", "proton", "wine-preloader",
                     "wine64-preloader", "umu-run", "steam-runtime-launcher-service"}


def identity(value):
    if not isinstance(value, str) or len(value) > 400 or not value.isprintable():
        return ""
    return value.strip().casefold().removesuffix(".desktop")


def process_info(pid):
    if type(pid) is not int or not 1 < pid <= 2147483647:
        return "", ""
    path = Path("/proc")/str(pid)
    try:
        if path.stat().st_uid != os.getuid():
            return "", ""
        executable = os.readlink(path/"exe")
    except OSError:
        executable = ""
    steam = ""
    if Path(executable).name.casefold() in IGNORED:
        return executable, ""
    try:
        # Only consume Steam's numeric game identifiers. Never return any
        # other fields or send the executable path through shell IPC.
        with (path/"environ").open("rb") as stream:
            for field in stream.read(1024 * 1024).split(b"\0"):
                match = re.fullmatch(rb"Steam(?:App|Game)Id=([1-9][0-9]{0,19})", field)
                if match:
                    steam = match[1].decode("ascii")
                    if field.startswith(b"SteamAppId="):
                        break
    except OSError:
        pass
    return executable, steam


def resolve(window, library, config, facts, *, foreground=True, players=None):
    if not isinstance(window, dict) or not isinstance(window.get("ids"), list) or len(window["ids"]) > 12:
        raise ValueError("Invalid window")
    ids = {identity(value) for value in window["ids"]} - {""}
    pid = window.get("pid")
    if players and type(pid) is int and pid in players:
        return players[pid]
    if ids & (IGNORED | {"org.quickintosh.quickgaming.xbox", "org.quickintosh.quickgaming.geforce"}):
        return None
    # Never inspect the environment of unrelated desktop processes. Background
    # detection requires an explicit class match or Steam window identifier.
    executable, appid = process_info(window.get("pid")) if foreground else ("", "")
    binary = Path(executable).name.casefold()
    if binary in IGNORED:
        return None
    steam = {m[1] for value in ids if (m := STEAM.fullmatch(value))}
    if len(steam) > 1 or (steam and appid and appid not in steam):
        return None
    if steam or appid:
        # A numeric WM_CLASS identifies the window even for a non-Steam
        # shortcut launched through a compatibility wrapper.
        uid = "steam:" + (next(iter(steam)) if steam else appid)
        if uid in library or steam:
            return {"uid":uid, "name":"", "applications":["steam_app_"+uid[6:]],
                    "source":"steam", "available":False}
    ids -= WRAPPERS
    matches = {}
    metadata = config.get("metadata", {})
    for key, (_, _, argv, _) in library.items():
        meta = metadata.get(key) if isinstance(metadata, dict) else {}
        meta = meta if isinstance(meta, dict) else {}
        info = facts.get(key, {})
        manual = key.startswith("manual:")
        if manual:
            meta = {**config["manual"][key[7:]], **meta}
        if meta.get("media") is True:
            continue
        custom = identity(meta.get("application"))
        if custom and custom in ids:
            matches[key] = 4
        elif manual and argv and executable and binary not in WRAPPERS and os.path.realpath(argv[0]) == executable:
            matches[key] = 3
        elif ids.intersection(identity(app) for app in info.get("applications", ())):
            matches[key] = 2
        elif (manual and argv and identity(Path(argv[0]).name) in ids and
              Path(argv[0]).suffix.casefold() == ".exe"):
            matches[key] = 2
        elif not manual and info.get("installation") and executable and binary not in WRAPPERS:
            # A per-game installation directory is useful for native titles
            # with no WM class. Do not infer a game from /usr/bin or HOME.
            base = Path(info["installation"])
            if (base.is_absolute() and len(base.parts) >= 4 and base != Path.home()
                    and Path(executable).is_relative_to(base) and not key.startswith("desktop:")):
                matches[key] = 1
    if not matches:
        return None
    best = max(matches.values())
    chosen = [key for key in matches if matches[key] == best]
    return {"uid":chosen[0]} if len(chosen) == 1 else None
