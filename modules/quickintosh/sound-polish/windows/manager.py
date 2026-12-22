"""VST2 lifecycle. Calls are serialized by soundfx's profile lock."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

from .relay import architecture

ROOT = Path(__file__).resolve().parent
WORKERS = Path(os.getenv("QUICKINTOSH_VST_WORKERS") or ROOT)
RUNTIME = Path(os.environ.get("XDG_RUNTIME_DIR", "/run/user/"+str(os.getuid()))) / "quickintosh-vst"


def effects(profile):
    return [item for item in profile["chain"] if profile["enabled"] and
            item["kind"]=="vst2" and item.get("enabled",True)]


def request(slot, message=b"status"):
    with socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET) as conn:
        conn.settimeout(.5)
        try:
            conn.connect(str(RUNTIME / f"{slot}.ctl"))
            conn.sendall(message)
            if message.startswith(b"parameters "):
                return b"".join(iter(lambda:conn.recv(16384), b"")).decode()
            return conn.recv(256).decode()
        except OSError:
            return ""


def parameters(profile):
    result={}
    for item in effects(profile):
        token=item["token"]
        raw=request(item["slot"],b"parameters "+token.encode())
        if raw and raw.startswith("["):
            result[token]=json.loads(raw)
    return result


def running(profile):
    return all(item.get("token") and request(item["slot"])==item["token"] for item in effects(profile))


def stop(items):
    for item in items:
        token=item.get("token")
        if token:
            request(item["slot"],b"stop "+token.encode())


def release_absent(base, connected):
    if not RUNTIME.is_dir():
        return
    for path in base.glob("*.json"):
        if path not in connected:
            try:
                stop(effects(json.loads(path.read_text())))
            except (ValueError, KeyError, OSError):
                continue


def prepare(profile, previous, path, started, restore=False):
    if not effects(profile):
        return
    reserved=set()
    for file in path.parent.glob("*.json"):
        reserved.update(e["slot"] for e in effects(json.loads(file.read_text())))
    for index,item in enumerate(effects(profile)):
        dll=Path(item["plugin"])
        if dll.suffix.lower()!=".dll" or not dll.is_absolute() or not dll.is_file():
            raise ValueError("Choose a VST2 DLL")
        bits=architecture(dll)
        if not (WORKERS/f"worker{bits}.exe").is_file():
            raise ValueError("Windows audio worker unavailable")
        with dll.open("rb") as f:
            digest=hashlib.file_digest(f,"sha256").hexdigest()
        if restore and item.get("digest")!=digest:
            raise ValueError("Plugin changed. Apply again to approve.")
        values=item.get("values",[])
        if not isinstance(values,list) or not all(type(v) in (int,float) and 0<=v<=1 for v in values):
            raise ValueError("Expected normalized controls")
        token=hashlib.sha256(str((path.stem,index,digest,values)).encode()).hexdigest()
        old=next((e for e in effects(previous) if e.get("token")==token),None)
        item.update(token=token,digest=digest,bits=bits)
        if old:
            item["slot"]=old["slot"]
            if request(item["slot"])==token:
                continue
        elif not restore:
            free=next((i for i in range(16) if i not in reserved and not request(i)),None)
            if free is None:
                raise ValueError("No free Wine slots")
            item["slot"]=free
        slot=item["slot"]
        reserved.add(slot)
        if request(slot):
            raise ValueError("Wine slot busy")
        for suffix in ("",".ctl"):
            socket_path=RUNTIME/f"{slot}{suffix}"
            if socket_path.is_socket():
                socket_path.unlink()
        env=os.environ.copy()
        prefix=Path(os.getenv("XDG_DATA_HOME") or Path.home()/".local/share")/"quickintosh/wine-audio"
        env.update(WINEPREFIX=os.getenv("QUICKINTOSH_VST_PREFIX") or str(prefix),
                   WINEDEBUG="-all",WINEDLLOVERRIDES="mscoree,mshtml=")
        Path(env["WINEPREFIX"]).parent.mkdir(parents=True,exist_ok=True)
        proc=subprocess.Popen([sys.executable,str(ROOT/"relay.py"),str(WORKERS),str(dll),
                               str(slot),*map(str,values),"--token",token],
                              stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                              env=env,start_new_session=True)
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            if proc.poll() is not None:
                raise ValueError("Could not start VST2 plugin")
            if request(slot)==token:
                started.append(item)
                break
            time.sleep(.08)
        else:
            proc.terminate()
            raise ValueError("Wine startup timed out")
