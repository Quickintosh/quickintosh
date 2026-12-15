"""Conservative Linux cache maintenance for Quickintosh-derived media."""
from contextlib import ExitStack
import fcntl
import hashlib
import os
from pathlib import Path
import re
import signal
import stat
import time

ATTR = "user.quickintosh.derivative.v1"
LIMIT = 256 * 1024 * 1024
MIN_IDLE = 31 * 86400  # Daily access updates may lag by up to one day.


def family(source, profile=""):
    return hashlib.sha256(os.fsencode(source) + b"\0" + profile.encode()).hexdigest()


def identity(info, name):
    return f"{name}:{info.st_dev}:{info.st_ino}:{info.st_size}:{info.st_mtime_ns}"


def mark(temporary, target, source, profile=""):
    """Attach provenance to our own unpublished inode. Never adopt legacy data."""
    try:
        info = os.lstat(temporary)
        record = family(source, profile) + ":" + identity(info, target.name)
        os.setxattr(temporary, ATTR, record.encode(), follow_symlinks=False)
    except OSError:
        pass  # Filesystems without xattrs keep their derivatives.


def _open(path, flags):
    return os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK)


def hit(path):
    """Account for cache hits on noatime mounts, at most once per day."""
    try:
        info = path.lstat()
    except OSError:
        return False
    if not stat.S_ISREG(info.st_mode):
        return path.is_file()
    if info.st_nlink != 1 or time.time() - info.st_atime < 86400:
        return True
    try:
        with open(path, "rb", opener=_open) as handle:
            fd = handle.fileno()
            record = os.getxattr(fd, ATTR).decode("ascii").partition(":")[2]
            info = os.fstat(fd)
            if info.st_nlink == 1 and record == identity(info, path.name):
                os.utime(fd, ns=(time.time_ns(), info.st_mtime_ns))
    except (OSError, UnicodeError):
        pass
    return True


def prune(directory, suffix, replacements, limit=LIMIT):
    """Only remove old versions with a known, usable replacement in this directory."""
    directory = Path(directory)
    if not replacements or suffix not in (".jpg", ".mp4") or directory.is_symlink():
        return 0
    cutoff = time.time() - MIN_IDLE
    total = 0
    old = []
    try:
        with os.scandir(directory) as entries:
            for entry in entries:
                if not re.fullmatch(r"[0-9a-f]{64}" + re.escape(suffix), entry.name):
                    continue
                info = entry.stat(follow_symlinks=False)
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
                    continue
                total += info.st_size
                used = max(info.st_atime, info.st_mtime)
                if used < cutoff:
                    old.append((used, entry.name, info))
    except OSError:
        return 0
    if total <= limit or not old:
        return 0
    if callable(replacements):
        replacements = replacements()
    removed = 0
    for _, name, original in sorted(old):
        if total <= limit:
            break
        path = directory / name
        try:
            with ExitStack() as stack:
                if suffix == ".mp4":
                    lock = stack.enter_context(open(path.with_suffix(".lock"), "rb", opener=_open))
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                handle = stack.enter_context(open(path, "r+b", buffering=0, opener=_open))
                fd = handle.fileno()
                info = os.fstat(fd)
                if not os.path.samestat(info, original):
                    continue
                token, _, stamp = os.getxattr(fd, ATTR).decode("ascii").partition(":")
                current = replacements.get(token)
                if not current or current == path or current.parent != directory:
                    continue
                replacement = current.lstat()
                if not stat.S_ISREG(replacement.st_mode) or not replacement.st_size:
                    continue
                expected = token + ":" + identity(replacement, current.name)
                if os.getxattr(current, ATTR, follow_symlinks=False) != expected.encode():
                    continue
                if stamp != identity(info, name):
                    continue
                # A write lease fails when any other process has the file open.
                # Use a nonfatal lease-break signal. Unsupported leases fail closed.
                fcntl.fcntl(fd, fcntl.F_SETSIG, signal.SIGURG)
                fcntl.fcntl(fd, fcntl.F_SETLEASE, fcntl.F_WRLCK)
                check = path.lstat()
                if (check.st_nlink != 1 or identity(check, name) != stamp
                        or max(check.st_mtime, check.st_atime) >= cutoff):
                    continue
                path.unlink()
                total -= info.st_size
                removed += 1
        except (AttributeError, OSError, UnicodeError):
            continue
    return removed
