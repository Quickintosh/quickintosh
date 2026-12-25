"""The process that opens previewed files, away from the desktop and from the Quick Look worker.

It answers one request at a time. A newer request on its input ends the current one at the next chance,
together with any program it started; the worker kills the whole process when that chance does not come
(see preview_lane.py). Whatever a damaged or hostile file does therefore ends with this process.
"""
import collections
import ctypes
import hashlib
import json
import os
import resource
import select
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CACHE = Path.home() / '.cache/quickintosh/quicklook'
# What a computer of ordinary size can spare. The shell sends other numbers for its performance tier.
LIMITS = dict(
    chunk=64 * 1024,           # bytes of text laid out at once
    text=4 * 1024 * 1024,      # bytes of one text shown in all
    direct=25_000_000,         # pixels the shell decodes itself, on a thread; larger pictures are reduced here
    animation=500_000,         # pixels per frame Qt animates on the interface thread
    page=1600, pageLimit=4000, # longest side of a PDF page, at first and zoomed in
    memory=1536 * 1024 * 1024, # for one decoded picture
    disk=256 * 1024 * 1024,    # kept previews
    neighbours=1,              # PDF pages prepared around the shown one
)


class Superseded(Exception):
    """Another file was chosen meanwhile."""


class Unavailable(Exception):
    """A file that is fine but not shown, with the reason."""


def die_with_parent():
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)  # PR_SET_PDEATHSIG


class Job:
    """What a reader may use while it works on one request."""

    def __init__(self, emit=lambda **data: None, limits=None, view=(1000, 700), waiting=lambda: False, watched=None):
        self.emit = emit
        self.limits = dict(LIMITS, **{k: v for k, v in (limits or {}).items() if k in LIMITS})
        self.view = tuple(max(64, min(16384, int(side or 0))) for side in view)
        self.waiting = waiting
        self.watched = watched

    def check(self):
        if self.waiting():
            raise Superseded

    def run(self, command, seconds, limit=1 << 20, late=None):
        """Output of a helper program. It is stopped for a newer request, after `seconds`, and beyond `limit` bytes.

        `late` is (seconds, function): called once when the program takes longer than that.
        """
        self.check()
        started = time.monotonic()
        with tempfile.TemporaryFile() as errors:
            process = subprocess.Popen([str(part) for part in command], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=errors, preexec_fn=die_with_parent)
            output = bytearray()
            try:
                while True:
                    passed = time.monotonic() - started
                    if passed >= seconds:
                        raise Unavailable('This file takes too long to preview.')
                    if late and passed >= late[0]:
                        function, late = late[1], None
                        function()
                        continue
                    wait = min(seconds, late[0] if late else seconds) - passed
                    inputs = [process.stdout] + ([self.watched] if self.watched is not None else [])
                    ready = select.select(inputs, [], [], max(0, wait))[0]
                    if self.waiting():
                        raise Superseded
                    if process.stdout in ready:
                        part = os.read(process.stdout.fileno(), 65536)
                        if not part:
                            break
                        output += part
                        if len(output) > limit:
                            return bytes(output[:limit])
                if process.wait(5):
                    errors.seek(0)
                    raise subprocess.CalledProcessError(process.returncode, command[0], bytes(output), errors.read(4096))
                return bytes(output)
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait()
                process.stdout.close()


def stored(stat, path, *parts):
    """Where the preview of this version of a file is kept, for these settings."""
    key = '\0'.join(map(str, (path, stat.st_mtime_ns, stat.st_size, stat.st_ino, *parts)))
    return CACHE / hashlib.sha256(key.encode('utf-8', 'surrogateescape')).hexdigest()


class Kept:
    """A cache file that appears complete or not at all."""

    def __init__(self, target):
        self.target = target

    def __enter__(self):
        self.target.parent.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(prefix='.new-', suffix=self.target.suffix, dir=self.target.parent)
        os.close(handle)
        self.path = Path(name)
        return self.path

    def __exit__(self, kind, *_):
        try:
            if kind is None:
                self.path.replace(self.target)
        finally:
            self.path.unlink(missing_ok=True)


def recall(target):
    """Whether a kept preview exists. Using it makes it the last to be removed."""
    try:
        os.utime(target)
        return True
    except OSError:
        return False


def trim_cache(folder, limit, keep=()):
    """Remove the longest unused previews until the folder is a fifth below its limit."""
    files = []
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.is_file(follow_symlinks=False):
                    stat = entry.stat(follow_symlinks=False)
                    files.append((stat.st_mtime, stat.st_size, entry.path))
    except FileNotFoundError:
        return 0
    total = sum(size for _, size, _ in files)
    if total <= limit:
        return total
    now = time.time()
    for used, size, path in sorted(files):
        if total <= limit * .8:
            break
        # A file this young may be on its way to the screen, or still be written.
        if path in keep or now - used < 30:
            continue
        Path(path).unlink(missing_ok=True)
        total -= size
    return total


class Requests:
    """Requests from the worker, one JSON object a line. Only the newest counts."""

    def __init__(self, handle):
        self.handle = handle
        self.buffer = b''
        self.lines = collections.deque()
        self.ended = False

    def fill(self, wait):
        while not self.ended and select.select([self.handle], [], [], wait)[0]:
            data = os.read(self.handle, 65536)
            self.ended = not data
            *lines, self.buffer = (self.buffer + data).split(b'\n')
            self.lines.extend(line for line in lines if line.strip())
            wait = 0

    def waiting(self):
        self.fill(0)
        return bool(self.lines) or self.ended

    def newest(self):
        while not self.lines and not self.ended:
            self.fill(None)
        if not self.lines:
            return None
        line = self.lines[-1]
        self.lines.clear()
        return json.loads(line)


def main():
    from readers import inspect, more
    die_with_parent()
    os.nice(5)
    try:  # When memory runs out, a preview is the first thing to give up and the desktop the last.
        Path('/proc/self/oom_score_adj').write_text('900')
    except OSError:
        pass
    requests = Requests(sys.stdin.fileno())

    def send(**message):
        sys.stdout.write(json.dumps(message) + '\n')
        sys.stdout.flush()

    send(type='ready')
    trimmed = 0
    release = ctypes.CDLL(None).malloc_trim
    while (request := requests.newest()) is not None:
        serial = request['serial']
        send(type='started', serial=serial)
        job = Job(lambda **data: send(type='data', serial=serial, data=data), request.get('limits'),
                  (request.get('width'), request.get('height')), requests.waiting, requests.handle)
        ceiling = int(job.limits['memory'] * 1.5) + (1 << 30)
        resource.setrlimit(resource.RLIMIT_AS, (ceiling, resource.getrlimit(resource.RLIMIT_AS)[1]))
        after = None
        try:
            if request['action'] == 'inspect':
                after = inspect(Path(request['path']), int(request.get('page') or 1), job)
            elif request['action'] == 'more':
                job.emit(**more(Path(request['path']), int(request['offset']), job, request.get('left')))
            send(type='done', serial=serial)
            if after:
                after()
            if request['action'] == 'inspect' and time.monotonic() - trimmed > 60:
                trimmed = time.monotonic()
                trim_cache(CACHE, job.limits['disk'])
        except Superseded:
            send(type='done', serial=serial)
        except MemoryError:
            send(type='failed', serial=serial, message='There is not enough memory to preview this file.')
        except Exception as error:
            detail = getattr(error, 'stderr', None)
            send(type='failed', serial=serial, message=(detail.decode(errors='replace').strip().split('\n')[0] if detail else '') or str(error))
        after = None
        release(0)  # A decoded picture can be hundreds of megabytes, which the allocator would keep for the next one.


if __name__ == '__main__':
    main()
