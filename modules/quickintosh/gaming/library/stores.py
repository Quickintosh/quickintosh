"""Local game origins and documented launcher protocols. Never import a launch command."""
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import quote, unquote

from providers import identifier, name_ok, read_bytes


EPIC_APP = "com.epicgames.launcher"
FAUGUS_APP = "io.github.Faugus.faugus-launcher"
ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,179}")
STORES = {"epic": "Epic Games Store", "egs": "Epic Games Store", "legendary": "Epic Games Store",
          "nile": "Amazon Games", "amazon": "Amazon Games", "ea": "EA app", "origin": "EA app",
          "gog": "GOG", "steam": "Steam", "ubisoft": "Ubisoft Connect", "uplay": "Ubisoft Connect",
          "battlenet": "Battle.net", "battle.net": "Battle.net", "itch": "itch.io"}
LAUNCHERS = {"steam": "Steam", "epic": "Epic Games Launcher", "heroic": "Heroic", "faugus": "Faugus",
             "lutris": "Lutris", "bottles": "Bottles", "legendary": "Legendary"}


def data_dir(home):
    path = Path(os.getenv("XDG_DATA_HOME") or home/".local/share")
    return path if path.is_absolute() else home/".local/share"


def read_json(path, limit=8388608):
    try:
        return json.loads(read_bytes(path, limit))
    except (OSError, ValueError, RecursionError):
        return None


def field(value, limit=256):
    return value if isinstance(value, str) and len(value) <= limit and value.isprintable() else ""


def location(value):
    path = Path(field(value, 4096))
    return str(path) if path.is_absolute() and ".." not in path.parts and path != Path("/") else ""


def describe(entry):
    """Identify known desktop integrations without executing or returning their Exec lines."""
    line = entry.get("Exec", "")
    flatpak = entry.get("X-Flatpak", "")
    info = {"launcher": field(flatpak), "package": "flatpak" if flatpak else "desktop"}
    if match := re.search(r"heroic://launch\?appName=([\w.-]+)&runner=(legendary|gog|nile)\b", line):
        info.update(store=STORES[match[2]], launcher="Heroic", originId=match[1])
    elif match := epic_address(line):
        info.update(launcher=LAUNCHERS["epic"], store=STORES["epic"], originId=match.split(":")[-1])
    elif re.search(r"\blutris:rungame(id)?/", line):
        info.update(launcher="Lutris")
    elif re.search(r"\bbottles-cli\s", line):
        info.update(launcher="Bottles")
    elif re.search(r"\bfaugus-launcher\b.* --game ", line):
        info.update(launcher="Faugus")
    return info


def epic_address(line):
    match = re.search(r"com\.epicgames\.launcher://apps/([A-Za-z0-9_.%:-]+)\?action=launch\b", line)
    if match:
        parts = unquote(match[1]).split(":")
        if len(parts) == 3 and all(ID.fullmatch(part) for part in parts):
            return ":".join(parts)
    return ""


def epic_journal(root):
    # installations.jsonl is an append-only log, including cancelled installs.
    # Never resurrect a stale, complete revision when a newer one is pending.
    latest = {}
    try:
        path = root/"installations.jsonl"
        if not path.is_file() or path.stat().st_size > 64*1024**2:
            return
        with path.open("rb") as stream:
            consumed = 0
            while raw := stream.readline(1024**2):
                consumed += len(raw)
                if consumed > 64*1024**2 or len(raw) == 1024**2 or len(latest) > 10000:
                    return
                try:
                    item = json.loads(raw)
                except (ValueError, RecursionError):
                    continue
                if not isinstance(item, dict):
                    continue
                key = field(item.get("installationId"))
                if ID.fullmatch(key):
                    latest[key] = item
    except OSError:
        return
    for item in latest.values():
        folder = location(item.get("dir"))
        if item.get("complete") is True and folder and Path(folder).is_dir():
            yield item


def epic_runtime(root):
    folder = root/"compat/runtime"
    cache = read_json(folder/"pin-cache.json", 65536)
    version = field(cache.get("version")) if isinstance(cache, dict) else ""
    if ID.fullmatch(version) and (folder/version/"proton").is_file():
        return version
    versions = [p.parent.name for p in folder.glob("*/proton") if p.is_file() and ID.fullmatch(p.parent.name)]
    return versions[0] if len(versions) == 1 else ""


def epic(home, facts, desktops, gio):
    """Epic Games Launcher for Linux, both system/AppImage and Flatpak data roots."""
    native = ["epic-games-launcher"] if shutil.which("epic-games-launcher") else []
    if not native:
        for name, entry in desktops.items():
            if (name in ("EpicGamesLauncher.desktop", "epic-games-launcher.desktop") or
                    name != EPIC_APP+".desktop" and name.lower().startswith("appimagekit-") and "epic" in name.lower()):
                native = [gio, "launch", entry]
                break
    flatpak = ["flatpak", "run", EPIC_APP] if shutil.which("flatpak") else []
    for index, (base, command) in enumerate(((data_dir(home), native), (home/".var/app"/EPIC_APP/"data", flatpak))):
        root = base/"com.epicgames.eglv2"
        entries = list(epic_journal(root))
        if not entries:
            continue
        catalog = read_json(root/"cache/prod/catalog-cache.json", 32*1024**2)
        items = catalog.get("items") if isinstance(catalog, dict) else None
        runtime = epic_runtime(root)
        for entry in entries:
            ids = [field(entry.get(name)) for name in ("namespace", "itemId", "artifactId")]
            if not all(ID.fullmatch(part) for part in ids):
                continue
            item = items.get(ids[1]) if isinstance(items, dict) else None
            detail = item.get("item") if isinstance(item, dict) else None
            title = field(detail.get("title")) if isinstance(detail, dict) else ""
            folder = Path(entry["dir"])
            name = title or field(entry.get("displayName")) or folder.name
            if not name_ok(name):
                continue
            key = ":".join(ids)
            uid = f"epic:{index}:{entry['installationId']}"
            address = "com.epicgames.launcher://apps/" + quote(key, safe="") + "?action=launch&silent=true"
            platform = field(entry.get("platform"))
            exe = Path(field(entry.get("launchExecutable"), 1024).replace("\\", "/")).name
            facts[uid] = dict(installed=True, store=STORES["epic"], originId=ids[2], epicKey=key,
                              installation=str(folder), platform=platform, build=field(entry.get("version")),
                              applications=[exe] if exe.lower().endswith(".exe") else [],
                              runtime=runtime if platform.lower() == "windows" else "")
            yield uid, (name, None, command+[address] if command else [], None)


def legendary(home, facts):
    if not shutil.which("legendary"):
        return
    root = Path(os.getenv("XDG_CONFIG_HOME") or home/".config")/"legendary"
    data = read_json(root/"installed.json")
    if not isinstance(data, dict):
        return
    for key, entry in list(data.items())[:5000]:
        if not ID.fullmatch(key) or not isinstance(entry, dict) or entry.get("is_dlc"):
            continue
        name = entry.get("title") or key
        folder = location(entry.get("install_path"))
        if not name_ok(name) or not folder or not Path(folder).is_dir():
            continue
        uid = "legendary:0:"+key
        facts[uid] = dict(store=STORES["epic"], originId=key, installation=folder, installed=True,
                          build=field(entry.get("version")), platform=field(entry.get("platform")))
        yield uid, (name, None, ["legendary", "launch", key], None)


def faugus(home, facts):
    locations = [(data_dir(home), ["faugus-launcher"]),
                 (home/".var/app"/FAUGUS_APP/"data", ["flatpak", "run", FAUGUS_APP])]
    for index, (base, command) in enumerate(locations):
        if not shutil.which(command[0]):
            continue
        root = base/"faugus-launcher"
        games = read_json(root/"games.json")
        if not isinstance(games, list):
            continue
        for row in games[:5000]:
            if not isinstance(row, dict):
                continue
            key = field(row.get("gameid"))
            name = row.get("title") or key
            if not ID.fullmatch(key) or not name_ok(name):
                continue
            uid = f"faugus:{index}:{key}"
            path = location(row.get("path"))
            store = "epic" if row.get("epic_app") else "gog" if row.get("gog_app") else ""
            facts[uid] = dict(store=STORES.get(store, ""), originId=key, runtime=field(row.get("runner")),
                              installation=str(Path(path).parent) if path else "",
                              installed=bool(path and Path(path).is_file()))
            image = next((p for p in (root/"covers").glob(key+".*") if p.suffix in (".png", ".jpg", ".webp")), None)
            yield uid, (name, image, command+["--game", key], None)


def properties(uid, method="default", argv=()):
    """Open only a known launcher. Never reuse a shortcut's game invocation."""
    if re.fullmatch(r"steam:[1-9][0-9]{0,9}",uid):
        uri="steam://gameproperties/"+uid[6:]
        flat=["flatpak","run","com.valvesoftware.Steam"]
        sandbox=Path.home()/".var/app/com.valvesoftware.Steam/data/Steam"
        prefer_flat=(method=="flatpak" or (method!="native" and
                     (argv[:3]==flat or not shutil.which("steam"))))
        if prefer_flat and sandbox.is_dir() and shutil.which("flatpak"):
            return [*flat,uri]
        return ["steam",uri] if shutil.which("steam") else []
    match=re.fullmatch(r"(epic|heroic|lutris|bottles|faugus):([01]):[^\x00-\x1f]{1,360}",uid)
    if not match:
        return []
    commands={"epic":("epic-games-launcher",EPIC_APP),"heroic":("heroic","com.heroicgameslauncher.hgl"),
              "lutris":("lutris","net.lutris.Lutris"),"bottles":("bottles","com.usebottles.bottles"),
              "faugus":("faugus-launcher",FAUGUS_APP)}
    native,app=commands[match[1]]
    if match[2]=="1":
        return ["flatpak","run",app] if shutil.which("flatpak") else []
    return [native] if shutil.which(native) else []


def summary(uid, info):
    source, _, identity = uid.partition(":")
    details = {k: info[k] for k in ("store", "originId", "installation", "runtime", "build", "platform",
                                    "launcher", "package") if info.get(k)}
    if source in LAUNCHERS:
        details.setdefault("launcher", LAUNCHERS[source])
        details.setdefault("package", "flatpak" if identity.startswith("1:") else "native")
    if source in ("steam", "desktop"):
        details.setdefault("originId", identity)
    return details
