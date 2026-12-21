"""Local streaming index. Browsing, matching windows and filtering stay offline.

A library snapshot is a hint for showing the play choices. Neither a title
match nor an artwork ID authorizes a session. Each provider rechecks the
original account, title and exact store edition at launch.
"""
from collections import Counter, defaultdict
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import time
import unicodedata
import urllib.parse

PROVIDERS = ("gfn", "xbox")
LANGUAGES = ("auto", "pt-BR", "en-US", "es-ES", "es-MX", "fr-FR", "de-DE", "it-IT", "ja-JP")
SERVICES = {"gfn": "GeForce NOW", "xbox": "Xbox Cloud Gaming"}
MAX_GAMES = 20000
MAX_CATALOG = 32 * 1024**2
KEY = re.compile("[a-f0-9]{32}")
# These are requests. Providers, the plan, hardware and network negotiate
# the actual stream. No option below advertises a guaranteed resolution.
CHOICES = {
    "resolution": ("1920x1080", "1280x720", "1280x800", "1920x1200", "2560x1440", "2560x1600", "3440x1440", "3840x2160"),
    "fps": (60, 30, 120),
    "bitrate": (0, 5, 10, 15, 20, 25, 30, 40, 50, 65, 75),
    "codec": ("auto", "H264", "H265", "AV1"),
    "language": LANGUAGES,
    "keyboardLayout": LANGUAGES,
    "controllerLauncher": (True,False),
    "swapAB": (False,True),
    "vibration": (100, 0, 25, 50, 75),
    "deadzone": (5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 0),
    "rightDeadzone": (-1, 0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50),
    "microphone": (False, True),
    "muteBackground": (True, False),
    "stats": (False, True),
    "statsPosition": ("top-right","bottom-right","bottom-left","top-left"),
    "statsScale": (100,110,125,150,85,90),
    "statsOpacity": (85,90,100,40,55,70),
    "color": ("8bit_420","10bit_420","8bit_444","10bit_444"),
    "l4s": (False,True),
    "networkTest": (False,True),
    "decoder": ("auto","hardware","software"),
    "saveBandwidth": (False,True),
    "fsr": (False,True),
    "sharpness": (10,11,12,13,14,15,0,1,2,3,4,5,6,7,8,9),
    "denoise": (0,5,10,15,20),
    "hdr": (False, True),
    "keyboard": (False, True),
    "stretch": (False, True),
    "profile": ("auto", "4d", "42e", "420"),
    "showCloud": (True, False),
    "artwork": (True, False),
}
DEFAULTS = {k: v[0] for k, v in CHOICES.items()}


class CloudError(Exception):
    """Only stable non-sensitive error keys are sent to QML."""


def path():
    root = Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local/state")
    if not root.is_absolute():
        root = Path.home()/".local/state"
    return root/"quickintosh"/"streaming"


def private(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise CloudError("storage")
    if info.st_mode & 0o077:
        folder.chmod(0o700)
    return folder


def runtime():
    root = Path(os.getenv("XDG_RUNTIME_DIR") or "")
    if not root.is_absolute() or root.is_symlink() or not root.is_dir():
        raise CloudError("storage")
    info = root.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise CloudError("storage")
    return private(root/"quickgaming-streaming")


def read(file, limit=65536):
    try:
        with os.fdopen(os.open(file, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit or info.st_uid != os.getuid():
                return {}
            data = json.loads(source.read(limit+1))
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def write(file, data):
    folder = private(file.parent)
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode()
    if len(raw)>MAX_CATALOG:
        raise CloudError("library")
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as temp:
        try:
            temp.write(raw)
            temp.flush()
            os.fsync(temp.fileno())
            os.replace(temp.name, file)
        finally:
            Path(temp.name).unlink(missing_ok=True)


def lock(provider):
    if provider not in (*PROVIDERS, "preferences"):
        raise CloudError("service")
    handle = (private(path())/(provider+".lock")).open("a")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        raise CloudError("busy") from None
    return handle


def clean(value, size=200):
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c for c in value if c.isprintable() or c.isspace()).split())[:size]


def match_key(name):
    # Never strip edition qualifiers, numerals, punctuation or platform
    # suffixes. A match can only merge presentation, never launch parameters.
    return unicodedata.normalize("NFC", clean(name).replace("™","").replace("®","")).casefold().strip()


def key(*parts):
    return hashlib.sha256(json.dumps(parts, separators=(",", ":")).encode()).hexdigest()[:32]


def valid_choice(name, value):
    return any(type(value) is type(v) and v==value for v in CHOICES.get(name, ()))


def video_choices(prefs):
    # These combinations are explicitly rejected or downgraded by the
    # streaming core. Other limits depend on the connected display and plan.
    colors = CHOICES["color"]
    if prefs["codec"] == "H264" or prefs["decoder"] == "software":
        colors = colors[:1]
    elif prefs["codec"] == "AV1":
        colors = colors[:2]
    return {**CHOICES, "color":colors, "hdr":CHOICES["hdr"] if len(colors)>1 else (False,)}


def preferences():
    stored = read(path()/"settings.json")
    prefs = {k: stored[k] if valid_choice(k, stored.get(k)) else v for k, v in DEFAULTS.items()}
    return normalize_video(prefs)


def normalize_video(prefs):
    for k in ("hdr","color"):
        allowed=video_choices(prefs)[k]
        if prefs[k] not in allowed:
            prefs[k]=allowed[0]
    return prefs


def configure(name, value):
    if not isinstance(name, str) or not valid_choice(name, value):
        raise CloudError("option")
    with lock("preferences"):
        current = preferences()
        if value not in video_choices(current)[name]:
            raise CloudError("option")
        write(path()/"settings.json", normalize_video({**current,name:value}))


def locale(prefs):
    if prefs["language"] != "auto":
        return prefs["language"]
    lang = (os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG") or "").split(".")[0].replace("_","-")
    if lang in CHOICES["language"][1:]:
        return lang
    return {"pt":"pt-BR","es":"es-ES"}.get(lang[:2], "en-US")


def binary(provider, player=False):
    return shutil.which(("quickgaming-opennow" if player else "quickgaming-opennow-core")
                        if provider=="gfn" else ("quickgaming-xbox" if player else "quickgaming-xbox-account"))


def verified_image(url, provider):
    if not isinstance(url,str) or not url or len(url)>2048 or "\\" in url or not url.isprintable():
        return ""
    if url.startswith("//"):
        url = "https:"+url
    try:
        target = urllib.parse.urlsplit(url)
        if target.scheme!="https" or target.username is not None or target.port not in (None,443):
            return ""
        approved = (("nvidia.com","nvidiagrid.net","geforcenow.com","nvidia.cn") if provider=="gfn" else
                    ("xboxlive.com","xbox.com","xboxservices.com","microsoft.com","microsoftstore.com","xboxab.com","xboxservices.net","msedge.net"))
        if provider=="xbox" and target.hostname=="store-images.s-microsoft.com":
            return url
        if target.hostname and any(target.hostname==suffix or target.hostname.endswith("."+suffix) for suffix in approved):
            return url
    except ValueError:
        pass
    return ""


def route(provider, account, game, variant, store, title, studio="", summary="", image="", banner="", steam=""):
    if provider not in PROVIDERS or not isinstance(account, str) or not KEY.fullmatch(account):
        return None
    if (not isinstance(game, str) or not re.fullmatch(r"[A-Za-z0-9_.:~-]{1,256}", game)
        or not clean(title) or not match_key(title)):
        return None
    if provider=="gfn" and (not isinstance(variant,str) or not re.fullmatch("[1-9][0-9]{0,9}",variant) or int(variant)>2147483647):
        return None
    if provider=="xbox" and (not isinstance(variant,str) or not re.fullmatch("[a-zA-Z0-9]{1,48}",variant)):
        return None
    return {"key":key(provider,account,game,variant), "provider":provider, "game":game, "variant":variant,
            "store":clean(store,48),"name":clean(title),"studio":clean(studio,100),"summary":clean(summary,512),
            "image":verified_image(image,provider), "banner":verified_image(banner,provider),
            "steam":steam if isinstance(steam,str) and re.fullmatch("[1-9][0-9]{0,9}",steam) else ""}


def routes(provider, account, titles):
    """Reconstruct identities at the disk boundary. A cached row can never
    change its provider or retain a key from another account or edition.
    """
    result = {}
    for item in titles:
        if not isinstance(item, dict) or item.get("provider") != provider:
            continue
        candidate = route(provider, account, *(item.get(field) for field in (
            "game", "variant", "store", "name", "studio", "summary", "image", "banner", "steam")))
        if candidate and candidate["key"] == item.get("key"):
            result[candidate["key"]] = candidate
    return list(result.values())


def snapshot(provider):
    if provider not in PROVIDERS:
        return {}
    data = read(path()/(provider+".json"), MAX_CATALOG)
    if (not isinstance(data.get("account"),str) or not KEY.fullmatch(data["account"])
            or not isinstance(data.get("routes"),list) or len(data["routes"])>MAX_GAMES):
        return {}
    if data.get("temporary") is True:
        # A temporary credential cannot survive a new desktop login. Do
        # not offer stale library entries to a different authenticated user.
        try:
            active = read(runtime()/(provider+".temporary"))
            if active.get("account")!=data["account"]:
                return {}
        except (CloudError,OSError):
            return {}
    data["routes"] = routes(provider, data["account"], data["routes"])
    return data


def save(provider, account, label, titles, temporary=False):
    if provider not in PROVIDERS or not isinstance(account,str) or not KEY.fullmatch(account):
        raise CloudError("account")
    rows = routes(provider, account, titles)
    if len(rows)>MAX_GAMES:
        raise CloudError("library")
    if temporary:
        write(runtime()/(provider+".temporary"),{"account":account})
    write(path()/(provider+".json"), {"account":account,"label":clean(label,80),"updated":int(time.time()),
          "temporary":temporary,"routes":rows})
    if not temporary and os.getenv("XDG_RUNTIME_DIR"):
        try:
            (runtime()/(provider+".temporary")).unlink(missing_ok=True)
        except (OSError,CloudError):
            pass  # A stale account identifier cannot authorize a sign-in.


def find(route_key):
    if not isinstance(route_key,str) or not KEY.fullmatch(route_key):
        raise CloudError("missing")
    for provider in PROVIDERS:
        data = snapshot(provider)
        for item in data.get("routes",()):
            if item["key"]==route_key:
                return data, item
    raise CloudError("missing")


def status():
    providers = []
    for provider in PROVIDERS:
        data = snapshot(provider)
        providers.append({"provider":provider,"label":clean(data.get("label"),80),
            "linked":bool(data),"temporary":data.get("temporary") is True,
            "available":bool(binary(provider) and binary(provider,True)),
            "updated":data.get("updated") if type(data.get("updated")) is int else 0,
            "count":len({item["game"] for item in data.get("routes",()) if isinstance(item,dict) and isinstance(item.get("game"),str)})})
    prefs=preferences()
    return {"providers":providers, "settings":prefs, "choices":video_choices(prefs)}


def artwork_root():
    root = Path(os.getenv("XDG_CACHE_HOME") or Path.home()/".cache")
    return (root if root.is_absolute() else Path.home()/".cache")/"quickintosh"/"stream-art"


def stamp(pid):
    # Field 22 distinguishes our player from a recycled PID.
    if type(pid) is int and 1<pid<=2147483647:
        try:
            proc = Path("/proc")/str(pid)
            info = (proc/"stat").read_text().rsplit(")",1)[1].split()
            if proc.stat().st_uid==os.getuid() and info[0] not in ("Z","X"):
                return int(info[19])
        except (OSError,ValueError,IndexError):
            pass
    return None


def running(windows, library, facts, config):
    """Recover a live player after a shell restart without reading the
    environment of background clients. Only our own stamped PIDs qualify.
    """
    observed = {w["pid"] for w in windows if isinstance(w,dict) and type(w.get("pid")) is int and w["pid"]>1}
    if not observed:
        return {}
    try:
        folder = runtime()
    except (CloudError,OSError):
        return {}
    active = {}
    for provider in PROVIDERS:
        record = read(folder/(provider+".running"))
        pid = record.get("pid")
        if type(pid) is not int or pid not in observed:
            continue
        if not all(isinstance(record.get(k),str) and KEY.fullmatch(record[k]) for k in ("key","channel")):
            continue
        start = stamp(pid)
        if start and start==record.get("stamp"):
            active[record["key"]] = (provider,pid,record["channel"])
    if not active:
        return {}
    # Resolve the exact edition against the current account. Even with
    # cloud browsing disabled, a player already on screen can be resumed.
    merge(library,facts,config,active=active)
    result = {}
    for uid,info in facts.items():
        for route in info.get("streams",()):
            ongoing = active.get(route["key"])
            if ongoing and ongoing[0]==route["provider"]:
                provider,pid,channel = ongoing
                result[pid] = dict(uid=uid,streamProvider=provider,streamKey=route["key"],inputChannel=channel,
                                   applications=[],customApplication=False,nested=False,managed=False,
                                   localAvailable=False,available=True)
    return result


def merge(library, facts, config, *, active=None):
    """Add playable choices without shadowing an installed game or a different edition."""
    prefs = preferences()
    if not active and not prefs["showCloud"]:
        return
    records = defaultdict(list)
    seen = Counter()
    editions = defaultdict(set)
    for provider in PROVIDERS:
        data = snapshot(provider)
        if not data or not binary(provider,True):
            continue
        for item in data["routes"]:
            name = match_key(item["name"])
            group = (provider,item["game"])
            if not records[group]:
                seen[provider,name] += 1
            records[group].append(item)
            if item.get("steam"):
                editions[name].add(item["steam"])
    if not records:
        return
    local = defaultdict(list)
    steam = defaultdict(list)
    app_ids = {}
    metadata = config.get("metadata")
    metadata = metadata if isinstance(metadata,dict) else {}
    for uid,(name,_,_,_) in library.items():
        meta = metadata.get(uid)
        meta = meta if isinstance(meta,dict) else {}
        media = config.get("media")
        legacy_media = uid.startswith("desktop:") and isinstance(media,list) and uid[8:] in media
        if meta.get("media", legacy_media) is True or facts.get(uid,{}).get("candidate"):
            continue
        local[match_key(meta.get("name") or name)].append(uid)
        app = uid[6:] if uid.startswith("steam:") else meta.get("steamId")
        if app:
            app_ids[uid] = str(app)
            steam[str(app)].append(uid)
    for (provider, ident),variants in records.items():
        item = variants[0]
        name = match_key(item["name"])
        unique = all(seen[p,name]<=1 for p in PROVIDERS)
        ids = {r.get("steam") for r in variants if r.get("steam")}
        # Match both services to the same library row even after a local
        # rename. Never infer a Steam grant or modify either launch key.
        if unique and not ids and len(editions[name]) == 1:
            ids = editions[name]
        candidates = list(steam[next(iter(ids))]) if len(ids)==1 and next(iter(ids)) in steam else []
        if not candidates and unique and len(ids)<=1:
            # A custom title can share a name with a different Steam release.
            # Its explicitly assigned Steam ID has the same weight as a manifest.
            matches = local[name]
            if not ids or all(uid not in app_ids or app_ids[uid] in ids for uid in matches):
                candidates = matches
        standalone = len(candidates)!=1
        uid = ("cloud:"+(key("name",name) if unique else key(provider,ident))) if standalone else candidates[0]
        if active:
            variants = [route for route in variants if route["key"] in active]
            if not variants:
                continue
            item = variants[0]
        info = facts.setdefault(uid,{})
        if standalone:
            library.setdefault(uid,(item["name"],None,[],None))
            info.update(installed=False,launcher="QuickGaming")
            # Preserve a confirmed Steam edition for store matching without
            # adding it to the installed list or granting a store action.
            if len(ids)==1:
                info["cloudSteam"] = next(iter(ids))
        targets = info.setdefault("streams",[])
        for variant in variants:
            targets.append({k:clean(variant.get(k),64) for k in ("key","provider","store")})
            if prefs["artwork"]:
                folder = artwork_root()/variant["key"]
                for role in ("image","banner"):
                    art = folder/(role+".webp")
                    if art.is_file() and not art.is_symlink():
                        info.setdefault("stream"+role,art)
        info.setdefault("cloudStudio",clean(item.get("studio"),100))
        info.setdefault("cloudSummary",clean(item.get("summary"),512))


def attach(row, info):
    if not info.get("streams"):
        return row
    row["streams"] = info["streams"]
    if info.get("cloudSteam") and not row.get("steamId"):
        row["steamId"] = info["cloudSteam"]
    row["localAvailable"] = row["available"] and row["source"]!="cloud"
    row["available"] = True
    if not row.get("cover") and info.get("streamimage"):
        row.update(image=info["streamimage"].as_uri(),cover=True)
    if not row.get("banner") and info.get("streambanner"):
        row["banner"] = info["streambanner"].as_uri()
    if not row.get("studio"):
        row["studio"] = info.get("cloudStudio","")
    if not row.get("summary"):
        row["summary"] = info.get("cloudSummary","")
    return row
