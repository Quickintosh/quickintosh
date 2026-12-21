"""Per-profile play time, achievement snapshots and private save backups."""
from __future__ import annotations

import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sqlite3
import stat
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

from game_contacts import safe

MAX_BYTES=16*1024**3
RESERVE=128*1024**2
LIMIT=24000
SCHEMA="""
CREATE TABLE IF NOT EXISTS profiles(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, bio TEXT DEFAULT '', avatar TEXT DEFAULT 'game', status TEXT DEFAULT 'available',
 show_game INTEGER DEFAULT 0, show_time INTEGER DEFAULT 0, show_awards INTEGER DEFAULT 0, alerts INTEGER DEFAULT 1,
 address TEXT DEFAULT '', identity BLOB, created INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS options(key TEXT PRIMARY KEY,value TEXT);
CREATE TABLE IF NOT EXISTS portraits(
 owner TEXT REFERENCES profiles(id) ON DELETE CASCADE, subject TEXT, token TEXT NOT NULL,
 PRIMARY KEY(owner,subject));
CREATE TABLE IF NOT EXISTS replies(
 owner TEXT REFERENCES profiles(id) ON DELETE CASCADE, slot INTEGER, text TEXT NOT NULL,
 PRIMARY KEY(owner,slot));
CREATE TABLE IF NOT EXISTS friends(
 owner TEXT REFERENCES profiles(id) ON DELETE CASCADE, public TEXT, alias TEXT, relation TEXT, activity TEXT DEFAULT '{}',
 muted INTEGER DEFAULT 0, last INTEGER DEFAULT 0, unread INTEGER DEFAULT 0, PRIMARY KEY(owner,public));
CREATE TABLE IF NOT EXISTS chat(
 id INTEGER PRIMARY KEY, owner TEXT, public TEXT, mine INTEGER, message TEXT, date INTEGER,
 delivered INTEGER DEFAULT 0, receipt INTEGER, session TEXT, FOREIGN KEY(owner,public) REFERENCES friends(owner,public) ON DELETE CASCADE);
CREATE INDEX IF NOT EXISTS history ON chat(owner,public,id DESC);
CREATE TABLE IF NOT EXISTS playtime(
 owner TEXT REFERENCES profiles(id) ON DELETE CASCADE, game TEXT, title TEXT, app TEXT DEFAULT '', seconds REAL DEFAULT 0,
 played INTEGER DEFAULT 0, PRIMARY KEY(owner,game));
CREATE TABLE IF NOT EXISTS steam_counts(owner TEXT REFERENCES profiles(id) ON DELETE CASCADE, game TEXT,
 unlocked INTEGER, total INTEGER, stamp INTEGER, PRIMARY KEY(owner,game));
CREATE TABLE IF NOT EXISTS achievements(
 owner TEXT REFERENCES profiles(id) ON DELETE CASCADE, game TEXT, name TEXT, description TEXT, code TEXT,
 unlocked INTEGER, stamp INTEGER, pinned INTEGER DEFAULT 0, provider TEXT, PRIMARY KEY(owner,game,provider,code));
CREATE TABLE IF NOT EXISTS watched(owner TEXT REFERENCES profiles(id) ON DELETE CASCADE, game TEXT, path TEXT,
 updated INTEGER DEFAULT 0, fingerprint TEXT DEFAULT '', link TEXT DEFAULT '', PRIMARY KEY(owner,game));
CREATE TABLE IF NOT EXISTS savedata(owner TEXT REFERENCES profiles(id) ON DELETE CASCADE,
 game TEXT, path TEXT, auto INTEGER DEFAULT 0, PRIMARY KEY(owner,game));
CREATE TABLE IF NOT EXISTS backups(owner TEXT REFERENCES profiles(id) ON DELETE CASCADE,
 game TEXT, id TEXT PRIMARY KEY, path TEXT, date INTEGER, bytes INTEGER, count INTEGER, reason TEXT, digest TEXT);
CREATE TABLE IF NOT EXISTS updates(owner TEXT REFERENCES profiles(id) ON DELETE CASCADE,
 id INTEGER PRIMARY KEY, kind TEXT, title TEXT, detail TEXT, date INTEGER, unread INTEGER DEFAULT 1,
 token TEXT, target TEXT DEFAULT '');
"""


class RecordError(ValueError):
    pass


def root():
    directory=Path(os.getenv("XDG_STATE_HOME") or Path.home()/".local"/"state")/"quickintosh"/"players"
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    if directory.is_symlink() or directory.stat().st_uid!=os.getuid():raise RecordError("folder")
    directory.chmod(0o700)
    return directory.resolve()


def database():
    file=root()/"profiles.sqlite"
    if file.is_symlink():raise RecordError("file")
    db=sqlite3.connect(file,timeout=6)
    db.row_factory=sqlite3.Row
    file.chmod(0o600)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA secure_delete=ON")
    db.executescript(SCHEMA)
    # Older off-line profiles keep their alerts. A random token survives a
    # refresh and never identifies a new row after SQLite reuses the last ID.
    with db:
        db.execute("BEGIN IMMEDIATE")
        columns={r["name"] for r in db.execute("PRAGMA table_info(watched)")}
        for name in ("fingerprint","link"):
            if name not in columns:db.execute(f"ALTER TABLE watched ADD COLUMN {name} TEXT DEFAULT ''")
        db.execute("UPDATE watched SET link=lower(hex(randomblob(16))) WHERE link=''")
        columns={r["name"] for r in db.execute("PRAGMA table_info(updates)")}
        if "token" not in columns:db.execute("ALTER TABLE updates ADD COLUMN token TEXT")
        if "target" not in columns:db.execute("ALTER TABLE updates ADD COLUMN target TEXT DEFAULT ''")
        db.execute("UPDATE updates SET token=lower(hex(randomblob(16))) WHERE token IS NULL")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS update_token ON updates(token)")
    return db


def profile(db, owner):
    if not isinstance(owner,str) or not re.fullmatch("[a-f0-9]{32}",owner):raise RecordError("profile")
    row=db.execute("SELECT * FROM profiles WHERE id=?",(owner,)).fetchone()
    if not row:raise RecordError("profile")
    return row


def active(db):
    row=db.execute("SELECT p.id FROM options o JOIN profiles p ON o.value=p.id WHERE key='current'").fetchone()
    if not row:raise RecordError("profile")
    return row[0]


def game_info(data):
    if not isinstance(data,dict):raise RecordError("game")
    # An opaque library ID must never be shortened or whitespace-normalized.
    # Distinct titles can share a prefix, including two long desktop IDs.
    uid,title=data.get("uid"),safe(data.get("name"),200)
    if not isinstance(uid,str) or not uid.strip() or len(uid)>400 or not uid.isprintable() or not title:
        raise RecordError("game")
    app=str(data.get("steamId") or "")
    return uid,title,app if re.fullmatch("[1-9][0-9]{0,9}",app) else ""


def notify(db,owner,kind,title,detail,target=""):
    stamp=int(time.time())
    with db:
        db.execute("INSERT INTO updates(owner,kind,title,detail,date,token,target) VALUES (?,?,?,?,?,?,?)",
                   (owner,kind,title,detail,stamp,secrets.token_hex(16),target))
        db.execute("DELETE FROM updates WHERE owner=? AND id NOT IN (SELECT id FROM updates WHERE owner=? ORDER BY id DESC LIMIT 80)",
                   (owner,owner))
    return {"kind":kind,"title":title,"detail":detail,"date":stamp}


class Activity:
    def __init__(self,db,clock=time.monotonic):
        self.db=db
        self.clock=clock
        self.running={}
        self.focus=""

    def sync(self,owner,games,foreground):
        if not isinstance(games,list) or len(games)>33:raise RecordError("game")
        records={game_info(g)[0]:g for g in games}
        self.flush()
        ended=[]
        for key,item in list(self.running.items()):
            if key not in records or item["owner"]!=owner:
                ended.append(item)
                del self.running[key]
        for key,game in records.items():
            if key in self.running:continue
            _,title,app=game_info(game)
            self.running[key]={"owner":owner,"game":key,"title":title,"app":app,"last":self.clock(),"observed":0.}
        self.focus=foreground if foreground in self.running else ""
        return ended

    def flush(self):
        """Measure only verified foreground time. A launcher can never infer a match."""
        now=self.clock()
        for key,item in self.running.items():
            elapsed=max(0,now-item["last"])
            if key==self.focus and elapsed>0:
                with self.db:
                    self.db.execute("""INSERT INTO playtime(owner,game,title,app,seconds,played) VALUES (?,?,?,?,?,?)
                        ON CONFLICT(owner,game) DO UPDATE SET title=excluded.title,app=excluded.app,
                        seconds=playtime.seconds+excluded.seconds,played=excluded.played""",
                        (item["owner"],key,item["title"],item["app"],elapsed,int(time.time())))
                item["observed"]+=elapsed
            item["last"]=now


    def overlay(self,owner):
        """Local counters for open windows, scoped to this observation and profile."""
        result=[]
        for key,item in self.running.items():
            if item["owner"]!=owner:continue
            row={"uid":key,"seconds":int(item["observed"])}
            # Only count results from an explicitly linked source. A local
            # export describes the records it contains, not all achievements
            # a game might offer. Never mix them with the Steam cache.
            source=self.db.execute("""SELECT c.unlocked,c.total FROM watched AS w
                LEFT JOIN steam_counts AS c ON c.owner=w.owner AND c.game=w.game
                WHERE w.owner=? AND w.game=?""",(owner,key)).fetchone()
            if source:
                if source["total"]:
                    row.update(done=source["unlocked"],total=source["total"],source="steam")
                else:
                    done,total=self.db.execute("""SELECT sum(unlocked),count(*) FROM achievements
                        WHERE owner=? AND game=? AND provider='local'""",(owner,key)).fetchone()
                    if total:row.update(done=done,total=total,source="local")
            result.append(row)
        return result


def game_stats(db,owner,key):
    games=[dict(row) for row in db.execute("""SELECT game,title,app,CAST(seconds AS INTEGER) AS seconds,played
        FROM playtime WHERE owner=? AND seconds>=1 ORDER BY played DESC LIMIT 100""",(owner,))]
    total,count=db.execute("SELECT sum(seconds),count(*) FROM playtime WHERE owner=? AND seconds>=1",(owner,)).fetchone()
    earned=db.execute("SELECT sum(unlocked) FROM achievements WHERE owner=?",(owner,)).fetchone()[0]
    result={"games":games,"gameCount":count,"seconds":int(total) if total else None,"earned":earned}
    if key:
        row=db.execute("SELECT CAST(seconds AS INTEGER) AS seconds,played FROM playtime WHERE owner=? AND game=? AND seconds>=1",
                       (owner,key)).fetchone()
        result["focus"]=dict(row) if row else None
    return result


def accessible(path):
    try:
        file=Path(path)
        return bool(path and file.is_absolute() and not file.is_symlink() and file.is_file()
                    and file.stat().st_size<=4*1024**2 and os.access(file,os.R_OK))
    except (OSError,ValueError):return False


def awards(db,owner,key):
    entries=db.execute("""SELECT name,description,code,unlocked,stamp,pinned,provider FROM achievements
                WHERE owner=? AND game=? ORDER BY pinned DESC,unlocked DESC,stamp DESC,name COLLATE NOCASE LIMIT 5000""",(owner,key))
    watcher=db.execute("SELECT * FROM watched WHERE owner=? AND game=?",(owner,key)).fetchone()
    counts=db.execute("SELECT unlocked,total,stamp FROM steam_counts WHERE owner=? AND game=?",(owner,key)).fetchone()
    readable=bool(watcher and accessible(watcher["path"]))
    stale=False
    if readable:
        try:stale=watcher["fingerprint"]!=json.dumps(signature(Path(watcher["path"]).lstat()))
        except OSError:readable=False
    return {"achievements":[dict(r) for r in entries],"watch":watcher["path"] if watcher else "",
            "watchReadable":readable,"watchChanged":stale,
            "updated":watcher["updated"]//10**9 if watcher else None,
            "steamCounts":dict(counts) if counts else None}


def parse_counts(raw,uid):
    """Only the caller-selected cache and the exact, native Steam library entry.

    These counters have no names, descriptions or individual unlock times.
    A store ID set solely for artwork must never link an unrelated game.
    """
    if not re.fullmatch(r"steam:[1-9][0-9]{0,9}",uid):raise RecordError("awards")
    key=int(uid[6:])
    data=json.loads(raw)
    rows=data.get("mapCache") if isinstance(data,dict) else None
    if not isinstance(rows,list) or len(rows)>50000:raise RecordError("awards")
    matches=[]
    for row in rows:
        if not isinstance(row,list) or len(row)!=2 or type(row[0]) is not int or row[0]!=key:continue
        v=row[1]
        if not isinstance(v,dict) or type(v.get("appid")) is not int or v["appid"]!=key:continue
        done,total,stamp=v.get("unlocked"),v.get("total"),v.get("cache_time",0)
        if (type(done) is int and type(total) is int and 0<=done<=total and 0<total<=1000000
                and type(stamp) is int and 0<=stamp<=time.time()+300):
            matches.append((done,total,stamp))
    if len(matches)!=1:raise RecordError("awards")
    return matches[0]


def parse_awards(raw,appid=""):
    if len(raw)>4*1024**2:raise RecordError("awards")
    parsed=[]
    if raw.lstrip().startswith(b"<"):
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper() or b"\x00" in raw:raise RecordError("awards")
        doc=ET.fromstring(raw)
        app=doc.findtext("game/appID") or doc.findtext("game/appId")
        if appid and app and str(app)!=appid:raise RecordError("game")
        for item in doc.findall("./achievements/achievement"):
            parsed.append({"apiname":item.findtext("apiname") or item.findtext("apiName"),
                "name":item.findtext("name"),"description":item.findtext("description"),
                "achieved":item.get("closed"),"unlocktime":item.findtext("unlockTimestamp") or 0})
    else:
        data=json.loads(raw)
        if isinstance(data,dict):data=data.get("playerstats",data)
        if isinstance(data,dict):
            if appid and data.get("appid") and str(data["appid"])!=appid:raise RecordError("game")
            data=data.get("achievements")
        if not isinstance(data,list):raise RecordError("awards")
        parsed=data
    if not 0<len(parsed)<=5000:raise RecordError("awards")
    result={}
    for r in parsed:
        # Ignore an incomplete write as a whole instead of dropping fields
        # or pins from the last known good snapshot.
        if not isinstance(r,dict):raise RecordError("awards")
        code=r.get("apiname") or r.get("id") or r.get("name")
        if not isinstance(code,str) or not code.strip() or not code.isprintable() or len(code)>150 or code in result:
            raise RecordError("awards")
        name=safe(r.get("name") or r.get("displayName"),130) or code
        value=r.get("achieved",r.get("unlocked"))
        if type(value) not in (str,int,bool) or value not in (1,0,"1","0"):raise RecordError("awards")
        unlocked=int(value in (1,"1"))
        try:stamp=int(r.get("unlocktime",r.get("unlockedAt",0)))
        except (ValueError,TypeError,OverflowError):stamp=0
        result[code]=(code,name,safe(r.get("description"),380),unlocked,stamp if unlocked and 0<stamp<=time.time()+300 else 0)
    if not result:raise RecordError("awards")
    return list(result.values())


def store_awards(db,owner,key,kind,items):
    previous={r["code"]:r["unlocked"] for r in db.execute("SELECT code,unlocked FROM achievements WHERE owner=? AND game=? AND provider=?",(owner,key,kind))}
    changed=[]
    for code,name,desc,unlocked,stamp in items:
        if previous.get(code)==0 and unlocked:changed.append(name)
        db.execute("""INSERT INTO achievements(owner,game,name,description,code,unlocked,stamp,provider)
            VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(owner,game,provider,code)
            DO UPDATE SET name=excluded.name,description=excluded.description,unlocked=excluded.unlocked,stamp=excluded.stamp""",
            (owner,key,name,desc,code,unlocked,stamp,kind))
    # An export is a single authoritative snapshot. Do not mix titles from old files.
    valid={r[0] for r in items}
    db.executemany("DELETE FROM achievements WHERE owner=? AND game=? AND provider=? AND code=?",
                   ((owner,key,kind,c) for c in previous if c not in valid))
    return changed


def import_awards(db,owner,game,path,expected_link=None):
    file=Path(path)
    if not accessible(path) or file.suffix.lower() not in (".json",".xml"):
        raise RecordError("awards")
    uid,name,app=game_info(game)
    if re.fullmatch(r"steam:[1-9][0-9]{0,9}",uid):app=uid[6:]
    counts=None
    try:
        with os.fdopen(os.open(file,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),"rb") as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode):raise RecordError("awards")
            stamp=info.st_mtime_ns
            raw=stream.read(4*1024**2+1)
            if len(raw)>4*1024**2 or signature(file.lstat())!=signature(info):raise RecordError("changed")
        if file.name=="achievement_progress.json":
            counts=parse_counts(raw,uid)
        else:
            parsed=parse_awards(raw,app)
    except (ValueError,ET.ParseError,RecursionError,AttributeError,OSError) as exc:
        raise RecordError("awards") from exc
    with db:
        # A poll may finish after the player changed or removed the source
        # from another worker. Never revive or overwrite that link.
        db.execute("BEGIN IMMEDIATE")
        previous=db.execute("SELECT path,link FROM watched WHERE owner=? AND game=?",(owner,uid)).fetchone()
        same=bool(previous and previous["path"]==str(file))
        if expected_link is not None and (not same or previous["link"]!=expected_link):
            raise RecordError("changed")
        if signature(file.lstat())!=signature(info):raise RecordError("changed")
        if not same or counts:
            db.execute("DELETE FROM achievements WHERE owner=? AND game=?",(owner,uid))
        if counts:
            db.execute("INSERT OR REPLACE INTO steam_counts VALUES (?,?,?,?,?)",(owner,uid,*counts))
            changes=[]
        else:
            db.execute("DELETE FROM steam_counts WHERE owner=? AND game=?",(owner,uid))
            changes=store_awards(db,owner,uid,"local",parsed)
        db.execute("""INSERT OR REPLACE INTO watched(owner,game,path,updated,fingerprint,link)
                      VALUES (?,?,?,?,?,?)""",(owner,uid,str(file),stamp,json.dumps(signature(info)),
                      expected_link or secrets.token_hex(16)))
    return changes if same else []


def saved(db,owner,key):
    row=db.execute("SELECT path,auto FROM savedata WHERE owner=? AND game=?",(owner,key)).fetchone()
    if not row:return {"save":{},"backups":[]}
    info=dict(row)
    try:
        directory=valid_directory(row["path"])
        info["readable"]=os.access(directory,os.R_OK|os.X_OK)
        info["writable"]=info["readable"] and os.access(directory.parent,os.W_OK|os.X_OK) and not directory.is_mount()
    except (OSError,RecordError):info.update(readable=False,writable=False)
    items=db.execute("""SELECT id,date,bytes,count,reason FROM backups WHERE owner=? AND game=? AND path=?
                        ORDER BY date DESC,rowid DESC LIMIT 100""",(owner,key,row["path"]))
    base=root()/"backups"/owner
    return {"save":info,"backups":[dict(item) for item in items if (base/item["id"]).is_dir()]}


def valid_directory(value):
    folder=Path(value)
    if (not folder.is_absolute() or folder.is_symlink() or not folder.is_dir() or not str(folder).isprintable()
        or folder.resolve()!=folder or folder.stat().st_uid!=os.getuid() or folder.is_mount()):
        raise RecordError("folder")
    home=Path.home().resolve()
    config=Path(os.getenv("XDG_CONFIG_HOME") or home/".config").resolve()
    state=Path(os.getenv("XDG_STATE_HOME") or home/".local/state").resolve()
    share=Path(os.getenv("XDG_DATA_HOME") or home/".local/share").resolve()
    cache=Path(os.getenv("XDG_CACHE_HOME") or home/".cache").resolve()
    roots=[home,config,share,state,cache,home/".local",home/".var/app",home/".wine",home/"Games",
           home/"Desktop",home/"Documents",home/"Downloads",home/"Pictures",home/"Music",home/"Videos",
           share/"Steam",share/"Steam/steamapps",share/"Steam/userdata",home/".steam"]
    private=[root(),home/".ssh",home/".gnupg",share/"keyrings",home/".pki",config/"quickintosh",state/"quickintosh",
             share/"quickintosh",cache/"quickintosh",home/".aws",home/".kube",Path("/proc"),Path("/sys")]
    if (len(folder.parts)<3 or any(p.is_relative_to(folder) for p in roots+private)
            or any(folder.is_relative_to(p) for p in private)):
        raise RecordError("folder")
    return folder


def signature(entry):
    return entry.st_dev,entry.st_ino,entry.st_mode,entry.st_size,entry.st_mtime_ns,entry.st_ctime_ns


def scan(directory,visitor=None):
    """Pin each source directory by descriptor, including while reading a file.
    Never traverse a symlink, special device or nested mount in a user tree.
    """
    flags=os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW
    manifest={}
    def walk(parent,relative,expected):
        if len(relative.parts)>42:raise RecordError("size")
        if signature(os.fstat(parent))!=signature(expected):raise RecordError("changed")
        manifest[relative]=signature(expected)
        names,folders=[],[]
        with os.scandir(parent) as children:
            for item in children:
                if len(manifest)+len(names)+len(folders)>LIMIT:raise RecordError("size")
                info=item.stat(follow_symlinks=False)
                if info.st_uid!=os.getuid() or info.st_dev!=expected.st_dev:raise RecordError("file")
                if stat.S_ISDIR(info.st_mode):
                    folders.append((item.name,info))
                elif stat.S_ISREG(info.st_mode) and info.st_nlink==1:
                    names.append((item.name,info))
                else:raise RecordError("file")
        # Keep the digest order used by existing backups.
        folders.sort()
        for name,info in folders+sorted(names):
            path=relative/name
            if len(manifest)>LIMIT:raise RecordError("size")
            manifest[path]=signature(info)
            if visitor:visitor(parent,path,info)
        for name,info in folders:
            child=os.open(name,flags,dir_fd=parent)
            try:walk(child,relative/name,info)
            finally:os.close(child)
        if signature(os.fstat(parent))!=signature(expected):raise RecordError("changed")
    info=directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid():raise RecordError("folder")
    fd=os.open(directory,flags)
    try:walk(fd,Path(),info)
    finally:os.close(fd)
    if signature(directory.lstat())!=signature(info):raise RecordError("changed")
    return manifest


def sync_dir(path):
    fd=os.open(path,os.O_DIRECTORY|os.O_RDONLY|os.O_NOFOLLOW)
    try:os.fsync(fd)
    finally:os.close(fd)


def copy_verified(directory,target,observed=None):
    size=count=0
    available=shutil.disk_usage(target.parent).free-RESERVE
    digest=hashlib.sha256()
    folders=[]
    def copy(parent,rel,entry):
        nonlocal size,count
        dest=target/rel
        digest.update(os.fsencode(rel)+b"\x00")
        if stat.S_ISDIR(entry.st_mode):
            dest.mkdir(mode=0o700)
            folders.append(dest)
            return
        count+=1
        size+=entry.st_size
        if size>MAX_BYTES or size>available:raise RecordError("space")
        digest.update(str(entry.st_size).encode()+b"\x00")
        fd=os.open(rel.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
        with os.fdopen(fd,"rb") as inp:
            if signature(os.fstat(fd))!=signature(entry):raise RecordError("changed")
            with dest.open("xb") as out:
                remaining=entry.st_size
                while remaining:
                    chunk=inp.read(min(1024**2,remaining))
                    if not chunk:raise RecordError("changed")
                    digest.update(chunk)
                    out.write(chunk)
                    remaining-=len(chunk)
                if inp.read(1) or signature(os.fstat(fd))!=signature(entry):raise RecordError("changed")
                out.flush()
                os.utime(out.fileno(),ns=(entry.st_atime_ns,entry.st_mtime_ns))
                os.fsync(out.fileno())
    before=scan(directory,copy)
    for folder in reversed(folders):sync_dir(folder)
    sync_dir(target)
    if scan(directory)!=before:raise RecordError("changed")
    if observed is not None:observed.update(before)
    return size,count,digest.hexdigest()


def backup(db,owner,key,reason,observed=None):
    row=db.execute("SELECT * FROM savedata WHERE owner=? AND game=?",(owner,key)).fetchone()
    if not row:raise RecordError("folder")
    source=valid_directory(row["path"])
    folder=root()/"backups"/owner
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    if folder.resolve()!=folder or folder.stat().st_uid!=os.getuid():raise RecordError("folder")
    backup_id=secrets.token_hex(16)
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        dest=Path(scratch)/"data"
        dest.mkdir(mode=0o700)
        size,count,digest=copy_verified(source,dest,observed)
        if not count and reason!="restore":raise RecordError("empty")
        previous=db.execute("SELECT digest,id FROM backups WHERE owner=? AND game=? AND path=? ORDER BY date DESC,rowid DESC LIMIT 1",
                            (owner,key,str(source))).fetchone()
        if (reason=="automatic" and previous and previous[0]==digest and
                (folder/previous["id"]).is_dir() and not (folder/previous["id"]).is_symlink()):return False
        dest.rename(folder/backup_id)
        sync_dir(folder)
        with db:
            db.execute("INSERT INTO backups VALUES (?,?,?,?,?,?,?,?,?)",
                (owner,key,backup_id,str(source),int(time.time()),size,count,reason,digest))
    return True


def restore(db,owner,key,ident):
    row=db.execute("""SELECT b.* FROM backups b JOIN savedata s ON b.owner=s.owner AND b.game=s.game
               WHERE b.owner=? AND b.game=? AND b.id=? AND b.path=s.path""",(owner,key,ident)).fetchone()
    if not row or not re.fullmatch("[0-9a-f]{32}",ident):raise RecordError("backup")
    source=root()/"backups"/owner/ident
    target=valid_directory(row["path"])
    if not source.is_dir() or source.resolve()!=source or target.is_mount():raise RecordError("folder")
    with tempfile.TemporaryDirectory(prefix=".quickgaming-",dir=target.parent) as scratch:
        new=Path(scratch)/"ready"
        new.mkdir(mode=0o700)
        size,count,digest=copy_verified(source,new)
        if digest!=row["digest"] or count!=row["count"] or size!=row["bytes"]:raise RecordError("integrity")
        observed={}
        backup(db,owner,key,"restore",observed)
        selected=db.execute("SELECT path FROM savedata WHERE owner=? AND game=?",(owner,key)).fetchone()
        if (not selected or selected["path"]!=str(target) or valid_directory(str(target))!=target
                or scan(target)!=observed):raise RecordError("changed")
        # Both paths are on the same filesystem. Linux either exchanges both
        # names or keeps the old directory untouched, even on a process crash.
        exchange=getattr(ctypes.CDLL(None,use_errno=True),"renameat2",None)
        if not exchange:raise RecordError("folder")
        exchange.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
        exchange.restype=ctypes.c_int
        if exchange(-100,os.fsencode(target),-100,os.fsencode(new),2)!=0:
            raise RecordError("folder")
        sync_dir(target.parent)


def auto(db,owner,key):
    row=db.execute("SELECT auto FROM savedata WHERE owner=? AND game=?",(owner,key)).fetchone()
    if row and row[0]:return backup(db,owner,key,"automatic")
    return False


def summary(db,owner,key):
    return {**game_stats(db,owner,key),**awards(db,owner,key),**saved(db,owner,key)}


def request(db,data):
    if data.get("op") in ("backup","restore","ended","folder","unlink","auto"):
        with (root()/"folders.lock").open("a") as guard:
            try:fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError as exc:raise RecordError("busy") from exc
            return run(db,data)
    return run(db,data)


def run(db,data):
    owner=data.get("owner") or active(db)
    profile(db,owner)
    op=data.get("op")
    game=data.get("game")
    key,title,_=game_info(game)
    if op=="folder":
        path=valid_directory(data["path"])
        with db:db.execute("INSERT OR REPLACE INTO savedata VALUES (?,?,?,0)",(owner,key,str(path)))
    elif op=="auto":
        with db:db.execute("UPDATE savedata SET auto=1-auto WHERE owner=? AND game=?",(owner,key))
    elif op=="backup":backup(db,owner,key,"manual")
    elif op=="ended":
        if auto(db,owner,key):notify(db,owner,"backup",title,"",key)
    elif op=="restore":restore(db,owner,key,data.get("id"))
    elif op=="pin":
        with db:db.execute("UPDATE achievements SET pinned=1-pinned WHERE owner=? AND game=? AND provider=? AND code=?",
                           (owner,key,data["provider"],data["code"]))
    elif op=="watch":
        # Importing an existing file establishes a baseline. Only changes
        # observed by the active game's watcher can generate a notification.
        import_awards(db,owner,game,data["path"])
    elif op=="refreshAwards":
        row=db.execute("SELECT path,link FROM watched WHERE owner=? AND game=?",(owner,key)).fetchone()
        if not row:raise RecordError("awards")
        import_awards(db,owner,game,row["path"],row["link"])
    elif op=="unwatch":
        with db:
            for table in ("watched","steam_counts","achievements"):
                db.execute("DELETE FROM "+table+" WHERE owner=? AND game=?",(owner,key))
    elif op=="unlink":
        with db:db.execute("DELETE FROM savedata WHERE owner=? AND game=?",(owner,key))
    elif op!="game":raise RecordError("command")
    return summary(db,owner,key)


def main():
    os.umask(0o077)
    try:
        db=database()
        result=request(db,json.loads(sys.stdin.buffer.readline(32769)))
    except RecordError as exc:result={"error":str(exc)}
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,ET.ParseError,RecursionError):result={"error":"file"}
    print(json.dumps(result,separators=(",",":")),flush=True)


if __name__=="__main__":
    main()
