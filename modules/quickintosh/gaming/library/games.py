"""Local library. Launch IDs are resolved again against trusted local entries."""
import fcntl
import json
import os
import math
from pathlib import Path
import re
import shutil
import subprocess
import sqlite3
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from app_catalog import AppCatalog
import editor
import providers
import media_store
import stores
import runner
import game_identity
import cloud_catalog


MAX_LIBRARY_BYTES = 1024 * 1024


def read(path, strict=False):
    """Allow read-only discovery without making broken data writable."""
    try:
        try:
            path.stat()
        except FileNotFoundError:
            if not path.is_symlink():
                return {"version": 1}
            raise
        data = json.loads(providers.read_bytes(path, MAX_LIBRARY_BYTES))
        if isinstance(data, dict) and type(data.get("version")) is int and data["version"] == 1:
            return data
        raise ValueError("Unsupported library")
    except (OSError, ValueError, RecursionError):
        if strict:
            raise
        return {"version": 1}


def collection_key(name):
    if (not isinstance(name, str) or not 1 <= len(name) <= 60
            or name != name.strip() or not name.isprintable()):
        raise ValueError("Invalid collection name")
    return name.casefold()


def validate_collections(groups):
    if not isinstance(groups, dict) or len(groups) > 512:
        raise ValueError("Invalid collections")
    seen = set()
    for name, members in groups.items():
        key = collection_key(name)
        if (key in seen or not isinstance(members, list)
                or any(not isinstance(uid, str) or not uid for uid in members)
                or len(set(members)) != len(members)):
            raise ValueError("Invalid collection")
        seen.add(key)


def update_collection(groups, library, uid, fields):
    """Apply one operation under the library lock, retaining offline entries."""
    if not isinstance(fields, dict):
        raise ValueError("Invalid change")
    command, name = fields.get("action"), fields.get("name")
    key = collection_key(name)
    if command == "new":
        if any(collection_key(other) == key for other in groups):
            raise ValueError("Duplicate collection")
        if uid and uid not in library:
            raise ValueError("Unknown game")
        groups[name] = [uid] if uid else []
    elif name not in groups:
        raise ValueError("Missing collection")
    elif command == "rename":
        target = fields.get("target")
        target_key = collection_key(target)
        if any(other != name and collection_key(other) == target_key for other in groups):
            raise ValueError("Duplicate collection")
        groups[target] = groups.pop(name)
    elif command == "delete":
        del groups[name]
    elif command == "add" and uid in library:
        if uid not in groups[name]:
            groups[name].append(uid)
    elif command == "remove":
        if uid in groups[name]:
            groups[name].remove(uid)
    else:
        raise ValueError("Invalid change")
    validate_collections(groups)


def read_state(path):
    if path.is_symlink():
        raise ValueError("Linked state")
    state = read(path, strict=True)
    for key in ("favorites", "hidden"):
        items = state.setdefault(key, [])
        if not isinstance(items, list) or any(not isinstance(k, str) for k in items):
            raise ValueError("Invalid game IDs")
    recent = state.setdefault("recent", {})
    if not isinstance(recent, dict) or any(
        type(v) not in (int, float) or not 0 <= v < 1e12 or not math.isfinite(v)
        for v in recent.values()
    ):
        raise ValueError("Invalid history")
    validate_collections(state.get("collections", {}))
    return state


def write_state(path, state):
    payload = json.dumps(state, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    if len(payload) > MAX_LIBRARY_BYTES:
        raise ValueError("Oversized history")
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(payload)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def lutris_entries(home, facts=None):
    locations = [Path(os.getenv("XDG_DATA_HOME", home/".local/share"))/"lutris/pga.db",
                 home/".var/app/net.lutris.Lutris/data/lutris/pga.db"]
    for index, database in enumerate(locations):
        if not database.is_file():
            continue
        command = ["lutris"] if not index else ["flatpak","run","net.lutris.Lutris"]
        if not shutil.which(command[0]):
            continue
        try:
            db = sqlite3.connect(database.as_uri()+"?mode=ro", uri=True, timeout=.2)
            try:
                db.execute("PRAGMA trusted_schema=OFF")
                available = {row[1] for row in db.execute("PRAGMA table_info(games)")}
                columns = [key for key in ("id", "name", "runner", "service", "service_id", "directory", "platform")
                           if key in available]
                for row in db.execute("SELECT "+",".join(columns)+" FROM games WHERE installed=1 LIMIT 5000"):
                    item = dict(zip(columns, row))
                    number, name = item.get("id"), item.get("name")
                    if type(number) is not int or number <= 0 or not providers.name_ok(name):
                        continue
                    uid = f"lutris:{index}:{number}"
                    if facts is not None:
                        source = stores.field(item.get("service"))
                        facts[uid] = dict(installed=True, store=stores.STORES.get(source.lower(),source),
                            originId=stores.field(item.get("service_id")) or str(number),
                            installation=stores.location(item.get("directory")),
                            platform=stores.field(item.get("platform")), runtime=stores.field(item.get("runner")))
                    yield uid, (name,None,command+[f"lutris:rungameid/{number}"],None)
            finally:
                db.close()
        except sqlite3.Error:
            continue


def games(catalog, config, choices=None, facts=None, browse=False):
    if facts is None:
        facts = {}
    if choices is None:
        choices = {}
    catalog.refresh()
    results = {}
    desktop_files = {}
    for path in catalog.entry_cache:
        for root in catalog.roots:
            if Path(path).is_relative_to(root):
                desktop_files.setdefault(str(Path(path).relative_to(root)).replace("/", "-"), path)
                break
    steam = {app["key"]: key.split("_")[-1] for key, app in catalog.aliases.items()
             if re.fullmatch(r"steam_app_[0-9]+", key)}
    home = Path.home()
    media = config.get("media", [])
    if not isinstance(media, list):
        media = []
    metadata = config.get("metadata")
    if not isinstance(metadata, dict):
        metadata = {}
    art = providers.SteamArt(home) if catalog.system_catalog else None
    seen = set()
    for entry in catalog.aliases.values():
        key = entry["key"]
        # QuickGaming belongs in Applications → Games, never in its own library.
        if key in seen or entry.get("desktopId") == "org.quickintosh.QuickGaming.desktop":
            continue
        seen.add(key)
        appid = steam.get(key)
        uid = "steam:" + appid if appid else "desktop:" + key
        categories = entry.get("categories", [])
        meta = metadata.get(uid)
        is_media = meta.get("media", key in media) is True if isinstance(meta, dict) else key in media
        candidate = bool({"AudioVideo", "Player", "Audio", "Video"}.intersection(categories))
        linked = isinstance(meta, dict) and meta.get("includeApp") is True
        if not appid and "Game" not in categories and not is_media and not linked and not (browse and (candidate or browse == "apps")):
            continue
        icon = entry.get("icon", "")
        image = Path(icon) if icon.startswith("/") else None
        shortcut = desktop_files.get(entry["desktopId"])
        fields = catalog.entry_cache[shortcut][1] if shortcut else {}
        apps = [key, fields.get("StartupWMClass", ""), fields.get("X-Flatpak", "")]
        info = facts.setdefault(uid, {})
        info["candidate"] = not appid and (not (linked or is_media or "Game" in categories) if browse == "apps" else is_media or bool(browse and candidate))
        if appid:
            apps = ["steam_app_" + appid] + apps[:1]
            local = catalog.steam_local.get(appid, {})
            info.update(installed=local.get("installed", False), store="Steam",
                        installation=local.get("installation",""), build=local.get("build",""))
            info["recent"] = local.get("recent", 0)
            options = choices.setdefault(uid, {})
            address = "steam://rungameid/" + appid
            if shutil.which("steam"):
                options["native"] = ["steam", address]
            if shutil.which("flatpak") and (home/".var/app/com.valvesoftware.Steam/data/Steam").is_dir():
                options["flatpak"] = ["flatpak", "run", "com.valvesoftware.Steam", address]
            if shortcut:
                options["desktop"] = ["@gio@", "launch", shortcut]
            argv = next((args for method, args in options.items() if method in local.get("methods", ())),
                        next(iter(options.values()), []))
        else:
            if not shortcut:
                continue
            argv = ["@gio@", "launch", shortcut]
            info.update(stores.describe(fields))
            info["installed"] = not re.search(r"(heroic://|lutris:|steam://|com\.epicgames\.launcher://|bottles-cli\s)", fields.get("Exec", ""))
        info["applications"] = list(dict.fromkeys(value for value in apps if value and len(value) <= 400))
        results[uid] = (entry["name"], image, argv, None)
    if catalog.system_catalog:
        for provider in (lutris_entries(home, facts), providers.heroic(home, facts), providers.bottles(home, facts),
                         providers.steam_shortcuts(home), stores.epic(home, facts, desktop_files, "@gio@"),
                         stores.legendary(home, facts), stores.faugus(home, facts)):
            for uid, row in provider:
                if uid.startswith("legendary:"):
                    other = "heroic:0:legendary:"+facts[uid]["originId"]
                    if other in results and facts[uid]["installation"] == facts[other].get("installation"):
                        choices.setdefault(other, {})["legendary"] = row[2]
                        continue
                if uid not in results or not results[uid][2]:
                    results[uid] = row
                if uid.startswith("steam:"):
                    method = "flatpak" if row[2][0] == "flatpak" else "native"
                    choices.setdefault(uid, {})[method] = row[2]
        for uid, (name, image, argv, cwd) in results.items():
            if not uid.startswith("steam:"):
                continue
            appid = uid[6:]
            cover, banner, logo, capsule = art.find(appid)
            facts.setdefault(uid, {}).update(banner=banner, logo=logo, capsule=capsule,
                                              cover=bool(cover or image and image.stem.endswith("p")))
            results[uid] = (name, cover or image, argv, cwd)
        results.update(providers.emulators(config))
        # Only consolidate desktop shortcuts with an exact launcher identity.
        for uid, (_, image, argv, _) in list(results.items()):
            if not uid.startswith("desktop:"):
                continue
            cached = catalog.entry_cache.get(str(argv[-1]))
            if not cached:
                continue
            line = cached[1].get("Exec", "")
            match = re.search(r"heroic://launch\?appName=([\w.-]+)&runner=(legendary|gog|nile)(?:\s|$)",line)
            other = None
            if match:
                other = f"heroic:{int('com.heroicgameslauncher.hgl' in line)}:{match[2]}:{match[1]}"
            match = re.search(r"lutris:rungameid/(\d+)(?:\s|$)",line)
            if match:
                other = f"lutris:{int('net.lutris.Lutris' in line)}:{match[1]}"
            epic_key=stores.epic_address(line)
            if epic_key:
                edition=int(stores.EPIC_APP+" " in line or cached[1].get("X-Flatpak")==stores.EPIC_APP)
                matches=[k for k, data in facts.items() if k.startswith(f"epic:{edition}:") and data.get("epicKey")==epic_key]
                other=matches[0] if len(matches)==1 else None
            if other in results:
                name, artwork, launcher, cwd = results[other]
                results[other] = name, artwork or image, launcher, cwd
                choices.setdefault(other,{})["desktop"]=argv
                info = facts.setdefault(other, {})
                info.setdefault("applications", []).extend(facts[uid]["applications"])
                del results[uid]
    manual = config.get("manual")
    if not isinstance(manual, dict):
        return results
    for key, item in manual.items():
        if not isinstance(item, dict) or not re.fullmatch(r"[\w.-]{1,80}", key):
            continue
        argv = item.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and "\0" not in a for a in argv):
            continue
        if not os.path.isabs(argv[0]) or not os.path.isfile(argv[0]):
            continue
        options=metadata_for(config,"manual:"+key).get("launch",item.get("launch",{}))
        windows=isinstance(options,dict) and options.get("runtime") in ("wine","proton")
        if not windows and not os.access(argv[0],os.X_OK):
            continue
        if item.get("cwd") is not None and (not isinstance(item["cwd"], str)
                or "\x00" in item["cwd"] or not Path(item["cwd"]).is_absolute() or not Path(item["cwd"]).is_dir()):
            continue
        image = None
        facts["manual:"+key]=dict(installation=str(Path(argv[0]).parent),platform="Windows" if windows else "Linux",
                                  runtime=options.get("runtime","") if isinstance(options,dict) else "")
        results["manual:" + key] = (str(item.get("name", key)), image, argv, item.get("cwd"))
    return results


def metadata_for(config, uid):
    stored = config.get("metadata", {})
    meta = stored.get(uid) if isinstance(stored, dict) else None
    meta = meta if isinstance(meta, dict) else {}
    if uid.startswith("emulator:"):
        source = config["emulators"][uid.split(":")[1]]
        defaults = source.get("defaults")
        if isinstance(defaults, dict):
            meta = {**defaults, **meta}
    return meta


def launch_options(config,uid):
    meta=metadata_for(config,uid)
    if uid.startswith("manual:"):
        item=config["manual"][uid[7:]]
        meta={**item,**meta}
    return meta.get("launch",{"gamescope":True} if meta.get("gamescope") is True else {})


def settings_path():
    return Path(os.getenv("XDG_CONFIG_HOME", Path.home()/".config"))/"quickintosh/games.json"


def run(action, uid, fields=None, started=None, expected=None, status=None):
    if status is None:
        status = {}
    home = Path.home()
    settings = settings_path()
    multiple = action=="windows"
    identify = action=="identify" or multiple
    if identify:
        action = "list"
    if action=="media":
        # Change just the assignment. The advanced editor may already have
        # assigned custom artwork, a profile and other fields to this app.
        if not uid.startswith("desktop:") or not isinstance(fields,dict) or set(fields)!={"media"} or type(fields["media"]) is not bool:
            raise ValueError("Invalid media choice")
        with editor.update(settings) as config:
            candidates={}
            entries=games(AppCatalog(),config,facts=candidates,browse=True)
            if uid not in entries or not candidates.get(uid,{}).get("candidate"):
                raise ValueError("Media app unavailable")
            row=config.setdefault("metadata",{}).setdefault(uid,{})
            if not isinstance(row,dict):
                raise ValueError("Invalid app settings")
            row["media"]=fields["media"]
        action="list"
    saving = action=="save"
    if saving:
        uid=editor.save(settings,uid,fields)
        action="list"
    try:
        config = read(settings, strict=True)
    except (OSError, ValueError, RecursionError):
        if action not in ("list", "browse", "apps"):
            raise
        status["configuration"] = False
        config = {"version": 1}
    if expected is not None and expected != config:
        raise ValueError("Launch settings changed")
    choices = {}
    facts = {}
    browse = "apps" if action == "apps" else action == "browse"
    if browse:
        action = "list"
    library = games(AppCatalog(), config, choices, facts, browse)
    if not browse and not identify and (action in ('list','collection','favorite','hide') or uid.startswith('cloud:')):
        cloud_catalog.merge(library, facts, config)
    if identify:
        windows = fields if multiple else [fields]
        if not isinstance(windows,list) or not 1 <= len(windows) <= 33:
            raise ValueError("Invalid windows")
        players = cloud_catalog.running(windows, library, facts, config)
        matches = [game_identity.resolve(window, library, config, facts, foreground=i==0, players=players)
                   for i,window in enumerate(windows)]
        wanted = {match["uid"] for match in matches if match}
        if not wanted.intersection(library):
            return matches if multiple else matches[0]
    metadata=config.get("metadata")
    if not isinstance(metadata,dict):
        metadata={}
    def meta_for(key):
        item=metadata.get(key)
        return item if isinstance(item,dict) else {}
    if action=="properties":
        if uid not in library:
            raise ValueError("Missing game")
        command=stores.properties(uid, meta_for(uid).get("method"), library[uid][2])
        if not command:
            raise ValueError("Launcher unavailable")
        subprocess.Popen(command,start_new_session=True,stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        return True
    groups={}
    for key in library:
        group=meta_for(key).get("group")
        if isinstance(group,str) and group and group!=key and group in library and not meta_for(group).get("group"):
            groups.setdefault(group,[]).append(key)
    folder = Path(os.getenv("XDG_STATE_HOME", home/".local/state"))/"quickintosh"
    folder.mkdir(mode=0o700, exist_ok=True, parents=True)
    with (folder/"games.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path = folder/("games-state.json" if folder.resolve()==settings.parent.resolve() else "games.json")
        try:
            state = read_state(path)
        except (OSError, ValueError, RecursionError):
            if action not in ("list", "launch", "opened"):
                raise
            # A damaged history does not affect launch or routing decisions.
            # Keep the file intact and stay attached to a launched game.
            status["history"] = False
            state = {"favorites": [], "recent": {}, "hidden": []}
        favorites, recent, hidden = state["favorites"], state["recent"], state["hidden"]
        if action == "collection":
            update_collection(state.setdefault("collections", {}), library, uid, fields)
            write_state(path, state)
            action = "list"
        if action == "list" and not identify and "collections" in state:
            status["collections"] = [{"name": name, "members": ids}
                                     for name, ids in sorted(state.get("collections", {}).items(),
                                                             key=lambda item: collection_key(item[0]))]
        if action != "list":
            name, image, argv, cwd = library[uid]
            if action == "launch":
                method=meta_for(uid).get("method","default")
                if method!="default":
                    argv=choices[uid][method]
                if not argv:
                    raise ValueError("No local launcher")
                argv=runner.launcher_command(uid,method,argv,meta_for(uid).get("arguments",""))
                options=launch_options(config,uid)
                argv,cwd,extras,missing=runner.execution(options,uid,argv,cwd)
                if missing:
                    raise ValueError("Missing launch tool")
                env=os.environ.copy()
                if options.get("runtime") in ("proton","wine"):
                    for key in ("PROTONPATH","WINEPREFIX","GAMEID","STORE",*runner.FLAGS.values()):
                        env.pop(key,None)
                    if not options.get("prefix"):
                        Path(extras["WINEPREFIX"]).parent.mkdir(mode=0o700,parents=True,exist_ok=True)
                env.update(extras)
                child=subprocess.Popen(argv, cwd=cwd, env=env, start_new_session=True, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if started:
                    started(child)
                # A successful spawn may only open a store client or a
                # configuration dialog. Wait for the game window itself.
                if started:
                    return
            elif action == "opened":
                recent[uid] = time.time()
            elif action == "hide":
                hidden.remove(uid) if uid in hidden else hidden.append(uid)
            elif action == "favorite":
                favorites.remove(uid) if uid in favorites else favorites.append(uid)
            else:
                raise ValueError("Unknown action")
            if action != "launch" and status.get("history", True):
                try:
                    write_state(path, state)
                except (OSError, ValueError):
                    if action != "opened":
                        raise
                    status["history"] = False
            if action == "opened":
                return status.get("history", True)
        categories = config.get("categories", {})
        if not isinstance(categories,dict):
            categories = {}
        metadata=config.get("metadata")
        if not isinstance(metadata,dict):
            metadata={}
        media = config.get("media")
        if not isinstance(media,list):
            media=[]
        rows = []
        versions=None
        for key, (name, image, argv, cwd) in library.items():
            if identify and key not in wanted:
                continue
            info = facts.get(key, {})
            if browse and not info.get("candidate"):
                continue
            meta=metadata_for(config,key)
            category=categories.get(key)
            if category is None and key.startswith("emulator:"):
                category=config["emulators"][key.split(":")[1]].get("category","")
            source, _, identifier=key.partition(":")
            if source=="manual":
                item=config["manual"][identifier]
                meta={**item,**meta}
            def artwork(key):
                try:
                    return Path(editor.image_path(meta.get(key)))
                except (TypeError,OSError,ValueError):
                    return Path()
            cover=artwork("cover")
            banner=artwork("banner")
            logo=artwork("logo")
            capsule=artwork("capsule")
            if not logo.is_absolute() and info.get("logo"):
                logo=info["logo"]
            if not capsule.is_absolute() and info.get("capsule") and not cover.is_absolute():
                capsule=info["capsule"]
            try:
                video=media_store.local_video(meta.get("video"))
            except (TypeError, OSError, ValueError):
                video=""
            steam_id=media_store.app_id(meta.get("steamId")) or (media_store.app_id(identifier) if source=="steam" else "")
            if cover.is_absolute():
                image=cover
            if not banner.is_absolute() and info.get("banner"):
                banner = info["banner"]
            apps = list(info.get("applications", []))
            if source == "steam" and not apps:
                apps.append("steam_app_"+identifier)
            custom = meta.get("application", "")
            if isinstance(custom, str) and 0 < len(custom) <= 400 and custom.isprintable():
                apps.append(custom)
            method = meta.get("method", "default")
            available = bool(argv) and isinstance(method, str) and (method == "default" or method in choices.get(key, {}))
            missing=[]
            options={}
            if source in ("manual","emulator"):
                try:
                    options=launch_options(config,key)
                    if isinstance(options,dict) and options.get("versionId") and versions is None:
                        versions=runner.proton.inventory()
                    _,_,_,missing=runner.execution(options,key,argv,cwd,versions)
                except (ValueError, OSError, TypeError):
                    missing=["configuration"]
                available=available and not missing
            group=meta.get("group")
            grouped=isinstance(group,str) and key in groups.get(group,[])
            origin = stores.summary(key, info)
            if source == "steam" and argv:
                origin["package"] = "flatpak" if argv[0]=="flatpak" else "native" if argv[0]=="steam" else "desktop"
            row = {"uid":key, "origin":origin, "missing":missing, "customApplication":bool(custom),
                         "nested":source in ("manual","emulator") and isinstance(options,dict) and options.get("gamescope") is True, "steamId":steam_id, "video":Path(video).as_uri() if video else "",
                         "customCover":cover.is_absolute(),"methods":["default",*choices.get(key,{})],
                         "method":meta.get("method","default") if isinstance(meta.get("method"),str) else "default",
                         "group":group if grouped else "","editions":groups.get(key,[]),
                         "managed":meta.get("managed") is True and source in ("manual","emulator"),
                         "applications":list(dict.fromkeys(apps)),"name":str(meta.get("name") or name),
                         "favorite":key in favorites, "available":available, "includeApp":meta.get("includeApp") is True,
                         "hidden":key in hidden,"source":source,
                         "installed":info.get("installed",source in ("manual","emulator","heroic","lutris")),
                         "profile":meta.get("profile","") if isinstance(meta.get("profile",""),str) else "",
                         "media":meta.get("media", source=="desktop" and identifier in media) is True,
                         "category":category if isinstance(category, str) else "",
                         "recent":max(max(recent.get(k,0), facts.get(k, {}).get('recent',0)) for k in [key,*groups.get(key,[])]),
                         "image":image.as_uri() if image and image.is_absolute() and image.is_file() else "",
                         "logo":logo.as_uri() if logo.is_absolute() else "",
                         "capsule":capsule.as_uri() if capsule.is_absolute() else "",
                         "cover":cover.is_absolute() or info.get("cover",False),
                         "banner":banner.as_uri() if banner.is_absolute() and banner.is_file() else ""}
            item = media_store.attach(row, media_store.read(steam_id)) if steam_id else row
            rows.append(cloud_catalog.attach(item, info))
        if identify:
            by_uid = {row["uid"]:row if not row["media"] else None for row in rows}
            def identified(match):
                if not match:
                    return None
                item = by_uid.get(match["uid"],match)
                return {**item, **match} if item and "streamKey" in match else item
            results = [identified(match) for match in matches]
            return results if multiple else results[0]
        rows.sort(key=lambda row: (-row["recent"], row["name"].casefold()))
        return {"games":rows,"uid":uid} if saving else rows


if __name__ == "__main__":
    try:
        if sys.argv[1]=="edit":
            config=read(settings_path(), strict=True)
            uid=sys.argv[2]
            data=metadata_for(config,uid)
            if uid.startswith("emulator:"):
                recipe=config["emulators"][uid.split(":")[1]]
                data={**data, "cwd":recipe["directory"],"extensions":", ".join(recipe["extensions"]),
                      "executable":recipe["argv"][0],"arguments":"\n".join(recipe["argv"][1:])}
            if uid.startswith("manual:"):
                manual=config["manual"][uid[7:]]
                data={**manual,**data,"executable":manual["argv"][0],"arguments":"\n".join(manual["argv"][1:])}
            data["launch"]=launch_options(config,uid) if uid else {}
            print(json.dumps({"hasGamescope":bool(shutil.which("gamescope")), "runtimeInfo":dict(runner.capabilities(),properties=bool(stores.properties(uid))),
                              **{key:data[key] for key in ("cover","banner","logo","capsule","video","steamId","executable","arguments","cwd","gamescope","outputs","profile","method","managed","group","application","extensions","launch") if key in data}}))
        else:
            limit=262144 if sys.argv[1]=="windows" else 32768
            fields=json.loads(sys.stdin.buffer.readline(limit+1)) if sys.argv[1] in ("save","media","identify","windows","collection") else None
            status = {}
            result = run(sys.argv[1], sys.argv[2], fields, status=status)
            if "--status" in sys.argv[3:]:
                result = {"result": result, "status": status}
            print(json.dumps(result))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError, IndexError):
        sys.exit(1)
