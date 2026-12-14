"""Build once, lazily. The closure is a per-user GC root, separate from the shell."""
import fcntl
import os
from pathlib import Path
import subprocess
import sys

from player import CACHE

CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
with (CACHE/'install.lock').open('w') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    target = CACHE/'package'
    if (target/'bin/linux-wallpaperengine').is_file() and str(target.resolve()).endswith('-0.9.13'):
        sys.exit(0)
    result = subprocess.run(['nix-build',str(Path(__file__).with_name('engine.nix')),
                             '--out-link',str(target)],stdout=subprocess.DEVNULL)
    sys.exit(result.returncode)
