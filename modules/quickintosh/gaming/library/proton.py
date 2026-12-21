"""Opt-in GE-Proton manager. Local inventory is always offline.

The UI passes a release tag and destination identifier. Network origins,
asset names, digests and destination paths are resolved here. This worker
does not launch downloaded code, edit Steam files or replace installations.
"""
import ctypes
import errno
import fcntl
import hashlib
import hmac
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import signal
import stat
import sys
import tarfile
import tempfile
import time
from urllib.parse import urlsplit
import urllib.request

from stores import data_dir


REPO = "GloriousEggroll/proton-ge-custom"
API = "https://api.github.com/repos/"+REPO+"/releases"
RELEASES = "https://github.com/"+REPO+"/releases/download/"
HOSTS = {"api.github.com", "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}
TAG = re.compile(r"GE-Proton[0-9]{1,3}-[0-9]{1,4}(?:-[0-9]{1,3})?")
SHA = re.compile(r"sha256:([a-f0-9]{64})")
ARCH = {"amd64":"x86_64","x86_64":"x86_64","arm64":"aarch64","aarch64":"aarch64"}.get(platform.machine().lower())
MIB = 1024*1024
MAX_FILE = 1400*MIB
MAX_TREE = 5*1024*MIB
RESERVE = 512*MIB
MAX_ENTRIES = 40000


class Problem(ValueError):
    pass


def check_origin(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in HOSTS or parsed.fragment:
        raise Problem("origin")


class Redirects(urllib.request.HTTPRedirectHandler):
    max_redirections = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_origin(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def fetch(url):
    check_origin(url)
    req = urllib.request.Request(url, headers={"User-Agent":"QuickGaming/1.0 (GE-Proton)",
                                               "Accept":"application/vnd.github+json" if url.startswith(API) else "application/octet-stream"})
    return urllib.request.build_opener(Redirects()).open(req, timeout=25)


def limited(url, maximum):
    with fetch(url) as response:
        data = response.read(maximum+1)
    if not data or len(data)>maximum:
        raise Problem("size")
    return data


def destinations():
    home = Path.home()
    root = data_dir(home)
    native = next((p for p in (home/".local/share/Steam", home/".steam/steam", root/"Steam")
                   if p.is_dir()),root/"Steam")
    result = {"steam":native/"compatibilitytools.d", "umu":root/"umu/compatibilitytools"}
    sandbox = home/".var/app/com.valvesoftware.Steam/data/Steam"
    if sandbox.is_dir():
        result["flatpak"] = sandbox/"compatibilitytools.d"
    return result


def inventory():
    home = Path.home()
    folders = list(destinations().items())
    folders.extend([("steam",home/".steam/steam/compatibilitytools.d"),("steam",home/".local/share/Steam/compatibilitytools.d"),
                    ("steam",data_dir(home)/"Steam/compatibilitytools.d"),("umu",data_dir(home)/"umu/versions"),
                    ("heroic",home/".config/heroic/tools/proton"),("lutris",data_dir(home)/"lutris/runners/proton")])
    result = {}
    for source, parent in folders:
        try:
            for child in parent.iterdir():
                if (len(result)>=160 or not child.name.isprintable() or child.name.startswith(".")
                        or len(child.name)>128 or not (child/"proton").is_file() or not os.access(child/"proton",os.X_OK)):
                    continue
                path = str(child.resolve())
                # Deduplicate Steam's alias roots. A moved version must not
                # silently select a different runtime with the same display name.
                key = hashlib.sha256(os.fsencode(path)).hexdigest()[:24]
                result.setdefault(key,dict(id=key,name=child.name,path=path,source=source))
        except (OSError,RuntimeError):
            continue
    return sorted(result.values(), key=lambda item:(item["source"],item["name"].casefold()))


def asset(row,tag,name):
    if not isinstance(row,dict):
        return None
    url = RELEASES+tag+"/"+name
    size = row.get("size")
    digest = SHA.fullmatch(str(row.get("digest")))
    if (row.get("name")!=name or row.get("browser_download_url")!=url or type(size) is not int or
            size<=0 or size>MAX_FILE or not digest or row.get("state")!="uploaded"):
        return None
    return dict(url=url,size=size,digest=digest[1],name=name)


def release(data):
    if not isinstance(data,dict) or data.get("draft") or data.get("prerelease") or not ARCH:
        return None
    tag = data.get("tag_name")
    files = data.get("assets")
    if not isinstance(tag,str) or not TAG.fullmatch(tag) or not isinstance(files,list):
        return None
    names = [tag+"-"+ARCH]+([tag] if ARCH=="x86_64" else [])
    for name in names:
        archive = next((a for f in files if (a:=asset(f,tag,name+".tar.gz"))),None)
        sums = next((a for f in files if (a:=asset(f,tag,name+".sha512sum"))),None)
        if archive and sums and sums["size"]<=4096:
            return dict(tag=tag,name=name,archive=archive,sums=sums)
    return None


def list_releases():
    value = json.loads(limited(API+"?per_page=10",3*MIB))
    if not isinstance(value,list):
        raise Problem("releases")
    rows = [dict(tag=r["tag"],name=r["name"],size=r["archive"]["size"]) for data in value[:10]
            if (r:=release(data))]
    if not rows:
        raise Problem("releases")
    return rows


def checksum(spec):
    item = spec["sums"]
    raw = limited(item["url"],4096)
    if len(raw)!=item["size"] or not hmac.compare_digest(hashlib.sha256(raw).hexdigest(),item["digest"]):
        raise Problem("checksum")
    parts = raw.decode("ascii").split()
    if len(parts)!=2 or not re.fullmatch("[a-f0-9]{128}",parts[0]) or parts[1].lstrip("*")!=spec["archive"]["name"]:
        raise Problem("checksum")
    return parts[0]


def download(spec,output,progress):
    expected = checksum(spec)
    item = spec["archive"]
    until = time.monotonic()+1800
    short, long = hashlib.sha256(),hashlib.sha512()
    amount, last = 0,-1
    with fetch(item["url"]) as source, output.open("xb") as stream:
        while data:=source.read(MIB):
            amount+=len(data)
            if amount>item["size"] or time.monotonic()>until:
                raise Problem("size")
            short.update(data)
            long.update(data)
            stream.write(data)
            percent=amount*100//item["size"]
            if percent>last:
                last=percent
                progress("download",percent)
    if (amount!=item["size"] or not hmac.compare_digest(short.hexdigest(),item["digest"]) or
            not hmac.compare_digest(long.hexdigest(),expected)):
        raise Problem("checksum")


def unpack(archive,folder,name,progress):
    if not re.fullmatch(r"GE-Proton[0-9]+-[0-9]+(?:-[0-9]+)?(?:-x86_64|-aarch64)?",name):
        raise Problem("archive")
    total, last, count = 0,-1,0
    seen = set()
    size = archive.stat().st_size
    budget = min(MAX_TREE,shutil.disk_usage(folder).free-RESERVE)
    with archive.open("rb") as raw,tarfile.open(fileobj=raw,mode="r|gz",errorlevel=2) as src:
        for item in src:
            count+=1
            total+=item.size
            if total>budget:
                raise Problem("space")
            p = PurePosixPath(item.name)
            if (count>MAX_ENTRIES or item.size<0 or len(item.name)>1024 or not p.parts or p.parts[0]!=name or
                    ".." in p.parts or p in seen or item.issparse() or
                    not (item.isdir() or item.isfile() or item.issym() or item.islnk()) or
                    item.linkname.startswith("/") or (item.islnk() and PurePosixPath(item.linkname) not in seen)):
                raise Problem("archive")
            # Keep relative symlinks inside this one release even when the
            # extraction directory is later renamed out of staging.
            if item.issym() or item.islnk():
                link = folder/p.parent/item.linkname if item.issym() else folder/item.linkname
                if not link.resolve().is_relative_to(folder/name):
                    raise Problem("archive")
            seen.add(p)
            src.extract(item,folder,filter=tarfile.data_filter)
            if item.isfile():
                os.chmod(folder/p,0o755 if item.mode & stat.S_IXUSR else 0o644)
            percent=min(100,raw.tell()*100//max(size,1))
            if percent!=last:
                progress("unpack",percent)
                last=percent
    root = folder/name
    for file in ("proton","compatibilitytool.vdf"):
        if (root/file).is_symlink() or not (root/file).is_file():
            raise Problem("archive")
    if not os.access(root/"proton",os.X_OK):
        raise Problem("archive")
    return root


def publish(source,dest):
    # renameat2 with RENAME_NOREPLACE is atomic on Linux. A second installer
    # creating a folder during a download must keep its own files.
    rename = ctypes.CDLL(None,use_errno=True).renameat2
    rename.argtypes = [ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100,os.fsencode(source),-100,os.fsencode(dest),1)!=0:
        if ctypes.get_errno()==errno.EEXIST:
            raise Problem("exists")
        raise OSError(ctypes.get_errno(),"Install failed")


def install(tag,target,progress):
    targets = destinations()
    if not isinstance(tag,str) or not TAG.fullmatch(tag) or target not in targets:
        raise Problem("release")
    spec = release(json.loads(limited(API+"/tags/"+tag,1024*1024)))
    if not spec or spec["tag"]!=tag:
        raise Problem("release")
    parent = targets[target]
    parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    parent = parent.resolve()
    dest = parent/spec["name"]
    fd = os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise Problem("busy")
        if os.path.lexists(dest):
            raise Problem("exists")
        if shutil.disk_usage(parent).free<spec["archive"]["size"]+1800*MIB+RESERVE:
            raise Problem("space")
        with tempfile.TemporaryDirectory(prefix=".quickgaming-",dir=parent) as tmp:
            folder = Path(tmp)
            archive = folder/"release.tar.gz"
            download(spec,archive,progress)
            release_root = unpack(archive,folder,dest.name,progress)
            publish(release_root,dest)
    finally:
        os.close(fd)
    return str(dest)


def emit(**values):
    print(json.dumps(values,separators=(",",":")),flush=True)


def main():
    def progress(stage,percent):
        emit(stage=stage,progress=percent)
    def cancel(*_):
        raise SystemExit(130)
    signal.signal(signal.SIGTERM,cancel)
    signal.signal(signal.SIGINT,cancel)
    if sys.argv[1:]==["list"]:
        emit(releases=list_releases())
    elif len(sys.argv)==4 and sys.argv[1]=="install":
        path = install(sys.argv[2],sys.argv[3],progress)
        emit(installed=next(row for row in inventory() if row["path"]==path))
    else:
        raise Problem("release")


if __name__=="__main__":
    try:
        main()
    except Problem as error:
        emit(error=str(error))
        sys.exit(1)
    except (OSError,tarfile.TarError,EOFError,ValueError,RuntimeError,TypeError,AttributeError,StopIteration):
        emit(error="unavailable")
        sys.exit(1)
