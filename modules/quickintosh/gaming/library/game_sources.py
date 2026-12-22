"""QuickGaming store catalogue. Read local ownership hints, never credentials.

A source supplies metadata and download options only. It cannot create an
executable shortcut or decide which store account the player owns.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import time
import unicodedata
import urllib.parse
import urllib.request

import cloud_catalog
import media_store
from providers import read_bytes

SOURCE_LIMIT = 32 * 1024**2
MAX_TITLES = 50000
MAX_JOBS = 200
DIGEST = re.compile(r"[A-Fa-f0-9]{64}")
MAGNET = re.compile(r"urn:btih:(?:[0-9a-f]{40}|[a-z2-7]{32})", re.I)
IDENT = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,179}")
STORE_NAME = {"steam":"Steam", "legendary":"Epic Games Store", "gog":"GOG", "nile":"Amazon Games"}
ORIGIN_ORDER = ("steam", "legendary", "gog", "nile", "sources")
STAGES = ("waiting", "active", "paused", "interrupted", "failed", "complete", "canceled", "stopping")
LIMITS = (0, 1, 2, 5, 10, 15, 20, 30, 50, 100)
SCHEMA = """
CREATE TABLE IF NOT EXISTS listing_art(app TEXT PRIMARY KEY, checked INTEGER, payload TEXT);
CREATE TABLE IF NOT EXISTS discovery(query TEXT PRIMARY KEY, checked INTEGER NOT NULL, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS storefront(app TEXT PRIMARY KEY, title TEXT NOT NULL, checked INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS sources(
 id TEXT PRIMARY KEY, title TEXT NOT NULL, location TEXT UNIQUE NOT NULL,
 enabled INTEGER NOT NULL DEFAULT 1, checked INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS offers(
 id TEXT PRIMARY KEY, source TEXT NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
 title TEXT NOT NULL, name TEXT NOT NULL, steam TEXT NOT NULL, display TEXT NOT NULL,
 posted TEXT NOT NULL, urls TEXT NOT NULL, digest TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS matches ON offers(name,steam);
CREATE INDEX IF NOT EXISTS offers_source ON offers(source);
CREATE TABLE IF NOT EXISTS accounts(
 id TEXT PRIMARY KEY, store TEXT NOT NULL, app TEXT NOT NULL, title TEXT NOT NULL,
 name TEXT NOT NULL, kind TEXT NOT NULL, imported INTEGER NOT NULL DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS ownership ON accounts(store,app,kind);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS jobs(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, source TEXT NOT NULL, steam TEXT NOT NULL,
 kind TEXT NOT NULL, urls TEXT NOT NULL, digest TEXT NOT NULL, fingerprint TEXT NOT NULL,
 folder TEXT NOT NULL, stage TEXT NOT NULL, priority INTEGER NOT NULL,
 updated INTEGER NOT NULL, done INTEGER NOT NULL DEFAULT 0, total INTEGER NOT NULL DEFAULT 0,
 error TEXT NOT NULL DEFAULT '', filename TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS wishlist(id TEXT PRIMARY KEY,title TEXT NOT NULL,steam TEXT NOT NULL);
"""


class StoreError(ValueError):
    pass


def state_dir():
    state = Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local/state")
    if not state.is_absolute():
        state = Path.home()/".local/state"
    return state/"quickintosh"/"downloads"


def database():
    root = state_dir()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = root/"catalog.sqlite"
    if (root.is_symlink() or path.is_symlink() or root.stat().st_uid != os.getuid() or
            (path.exists() and (not path.is_file() or path.stat().st_uid != os.getuid()))):
        raise StoreError("state")
    root.chmod(0o700)
    db = sqlite3.connect(path, timeout=4)
    path.chmod(0o600)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    return db


def option(db, key, default=""):
    row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def destination(db):
    return Path(option(db, "folder", str(Path.home()/"Games"/"QuickGaming")))


def origin_order(db):
    current = option(db, "originOrder").split(",")
    if len(current) != len(ORIGIN_ORDER) or set(current) != set(ORIGIN_ORDER):
        return list(ORIGIN_ORDER)
    return current


def settings(db):
    path = destination(db)
    nearest = path
    while not nearest.exists() and nearest.parent != nearest:
        nearest = nearest.parent
    space = shutil.disk_usage(nearest)
    return {"folder":str(path), "free":space.free, "capacity":space.total, "parallel":int(option(db, "parallel", 2)),
            "preferLibrary":option(db, "preferLibrary", "yes") == "yes",
            "originOrder":origin_order(db),
            "scheduled":option(db, "scheduled", "no") == "yes",
            "start":int(option(db, "start", 0)), "end":int(option(db, "end", 360)),
            "split":int(option(db, "split", 6)), "rate":int(option(db, "rate", 0)),
            "gameRate":int(option(db, "gameRate", 10)), "during":option(db, "during", "yes") == "yes",
            "limits":LIMITS, "available":bool(shutil.which("aria2c"))}


def configure(db, key, value):
    if key == "folder":
        path = Path(value)
        if not path.is_absolute() or not path.is_dir() or not os.access(path, os.W_OK) or not str(path).isprintable():
            raise StoreError("folder")
        value = str(path.resolve())
    elif key in ("start","end") and type(value) is int and 0 <= value < 1440 and value % 15 == 0:
        if value==int(option(db,"end" if key=="start" else "start",360 if key=="start" else 0)):raise StoreError("option")
        value=str(value)
    elif key == "originOrder" and isinstance(value,list) and len(value)==len(ORIGIN_ORDER):
        if not all(isinstance(item,str) for item in value) or set(value)!=set(ORIGIN_ORDER):
            raise StoreError("option")
        value = ",".join(value)
    elif key in ("scheduled","during","preferLibrary") and type(value) is bool:
        value = "yes" if value else "no"
    elif type(value) is int and value in {"parallel":range(1, 5), "split":(1, 2, 4, 6, 8, 12, 16),
                                          "rate":LIMITS, "gameRate":LIMITS}.get(key, ()):
        value = str(value)
    else:
        raise StoreError("option")
    with db:
        db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, value))


def safe(value, size=200):
    if not isinstance(value, str):
        return ""
    return " ".join("".join(c for c in value if c.isprintable()).split())[:size]


def normalized(value):
    folded = unicodedata.normalize("NFKD", value.casefold().replace("™","").replace("®",""))
    return " ".join(re.findall(r"[^\W_]+", "".join(c for c in folded if not unicodedata.combining(c))))


def fingerprint(*fields):
    return hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode("ascii")).hexdigest()


def classify(address, local=False):
    if (not isinstance(address, str) or not address.isprintable() or len(address) > 8192
            or any(c.isspace() for c in address) or "\\" in address):
        raise StoreError("link")
    try:
        url = urllib.parse.urlsplit(address)
        if url.scheme == "magnet":
            params = urllib.parse.parse_qs(url.query, max_num_fields=80)
            if not any(MAGNET.fullmatch(v) for v in params.get("xt", ())):
                raise StoreError("link")
            return "magnet"
        host = url.hostname
        if not host or url.username is not None or url.password is not None or url.port == 0:
            raise StoreError("link")
        if url.scheme != "https" and not (local and url.scheme == "http"):
            raise StoreError("link")
        if not re.fullmatch(r"[A-Za-z0-9._:-]+", host):
            raise StoreError("link")
        return url.scheme
    except ValueError as exc:
        raise StoreError("link") from exc


class StrictRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if classify(newurl) != "https":
            raise StoreError("link")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(location):
    if not isinstance(location, str) or len(location) > 4096 or not location.isprintable():
        raise StoreError("source")
    if location.startswith("/"):
        if Path(location).suffix.lower() != ".json":
            raise StoreError("source")
        return read_bytes(Path(location), SOURCE_LIMIT)
    if classify(location) != "https":
        raise StoreError("source")
    client = urllib.request.build_opener(StrictRedirect())
    request = urllib.request.Request(location, headers={"Accept":"application/json","User-Agent":"QuickGaming/1.0"})
    with client.open(request, timeout=12) as response:
        if response.status != 200 or int(response.headers.get("Content-Length", 0)) > SOURCE_LIMIT:
            raise StoreError("large")
        body = response.read(SOURCE_LIMIT + 1)
    if len(body) > SOURCE_LIMIT:
        raise StoreError("large")
    return body


def decode(raw):
    document = json.loads(raw)
    if not isinstance(document, dict):
        raise StoreError("source")
    title = safe(document.get("name"), 80)
    items = document.get("downloads")
    if not title or not isinstance(items, list) or not 1 <= len(items) <= MAX_TITLES:
        raise StoreError("source")
    result = []
    skipped = 0
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("uris"), list):
            skipped += 1
            continue
        label = safe(item.get("title"))
        tags = (item.get("steamId"), item.get("steamAppId"))
        steam = next((k for v in tags if (k := media_store.app_id(v))), "")
        digest = item.get("sha256") or ""
        if not label or not normalized(label) or (digest and (not isinstance(digest,str) or not DIGEST.fullmatch(digest))):
            skipped += 1
            continue
        urls = []
        for uri in item["uris"][:32]:
            try:
                classify(uri)
                if uri not in urls:
                    urls.append(uri)
            except StoreError:
                skipped += 1
        if not urls:
            continue
        result.append((label, normalized(label), steam, safe(item.get("fileSize"), 50),
                       safe(item.get("uploadDate"), 40), json.dumps(urls), digest.lower()))
    if not result:
        raise StoreError("empty")
    return title, result, skipped


def import_catalog(db, location, confirm="", refresh=""):
    if refresh:
        row = db.execute("SELECT location FROM sources WHERE id=?", (refresh,)).fetchone()
        if not row:
            raise StoreError("missing")
        location = row[0]
    raw = fetch(location)
    title, entries, skipped = decode(raw)
    key = fingerprint(location)[:32]
    revision = hashlib.sha256(raw).hexdigest()
    if refresh and key != refresh:
        raise StoreError("missing")
    if not refresh and not confirm:
        direct = peer = 0
        for entry in entries:
            for url in json.loads(entry[5]):
                if url.lower().startswith("magnet:"):
                    peer += 1
                else:
                    direct += 1
        return {"preview":{"title":title, "count":len(entries), "skipped":skipped, "revision":revision,
                           "domain":urllib.parse.urlsplit(location).hostname or Path(location).name,
                           "direct":direct,"peers":peer,
                           "sample":[dict(name=row[0],steamId=row[2]) for row in entries[:3]]}}
    if not refresh and confirm != revision:
        raise StoreError("changed")
    with db:
        db.execute("""INSERT INTO sources(id,title,location,checked) VALUES (?,?,?,?)
                      ON CONFLICT(id) DO UPDATE SET title=excluded.title,checked=excluded.checked""",
                   (key, title, location, int(time.time())))
        db.execute("DELETE FROM offers WHERE source=?", (key,))
        db.executemany("INSERT OR IGNORE INTO offers VALUES (?,?,?,?,?,?,?,?,?)",
                       ((fingerprint(key, row[0], row[2], row[5])[:32], key, *row) for row in entries))
    return {"imported":key}


def sources(db):
    rows = db.execute("""SELECT s.id,s.title,s.location,s.checked,s.enabled,count(o.id) AS count
                         FROM sources s LEFT JOIN offers o ON s.id=o.source GROUP BY s.id ORDER BY s.checked DESC""")
    result = []
    for source in rows:
        row = dict(source)
        location = row.pop("location")
        row["domain"] = urllib.parse.urlsplit(location).hostname or Path(location).name
        row["remote"] = bool(urllib.parse.urlsplit(location).hostname)
        row["sample"] = [dict(name=item[0],steamId=item[1]) for item in db.execute(
            "SELECT title,steam FROM offers WHERE source=? ORDER BY rowid LIMIT 3",(source["id"],))]
        result.append(row)
    return result


def change_source(db, key, remove):
    with db:
        if remove:
            db.execute("DELETE FROM sources WHERE id=?", (key,))
        else:
            db.execute("UPDATE sources SET enabled=1-enabled WHERE id=?", (key,))


def account(store, key, title, kind):
    key, title = str(key), safe(title)
    if (store not in STORE_NAME or not title or not normalized(title) or not IDENT.fullmatch(key)
            or (store == "steam" and not media_store.app_id(key))):
        return None
    return (fingerprint(store, key, kind)[:32], store, key, title, normalized(title), kind)


def account_cache():
    """Only public game fields from installed launchers' local caches."""
    home = Path.home()
    config = Path(os.getenv("XDG_CONFIG_HOME") or home/".config")
    for root, kind in ((config/"heroic", "heroic"), (home/".var/app/com.heroicgameslauncher.hgl/config/heroic", "flatpak")):
        for store in ("legendary", "gog", "nile"):
            path = root/"store_cache"/(store + "_library.json")
            try:
                doc = json.loads(read_bytes(path, SOURCE_LIMIT))
                games = doc.get("games" if store == "gog" else "library")
                if not isinstance(games, list):
                    continue
                for game in games[:MAX_TITLES]:
                    if not isinstance(game, dict) or game.get("is_dlc") or game.get("isDlc") or game.get("is_installed"):
                        continue
                    key = game.get("app_name") or game.get("appName")
                    if key and (row := account(store, key, game.get("title"), kind)):
                        yield row
            except (ValueError, OSError, AttributeError, RecursionError):
                continue


def import_steam(db, raw):
    doc = json.loads(raw)
    if isinstance(doc, dict):
        doc = doc.get("response", doc)
    rows = doc.get("games") if isinstance(doc, dict) else None
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_TITLES:
        raise StoreError("account")
    values = [r for game in rows if isinstance(game, dict)
              and (r := account("steam", game.get("appid"), game.get("name"), "steam"))]
    if not values:
        raise StoreError("account")
    with db:
        db.execute("DELETE FROM accounts WHERE imported=1")
        db.executemany("INSERT OR REPLACE INTO accounts VALUES (?,?,?,?,?,?,1)", values)


def refresh_accounts(db):
    accounts = list(account_cache())
    with db:
        db.execute("DELETE FROM accounts WHERE imported=0")
        db.executemany("INSERT OR IGNORE INTO accounts VALUES (?,?,?,?,?,?,0)", accounts)


def discover(db, term, language):
    """Keep public listings separate from account grants and user sources."""
    locale = {"pt_BR":"brazilian","es":"spanish"}.get(language,"english")
    query = locale + ":" + term.casefold()
    now = int(time.time())
    cached = db.execute("SELECT * FROM discovery WHERE query=?", (query,)).fetchone()
    if cached and now-cached["checked"] < (900 if term else 21600):
        return json.loads(cached["payload"]), False
    params = {"l":locale,"cc":{"brazilian":"BR","spanish":"ES"}.get(locale,"US")}
    if term:
        params["term"] = term
    endpoint = "storesearch/" if term else "featuredcategories"
    url = "https://store.steampowered.com/api/" + endpoint + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=5) as response:
            if urllib.parse.urlsplit(response.geturl()).hostname != "store.steampowered.com":
                raise ValueError()
            raw = response.read(2**20+1)
        if len(raw)>2**20:
            raise ValueError()
        data = json.loads(raw)
        groups = [data["items"]] if term else [data[key]["items"] for key in ("top_sellers","specials","new_releases")]
        found = {}
        for group in groups:
            if not isinstance(group,list):
                raise ValueError()
            for item in group[:50]:
                if not isinstance(item,dict) or item.get("type") != ("app" if term else 0):
                    continue
                app = media_store.app_id(item.get("id"))
                title = safe(item.get("name"))
                if app and title and app not in found:
                    found[app] = title
        if not term and not found:
            raise ValueError()
    except (OSError, ValueError, KeyError, TypeError):
        return (json.loads(cached["payload"]) if cached else {}), True
    with db:
        db.executemany("INSERT OR REPLACE INTO storefront VALUES (?,?,?)",
                       [(app,title,now) for app,title in found.items()])
        db.execute("INSERT OR REPLACE INTO discovery VALUES (?,?,?)",(query,now,json.dumps(found)))
        db.execute("DELETE FROM discovery WHERE query IN (SELECT query FROM discovery WHERE query NOT LIKE '%:' ORDER BY checked DESC,rowid DESC LIMIT -1 OFFSET 48)")
        db.execute("DELETE FROM storefront WHERE app NOT IN (SELECT steam FROM wishlist) AND checked<?",(now-30*86400,))
    return found, False


def public_art(db, rows, language):
    """One bounded request per page for hashed Steam CDN paths."""
    import game_media as media
    now = int(time.time())
    cached = {}
    missing = []
    for row in rows:
        app = row["steamId"]
        rec = db.execute("SELECT checked,payload FROM listing_art WHERE app=?",(app,)).fetchone()
        if rec:
            cached[app] = json.loads(rec["payload"])
            if rec["checked"] < now-86400:
                cached[app].pop("freeSteam",None)
        if not rec or rec["checked"] < now-86400 or "summary" not in cached[app]:
            missing.append({"appid":int(app)})
    if missing:
        lang, country = media.LANGUAGES.get(language,media.LANGUAGES["en"])
        body = {"ids":missing,"context":{"language":lang,"country_code":country,"steam_realm":1},
                "data_request":{"include_assets":True,"include_basic_info":True}}
        try:
            client = media.Client()
            client.until = time.monotonic()+4
            result = client.query(media.BROWSE, {"input_json":json.dumps(body,separators=(",",":"))})
            with db:
                for entry in result["response"]["store_items"]:
                    app = media.store.app_id(entry.get("appid"))
                    if (not app or {"appid":int(app)} not in missing or not isinstance(entry.get("assets"),dict)
                            or entry.get("success")!=1 or not entry.get("visible")):
                        continue
                    paths = media.resources(entry,app)
                    art = {k:v[-1 if k in ("banner","cover") else 0] for k,v in paths.items() if v and k in ("banner","logo","capsule","cover")}
                    if not (entry["assets"].get("library_logo") or entry["assets"].get("logo")):
                        art.pop("logo",None)
                    art["freeSteam"] = entry.get("is_free") is True and entry.get("type")==0
                    basic = entry.get("basic_info") or {}
                    art["studio"] = safe(next((d.get("name") for d in basic.get("developers",[]) if isinstance(d,dict)), ""))
                    art["summary"] = safe(basic.get("short_description"),450)
                    cached[app] = art
                    db.execute("INSERT OR REPLACE INTO listing_art VALUES (?,?,?)",(app,now,json.dumps(art)))
                db.execute("DELETE FROM listing_art WHERE checked<?",(now-7*86400,))
        except (OSError,ValueError,TypeError,KeyError,AttributeError,RuntimeError):
            pass
    for row in rows:
        for field,url in cached.get(row["steamId"],{}).items():
            if field=="cover":
                if not row.get("cover"):
                    row.update(image=url,cover=True)
            elif not row.get(field):
                row[field]=url


def assemble(db, library, term, page, wish=False, channel="", availability="all", sort="default", public=None, language="en"):
    """Group by AppID or unique name and resolve links only for visible titles."""
    entries, names, installed = {}, {}, []
    favorites = {row["id"] for row in db.execute("SELECT id FROM wishlist")}
    match = normalized(term)
    if availability not in ("all","owned","installed","available","sources") or sort not in ("default","title","reverse"):
        raise StoreError("source")
    if not isinstance(channel,str):raise StoreError("source")
    if channel and channel not in STORE_NAME.values() and not re.fullmatch("[a-f0-9]{32}",channel):
        raise StoreError("source")

    def index(name, steam):
        if steam and name:
            previous = names.setdefault(name, steam)
            if previous != steam:
                names[name] = ""

    # Keep conflicts even when the conflicting release is not on the page.
    for name, steam in db.execute("""
        SELECT name,app FROM accounts WHERE store='steam' AND imported=1
        UNION ALL SELECT o.name,o.steam FROM offers o JOIN sources s ON s.id=o.source
        WHERE s.enabled=1 AND o.steam!=''"""):
        index(name, steam)
    # Only use a title already bound by the library. A catalogue cannot
    # declare a provider, account grant, launch key or executable. Keep
    # cloud-only games without a store/source offer in the library.
    remote = {}
    for app in library:
        if app.get("media") or app.get("hidden") or app.get("available") is False:
            continue
        uid = str(app.get("uid") or "")
        title = safe(app.get("name"))
        if not title or not uid:
            continue
        # An artwork ID can group products. Only an account can add a store route.
        key = media_store.app_id(uid[6:] if uid.startswith("steam:") else app.get("steamId"))
        name = normalized(title)
        if app.get("streams"):
            exact = cloud_catalog.match_key(title)
            for alias in ([("steam",key)] if key else []) + [("title",exact)]:
                if alias in remote:
                    remote[alias] = None
                else:
                    remote[alias] = (uid, key, exact)
        if app.get("installed") and app.get("localAvailable") is not False:
            index(name, key)
            installed.append((app, title, name, key))

    def product(title, name, steam):
        key = steam or names.get(name, "")
        uid = "steam:"+key if key else "name:"+name
        if wish and uid not in favorites:
            return None
        row = entries.get(uid)
        if row is None:
            row = {"uid":uid, "name":title, "steamId":key, "favorite":uid in favorites, "origins":[]}
            entries[uid] = row
        if match and match in name:
            row["_matched"] = True
        return row

    for app, title, name, key in installed:
        row = product(title, name, key)
        if row and not row.get("installed"):
            row["installed"] = app["uid"]
            row.update({k:app[k] for k in ("image","cover","logo","banner","capsule","studio","summary","video")
                        if app.get(k)})
    for item in db.execute("""SELECT * FROM accounts WHERE store!='steam' OR imported=1
                          ORDER BY store='steam' DESC,title COLLATE NOCASE"""):
        row = product(item["title"], item["name"], item["app"] if item["store"]=="steam" else "")
        if row:
            label = STORE_NAME[item["store"]]
            if channel==label:row["_channel"]=True
            if not any(option["label"] == label for option in row["origins"]):
                row["origins"].append({"id":"account:"+item["id"],"label":label,"kind":"store","store":item["store"],"provider":item["kind"]})
    # Do not fetch or parse a catalogue's URLs for every keystroke, page,
    # or artwork refresh. The database already holds their normalized titles.
    for ident, title, name, key, group in db.execute("""
            SELECT o.id,o.title,o.name,o.steam,o.source FROM offers o JOIN sources s ON s.id=o.source
            WHERE s.enabled=1 ORDER BY s.checked DESC,o.rowid"""):
        row = product(title, name, key)
        if row:
            ids = row.setdefault("_offers", [])
            if channel==group:
                row["_channel"]=True
                # Keep the chosen source ahead of other sources without
                # reversing its releases or dropping the first at the cap.
                position = row.get("_selectedOffers", 0)
                if position < 30:
                    ids.insert(position,ident)
                    row["_selectedOffers"] = position + 1
                    del ids[30:]
            elif len(ids)<30:
                ids.append(ident)

    if public is not None:
        listings = dict(public)
        if wish:
            listings.update(db.execute("SELECT app, storefront.title FROM storefront JOIN wishlist ON app=steam"))
        for rank,(app,title) in enumerate(listings.items()):
            row = product(title,normalized(title),app)
            if not row:
                continue
            row["_rank"] = rank
            if term and app in public:
                row["_matched"] = True
            if not any(o.get("store")=="steam" for o in row["origins"]):
                row["publicSteam"] = True

    def includes(row):
        if (match and not row.get("_matched")) or (channel and not row.get("_channel")):
            return False
        if availability=="owned":
            return bool(row["origins"])
        if availability=="installed":
            return bool(row.get("installed"))
        if availability=="sources":
            return bool(row.get("_offers"))
        if availability=="available":
            return not row.get("installed") and bool(row["origins"] or row.get("_offers") or row.get("publicSteam"))
        return True

    preferred = [row for row in entries.values() if includes(row)]
    if sort=="default":
        preferred.sort(key=lambda row: (row.get("_rank",999), not (row["origins"] or row.get("_offers")), not row["favorite"]))
    else:
        preferred.sort(key=lambda row: (normalized(row["name"]), row["uid"]),reverse=sort=="reverse")
    order = origin_order(db)
    if option(db,"preferLibrary","yes")=="yes":
        order.remove("sources")
        order.append("sources")
    start = max(0, min(page, (max(len(preferred),1)-1)//24))*24
    items, visible = [], []
    for item in preferred[start:start+24]:
        listed = item.pop("_rank", None) is not None
        item.pop("_matched", None)
        item.pop("_channel", None)
        item.pop("_selectedOffers", None)
        # A known app id takes precedence. Never resolve a conflicting id
        # or an ambiguous edition from a punctuation-insensitive search.
        if not item.get("installed"):
            key = item.get("steamId")
            alias = ("steam",key)
            exact = cloud_catalog.match_key(item["name"])
            # A source may supply an arbitrary artwork ID. A different
            # localized name is safe only with a matching Steam account ID.
            if alias in remote:
                candidate = remote[alias]
                if candidate and (candidate[2] == exact or any(origin.get("store")=="steam"
                                                               for origin in item["origins"])):
                    item["streamEntry"] = candidate[0]
            elif names.get(normalized(item["name"])) != "":
                # Titles without an ID cannot pick one of several editions,
                # even when a filter leaves just one of them on screen.
                candidate = remote.get(("title",exact))
                if candidate and (not key or not candidate[1] or key==candidate[1]):
                    item["streamEntry"] = candidate[0]
        for ident in item.pop("_offers", ()):
            if len(item["origins"]) >= 30:
                break
            offer = db.execute("""SELECT o.urls,o.display,o.posted,o.digest,s.title AS channel,s.id AS channel_id
                                FROM offers o JOIN sources s ON s.id=o.source
                                WHERE s.enabled=1 AND o.id=?""", (ident,)).fetchone()
            if not offer:
                continue
            for i, uri in enumerate(json.loads(offer["urls"])):
                if len(item["origins"]) >= 30:
                    break
                item["origins"].append({"id":ident+":"+str(i),"label":offer["channel"],"sourceId":offer["channel_id"],"kind":classify(uri),
                    "size":offer["display"],"posted":offer["posted"],"verified":bool(offer["digest"]),
                    "domain":urllib.parse.urlsplit(uri).hostname or "BitTorrent"})
        # Preference changes the order only. It never creates a client link
        # from a cover ID or a catalogue title.
        item["origins"].sort(key=lambda origin:order.index(origin.get("store","sources")))
        if item.get("publicSteam"):
            item["origins"].append({"id":"public:"+item["steamId"],"label":"Steam","kind":"store","provider":"public"})
        item = media_store.attach(item, media_store.read(item["steamId"]))
        items.append(item)
        if listed:
            item["listed"] = True
            visible.append(item)
    if visible:
        public_art(db,visible,language)
    return {"products":items, "count":len(preferred), "page":start//24}


def get_offer(db, selected):
    source, _, index = selected.partition(":")
    if not re.fullmatch("[0-9a-f]{32}", source) or not re.fullmatch(r"[0-9]{1,2}", index):
        raise StoreError("missing")
    offer = db.execute("""SELECT o.*,s.title AS channel FROM offers o JOIN sources s ON s.id=o.source
                          WHERE s.enabled=1 AND o.id=?""", (source,)).fetchone()
    if not offer:
        raise StoreError("missing")
    urls = json.loads(offer["urls"])
    if int(index) >= len(urls):
        raise StoreError("missing")
    return offer, urls[int(index)]


def store_command(db, selected):
    # Only the opaque option IDs returned by assemble can start a store.
    if selected.startswith("public:"):
        app = media_store.app_id(selected[7:])
        if not app or not db.execute("SELECT 1 FROM storefront WHERE app=?", (app,)).fetchone():
            raise StoreError("missing")
        rec = db.execute("SELECT payload FROM listing_art WHERE app=? AND checked>?",(app,int(time.time())-86400)).fetchone()
        free = rec and json.loads(rec["payload"]).get("freeSteam") is True
        uri = ("steam://install/" if free else "steam://store/") + app
        if shutil.which("steam"):
            return ["steam",uri]
        if shutil.which("flatpak") and (Path.home()/".var/app/com.valvesoftware.Steam").is_dir():
            return ["flatpak","run","com.valvesoftware.Steam",uri]
        if shutil.which("xdg-open"):
            return ["xdg-open","https://store.steampowered.com/app/"+app+"/"]
        raise StoreError("client")
    if not re.fullmatch("account:[0-9a-f]{32}",selected):
        raise StoreError("missing")
    row=db.execute("SELECT * FROM accounts WHERE id=?",(selected[8:],)).fetchone()
    if not row or (row["store"]=="steam" and not row["imported"]):
        raise StoreError("account")
    provider, app, kind = row["store"], row["app"], row["kind"]
    if not IDENT.fullmatch(app):
        raise StoreError("account")
    if provider == "steam" and media_store.app_id(app):
        uri = "steam://install/" + app
        if shutil.which("steam"):
            return ["steam", uri]
        if shutil.which("flatpak") and (Path.home()/".var/app/com.valvesoftware.Steam").is_dir():
            return ["flatpak","run","com.valvesoftware.Steam",uri]
    if provider in ("gog","nile","legendary"):
        # A stale Heroic link can otherwise start an already installed game.
        if not any(r[0]==row["id"] for r in account_cache()):
            raise StoreError("changed")
        uri = "heroic://launch?" + urllib.parse.urlencode({"appName":app, "runner":provider})
        if kind == "flatpak" and shutil.which("flatpak"):
            return ["flatpak","run","com.heroicgameslauncher.hgl",uri]
        if kind == "heroic" and shutil.which("heroic"):
            return ["heroic",uri]
    raise StoreError("client")
