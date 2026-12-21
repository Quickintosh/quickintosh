"""Read-only launcher adapters. No activation, logins or launcher processes during discovery."""
import hashlib
import json
from pathlib import Path
import os
import re
import shutil
from urllib.parse import urlencode


def read_bytes(path, size=4194304):
    if not path.is_file() or path.stat().st_size > size:
        raise ValueError("Invalid catalogue")
    with path.open("rb") as stream:
        data = stream.read(size + 1)
    if len(data) > size:
        raise ValueError("Oversized catalogue")
    return data


def identifier(*parts):
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:32]


def name_ok(name):
    return (isinstance(name, str) and 0 < len(name.strip()) <= 256 and not name.startswith("-")
            and all(c.isprintable() for c in name))


def heroic(home, facts=None):
    app = "com.heroicgameslauncher.hgl"
    locations = [(Path(os.getenv("XDG_CONFIG_HOME", home/".config")), ["heroic"]),
                 (home/".var/app"/app/"config", ["flatpak", "run", app])]
    for number, (location, command) in enumerate(locations):
        if not shutil.which(command[0]):
            continue
        root = location/"heroic"
        for runner, path in [
                ("legendary", root/"legendaryConfig/legendary/installed.json"),
                ("legendary", location/"legendary/installed.json"),
                ("gog", root/"gog_store/installed.json"),
                ("nile", root/"nile_config/nile/installed.json")]:
            try:
                data = json.loads(read_bytes(path))
            except (OSError, ValueError, RecursionError):
                continue
            if not isinstance(data, dict):
                continue
            data = data.get("installed", data)
            if isinstance(data, list):
                data = {str(row.get("appName", row.get("app_name", ""))): row
                        for row in data if isinstance(row, dict)}
            if not isinstance(data, dict):
                continue
            for key, item in list(data.items())[:5000]:
                if (not re.fullmatch(r"[\w.-]{1,150}", key) or not isinstance(item, dict)
                        or item.get("is_dlc") or item.get("isDlc")):
                    continue
                name = item.get("title") or item.get("name") or key
                if not name_ok(name):
                    continue
                query = urlencode({"appName": key, "runner": runner})
                uid = f"heroic:{number}:{runner}:{key}"
                if facts is not None:
                    import stores
                    folder = stores.location(item.get("install_path") or item.get("installPath") or item.get("path"))
                    exe = Path(stores.field(item.get("executable"),1024).replace("\\","/")).name
                    facts.setdefault(uid, dict(store=stores.STORES[runner], originId=key, installation=folder,
                        installed=not folder or Path(folder).is_dir(), build=stores.field(item.get("version")),
                        platform=stores.field(item.get("platform")),
                        applications=[exe] if exe.lower().endswith(".exe") else []))
                yield uid, (name, None, command + ["heroic://launch?" + query], None)


def bottle_manifest(path):
    import yaml

    class Manifest(yaml.SafeLoader):
        # No anchors, aliases, nested object tags or unbounded recursion.
        def compose_node(self, parent, index):
            if self.check_event(yaml.AliasEvent) or self.peek_event().anchor:
                raise ValueError("YAML references disabled")
            return super().compose_node(parent, index)

    try:
        config = yaml.load(read_bytes(path, 262144), Loader=Manifest)
    except yaml.YAMLError as exc:
        raise ValueError("Invalid bottle") from exc
    if not isinstance(config, dict) or not isinstance(config.get("External_Programs"), dict):
        return
    bottle = config.get("Name", path.parent.name)
    if not name_ok(bottle):
        return
    for item in config["External_Programs"].values():
        if isinstance(item, dict) and not item.get("removed") and name_ok(item.get("name")):
            yield bottle, item["name"]


def bottles(home, facts=None):
    app = "com.usebottles.bottles"
    locations = [(Path(os.getenv("XDG_DATA_HOME", home/".local/share")), ["bottles-cli"]),
                 (home/".var/app"/app/"data", ["flatpak", "run", "--command=bottles-cli", app])]
    for number, (location, command) in enumerate(locations):
        if not shutil.which(command[0]):
            continue
        for manifest in (location/"bottles/bottles").glob("*/bottle.yml"):
            try:
                for bottle, name in bottle_manifest(manifest):
                    key = identifier(bottle, name)
                    uid = f"bottles:{number}:{key}"
                    if facts is not None:
                        facts[uid] = dict(installed=True, platform="Windows", runtime=bottle, originId=name,
                                          installation=str(manifest.parent))
                    yield uid, (name, None, command + ["run", "-b", bottle, "-p", name], None)
            except (ImportError, OSError, ValueError, RecursionError, TypeError):
                continue


def shortcuts(data):
    """Decode the bounded subset of binary KeyValues used in Steam shortcuts.

    Never retain or run the executable, start directory or command line in a shortcut.
    """
    pos = 0
    count = 0

    def string():
        nonlocal pos
        end = data.index(b"\x00", pos, pos + 16384)
        value = data[pos:end].decode("utf-8", errors="replace")
        pos = end + 1
        return value

    def section(depth=0):
        nonlocal pos, count
        result = {}
        if depth > 6:
            raise ValueError("Nested shortcut data")
        while pos < len(data):
            kind = data[pos]
            pos += 1
            if kind == 8:
                return result
            count += 1
            if count > 120000:
                raise ValueError("Too many keys")
            key = string().lower()
            if kind == 0:
                result[key] = section(depth+1)
            elif kind == 1:
                value = string()
                if key == "appname":
                    result[key] = value
            elif kind == 2 and pos+4 <= len(data):
                if key in ("appid", "ishidden"):
                    result[key] = int.from_bytes(data[pos:pos+4], "little")
                pos += 4
            else:
                raise ValueError("Unknown shortcut record")
        raise ValueError("Incomplete shortcut data")

    entries = section().get("shortcuts")
    if isinstance(entries, dict):
        for item in entries.values():
            if (isinstance(item, dict) and not item.get("ishidden") and name_ok(item.get("appname"))
                    and type(item.get("appid")) is int and item["appid"] >= 0x80000000):
                yield item["appid"], item["appname"]


def steam_shortcuts(home):
    roots = [home/".steam/steam", home/".local/share/Steam", home/".var/app/com.valvesoftware.Steam/data/Steam"]
    for number, root in enumerate(roots):
        command = ["steam"] if number < 2 else ["flatpak", "run", "com.valvesoftware.Steam"]
        if not shutil.which(command[0]):
            continue
        for path in (root/"userdata").glob("*/config/shortcuts.vdf"):
            try:
                for appid, name in shortcuts(read_bytes(path, 8388608)):
                    game = (appid << 32) | 0x02000000
                    grid = path.parent/"grid"
                    cover = next((p for p in grid.glob(str(appid)+"p.*") if p.suffix in {".png", ".jpg", ".webp"}), None)
                    yield f"steam:{game}", (name, cover, command + [f"steam://rungameid/{game}"], None)
            except (ValueError, OSError):
                continue


def emulators(config):
    libraries = config.get("emulators")
    if not isinstance(libraries, dict):
        return
    for key, spec in libraries.items():
        if not re.fullmatch(r"[\w.-]{1,80}",key) or not isinstance(spec,dict):
            continue
        argv, root, extensions = (spec.get(k) for k in ("argv", "directory", "extensions"))
        if (not isinstance(argv,list) or not argv or not all(isinstance(a,str) and "\0" not in a for a in argv)
                or not Path(argv[0]).is_absolute() or not Path(argv[0]).is_file() or not os.access(argv[0], os.X_OK)
                or not isinstance(root,str) or "\0" in root or not Path(root).is_absolute()
                or not isinstance(extensions, list) or not extensions
                or not all(isinstance(x,str) and re.fullmatch(r"\.[a-z0-9]{1,12}", x) for x in extensions)):
            continue
        try:
            for i, path in enumerate(Path(root).iterdir()):
                if i >= 10000:
                    break
                if path.suffix.lower() not in extensions or path.is_symlink() or not path.is_file():
                    continue
                image = path.with_suffix(".png")
                yield f"emulator:{key}:{identifier(path.name)}", (path.stem, image, [*argv, str(path)], root)
        except OSError:
            continue


class SteamArt:
    """Index local artwork once per refresh. Prefer user art to downloaded art."""

    def __init__(self, home):
        self.cache = []
        self.files = {}
        self.lookups = {}
        for root in (home/".local/share/Steam", home/".steam/steam",
                     home/".var/app/com.valvesoftware.Steam/data/Steam"):
            try:
                cache = root/"appcache/librarycache"
                if cache.is_dir() and cache.resolve() not in self.cache:
                    self.cache.append(cache.resolve())
                for grid in (root/"userdata").glob("*/config/grid"):
                    self._index(grid, "")
            except (OSError, RuntimeError):
                continue
        for cache in self.cache:
            self._index(cache, "")

    def _index(self, folder, prefix):
        try:
            for path in folder.iterdir():
                if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp", ".avif"}:
                    continue
                if path.is_file() and path.stat().st_size <= 32*1024*1024:
                    self.files.setdefault(prefix + path.stem.lower(), path)
        except OSError:
            pass

    def find(self, key):
        if key in self.lookups:
            return self.lookups[key]
        ids = [key]
        if len(key) <= 20 and int(key) > 0xffffffff:
            ids.append(str(int(key) >> 32))
        for folder in self.cache:
            for appid in ids:
                self._index(folder/appid, appid+"_")
        def lookup(*suffixes):
            return next((self.files[k+s] for s in suffixes for k in ids if k+s in self.files), None)
        self.lookups[key] = (lookup("p", "_library_600x900_2x", "_library_600x900"),
                             lookup("_hero", "_library_hero_2x", "_library_hero", "", "_header"),
                             lookup("_logo", "_library_logo"),
                             lookup("", "_capsule_616x353", "_header_2x", "_header"))
        return self.lookups[key]
