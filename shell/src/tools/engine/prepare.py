"""Fetch the engine lazily. The closure is a per-user GC root, separate from the shell.

The compiled engine only ever comes from the Quickintosh cache: building it here
would take hours. Until it is available the ready-made release does the job, with
the same picture but a copy of every frame. An engine that already works is never
waited for: it stays in use while its successor arrives in the background.
"""
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from player import CACHE

HERE = Path(__file__).parent
TARGET, KEY = CACHE/'package', CACHE/'package.key'


def key():
    digest = hashlib.sha256()
    for name in ('engine.nix','engine.json','wallpaper-engine/pin.json'):
        digest.update((HERE/name).read_bytes())
    return digest.hexdigest()


def usable():
    return (TARGET/'bin/linux-wallpaperengine').is_file()


def current():
    return usable() and KEY.is_file() and KEY.read_text() == key()


def build(*arguments):
    return subprocess.run(['nix-build',str(HERE/'engine.nix'),'--out-link',str(TARGET),*arguments],
                          stdout=subprocess.DEVNULL).returncode


def install():
    core = json.loads((HERE/'engine.json').read_text())['path']
    # Realising a plain store path downloads it or fails. It never compiles.
    if not subprocess.run(['nix-store','--realise',core],stdout=subprocess.DEVNULL).returncode \
            and not build('--argstr','engine',core):
        KEY.write_text(key())
        return 0
    return 0 if usable() else build()


def main(background):
    CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not background and usable():
        if not current():
            subprocess.Popen([sys.executable,__file__,'--background'],stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL,start_new_session=True)
        return 0
    with (CACHE/'install.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return 0 if current() else install()


if __name__ == '__main__':
    sys.exit(main('--background' in sys.argv[1:]))
