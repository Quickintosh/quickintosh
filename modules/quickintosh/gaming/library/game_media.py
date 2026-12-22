"""Optional QuickGaming artwork worker. One explicit operation per process.

Only a search string or a public numeric Steam ID leaves the device. The
discovery and launch processes never import this worker. No cookies, accounts,
launcher metadata, remote URLs or executable commands cross this interface.
"""
import fcntl
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageOps
import media_store as store

LANGUAGES = {"pt_BR": ("brazilian", "BR"), "es": ("spanish", "ES"), "en": ("english", "US")}
APP = "https://store.steampowered.com/api/appdetails"
REVIEWS = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"
BROWSE = "https://api.steampowered.com/IStoreBrowseService/GetItems/v1/"
SEARCH = "https://store.steampowered.com/api/storesearch/"
IMAGES = "https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/"
MOVIES = "https://video.fastly.steamstatic.com/store_trailers/"
JSON_LIMIT = 2 * 1024 * 1024
MAX_PIXELS = 20_000_000
BUDGET = 52 * 1024 * 1024
ASSET = re.compile(r"(?:[0-9a-f]{16,64}/)?[a-zA-Z0-9_-]{1,100}\.(?:jpg|png|jpeg|webp)")
CLIP = re.compile(r"[0-9]+/[0-9a-f]{20,64}/[0-9]+/microtrailer\.(webm|mp4)")
ERRORS = (ValueError, OSError, TypeError, KeyError, RecursionError, IndexError, Image.DecompressionBombError)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self):
        self.opener = urllib.request.build_opener(NoRedirect())
        self.remaining = BUDGET
        self.until = time.monotonic() + 36

    def fetch(self, url, limit, kind):
        parsed = urllib.parse.urlsplit(url)
        if (parsed.scheme != "https" or parsed.fragment or parsed.username or parsed.password or
                not url.startswith((BROWSE+"?", SEARCH+"?", APP+"?", REVIEWS+"?", IMAGES, MOVIES))):
            raise ValueError("Unexpected origin")
        limit = min(limit, self.remaining)
        timeout = min(8, self.until - time.monotonic())
        if limit <= 0 or timeout <= 0:
            raise ValueError("Request budget exceeded")
        request = urllib.request.Request(url, headers={
            "User-Agent": "QuickGaming/1.0 (Quickintosh; optional game artwork)",
            "Accept": {"image": "image/*", "video": "video/*", "json": "application/json"}[kind]})
        with self.opener.open(request, timeout=timeout) as response:
            mime = response.headers.get_content_type()
            if response.status != 200 or int(response.headers.get("Content-Length", 0)) > limit:
                raise ValueError("Unexpected response")
            if mime not in {
                "image": ("image/jpeg", "image/png", "image/webp"),
                "video": ("video/mp4", "video/webm", "application/octet-stream"),
                "json": ("application/json", "text/json", "text/plain")
            }[kind]:
                raise ValueError("Unexpected response type")
            body = bytearray()
            while True:
                if time.monotonic() >= self.until:
                    raise ValueError("Request expired")
                chunk = response.read(min(65536, limit-len(body)+1))
                self.remaining -= len(chunk)
                if not chunk:
                    break
                body.extend(chunk)
                if len(body) > limit:
                    raise ValueError("File too big")
            return bytes(body)

    def query(self, url, args):
        return json.loads(self.fetch(url + "?" + urllib.parse.urlencode(args), JSON_LIMIT, "json"))


def search(client, text, language):
    if not isinstance(text, str) or not text.isprintable() or not 1 <= len(text.strip()) <= 120:
        raise ValueError("Search term required")
    lang, country = LANGUAGES[language]
    page = client.query(SEARCH, {"term": text.strip(), "l": lang, "cc": country})
    if not isinstance(page, dict) or not isinstance(page.get("items"), list):
        raise ValueError("Invalid results")
    rows = []
    for row in page["items"][:40]:
        if not isinstance(row, dict) or row.get("type") != "app":
            continue
        app = store.app_id(row.get("id"))
        name = store.clean(row.get("name"), 180)
        if app and name and not any(r["id"] == app for r in rows):
            rows.append({"id": app, "name": name})
    return rows[:10]


def details(client, key, language):
    lang, country = LANGUAGES[language]
    body = {"ids": [{"appid": int(key)}],
            "context": {"language": lang, "country_code": country, "steam_realm": 1},
            "data_request": {"include_assets": True, "include_screenshots": True,
                             "include_trailers": True, "include_basic_info": True}}
    response = client.query(BROWSE, {"input_json": json.dumps(body, separators=(",", ":"))})
    for row in response["response"]["store_items"]:
        if (isinstance(row, dict) and row.get("appid") == int(key) and row.get("success") == 1
                and row.get("visible") and row.get("name") and isinstance(row.get("assets"), dict)):
            return row
    raise ValueError("Unknown title")


def resources(item, key):
    """Use a fixed CDN path. Never follow URLs or format strings from the API."""
    assets = item["assets"]
    roles = {
        "banner": ("library_hero_2x", "library_hero"),
        "logo": ("library_logo", "logo"),
        "capsule": ("main_capsule", "header_2x", "header"),
        "cover": ("library_capsule_2x", "library_capsule")
    }
    result = {}
    for role, aliases in roles.items():
        candidates = [assets.get(alias) for alias in aliases]
        if role == "logo":
            candidates.append("logo.png")
        result[role] = list(dict.fromkeys(IMAGES + key + "/" + name for name in candidates
                                         if isinstance(name, str) and ASSET.fullmatch(name)))[:2]
    prefix = "steam/apps/" + key + "/"
    pictures = item.get("screenshots") or {}
    for row in (pictures.get("all_ages_screenshots", []) if isinstance(pictures, dict) else [])[:8]:
        path = str(row.get("filename", "")).split("?")[0] if isinstance(row, dict) else ""
        if path.startswith(prefix) and ASSET.fullmatch(path[len(prefix):]):
            n = sum(1 for role in result if role.startswith("still"))
            result["still"+str(n)] = [IMAGES + key + "/" + path[len(prefix):]]
            if n >= 2:
                break
    if not result["banner"] and "still0" in result:
        result["banner"] = result.pop("still0")
    trailers = item.get("trailers") or {}
    for trailer in (trailers.get("highlights", []) if isinstance(trailers, dict) else [])[:4]:
        if not isinstance(trailer, dict):
            continue
        for source in trailer.get("microtrailer", [])[:5]:
            name = source.get("filename") if isinstance(source, dict) else None
            if (isinstance(name, str) and name.startswith(key+"/") and CLIP.fullmatch(name[len(key)+1:])):
                result.setdefault("video", []).append(MOVIES + name)
        if result.get("video"):
            result["video"] = result["video"][:2]
            break
    return result


def normalize_image(role, body):
    with Image.open(io.BytesIO(body), formats=["PNG", "JPEG", "WEBP"]) as original:
        if (original.width*original.height > MAX_PIXELS or min(original.size) < 8 or
                max(original.size) > 8192 or getattr(original, "is_animated", False)):
            raise ValueError("Invalid image")
        im = ImageOps.exif_transpose(original).convert("RGBA" if role == "logo" else "RGB")
    output = io.BytesIO()
    if role == "logo":
        box = im.getbbox()
        if not box:
            raise ValueError("Empty logo")
        im = im.crop(box)
        im.thumbnail((1400, 800), Image.Resampling.LANCZOS)
        # A black single-colour wordmark disappears against the home vignette.
        # Preserve all alpha and keep full-colour logos in their original palette.
        probe = im.copy()
        probe.thumbnail((96, 96))
        pixels = [max(p[:3]) for p in probe.get_flattened_data() if p[3] > 96]
        if pixels and sum(v < 100 for v in pixels) / len(pixels) > .93:
            white = Image.new("RGBA", im.size, (255, 255, 255, 255))
            white.putalpha(im.getchannel("A"))
            im = white
        im.info.clear()
        im.save(output, format="PNG")
        return output.getvalue(), "png"
    bounds = {"capsule": (960, 560), "banner": (3840, 1660), "cover": (720, 1080)}
    im.thumbnail(bounds.get(role, (1600, 900)), Image.Resampling.LANCZOS)
    im.info.clear()
    im.save(output, format="WEBP", quality=91, method=3)
    return output.getvalue(), "webp"


def retrieve(client, role, urls):
    for url in urls:
        try:
            if role == "video":
                data = client.fetch(url, store.VIDEO_LIMIT, "video")
                if url.endswith(".webm") and data.startswith(b"\x1aE\xdf\xa3"):
                    return data, "webm"
                if url.endswith(".mp4") and data[4:8] == b"ftyp":
                    return data, "mp4"
            else:
                data, extension = normalize_image(role, client.fetch(url, store.IMAGE_LIMIT, "image"))
                if 0 < len(data) <= store.IMAGE_LIMIT:
                    return data, extension
        except ERRORS:
            continue
    return None


def atomic(path, body):
    f = tempfile.NamedTemporaryFile(dir=path.parent, prefix=".part-", delete=False)
    try:
        with f:
            f.write(body)
            f.flush()
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def reconcile(folder, keep, clear=False):
    """Only remove files owned by this version, never arbitrary directory contents."""
    total = 0
    for path in folder.iterdir():
        if (path.name != "index.json" and not store.FILE.fullmatch(path.name)
                and not path.name.startswith(".part-")):
            continue
        if path.is_symlink() or not path.is_file():
            continue
        if clear or (keep is not None and path.name != "index.json" and path.name not in keep):
            path.unlink()
        else:
            total += path.stat().st_size
    if clear:
        try:
            folder.rmdir()
        except OSError:
            pass
    return total


def cache_stats(root, current=None, clear=False):
    entries = []
    for folder in root.iterdir():
        if store.app_id(folder.name) and not folder.is_symlink() and folder.is_dir():
            entries.append((folder.stat().st_mtime, folder, reconcile(folder, None, clear)))
    size = sum(entry[2] for entry in entries) + trim_titles(root,clear)
    count = 0 if clear else len(entries)
    if current:
        for _, folder, length in sorted(entries):
            if size <= store.LIMIT:
                break
            if folder != current:
                reconcile(folder, None, True)
                size -= length
                count -= 1
    return {"bytes": size, "count": count}


def save(root, key, meta, files):
    folder = root/key
    if folder.is_symlink():
        raise ValueError("Invalid output folder")
    folder.mkdir(mode=0o700, exist_ok=True)
    previous = store.read(key)
    names = {role: Path(urllib.parse.urlsplit(previous[role]).path).name
             for role in store.ROLES if role in previous}
    for role, (data, extension) in files.items():
        filename = f"{role}-{hashlib.sha256(data).hexdigest()[:16]}.{extension}"
        atomic(folder/filename, data)
        names[role] = filename
    atomic(folder/"index.json", json.dumps(dict(meta, files=names, version=store.VERSION),
                                          ensure_ascii=False).encode())
    reconcile(folder, set(names.values()))
    return dict(cache_stats(root, folder), item=store.read(key))


def download(client, key, language, video, gallery):
    item = details(client, key, language)
    sources = resources(item, key)
    info = item.get("basic_info", {})
    studios = info.get("developers", []) if isinstance(info, dict) else []
    studio = studios[0].get("name", "") if studios and isinstance(studios[0], dict) else ""
    categories = item.get("categories", {})
    controllers = categories.get("controller_categoryids", []) if isinstance(categories, dict) else []
    meta = {"id": key, "name": store.clean(item["name"], 180),
            "summary": store.clean(info.get("short_description"), 600) if isinstance(info, dict) else "",
            "studio": store.clean(studio, 100), "language": language, "hasVideo": bool(sources.get("video")),
            "support": "full" if 28 in controllers else "partial" if 18 in controllers else ""}
    files = {}
    for role, urls in sources.items():
        if (role == "video" and not video) or (role.startswith("still") and not gallery):
            continue
        result = retrieve(client, role, urls)
        if result:
            files[role] = result
    if not files:
        raise ValueError("No usable artwork")
    return meta, files


def product_page(client, key, language):
    """Only public catalogue information. No player identifiers or account state."""
    lang, country = LANGUAGES[language]
    def text(value, size=180):
        return store.clean(html.unescape(re.sub(r"<[^>]*>", " ", value)), size) if isinstance(value, str) else ""

    def app_info(app):
        result = client.query(APP, {"appids": app, "l": lang, "cc": country})[app]
        data = result.get("data", {})
        if result.get("success") and str(data.get("steam_appid")) == app:
            return data
        raise ValueError("Wrong application")

    page = {}
    dlc = []
    try:
        data = app_info(key)
        page["description"] = text(data.get("about_the_game") or data.get("short_description"), 3500)
        page["genres"] = [text(g.get("description"), 48) for g in data.get("genres", [])[:5] if isinstance(g, dict)]
        page["studio"] = text(", ".join(data.get("developers", [])))
        page["released"] = text(data.get("release_date", {}).get("date"), 50)
        awards = data.get("achievements") or {}
        page["achievements"] = [text(a.get("name")) for a in awards.get("highlighted", [])[:12] if isinstance(a, dict)]
        page["total"] = max(0, int(awards.get("total", 0)))
        dlc = [i for raw in data.get("dlc", [])[:64] if (i := store.app_id(raw)) and i != key]
    except (*ERRORS, AttributeError):
        pass
    try:
        reviews = client.query(REVIEWS, {"appid": key, "languages[0]": "all", "num_per_page": 12})["response"]
        if reviews:
            summary = reviews["query_summary"]
            count, positive = int(summary["total_reviews"]), int(summary["total_positive"])
            if 0 <= positive <= count and count:
                page.update(votes=count, positive=positive)
            rows = sorted(reviews.get("reviews", []), key=lambda r: r.get("language") != lang)
            page["reviews"] = [{"positive": r["voted_up"] is True, "body": text(r["review"], 1800)}
                               for r in rows[:12] if r.get("review") and type(r.get("voted_up")) is bool]
    except (*ERRORS, AttributeError):
        pass
    if dlc:
        names = {}
        try:
            query = {"ids": [{"appid": int(i)} for i in dlc],
                     "context": {"language": lang, "country_code": country, "steam_realm": 1}}
            rows = client.query(BROWSE, {"input_json": json.dumps(query)})["response"]["store_items"]
            names = {str(r["appid"]): text(r["name"]) for r in rows if r.get("success") == 1 and r.get("visible")}
        except (*ERRORS, AttributeError):
            pass
        page["dlc"] = [{"id": i, "title": names.get(i) or "Steam · "+i} for i in dlc]
    if not page:
        raise ValueError("No product data")
    return {"page": page}


def trim_titles(root, clear=False):
    folder = root/"titles"
    if not folder.is_dir() or folder.is_symlink():
        return 0
    files = [p for p in folder.iterdir() if not p.is_symlink() and p.is_file()
             and re.fullmatch(r"[1-9][0-9]{0,9}-(en|es|pt_BR)\.png",p.name)]
    total = 0
    for file in sorted(files,key=lambda p:p.stat().st_mtime,reverse=True):
        size = file.stat().st_size
        if clear or total+size > 24*1024**2:
            file.unlink(missing_ok=True)
        else:
            total += size
    return total


def title_image(key, language):
    if not key:
        raise ValueError("Invalid AppID")
    root = store.base()
    folder = root/"titles"
    if root.is_symlink() or root.parent.is_symlink() or folder.is_symlink():
        raise ValueError("Invalid cache")
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    path = folder/(key+"-"+language+".png")
    if not path.is_symlink() and path.is_file() and time.time()-path.stat().st_mtime < 7*86400:
        return path.as_uri()
    image = retrieve(Client(),"logo",[library_logo(key,language)])
    if not image:
        raise ValueError("No usable title")
    with os.fdopen(os.open(root/".lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600),"w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        atomic(path,image[0])
        trim_titles(root)
    return path.as_uri()


def library_logo(key, language):
    # StoreBrowse often omits library_logo. Resolve only the asset filename
    # from public Steam appinfo, never a third-party image or arbitrary URL.
    if not store.app_id(key):
        raise ValueError("Invalid AppID")
    url = "https://api.steamcmd.net/v1/info/" + key
    with urllib.request.build_opener(NoRedirect()).open(url, timeout=4) as response:
        raw = response.read(JSON_LIMIT+1)
    if len(raw)>JSON_LIMIT:
        raise ValueError("App info too large")
    common = json.loads(raw)["data"][key]["common"]
    logo = common["library_assets_full"]["library_logo"]
    for size in ("image","image2x"):
        images = logo.get(size) or {}
        for lang in (LANGUAGES[language][0],"english"):
            path = images.get(lang)
            if isinstance(path,str) and ASSET.fullmatch(path) and path.endswith(".png"):
                return IMAGES + key + "/" + path
    raise ValueError("Missing library logo")


def main(request):
    op = request.get("action")
    language = request.get("language", "en")
    if language not in LANGUAGES:
        raise ValueError("Unknown language")
    if op == "logo":
        return {"logo":title_image(store.app_id(request.get("id")), language)}
    if op == "product":
        key = store.app_id(request.get("id"))
        if not key:
            raise ValueError("Invalid AppID")
        return product_page(Client(), key, language)
    if op == "search":
        return {"matches": search(Client(), request.get("term"), language)}
    if op not in ("fetch", "clear", "stats"):
        raise ValueError("Unexpected operation")
    root = store.base()
    if root.is_symlink() or root.parent.is_symlink():
        raise ValueError("Invalid cache")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if op == "fetch":
        key = store.app_id(request.get("id"))
        if not key:
            raise ValueError("Invalid AppID")
        meta, files = download(Client(), key, language, request.get("video") is True, request.get("gallery") is True)
    fd = os.open(root/".lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if op == "fetch":
            return save(root, key, meta, files)
        return cache_stats(root, clear=op == "clear")


if __name__ == "__main__":
    try:
        line = sys.stdin.buffer.readline(8193)
        data = json.loads(line) if len(line) <= 8192 else None
        if not isinstance(data, dict):
            raise ValueError("Expected request")
        print(json.dumps(main(data)))
    except (*ERRORS, AttributeError, EOFError):
        print('{"error":true}')
        sys.exit(1)
