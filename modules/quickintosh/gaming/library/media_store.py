"""Read local QuickGaming art. Catalogue and launch paths never access the network."""
import json
import os
from pathlib import Path
import re
import stat

VERSION = 1
LIMIT = 256 * 1024 * 1024
VIDEO_LIMIT = 16 * 1024 * 1024
IMAGE_LIMIT = 12 * 1024 * 1024
ROLES = ("banner", "logo", "capsule", "cover", "video", "still0", "still1", "still2")
FILE = re.compile(r"(banner|logo|capsule|cover|video|still[012])-([0-9a-f]{16})\.(webp|png|webm|mp4)")


def app_id(value):
    if type(value) not in (int, str):
        return ""
    text = str(value)
    return text if re.fullmatch("[1-9][0-9]{0,9}", text) and int(text) <= 0xffffffff else ""


def base():
    cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home()/".cache")
    if not cache.is_absolute():
        cache = Path.home()/".cache"
    return cache/"quickintosh"/"game-art"/str(VERSION)


def local_video(value):
    if not value:
        return ""
    if not isinstance(value, str):
        raise ValueError("Invalid film")
    path = Path(value)
    suffix = path.suffix.lower()
    if (not path.is_absolute() or suffix not in (".mp4", ".webm", ".m4v") or
            not path.is_file() or path.stat().st_size > 512*1024*1024):
        raise ValueError("Invalid film")
    with path.open("rb") as stream:
        header = stream.read(16)
    if not (header.startswith(b"\x1aE\xdf\xa3") if suffix == ".webm" else header[4:8] == b"ftyp"):
        raise ValueError("Unknown film format")
    return str(path)


def clean(value, length):
    return " ".join(value.split())[:length] if isinstance(value, str) else ""


def read(key):
    """Only expose immutable, regular local files, never URLs from JSON."""
    key = app_id(key)
    if not key:
        return {}
    folder = base()/key
    index = folder/"index.json"
    try:
        if not index.exists() or folder.is_symlink() or folder.parent.is_symlink():
            return {}
        info = index.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 16384:
            return {}
        with index.open("rb") as stream:
            raw = json.loads(stream.read(16385))
        if (not isinstance(raw, dict) or raw.get("id") != key or raw.get("version") != VERSION
                or not isinstance(raw.get("files"), dict)):
            return {}
        result = {"id": key, "name": clean(raw.get("name"), 180),
                  "studio": clean(raw.get("studio"), 100), "summary": clean(raw.get("summary"), 600),
                  "language": clean(raw.get("language"), 12),
                  "support": raw.get("support") if raw.get("support") in ("full", "partial") else "",
                  "hasVideo": raw.get("hasVideo") is True}
        for role in ROLES:
            name = raw["files"].get(role)
            match = FILE.fullmatch(name) if isinstance(name, str) else None
            if (not match or match[1] != role or
                    (role == "video") != (match[3] in ("mp4", "webm"))):
                continue
            try:
                data = (folder/name).lstat()
            except OSError:
                continue
            if stat.S_ISREG(data.st_mode) and 0 < data.st_size <= (VIDEO_LIMIT if role == "video" else IMAGE_LIMIT):
                result[role] = (folder/name).as_uri()
        return result if any(role in result for role in ROLES) else {}
    except (OSError, ValueError, RecursionError, TypeError):
        return {}


def attach(item, cached):
    """Explicit and launcher-owned art always wins over network cache."""
    result = dict(item)
    if cached and cached.get("id") == item.get("steamId"):
        result.update(artCached=True, artTitle=cached.get("name", ""), artLanguage=cached.get("language", ""),
                      studio=cached.get("studio", ""), summary=cached.get("summary", ""),
                      support=cached.get("support", ""), hasVideo=cached.get("hasVideo", False),
                      stills=[cached[k] for k in ("still0","still1","still2") if cached.get(k)])
        if not item.get("cover") and cached.get("cover"):
            result.update(image=cached["cover"], cover=True)
        for role in ("banner", "logo", "video", "capsule"):
            if role == "capsule" and item.get("customCover"):
                continue
            if cached.get(role) and not item.get(role):
                result[role] = cached[role]
    return result
