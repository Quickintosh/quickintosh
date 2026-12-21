"""On-demand transfer queue. All control is via the parent shell's private pipe.

No open RPC port, external hooks, shell evaluation or automatic execution of
downloaded content. One resumable aria2 process per active job.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import select
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
from urllib.parse import unquote, urlsplit, parse_qs
import xml.etree.ElementTree as ET

from game_sources import (DIGEST, MAX_JOBS, StoreError, classify, configure, database, destination,
                          fingerprint, get_offer, safe, settings, state_dir)
from providers import read_bytes

JOB = re.compile("[a-f0-9]{24}")
PROGRESS = re.compile(rb"\[#[0-9a-f]{6} ([0-9]+)B/([0-9]+)B(?:\([0-9]+%\))?[^\r\n\]]*?DL:([0-9]+)B")
LIMIT = 16 * 1024**2
ERRORS = (ValueError, OSError, KeyError, TypeError, RecursionError, IndexError,
          subprocess.SubprocessError, sqlite3.Error, ET.ParseError)


def file_name(label):
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", safe(label, 180).lstrip("/\\")).strip(". ")
    stem = name.encode("utf-8")[:200].decode("utf-8", "ignore")
    if stem.casefold().endswith((".aria2",".desktop")):
        stem += ".download"
    return stem.strip(". ") or "Download"


def data_file(path):
    if not path.is_absolute() or path.suffix.lower() not in (".torrent", ".meta4", ".metalink"):
        raise StoreError("file")
    return read_bytes(path, LIMIT)


def metalink(raw):
    # Accept a single payload and HTTPS mirrors. Never hand over arbitrary
    # download instructions or foreign paths to the engine.
    if b"<!" in raw.upper() or len(raw) > 2*1024**2:
        raise StoreError("file")
    doc = ET.fromstring(raw.decode("utf-8"))
    files = doc.findall(".//{*}file")
    if len(files) != 1:
        raise StoreError("file")
    info = files[0]
    urls = []
    digest = ""
    for url in info.findall(".//{*}url"):
        uri = (url.text or "").strip()
        if uri.startswith("https://") and classify(uri) == "https" and uri not in urls:
            urls.append(uri)
    for value in info.findall("./{*}hash"):
        if value.get("type") in ("sha256","sha-256") and DIGEST.fullmatch(value.text or ""):
            digest = value.text.lower()
    if not urls or len(urls) > 32:
        raise StoreError("file")
    return file_name(info.get("name")), urls, digest


def describe(db, request):
    selected = request.get("offer")
    steam, sha, label, file, raw = "", "", "", "", b""
    if selected:
        offer, link = get_offer(db, selected)
        label, channel, sha, steam = offer["title"], offer["channel"], offer["digest"], offer["steam"]
    else:
        link = request.get("link")
        channel = ""
    if not isinstance(link, str):
        raise StoreError("link")
    if link.startswith("/") and not selected:
        path = Path(link)
        raw = data_file(path)
        if path.suffix.lower() == ".torrent":
            if not raw.startswith(b"d") or b"4:info" not in raw or not raw.endswith(b"e"):
                raise StoreError("file")
            label, kind, links = file_name(path.stem), "torrent", []
        else:
            file, links, sha = metalink(raw)
            kind, label = "metalink", file
        channel = path.name
    else:
        kind = classify(link, local=not selected)
        address = urlsplit(link)
        links = [link]
        if kind == "magnet":
            label = label or safe((parse_qs(address.query).get("dn") or [""])[0]) or "BitTorrent"
        else:
            file = file_name(unquote(address.path.split("/")[-1]) or label or "Download")
            label = label or file
        channel = channel or address.hostname or "BitTorrent"
    if kind == "torrent":
        signature = hashlib.sha256(raw).hexdigest()
    elif kind == "magnet":
        signature = fingerprint(parse_qs(urlsplit(link).query)["xt"][0].lower())
    else:
        signature = fingerprint(links, sha)
    peers = kind in ("torrent", "magnet")
    display = {"name":label, "source":channel, "protocol":kind,
               "domain":urlsplit(links[0]).hostname if links and not peers else "",
               "peer":peers, "mirrors":len(links), "digest":sha, "signature":signature}
    return display, links, file, steam, raw


def enqueue(db, data):
    info, links, filename, steam, raw = describe(db, data)
    if data.get("signature") != info["signature"] or (info["peer"] and data.get("peers") is not True):
        raise StoreError("consent")
    kind = info["protocol"]
    job = secrets.token_hex(12)
    root = destination(db)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not root.is_absolute() or not root.is_dir():
        raise StoreError("folder")
    path = root.resolve() / (file_name(info["name"])[:54] + "-" + job[:10])
    db.execute("BEGIN IMMEDIATE")
    try:
        if db.execute("SELECT 1 FROM jobs WHERE fingerprint=? AND stage!='canceled'", (info["signature"],)).fetchone():
            raise StoreError("duplicate")
        if db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] >= MAX_JOBS:
            raise StoreError("full")
        path.mkdir(mode=0o700)
        if kind == "torrent":
            (state_dir()/f"{job}.torrent").write_bytes(raw)
        priority = db.execute("SELECT coalesce(max(priority),0)+1 FROM jobs").fetchone()[0]
        db.execute("""INSERT INTO jobs(id,name,source,steam,kind,urls,digest,fingerprint,folder,stage,priority,updated,filename)
                     VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                   (job, info["name"], info["source"], steam, kind, json.dumps(links), info["digest"],
                    info["signature"], str(path), "waiting", priority, int(time.time()), filename))
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return job


def safe_directory(row):
    folder = Path(row["folder"])
    if (not folder.is_absolute() or not JOB.fullmatch(row["id"]) or
            not folder.name.endswith("-" + row["id"][:10]) or not folder.is_dir() or
            folder.resolve() != folder or folder.stat().st_uid != os.getuid()):
        raise StoreError("folder")
    return folder


def local_files(row):
    root = safe_directory(row)
    result = []
    for base, folders, files in os.walk(root):
        path = Path(base)
        for entry in folders+files:
            item = path/entry
            if item.is_symlink() or not item.is_relative_to(root):
                raise StoreError("folder")
        for f in files:
            item = path/f
            if item.is_file() and not item.name.endswith(".aria2"):
                result.append(item)
        if len(result) > 40000:
            raise StoreError("many")
    return result


def status(db, running):
    result = []
    for row in db.execute("""SELECT id,name,source,steam,kind,stage,done,total,folder,error,filename,priority,updated,
                                  (length(digest)=64 AND kind IN ('https','http','metalink')) AS checksum
                           FROM jobs ORDER BY stage IN ('complete','canceled'),priority,id"""):
        value = dict(row)
        transfer = running.get(row["id"])
        if transfer:
            value.update(speed=transfer.speed, done=transfer.done, total=transfer.total)
        result.append(value)
    return result


def network_args(prefs, playing):
    rate = prefs["gameRate" if playing else "rate"]
    # Keep the aggregate below the selected ceiling even with parallel jobs.
    limit = rate * 1024**2 // prefs["parallel"]
    parts = prefs["split"]
    return [f"--max-download-limit={limit}", f"--split={parts}", f"--max-connection-per-server={parts}"]


class Transfer:
    def __init__(self, row, prefs, playing):
        self.id = row["id"]
        self.row = row
        folder = safe_directory(row)
        if not shutil.which("aria2c"):
            raise StoreError("missing")
        if shutil.disk_usage(folder).free < 128*1024**2:
            raise StoreError("space")
        self.done, self.total, self.speed = row["done"], row["total"], 0
        self.request = ""
        self.deadline = 0
        self.fragment = b""
        self.opts = network_args(prefs, playing)
        args = ["aria2c", "--no-conf", "--no-netrc", "--enable-rpc=false", "--file-allocation=none",
                "--auto-file-renaming=false", "--allow-overwrite=false", "--continue=true",
                "--max-tries=5", "--retry-wait=3", "--min-split-size=4M", "--max-concurrent-downloads=1",
                "--enable-color=false", "--show-console-readout=false", "--human-readable=false",
                "--summary-interval=1", "--console-log-level=warn", "--auto-save-interval=10",
                "--check-certificate=true", "--follow-torrent=false", "--follow-metalink=false",
                "--seed-time=0", "--bt-enable-lpd=false", "--bt-max-peers=48", "--bt-save-metadata=true",
                "--bt-load-saved-metadata=true", "--bt-remove-unselected-file=false",
                "--enable-dht=" + ("true" if row["kind"] in ("magnet","torrent") else "false"),
                "--enable-dht6=false", "--dir=.", "--disable-ipv6=false",
                f"--stop-with-process={os.getpid()}", *self.opts]
        dht = state_dir() / "dht.dat"
        args.extend(["--dht-file-path=" + str(dht), "--dht-file-path6=" + str(state_dir()/"dht6.dat")])
        data = b""
        if row["kind"] == "torrent":
            path = state_dir()/f"{self.id}.torrent"
            if hashlib.sha256(data_file(path)).hexdigest() != row["fingerprint"]:
                raise StoreError("changed")
            args.extend(["--torrent-file="+str(path), "--check-integrity=true"])
        else:
            urls = json.loads(row["urls"])
            if not isinstance(urls, list) or not 1 <= len(urls) <= 32:
                raise StoreError("link")
            for value in urls:
                if classify(value, local=row["kind"] == "http") != ("https" if row["kind"]=="metalink" else row["kind"]):
                    raise StoreError("link")
            if row["filename"]:
                if row["filename"] != file_name(row["filename"]):
                    raise StoreError("file")
                args.append("--out="+row["filename"])
            if row["digest"]:
                if not DIGEST.fullmatch(row["digest"]):
                    raise StoreError("file")
                args.extend(["--check-integrity=true", "--checksum=sha-256="+row["digest"]])
            args.append("--input-file=-")
            # Private/signed URLs stay out of process arguments and diagnostic logs.
            data = ("\t".join(urls)+"\n"+("  out="+row["filename"]+"\n" if row["filename"] else "")).encode()
        # A fresh private directory is used per download. Never follow a
        # symlink placed inside it between a pause and resume.
        if any(folder.iterdir()):
            local_files(row)
        self.child = subprocess.Popen(args, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL, env={**os.environ, "LC_ALL":"C"})
        try:
            if data:
                self.child.stdin.write(data)
            self.child.stdin.close()
        except OSError:
            self.child.kill()
            self.child.wait()
            self.child.stdout.close()
            raise
        os.set_blocking(self.child.stdout.fileno(), False)

    def read(self):
        try:
            chunk = os.read(self.child.stdout.fileno(), 65536)
        except BlockingIOError:
            return
        if not chunk:
            return
        buf = self.fragment+chunk
        for match in PROGRESS.finditer(buf):
            self.done, self.total, self.speed = map(int, match.groups())
        self.fragment = buf[-160:]

    def stop(self, target):
        if self.child.poll() is None:
            if not self.request:
                self.child.send_signal(signal.SIGINT)
                self.deadline = time.monotonic()+10
            self.request = target

    def finish(self, now):
        if self.request and self.child.poll() is None and now >= self.deadline:
            self.child.kill()
        if self.child.poll() is None:
            return None
        self.read()
        self.child.stdout.close()
        if self.request:
            return self.request, ""
        if self.child.returncode:
            issue = {3:"notFound", 6:"network", 7:"interrupted", 9:"space", 13:"folder", 16:"folder", 24:"unauthorized",
                     32:"integrity"}.get(self.child.returncode, "network")
            return "failed", issue
        try:
            files = local_files(self.row)
            files = [p for p in files if self.row["kind"]!="magnet" or p.suffix!=".torrent"]
            if self.row["filename"] and not (Path(self.row["folder"])/self.row["filename"]).is_file():
                raise StoreError("file")
            total = sum(p.stat().st_size for p in files)
            if not files or total <= 0:
                raise StoreError("file")
            self.total = self.done = total
        except ERRORS:
            return "failed", "file"
        return "complete", ""


def allowed_now(prefs, local=None):
    """Use local wall time so overnight windows survive suspension and DST."""
    if not prefs["scheduled"]:
        return True
    local = local or time.localtime()
    minute = local.tm_hour * 60 + local.tm_min
    start, end = prefs["start"], prefs["end"]
    return start <= minute < end if start < end else minute >= start or minute < end


class Queue:
    def __init__(self, db, send):
        self.db, self.send = db, send
        self.players = {}
        self.initialized = False
        self.playing = False
        self.last = 0
        self.stop = False
        self.prefs = settings(db)
        self.window = allowed_now(self.prefs)
        self.disk_time = 0.
        with db:
            db.execute("UPDATE jobs SET stage='interrupted' WHERE stage IN ('active','stopping')")

    def change(self, key, stage, error=""):
        player = self.players.get(key)
        stats = ", done=?,total=?" if player else ""
        with self.db:
            self.db.execute(f"UPDATE jobs SET stage=?,error=?,updated=?{stats} WHERE id=?",
                            [stage, error, int(time.time()), *([player.done,player.total] if player else []), key])

    def control(self, action, key):
        row = self.db.execute("SELECT * FROM jobs WHERE id=?", (key,)).fetchone()
        if not row:
            raise StoreError("missing")
        stage = row["stage"]
        if action in ("pause","cancel") and stage not in ("complete","canceled"):
            state = "paused" if action=="pause" else "canceled"
            if player := self.players.get(key):
                player.stop(state)
                self.change(key, "stopping")
            else:
                self.change(key, state)
        elif action == "resume" and stage in ("paused","failed","interrupted","canceled"):
            self.change(key, "waiting")
        elif action == "first" and stage in ("waiting","paused","interrupted"):
            with self.db:
                self.db.execute("UPDATE jobs SET priority=(SELECT MIN(priority)-1 FROM jobs) WHERE id=?", (key,))
        elif action == "forget" and stage not in ("active","waiting","stopping"):
            with self.db:
                self.db.execute("DELETE FROM jobs WHERE id=?", (key,))
            (state_dir()/f"{key}.torrent").unlink(missing_ok=True)
        else:
            raise StoreError("phase")

    def move(self,key,delta):
        if type(delta) is not int or delta not in (-1,1):
            raise StoreError("command")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            keys=[r[0] for r in self.db.execute(
                "SELECT id FROM jobs WHERE stage NOT IN ('complete','canceled') ORDER BY priority,id")]
            if key not in keys:raise StoreError("missing")
            position=keys.index(key)
            target=position+delta
            if 0<=target<len(keys):
                keys.insert(target,keys.pop(position))
                self.db.executemany("UPDATE jobs SET priority=? WHERE id=?",enumerate(keys,1))

    def policy(self):
        self.prefs = settings(self.db)
        self.window = allowed_now(self.prefs)
        stop = not self.window or self.playing and not self.prefs["during"]
        for i, player in enumerate(self.players.values()):
            if player.request:
                continue
            if stop or i >= self.prefs["parallel"] or network_args(self.prefs, self.playing) != player.opts:
                player.stop("waiting")
                self.change(player.id, "stopping")

    def dispatch(self, data):
        op = data.get("op")
        key = data.get("id")
        if op == "add":
            self.send(added=enqueue(self.db, data))
        elif op == "playing" and isinstance(data.get("value"), bool):
            self.initialized = True
            self.playing = data["value"]
            self.policy()
        elif op == "set":
            configure(self.db, data["key"], data["value"])
            self.policy()
        elif op == "move":
            self.move(key,data.get("delta"))
        elif op in ("pause","resume","cancel","first","forget"):
            self.control(op, key)
        elif op in ("pauseAll","resumeAll"):
            for job in status(self.db, self.players):
                if op == "pauseAll" and job["stage"] in ("active","waiting"):
                    self.control("pause", job["id"])
                if op == "resumeAll" and job["stage"] in ("paused","interrupted"):
                    self.control("resume", job["id"])
        elif op == "quit":
            self.stop = True
        elif op != "list":
            raise StoreError("command")
        self.last = 0

    def poll(self, now):
        if allowed_now(self.prefs)!=self.window:
            self.policy()
            self.last = 0
        for key, player in list(self.players.items()):
            if result := player.finish(now):
                stage, error = result
                self.change(key, stage, error)
                del self.players[key]
                if stage in ("complete", "failed"):
                    self.send(notification=stage, title=player.row["name"])
                self.last = 0
        if self.initialized and self.window and not (self.playing and not self.prefs["during"]) and len(self.players)<self.prefs["parallel"]:
            rows = self.db.execute("SELECT * FROM jobs WHERE stage='waiting' ORDER BY priority LIMIT ?",
                                   (self.prefs["parallel"] - len(self.players),)).fetchall()
            for row in rows:
                try:
                    self.players[row["id"]] = Transfer(row, self.prefs, self.playing)
                    self.change(row["id"], "active")
                except ERRORS as exc:
                    self.change(row["id"], "failed", str(exc) if isinstance(exc, StoreError) else "network")
                self.last = 0
        if not self.last or (self.players and now-self.last>=1):
            if now-self.disk_time>=4 or not self.players:
                self.prefs=settings(self.db)
                self.disk_time=now
            self.send(jobs=status(self.db, self.players), prefs=dict(self.prefs,window=self.window))
            self.last=now

    def close(self):
        for player in self.players.values():
            if not player.request:
                player.stop("interrupted")
        for key, player in list(self.players.items()):
            try:
                player.child.wait(timeout=6)
            except subprocess.TimeoutExpired:
                player.child.kill()
                player.child.wait()
            stage, error = player.finish(time.monotonic()) or ("interrupted","")
            self.change(key, stage, error)

    def serve(self):
        pending = b""
        fd = sys.stdin.fileno()
        try:
            while not self.stop:
                self.poll(time.monotonic())
                streams = [fd]+[p.child.stdout.fileno() for p in self.players.values()]
                timeout=.4 if self.players else max(1,60-time.localtime().tm_sec) if self.prefs["scheduled"] else None
                ready, _, _ = select.select(streams, [], [], timeout)
                if fd in ready:
                    data = os.read(fd, 16384)
                    if not data:
                        break
                    pending += data
                    if len(pending)>65536:
                        raise StoreError("command")
                    while b"\n" in pending:
                        raw, pending = pending.split(b"\n",1)
                        try:
                            message=json.loads(raw)
                            if not isinstance(message, dict):
                                raise StoreError("command")
                            self.dispatch(message)
                        except ERRORS as issue:
                            self.send(error=str(issue) if isinstance(issue, StoreError) else "command")
                for player in self.players.values():
                    if player.child.stdout.fileno() in ready:
                        player.read()
        finally:
            self.close()


def run():
    os.umask(0o077)
    db = database()
    with (state_dir()/"queue.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        signal.signal(signal.SIGTERM, lambda *_:sys.exit(0))
        Queue(db, lambda **d:print(json.dumps(d),flush=True)).serve()


if __name__ == "__main__":
    try:
        run()
    except ERRORS:
        sys.exit(1)
