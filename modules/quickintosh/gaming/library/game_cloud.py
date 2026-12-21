"""Streaming accounts, sync and artwork. One action, private newline JSON.

No background polling or SMS. Device authorization runs only after the
controller user selects Sign in. The caller closes stdin to cancel.
"""
import base64
import io
import json
import os
from pathlib import Path
import re
import secrets
import select
import signal
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import cloud_catalog as catalog
import cloud_gfn as gfn
from cloud_catalog import CloudError

MESSAGES = {"service","storage","option","library","missing","account","protocol","clock","network",
            "subscription","link","selection","ownership","maintenance","unavailable","limited",
            "busy","expired","denied","cancel","command","temporary"}
IMAGE_BUDGET = 128 * 1024**2


def emit(**item):
    print(json.dumps(item,separators=(",",":")),flush=True)


def pause(seconds):
    if select.select([sys.stdin],[],[],seconds)[0]:
        raise CloudError("cancel")


def display(uri, code, complete=""):
    # The user verifies the domain on screen. Do not launch a browser on
    # the gaming workspace or pass the sign-in URL to a shell.
    from urllib.parse import urlsplit
    try:
        for target in (uri,complete or uri):
            parts = urlsplit(target)
            domain = parts.hostname or ""
            valid = domain in ("microsoft.com","www.microsoft.com","aka.ms","microsoftonline.com",
                               "login.live.com","nvidia.com","geforcenow.com","gfn.link")
            if (len(target)>1024 or not target.isprintable() or "\\" in target or parts.username is not None
                    or parts.scheme!="https" or parts.port not in (None,443)
                    or not (valid or domain.endswith((".nvidia.com",".geforcenow.com",".microsoft.com",".microsoftonline.com")))):
                raise CloudError("protocol")
        if not re.fullmatch("[a-zA-Z0-9 -]{3,32}", code):
            raise CloudError("protocol")
    except (TypeError,ValueError):
        raise CloudError("protocol") from None
    try:
        import qrcode
        body = io.BytesIO()
        qrcode.make(complete or uri, box_size=7,border=4).save(body,format="PNG")
        qr = "data:image/png;base64,"+base64.b64encode(body.getvalue()).decode()
    except (ImportError,ValueError):
        qr = ""
    emit(device={"url":uri,"code":code,"qr":qr})


def progress(count):
    pause(0)
    emit(syncing=True,count=count)


def xbox_messages(payload):
    program = catalog.binary("xbox")
    if not program:
        raise CloudError("service")
    env = os.environ.copy()
    env.pop("QUICKGAMING_LAUNCH",None)
    env["QUICKGAMING_XBOX_RUNTIME"] = str(catalog.private(catalog.runtime()/"xbox"))
    child = subprocess.Popen([program],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL,bufsize=0)
    try:
        child.stdin.write(json.dumps(payload).encode()+b"\n")
        child.stdin.close()
        pending = b""
        deadline = time.monotonic()+90
        while True:
            remaining = deadline-time.monotonic()
            if remaining<=0:
                raise CloudError("network")
            ready = select.select([child.stdout,sys.stdin],[],[],remaining)[0]
            if sys.stdin in ready:
                raise CloudError("cancel")
            if child.stdout not in ready:
                raise CloudError("network")
            more = child.stdout.read(65536)
            if not more:
                raise CloudError("service")
            pending += more
            if len(pending)>2*1024**2:
                raise CloudError("protocol")
            while b"\n" in pending:
                raw,pending = pending.split(b"\n",1)
                event = json.loads(raw)
                kind = event["type"]
                if kind=="error":
                    raise CloudError(event.get("error","network"))
                if kind=="done":
                    return
                deadline = time.monotonic()+(1260 if kind=="device" else 90)
                yield event
    finally:
        child.stdout.close()
        if child.poll() is None:
            try:
                child.wait(timeout=.5)
            except subprocess.TimeoutExpired:
                child.terminate()
                try:
                    child.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()


def xbox(op, saved):
    if op=="sync" and not saved:
        raise CloudError("account")
    payload = {"op":op,"temporary":saved.get("temporary") is True,"language":catalog.locale(catalog.preferences()),
               "account":saved.get("account","") if op=="sync" else ""}
    rows = []
    account = ""
    for event in xbox_messages(payload):
        if event["type"]=="device":
            display(event["url"],event["code"])
        elif event["type"]=="authorized":
            if op=="sync" and event["account"]!=saved.get("account"):
                raise CloudError("account")
            account = event["account"]
            temporary = event["temporary"] is True
            if account!=saved.get("account"):
                catalog.save("xbox",account,"Xbox",[],temporary)
            progress(0)
        elif event["type"]=="batch" and account:
            for game in event["games"]:
                row = catalog.route("xbox",account,game["game"],game["variant"],"Xbox",game["name"],
                                    game.get("studio"),game.get("summary"),game.get("image"),game.get("banner"))
                if row:
                    rows.append(row)
            if len(rows)>catalog.MAX_GAMES:
                raise CloudError("library")
            progress(len(rows))
        else:
            raise CloudError("protocol")
    if op!="logout":
        if not account:
            raise CloudError("account")
        catalog.save("xbox",account,"Xbox",rows,temporary)


def geforce(op, saved, partner):
    with gfn.Core() as core:
        if op=="partners":
            return {"partners":gfn.partners(core)}
        if op=="logout":
            core.call("auth.accounts.logoutAll")
            return {}
        if op=="login":
            result = gfn.sign_in(core,partner,display,pause)
        else:
            result = core.call("auth.session.get")
        account, label = gfn.identify(result)
        if op=="sync" and saved.get("account")!=account:
            raise CloudError("account")
        if result.get("persistence") not in ("local-file","device-file","secure-store"):
            raise CloudError("storage")
        temporary = result["persistence"]!="secure-store"
        if saved.get("account")!=account:
            catalog.save("gfn",account,label,[],temporary)
        progress(0)
        rows = list(gfn.library(core,account,progress))
        catalog.save("gfn",account,label,rows,temporary)
    return {}


def cache_art(key):
    """Bound downloads to the focused game and the provider's HTTPS CDNs."""
    if not catalog.preferences()["artwork"]:
        return False
    _, item = catalog.find(key)
    import game_media
    folder = catalog.private(catalog.artwork_root()/key)
    opener = urllib.request.build_opener(game_media.NoRedirect())
    changed = False
    for role in ("image","banner"):
        url = catalog.verified_image(item.get(role),item["provider"])
        target = folder/(role+".webp")
        if not url or target.exists():
            continue
        try:
            request = urllib.request.Request(url,headers={"User-Agent":"QuickGaming/1.0","Accept":"image/*"})
            with opener.open(request,timeout=6) as response:
                if response.status!=200 or response.headers.get_content_maintype()!="image":
                    continue
                raw = response.read(6*1024**2+1)
            if len(raw)>6*1024**2:
                continue
            normalized,_ = game_media.normalize_image("cover" if role=="image" else role,raw)
            game_media.atomic(target,normalized)
            changed = True
        except (OSError,ValueError,OverflowError):
            continue
    if changed:
        trim_art()
    return changed


def trim_art(drop=()):
    root = catalog.artwork_root()
    if not root.is_dir() or root.is_symlink():
        return
    files = []
    for folder in root.iterdir():
        if not catalog.KEY.fullmatch(folder.name) or not folder.is_dir() or folder.is_symlink():
            continue
        for name in ("banner.webp","image.webp"):
            target = folder/name
            if target.is_symlink() or not target.is_file():
                continue
            if folder.name in drop:
                target.unlink(missing_ok=True)
            else:
                info = target.stat()
                files.append((info.st_mtime,target,info.st_size))
        if folder.name in drop:
            try:
                folder.rmdir()
            except OSError:
                pass
    total = 0
    for _,target,size in sorted(files,reverse=True):
        total += size
        if total>IMAGE_BUDGET:
            target.unlink(missing_ok=True)


def _presentation(item, options, directory):
    """Mirror only the two local library images shown by GameOpening.
    The sandboxed player never receives user paths or a URL to fetch.
    """
    import game_media
    import stat
    def number(name, low, high):
        v = options.get(name)
        return v if type(v) in (float,int) and low<=v<=high else 1
    language = {"pt_BR":"pt-BR","pt":"pt-BR","es":"es-ES","en":"en-US"}.get(
        catalog.clean(options.get("language"),8),catalog.locale(catalog.DEFAULTS))
    back = options.get("back")
    result = {"name":catalog.clean(item.get("name")), "language":language,
              "back":back if back in ("B","A","○","×","→","Esc","↓","←","↑") else "B",
              "motion":number("motion",0,3), "safe":number("safe",.85,1),
              "simple":options.get("simple") is True,"textScale":number("textScale",.7,1.45)}
    stills = item.get("stills")
    still = stills[0] if isinstance(stills,list) and stills else ""
    image = still or item.get("banner") or (item.get("image") if item.get("cover") else "") or item.get("capsule")
    for role,uri in (("scenery",image),("logo",item.get("logo"))):
        file = directory/("scenery.webp" if role=="scenery" else "logo.png")
        file.unlink(missing_ok=True)
        if (not isinstance(uri,str) or not uri.startswith("file:///") or options.get("opening") is False or
                (role=="logo" and options.get("logo") is False) or
                (role=="scenery" and (result["simple"] or options.get("backdrop") is False))):
            continue
        try:
            path = Path(urllib.parse.unquote(urllib.parse.urlsplit(uri).path))
            with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as src:
                info = os.fstat(src.fileno())
                if not stat.S_ISREG(info.st_mode) or not 0<info.st_size<=12*1024**2:
                    continue
                image_bytes = src.read(12*1024**2+1)
            if len(image_bytes)>12*1024**2:
                continue
            normalized, _ = game_media.normalize_image(role,image_bytes)
            if len(normalized)<=5*1024**2:
                game_media.atomic(file,normalized)
                result[role] = file.as_uri()
        except game_media.ERRORS:
            continue
    return result


def _idle(provider):
    # Some launch wrappers close inherited descriptors. The process stamp
    # covers that case and also survives detaching the UI to the desktop.
    path = catalog.runtime()/(provider+".running")
    entry = catalog.read(path)
    stamp = catalog.stamp(entry.get("pid"))
    if stamp and stamp==entry.get("stamp"):
        raise CloudError("busy")
    path.unlink(missing_ok=True)


def launch(target, game=None, presentation=None):
    """Resolve a bounded local key, never an externally supplied command or URL."""
    saved,item = catalog.find(target)
    provider = item["provider"]
    program = catalog.binary(provider,True)
    prefs = catalog.preferences()
    if not program or not prefs["showCloud"]:
        raise CloudError("service")
    with catalog.lock(provider) as lock:
        _idle(provider)
        # Do not act on cached data if another process just switched account.
        saved,item = catalog.find(target)
        directory = catalog.private(catalog.runtime()/provider)
        scene = _presentation(game or item,presentation or {},directory)
        if provider=="gfn":
            command,env = gfn.launch(saved["account"],item,prefs)
            env["QUICKGAMING_SCENE"] = json.dumps(scene,ensure_ascii=False)
            data = None
        else:
            env = os.environ.copy()
            env["QUICKGAMING_XBOX_RUNTIME"] = str(directory)
            command = [program]
            data = {"uiLanguage":scene["language"],"scene":scene,"account":saved["account"],
                    "title":item["game"],"product":item["variant"],
                    "name":scene["name"],"settings":dict(prefs,language=catalog.locale(prefs))}
        channel = secrets.token_hex(16)
        endpoint = str(catalog.runtime()/("input-"+channel))
        if len(os.fsencode(endpoint))>107:
            raise CloudError("storage")
        env["QUICKGAMING_INPUT_SOCKET"] = endpoint
        # Hold this provider's account lock for the life of the player.
        child = subprocess.Popen(command,env=env,stdin=subprocess.PIPE if data else subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,
                                 pass_fds=(lock.fileno(),))
        if data:
            with child.stdin as pipe:
                pipe.write(json.dumps(data).encode()+b"\n")
        stamp = catalog.stamp(child.pid)
        if stamp:
            try:
                catalog.write(catalog.runtime()/(provider+".running"),
                    {"pid":child.pid,"stamp":stamp,"key":target,"channel":channel})
            except OSError:
                pass  # Never abandon a successfully spawned player.
    return child, channel


def handle(task):
    op = task.get("op")
    provider = task.get("provider")
    if op=="status":
        return catalog.status()
    if op=="art":
        return {"changed":cache_art(task.get("key"))}
    if op=="set":
        catalog.configure(task.get("name"),task.get("value"))
        return catalog.status()
    if provider not in catalog.PROVIDERS or op not in ("login","sync","partners","logout","regions","measure","region"):
        raise CloudError("command")
    with catalog.lock(provider):
        _idle(provider)
        saved = catalog.snapshot(provider)
        if op in ("regions","measure","region"):
            if provider!="gfn" or not saved:
                raise CloudError("account")
            selection=task.get("key","") if op=="region" else None
            if op=="region" and not isinstance(selection,str):
                raise CloudError("option")
            with gfn.Core() as core:
                return gfn.regions(core,saved["account"],selection,op=="measure")
        if op=="sync" and not saved:
            raise CloudError("account")
        if op=="login" and saved:
            raise CloudError("busy")
        if op=="partners" and provider!="gfn":
            raise CloudError("command")
        if provider=="gfn":
            answer = geforce(op,saved,task.get("partner",""))
            if op=="partners":
                return answer
        else:
            xbox(op,saved)
        if op=="logout":
            (catalog.path()/(provider+".json")).unlink(missing_ok=True)
            (catalog.runtime()/(provider+".temporary")).unlink(missing_ok=True)
            trim_art({row.get("key") for row in saved.get("routes",[]) if isinstance(row,dict)})
    return catalog.status()


def cancel(*_):
    raise CloudError("cancel")


if __name__=="__main__":
    os.umask(0o077)
    signal.signal(signal.SIGTERM,cancel)
    try:
        request = json.loads(sys.stdin.buffer.raw.readline(16385))
        if not isinstance(request,dict):
            raise CloudError("command")
        emit(done=True,**handle(request))
    except CloudError as exc:
        code = str(exc)
        emit(done=True,error=code if code in MESSAGES else "network",**catalog.status())
    except (ValueError,TypeError,KeyError,AttributeError,OSError,OverflowError,RecursionError):
        emit(done=True,error="network")
