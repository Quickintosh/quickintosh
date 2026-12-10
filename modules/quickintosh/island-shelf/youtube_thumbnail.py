"""Public YouTube artwork; read-only owner profiles, no cookies or authentication.

Only exact, globally unambiguous history titles are eligible when MPRIS omits a
URL. Downloads use fixed public thumbnail URLs, reject redirects and proxies,
and have byte/time/pixel limits. The private cache holds at most 48 PNGs.
"""
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import io
import json
import os
import re
import sys
import tempfile
import time
from PIL import Image
from browser_favicon import profiles, query

MAX_BYTES = 3 * 1024 * 1024
MAX_PIXELS = 4 * 1024 * 1024
CACHE_LIMIT = 48
CACHE_TTL = 7 * 86400
VIDEO_ID = re.compile(r'[A-Za-z0-9_-]{11}\Z')


def video_id(url):
    try:
        parsed = urlsplit(str(url))
        if parsed.scheme not in ('https', 'http') or parsed.username or parsed.password or parsed.port not in (None,80,443):
            return ''
        host = (parsed.hostname or '').lower()
        parts = parsed.path.strip('/').split('/')
        if host in ('youtu.be', 'www.youtu.be') and len(parts) == 1:
            value = parts[0]
        elif host in ('youtube.com','www.youtube.com','m.youtube.com','music.youtube.com'):
            if parsed.path == '/watch':
                values = parse_qs(parsed.query).get('v', [])
                value = values[0] if len(values) == 1 else ''
            elif len(parts) == 2 and parts[0] in ('shorts','live','embed'):
                value = parts[1]
            else:
                return ''
        else:
            return ''
        return value if VIDEO_ID.fullmatch(value) else ''
    except (ValueError, TypeError):
        return ''


def unique_title_video(candidates, title):
    title = str(title).strip()
    if not 4 <= len(title) <= 512:
        return ''
    # Exact matches only; never choose a different video with a similar title.
    titles = {title, title+' - YouTube', title+' - YouTube Music'}
    for suffix in (' - YouTube Music',' - YouTube'):
        if title.endswith(suffix):
            titles.add(title[:-len(suffix)])
    values = sorted(titles)
    marks = ','.join('?' for _ in values)
    ids = set()
    for profile in candidates[:32]:
        profile = Path(profile)
        chromium = (profile/'History').is_file()
        database = profile/('History' if chromium else 'places.sqlite')
        table = 'urls' if chromium else 'moz_places'
        rows = query(database, f'SELECT DISTINCT url FROM {table} WHERE title COLLATE NOCASE IN ({marks}) LIMIT 9', values)
        if len(rows) >= 9:
            return ''
        for row in rows:
            ident = video_id(row[0])
            if ident:
                ids.add(ident)
        if len(ids) > 1:
            return ''
    return next(iter(ids)) if len(ids) == 1 else ''


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def download(ident):
    if not VIDEO_ID.fullmatch(ident):
        return b''
    opener = build_opener(ProxyHandler({}), NoRedirect())
    deadline = time.monotonic()+4
    # hqdefault is reliable for old videos; maxres can be missing/placeholder.
    for quality in ('maxresdefault','hqdefault'):
        if time.monotonic() >= deadline:
            break
        url = f'https://i.ytimg.com/vi/{ident}/{quality}.jpg'
        try:
            request = Request(url, headers={'User-Agent':'Quickintosh public artwork', 'Accept':'image/*'})
            with opener.open(request, timeout=min(1.8,max(.1,deadline-time.monotonic()))) as response:
                if response.geturl() != url:
                    continue
                data = response.read(MAX_BYTES+1)
            if len(data) > MAX_BYTES:
                continue
            with Image.open(io.BytesIO(data)) as image:
                if image.width < 240 or image.height < 120 or image.width*image.height > MAX_PIXELS:
                    continue
                image.load()
            return data
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
    return b''


def cached_thumbnail(ident, cache, fetch=None):
    if not VIDEO_ID.fullmatch(str(ident)):
        return ''
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = cache/(ident+'.png')
    try:
        with Image.open(path) as image:
            if image.format != 'PNG' or image.width*image.height > MAX_PIXELS:
                raise ValueError('Invalid thumbnail cache')
            image.verify()
        if time.time()-path.stat().st_mtime < CACHE_TTL:
            return path.as_uri()
    except (OSError, ValueError, Image.DecompressionBombError):
        pass
    data = (fetch or download)(ident)
    if not data or len(data) > MAX_BYTES:
        return ''
    temporary = None
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.width < 240 or image.height < 120 or image.width*image.height > MAX_PIXELS:
                return ''
            image.load()
            image = image.convert('RGB')
            image.thumbnail((1280,720),Image.Resampling.LANCZOS)
            with tempfile.NamedTemporaryFile(dir=cache, prefix=ident+'-', suffix='.tmp', delete=False) as output:
                temporary = Path(output.name)
                image.save(output,format='PNG')
            temporary.replace(path)
        for old in sorted(cache.glob('*.png'),key=lambda p:p.stat().st_mtime,reverse=True)[CACHE_LIMIT:]:
            old.unlink(missing_ok=True)
        return path.as_uri()
    except (OSError, ValueError, Image.DecompressionBombError):
        return ''
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def owner_profiles(bus):
    # Reuse the favicon helper's bounded, read-only profile discovery. No browser
    # remote debugging, profile copies, cookies, passwords or auth stores.
    import gi
    gi.require_version('Gio','2.0')
    from gi.repository import Gio,GLib
    if not re.fullmatch(r'org\.mpris\.MediaPlayer2\.[A-Za-z0-9_.-]{1,180}',bus):
        return []
    connection = Gio.bus_get_sync(Gio.BusType.SESSION,None)
    pid = connection.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','GetConnectionUnixProcessID',GLib.Variant('(s)',(bus,)),None,Gio.DBusCallFlags.NONE,1000,None).unpack()[0]
    props = connection.call_sync(bus,'/org/mpris/MediaPlayer2','org.freedesktop.DBus.Properties','GetAll',GLib.Variant('(s)',('org.mpris.MediaPlayer2',)),None,Gio.DBusCallFlags.NO_AUTO_START,1000,None).unpack()[0]
    proc = Path('/proc')/str(pid)
    args = proc.joinpath('cmdline').read_bytes().decode(errors='replace').split('\0')
    executable = Path(os.readlink(proc/'exe')).name
    environment = proc.joinpath('environ').read_bytes().split(b'\0')
    appid = next((x.split(b'=',1)[1].decode() for x in environment if x.startswith(b'FLATPAK_ID=')),None)
    if appid:
        args.append('--flatpak-id='+appid)
    config = next((x.split(b'=',1)[1].decode() for x in environment if x.startswith(b'XDG_CONFIG_HOME=')),None)
    return profiles(Path.home(),args,str(props.get('Identity','')),str(props.get('DesktopEntry','')),executable,config)


def resolve(bus, title, url):
    ident = video_id(url)
    # A present non-YouTube URL is authoritative: do not replace it by history.
    if not ident and not str(url).strip():
        ident = unique_title_video(owner_profiles(bus),title)
    if not ident:
        return ''
    cache = Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'quickintosh/youtube-thumbnails'
    return cached_thumbnail(ident,cache)


if __name__ == '__main__':
    request = sys.argv[1] if len(sys.argv)>1 else ''
    try:
        bus,title,url,*_ = json.loads(request)
        art = resolve(bus,title,url)
    except Exception:
        art = ''
    print(json.dumps({'request':request,'art':art}))
