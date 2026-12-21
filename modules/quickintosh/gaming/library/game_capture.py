"""One on-demand recorder for a single QuickGaming game and output.

Only the owner shell can send commands on the private stdin pipe. Nothing
runs at login. The buffer and any encoder are torn down on disconnect.
"""
import ctypes
import json
import os
from pathlib import Path
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from video_store import timeline_image, edit_clip, Draft, complete_draft, drafts, CaptureError, PERIODS, SEGMENT, Timeline, export, folder, folder_id, gallery, probe, require_space

MONITOR = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.:+-]{0,149}")
ERRORS = (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, CaptureError)


def output(**event):
    print(json.dumps(event), flush=True)


def codec_options(height, fps):
    if height not in (720, 1080, 1440, 2160) or fps not in (30, 60):
        raise CaptureError("config")
    return ["-r", str(fps), "-c", "libx264", "-b", "0", "-p", "threads=2",
            "-p", "preset=ultrafast", "-p", "crf=21", "-p", "g=" + str(fps),
            "-p", "sc_threshold=0", "-p", "tune=zerolatency", "-F",
            f"scale=-2:'trunc(min({height},ih)/2)*2':flags=fast_bilinear", "-x", "yuv420p"]


def audio_source():
    try:
        sink = subprocess.check_output(["pactl", "get-default-sink"], text=True,
                                       stderr=subprocess.DEVNULL, timeout=2).strip()
        sources = subprocess.check_output(["pactl", "list", "short", "sources"], text=True,
                                          stderr=subprocess.DEVNULL, timeout=2).splitlines()
        if re.fullmatch(r"[a-zA-Z0-9.:_-]{1,255}", sink):
            for source in sources:
                if len(source.split()) > 1 and source.split()[1] == sink + ".monitor":
                    return sink + ".monitor"
    except ERRORS:
        pass
    # Never substitute the default input (often the microphone).
    raise CaptureError("audio")


def die_with_worker(parent):
    # This child is started by a single-threaded worker. On a shell or
    # worker crash, the screen recorder must not outlive its owner.
    libc = ctypes.CDLL(None)
    if libc.prctl(1, signal.SIGKILL, 0, 0, 0) != 0 or os.getppid() != parent:
        os._exit(1)


class Recorder:
    def __init__(self, directory, target, monitor, title, emit=output, *, cache=None):
        if not MONITOR.fullmatch(monitor) or len(title) > 512:
            raise CaptureError("config")
        self.directory, self.target = directory, target
        self.display, self.title = monitor, title
        self.emit = emit
        self.frames = Timeline()
        self.cache = cache or directory
        self.draft = None
        self.child = None
        self.limit = 0
        self.height, self.rate, self.audio = 1080, 30, False
        self.audio_device = ""
        self.timer = False
        self.last_second = -1
        self.record = "off"
        self.run = 0
        self.started = 0.0
        self.number = 0
        self.failed = False
        self.armed = False
        self.done = False
        self.prefix = ""

    def part(self, index):
        return self.directory / f"{self.prefix}{index:07d}.ts"

    def configure(self, data):
        limit, height, fps = data.get("seconds", 0), data.get("height", 1080), data.get("fps", 30)
        audio = data.get("audio", False)
        if (any(type(value) is not int for value in (limit, height, fps)) or
                (limit != 0 and limit not in PERIODS) or not isinstance(audio, bool)):
            raise CaptureError("config")
        codec_options(height, fps)
        self.timer = data.get("timer") is True
        if (self.height, self.rate, self.audio) != (height, fps, audio):
            if self.record != "off":
                raise CaptureError("busy")
            self.frames.trim(0)
            self.audio_device = ""
        self.limit, self.height, self.rate, self.audio = limit, height, fps, audio
        self.frames.trim(limit)
        self.failed = False

    def start(self):
        if self.child or self.failed or not (self.limit or self.record == "active"):
            return
        if not all(shutil.which(tool) for tool in ("wf-recorder", "ffmpeg", "ffprobe")):
            raise CaptureError("missing")
        require_space(self.directory)
        self.run += 1
        self.prefix = f"run{self.run}-"
        self.number = 0
        args = ["wf-recorder", "-o", self.display, "-D", "-y", *codec_options(self.height, self.rate)]
        if os.getenv("WLR_BACKENDS") == "headless":
            args.append("--no-dmabuf")
        if self.audio:
            if not self.audio_device:
                self.audio_device = audio_source()
            args.extend(["--audio=" + self.audio_device, "-C", "aac"])
        args.extend(["-m", "segment", "-f", self.prefix + "%07d.ts"])
        parent = os.getpid()
        self.child = subprocess.Popen(args, cwd=self.directory, stdin=subprocess.DEVNULL,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                      preexec_fn=lambda: die_with_worker(parent))
        self.last_second = -1
        self.started = time.monotonic()
        self.armed = False

    def harvest(self, final=False):
        # segment writes a new, independently decodable transport stream
        # every 2 s. The final, shorter segment is measured on pause.
        while self.part(self.number + 1).exists() or (final and self.part(self.number).exists()):
            path = self.part(self.number)
            self.number += 1
            if not path.exists() or path.stat().st_size == 0:
                path.unlink(missing_ok=True)
                continue
            duration = probe(path) if final and not self.part(self.number).exists() else SEGMENT
            self.frames.append(path, duration, self.limit, self.record == "active")
            if self.record == "active" and self.draft:
                self.draft.append(path,duration)

    def hold(self):
        if not self.child:
            return
        child, self.child = self.child, None
        self.armed = False
        if child.poll() is None:
            child.send_signal(signal.SIGINT)
        try:
            child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
        (self.directory / (self.prefix + "%07d.ts")).unlink(missing_ok=True)
        self.harvest(True)

    def tick(self):
        if not self.child:
            return
        if self.child.poll() is not None:
            raise CaptureError("video")
        require_space(self.directory)
        self.harvest()
        elapsed = time.monotonic() - self.started
        if not self.armed and (self.number or self.part(0).is_file()):
            self.armed = True
            self.emit(started=True)
        elif not self.armed and elapsed > 6:
            raise CaptureError("video")
        if self.timer and self.armed and self.record == "active" and int(elapsed) != self.last_second:
            self.last_second = int(elapsed)
            self.emit(elapsed=self.last_second)
        if self.audio and not self.number and elapsed > 9:
            raise CaptureError("audio")

    def status(self, op="", **extra):
        self.emit(op=op, record=self.record, active=bool(self.child), seconds=self.limit,
                  recorded=round(self.frames.recorded, 2), buffered=round(min(self.frames.buffered, self.limit), 2),
                  **extra)

    def recover(self, error, op):
        try:
            self.hold()
        except ERRORS:
            pass
        if self.record == "active":
            self.record = "paused"
        self.failed = True
        reason = str(error) if isinstance(error, CaptureError) else "save" if op in ("stop", "clip") else "video"
        self.status(op, error=reason)

    def release(self,discard=False):
        if not self.draft:
            return
        draft,self.draft=self.draft,None
        if discard or not draft.count and not draft.parts():
            draft.remove()
        else:
            draft.close()

    def save(self, manual):
        parts = self.frames.record if manual else list(self.frames.replay)
        row = export(parts, self.target, self.title, 0 if manual else self.limit)
        if manual:
            self.release(discard=True)
            self.frames.clear_record()
            self.record = "off"
        self.emit(saved=row, kind="record" if manual else "clip")

    def command(self, data):
        op = data.get("op")
        if op == "quit":self.done=True
        if op == "run":
            self.timer = data.get("timer", self.timer) is True
            self.start()
        else:
            self.hold()
            if op == "setup":
                self.configure(data)
            elif op == "hold":
                pass
            elif op == "start" and self.record == "off":
                self.draft = Draft.create(self.cache,self.title)
                self.record = "active"
                self.failed = False
            elif op == "pause" and self.record == "active":
                self.record = "paused"
            elif op == "resume" and self.record == "paused":
                self.record = "active"
                self.failed = False
            elif op == "stop" and self.record != "off":
                self.save(True)
                self.failed = False
            elif op == "discard" and self.record != "off":
                self.release(discard=True)
                self.frames.clear_record()
                self.record = "off"
                self.failed = False
            elif op == "clip" and self.limit:
                self.save(False)
            elif op == "quit":
                self.frames.trim(0)
                if self.record != "off" and self.frames.record:
                    self.save(True)
            else:
                raise CaptureError("config")
        self.status(op)

    def serve(self, fd):
        pending = b""
        try:
            while not self.done:
                ready, _, _ = select.select([fd], [], [], .55 if self.child else None)
                if ready:
                    raw = os.read(fd, 8192)
                    if not raw:
                        break
                    pending += raw
                    while b"\n" in pending and not self.done:
                        line, pending = pending.split(b"\n", 1)
                        data = json.loads(line)
                        if not isinstance(data, dict) or not isinstance(data.get("op"), str):
                            raise ValueError("Invalid request")
                        try:
                            self.command(data)
                        except ERRORS as error:
                            self.recover(error, data["op"])
                    if len(pending) > 8192:
                        raise ValueError("Oversized message")
                elif self.child:
                    try:
                        self.tick()
                    except ERRORS as error:
                        self.recover(error, "run")
        finally:
            try:self.hold()
            finally:self.release()


def main(args):
    os.umask(0o077)
    cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home()/".cache") / "quickintosh" / "game-capture"
    if not cache.is_absolute():raise CaptureError("config")
    cache.mkdir(parents=True, mode=0o700, exist_ok=True)
    if cache.is_symlink() or cache.stat().st_uid!=os.getuid():raise CaptureError("config")
    cache.chmod(0o700)
    if args == ["timeline"]:
        output(**timeline_image(folder(), json.loads(sys.stdin.buffer.readline(32769))))
        return
    if args in (["gallery"], ["edit"]) or len(args)==2 and args[0] in ("recover","discard"):
        response = {}
        try:
            target = folder()
        except CaptureError as error:
            output(error=str(error), drafts=drafts(cache))
            return
        if os.getenv("QUICKINTOSH_CLIP_DIRECTORY"):
            response["folderId"] = folder_id(target)
        try:
            if args == ["edit"]:
                response = edit_clip(target, json.loads(sys.stdin.buffer.readline(32769)))
            elif len(args)==2:
                row = complete_draft(cache,target,args[1],discard=args[0]=="discard")
                if row:
                    response["saved"] = row
        except ERRORS as error:
            response["error"] = str(error) if isinstance(error,CaptureError) else "save"
        base = target
        while not base.exists() and base != base.parent:
            base = base.parent
        try:
            response["free"] = shutil.disk_usage(base).free
        except OSError:
            pass
        output(clips=gallery(target),location=str(target),drafts=drafts(cache),**response)
        return
    if len(args) != 2:
        raise CaptureError("config")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        target = folder()
    except CaptureError as error:
        output(op="setup", error=str(error), seconds=0, record="off", active=False, recorded=0, buffered=0)
        return
    with tempfile.TemporaryDirectory(prefix="buffer-", dir=cache) as temp:
        Recorder(Path(temp), target, *args, cache=cache).serve(sys.stdin.fileno())


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (RecursionError, *ERRORS):
        sys.exit(1)
