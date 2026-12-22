"""Read-only browse and explicit library operations, separate from the queue."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import zipfile

import game_sources as source
from game_transfers import ERRORS, describe, local_files, safe_directory
from providers import read_bytes
from game_sources import StoreError

ARCHIVES = (".zip",".tar.gz",".tar.xz",".tgz",".tar.bz2",".tar")
MAX_UNPACKED = 512 * 1024**3


def eligible(file):
    if file.suffix.casefold() in (".exe",".appimage"):
        return True
    if file.suffix:
        return False
    with file.open("rb") as stream:
        return stream.read(4) == b"\x7fELF"


def expand(path, directory):
    """Install packages into a new private tree. Never run setup scripts."""
    final = directory/"unpacked"
    if final.exists() or final.is_symlink():
        raise StoreError("exists")
    remaining = min(MAX_UNPACKED, shutil.disk_usage(directory).free-128*1024**2)
    if remaining <= 0:
        raise StoreError("space")
    zipped = path.suffix.casefold()==".zip"
    package = zipfile.ZipFile(path) if zipped else tarfile.open(path, mode="r:*")
    with package, tempfile.TemporaryDirectory(prefix=".install-", dir=directory) as tmp:
        root = Path(tmp)
        count = 0
        for member in (package.infolist() if zipped else package):
            count += 1
            label = member.filename if zipped else member.name
            relative = Path(label.replace("\\","/"))
            if (count>40000 or relative.is_absolute() or ".." in relative.parts or not label.isprintable()
                    or len(relative.parts)>32 or len(label)>1000):
                raise StoreError("archive")
            if member.is_dir() if zipped else member.isdir():
                continue
            if stat.S_ISLNK(member.external_attr >> 16) if zipped else not member.isfile():
                raise StoreError("archive")
            size = member.file_size if zipped else member.size
            if size<0 or not relative.parts:
                raise StoreError("archive")
            remaining -= size
            if remaining < 0:
                raise StoreError("space")
            dest = root / relative
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with (package.open(member) if zipped else package.extractfile(member)) as stream, dest.open("xb") as out:
                while size:
                    chunk = stream.read(min(size, 1024**2))
                    if not chunk:
                        raise StoreError("archive")
                    out.write(chunk)
                    size -= len(chunk)
            mode = (member.external_attr >> 16) if zipped else member.mode
            dest.chmod(0o700 if mode & 0o111 else 0o600)
        if not count or not any(root.iterdir()):
            raise StoreError("archive")
        root.rename(final)


def job_files(db, key):
    job = db.execute("SELECT * FROM jobs WHERE id=? AND stage='complete'",(key,)).fetchone()
    if not job:
        raise StoreError("missing")
    root = safe_directory(job)
    files = local_files(job)
    result = []
    for path in sorted(files):
        archive = path.name.lower().endswith(ARCHIVES)
        if not archive and not eligible(path):
            continue
        result.append({"name":str(path.relative_to(root)), "kind":"archive" if archive else
                      "wine" if path.suffix.lower()==".exe" else "native",
                      "bytes":path.stat().st_size, "id":source.fingerprint(path.name, str(path.relative_to(root)))})
        if len(result) >= 250:
            break
    result.sort(key=lambda item:(item["kind"]=="archive",-item["bytes"]))
    return job,root,result


def install(db, key, selected, mode):
    job, root, choices = job_files(db, key)
    file = next((item for item in choices if item["id"] == selected),None)
    if not file:
        raise StoreError("missing")
    path = root/file["name"]
    if path.resolve()!=path or not path.is_relative_to(root):
        raise StoreError("folder")
    if file["kind"]=="archive":
        if mode!="extract":
            raise StoreError("command")
        expand(path, root)
        return {"files":job_files(db,key)[2]}
    if mode!="link":
        raise StoreError("command")
    import games
    import editor
    item = {"name":job["name"],"executable":str(path),"cwd":str(path.parent),"steamId":job["steam"]}
    if file["kind"]=="wine":
        item["launch"]={"runtime":"wine"}
    else:
        path.chmod(0o700)
    uid = editor.save(games.settings_path(),"",item)
    return {"added":uid}


def library():
    import games
    return games.run("list","")


def open_client(db, key):
    args = source.store_command(db,key)
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)


def request(db, data):
    if not isinstance(data, dict):
        raise StoreError("command")
    op, key = data.get("op"), data.get("id","")
    if op in ("catalog","refresh","wish","steam","forgetSteam","toggle","remove","source"):
        if op=="refresh":
            source.refresh_accounts(db)
        elif op=="wish":
            name, steam = source.safe(data.get("name")),source.media_store.app_id(data.get("steam"))
            if not name or key not in ("steam:"+steam,"name:"+source.normalized(name)):
                raise StoreError("missing")
            with db:
                if not db.execute("DELETE FROM wishlist WHERE id=?",(key,)).rowcount:
                    db.execute("INSERT INTO wishlist VALUES (?,?,?)",(key,name,steam))
        elif op=="steam":
            path=Path(data.get("path",""))
            if not path.is_absolute() or path.suffix.casefold()!=".json":
                raise StoreError("file")
            source.import_steam(db, read_bytes(path,source.SOURCE_LIMIT))
        elif op=="forgetSteam":
            with db:
                db.execute("DELETE FROM accounts WHERE imported=1")
        elif op in ("toggle","remove"):
            source.change_source(db, key, op=="remove")
        elif op=="source":
            entry = source.import_catalog(db, data.get("path"), data.get("revision"), key)
            if "preview" in entry:
                return entry
        term = source.safe(data.get("term"),120)
        language = data.get("language","en")
        public, offline = None, False
        if data.get("discover") is True and not data.get("channel") and data.get("availability","all") in ("all","available"):
            public, offline = ({},False) if data.get("favorites") else source.discover(db,term,language)
        items = source.assemble(db, library(), term, int(data.get("page",0)),
                                data.get("favorites") is True,data.get("channel",""),
                              data.get("availability","all"),data.get("sort","default"),public,language)
        accounts = {source.STORE_NAME[r["store"]]:r["n"] for r in
                    db.execute("SELECT store, COUNT(*) AS n FROM accounts GROUP BY store")}
        return {**items, "publicLoaded":data.get("discover") is True,"offline":offline,
                "sources":source.sources(db), "accounts":accounts, "prefs":source.settings(db)}
    if op=="describe":
        return {"review":describe(db,data)[0]}
    if op=="client":
        source.store_command(db,key)
        return {"client":key}
    if op=="files":
        return {"files":job_files(db,key)[2]}
    if op in ("extract","link"):
        return install(db,key,data.get("file"),op)
    raise StoreError("command")


def main(args):
    os.umask(0o077)
    try:
        db=source.database()
        if len(args)==2 and args[0]=="client":
            open_client(db,args[1])
            return
        if args:
            raise StoreError("command")
        raw=sys.stdin.buffer.readline(32769)
        if len(raw)>32768:
            raise StoreError("command")
        result=request(db,json.loads(raw))
    except (zipfile.BadZipFile,tarfile.TarError,RuntimeError):
        result={"error":"archive"}
    except ERRORS as error:
        result={"error":str(error) if isinstance(error,StoreError) else "source"}
    print(json.dumps(result,separators=(",",":")),flush=True)


if __name__=="__main__":
    main(sys.argv[1:])
