"""Private rolling buffer and local, verified QuickGaming video exports."""
from __future__ import annotations

import base64
import collections
import datetime
import fcntl
import json
import math
import os
from pathlib import Path
import stat
import re
import secrets
import shutil
import subprocess
import tempfile

PERIODS = range(5, 901)
RESERVE = 128 * 1024**2
SEGMENT = 2
BASE_NAME = re.compile(r"^QG-\d{8}-\d{6}-[a-f0-9]{10}-(.+)\.mp4$")
PART = re.compile(r"^run[0-9]+-[0-9]{7}\.ts$")


class CaptureError(Exception):
    pass


def folder_id(path):
    info = path.stat(follow_symlinks=False)
    return f"{info.st_dev}:{info.st_ino}"


def folder():
    """Never recreate a chosen folder if a mount disappears or is replaced."""
    raw = os.getenv("QUICKINTOSH_CLIP_DIRECTORY", "")
    if raw:
        dest = Path(raw)
        key = os.getenv("QUICKINTOSH_CLIP_FOLDER_ID", "")
        try:
            if (len(raw) > 4096 or not dest.is_absolute() or ".." in dest.parts
                    or any(ord(c) < 32 for c in raw) or dest.is_symlink()
                    or not dest.is_dir() or not os.access(dest, os.R_OK | os.W_OK | os.X_OK)
                    or (key and key != folder_id(dest))):
                raise CaptureError("destination")
        except OSError as exc:
            raise CaptureError("destination") from exc
        return dest
    # Use the configured Videos directory without evaluating shell code.
    path = Path.home() / "Videos"
    if shutil.which("xdg-user-dir"):
        try:
            answer = subprocess.check_output(["xdg-user-dir", "VIDEOS"], text=True,
                                             stderr=subprocess.DEVNULL, timeout=2).strip()
            if Path(answer).is_absolute() and Path(answer) != Path.home():
                path = Path(answer)
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    dest = path / "QuickGaming"
    if dest.is_symlink() or (dest.exists() and not dest.is_dir()):
        raise CaptureError("destination")
    return dest


def require_space(path, extra=0):
    if shutil.disk_usage(path).free < RESERVE + extra:
        raise CaptureError("space")


def name(title):
    text = "".join(c if (c.isalnum() or c in " -_") else " " for c in title)
    return " ".join(text.split())[:45].strip() or "QuickGaming"


def inspect_video(path):
    try:
        raw = subprocess.check_output(
            ["ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", ("mpegts" if str(path).endswith(".ts") else "mov"), "-select_streams", "v:0", "-show_entries",
             "stream=codec_name,width,height:format=duration", "-of", "json", str(path)],
            stderr=subprocess.DEVNULL, timeout=15)
        info = json.loads(raw)
        stream = info["streams"][0]
        seconds = float(info["format"]["duration"])
        if (stream["codec_name"] == "h264" and stream["width"] > 0 and stream["height"] > 0
                and math.isfinite(seconds) and seconds > 0):
            return {"seconds":round(seconds, 3), "height":int(stream["height"]), "width":int(stream["width"])}
    except (KeyError, IndexError, ValueError, OverflowError, TypeError, OSError, subprocess.SubprocessError):
        pass
    raise CaptureError("video")


def probe(path):
    return inspect_video(path)["seconds"]


class Timeline:
    """Replay and explicit recording share bytes, never deletion ownership."""

    def __init__(self):
        self.replay = collections.deque()
        self.record = []
        self.kept = set()
        self.buffered = 0.0
        self.recorded = 0.0

    def append(self, path, duration, limit, recording):
        if recording:
            self.record.append((path, duration))
            self.kept.add(path)
            self.recorded += duration
        if limit:
            self.replay.append((path, duration))
            self.buffered += duration
        elif not recording:
            path.unlink(missing_ok=True)
        self.trim(limit)

    def trim(self, limit):
        while self.replay and (not limit or self.buffered - self.replay[0][1] >= limit):
            path, duration = self.replay.popleft()
            self.buffered -= duration
            if path not in self.kept:
                path.unlink(missing_ok=True)
        if not self.replay:
            self.buffered = 0.0

    def clear_record(self):
        for path in self.kept.difference(row[0] for row in self.replay):
            path.unlink(missing_ok=True)
        self.record.clear()
        self.kept.clear()
        self.recorded = 0.0


def export(parts, dest, title, limit=0):
    if not parts:
        raise CaptureError("empty")
    path = parts[0][0].parent
    if not all(p.parent == path and PART.fullmatch(p.name) and not p.is_symlink() for p, _ in parts):
        raise CaptureError("video")
    if os.getenv("QUICKINTOSH_CLIP_DIRECTORY"):
        if folder() != dest:
            raise CaptureError("destination")
    else:
        dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    require_space(dest, sum(p.stat().st_size for p, _ in parts))
    total = sum(duration for _, duration in parts)
    offset = max(0, total - limit) if limit else 0
    now = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    output = dest / f"QG-{now}-{secrets.token_hex(5)}-{name(title)}.mp4"
    # All part names are generated by us in a private directory. Keep the
    # first GOP decodable, even for a trim in the middle of a segment.
    listing = path / "segments.ffconcat"
    listing.write_text("ffconcat version 1.0\n" + "".join(f"file {p.name}\n" for p, _ in parts))
    with tempfile.NamedTemporaryFile(dir=dest, prefix=".writing-", suffix=".mp4") as staging:
        args = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "1",
                "-i", str(listing), "-map", "0:v:0", "-map", "0:a:0?", "-c", "copy",
                "-output_ts_offset", f"{-offset:.6f}", "-avoid_negative_ts", "disabled",
                "-use_editlist", "1", "-movflags", "+faststart", staging.name]
        try:
            subprocess.run(args, check=True, timeout=max(45, total / 2),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:
            raise CaptureError("save") from exc
        details = inspect_video(staging.name)
        length = details["seconds"]
        if length + max(.4, total * .03) < total - offset or (limit and length > limit + .55):
            raise CaptureError("video")
        os.fsync(staging.fileno())
        # Link instead of replace so a collision can never overwrite a clip.
        os.link(staging.name, output)
    return register(output, details)


def register(output, details):
    """A title or thumbnail failure must never invalidate the completed MP4."""
    fields = dict(details)
    thumb = output.with_suffix(".jpg")
    dest = output.parent
    try:
        with tempfile.NamedTemporaryFile(dir=dest, prefix=".thumbnail-", suffix=".jpg") as temp:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "1", "-i", str(output),
                            "-vf", "scale='min(iw,1280)':-2", "-frames:v", "1", "-q:v", "4", temp.name],
                           timeout=5, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if os.stat(temp.name).st_size:
                os.link(temp.name, thumb)
                fields["previewRevision"] = revision(thumb.lstat())
    except (OSError, subprocess.SubprocessError):
        pass  # A missing thumbnail does not invalidate a verified video.
    try:
        annotate(output, fields)
    except (OSError, ValueError, CaptureError):
        pass
    row = clip_info(output)
    row.update(details)
    return row


def revision(info):
    return f"{info.st_dev}:{info.st_ino}:{info.st_size}:{info.st_mtime_ns}"


def annotation(path):
    return path.with_name("." + path.name + ".json")


def annotate(path, fields):
    side = annotation(path)
    payload = dict(fields, revision=revision(path.stat(follow_symlinks=False)))
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".metadata-", mode="w", delete=False) as temp:
        try:
            json.dump(payload, temp, allow_nan=False)
            temp.flush()
            os.fsync(temp.fileno())
            if side.exists() or side.is_symlink():
                details = side.lstat()
                if (not stat.S_ISREG(details.st_mode) or details.st_uid != os.getuid()
                        or details.st_size > 4096):
                    raise CaptureError("save")
                try:
                    previous = json.loads(side.read_text())
                except (ValueError, RecursionError) as exc:
                    raise CaptureError("save") from exc
                if not isinstance(previous, dict) or previous.get("revision") != payload["revision"]:
                    raise CaptureError("save")
            os.replace(temp.name, side)
        finally:
            Path(temp.name).unlink(missing_ok=True)


def attached_metadata(path, version):
    """Only files positively linked to this exact version may follow it to Trash."""
    try:
        side = annotation(path)
        info = side.lstat()
        if stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_size <= 4096:
            fields = json.loads(side.read_text())
            if isinstance(fields, dict) and fields.get("revision") == version:
                return fields
    except (OSError, ValueError, RecursionError):
        pass
    return {}


def clip_info(path):
    match = BASE_NAME.fullmatch(path.name)
    info = path.lstat()
    if not match or not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or not info.st_size:
        raise CaptureError("video")
    thumb = path.with_suffix(".jpg")
    preview = thumb.as_uri() if thumb.is_file() and not thumb.is_symlink() else ""
    row = {"key":path.name, "revision":revision(info), "uri":path.as_uri(), "preview":preview,
           "title":match[1], "game":match[1], "time":int(info.st_mtime), "bytes":info.st_size}
    data = attached_metadata(path, row["revision"])
    label = data.get("label")
    if isinstance(label, str) and label.strip():
        row["title"] = " ".join(label.split())[:72]
    if data.get("favorite") is True:
        row["favorite"] = True
    for key in ("height", "width", "seconds"):
        value = data.get(key)
        if type(value) in (float, int) and 0 < value <= 10**8:
            row[key] = value
    return row


def gallery(dest):
    if not dest.is_dir() or dest.is_symlink():
        return []
    rows = []
    for path in sorted(dest.glob("QG-*.mp4"), reverse=True):
        try:
            rows.append(clip_info(path))
        except (OSError, CaptureError):
            continue
        if len(rows) == 250:
            break
    return sorted(rows, key=lambda item:item["time"], reverse=True)


def checked_clip(dest, data):
    key = data.get("key")
    if (not isinstance(key, str) or len(key) > 255 or not BASE_NAME.fullmatch(key)
            or Path(key).name != key or "\x00" in key or dest.is_symlink()):
        raise CaptureError("video")
    path = dest / key
    row = clip_info(path)
    if row["revision"] != data.get("revision"):
        raise CaptureError("stale")
    return path, row


def copy_clip(path, data):
    """Copy to a directory the player explicitly chose, never replacing a file."""
    raw = data.get("directory")
    if not isinstance(raw, str) or not raw or len(raw) > 4096:
        raise CaptureError("destination")
    dest = Path(raw)
    if not dest.is_absolute() or not dest.is_dir() or dest.is_symlink():
        raise CaptureError("destination")
    target = dest / path.name
    if target.exists() or target.is_symlink():
        raise CaptureError("exists")
    with path.open("rb") as source:
        before = os.fstat(source.fileno())
        if revision(before) != data["revision"]:
            raise CaptureError("stale")
        require_space(dest, before.st_size)
        # O_EXCL also works on removable media without hard-link support.
        with target.open("xb") as output:
            try:
                shutil.copyfileobj(source, output, length=1024*1024)
                output.flush()
                os.fsync(output.fileno())
                if output.tell() != before.st_size or revision(os.fstat(source.fileno())) != data["revision"]:
                    raise CaptureError("stale")
            except BaseException:
                if target.exists() and os.path.samestat(target.lstat(), os.fstat(output.fileno())):
                    target.unlink()
                raise
    return target


def trim_clip(path, row, data):
    """Frame-accurate cut into a new file. Never open the source for writing."""
    start, end = data.get("start"), data.get("end")
    length = probe(path)
    if (type(start) is not int or type(end) is not int or not 0 <= start < end <= round(length*1000)
            or end - start < 500):
        raise CaptureError("range")
    duration = (end - start)/1000
    dest = path.parent
    require_space(dest, int(row["bytes"] * duration / length))
    now = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    output = dest / f"QG-{now}-{secrets.token_hex(5)}-{name(row['game'])}.mp4"
    with tempfile.NamedTemporaryFile(dir=dest, prefix=".cut-", suffix=".mp4") as staging:
        args = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "2", "-ss", f"{start/1000:.3f}",
                "-protocol_whitelist", "file", "-f", "mov", "-i", str(path), "-t", f"{duration:.3f}",
                "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1", "-c:v", "libx264",
                "-preset", "veryfast", "-crf", "19", "-threads", "2", "-c:a", "aac",
                "-movflags", "+faststart", staging.name]
        try:
            subprocess.run(args, check=True, timeout=max(60, duration * 6),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:
            raise CaptureError("save") from exc
        details = inspect_video(staging.name)
        if abs(details["seconds"] - duration) > .25:
            raise CaptureError("video")
        if revision(path.lstat()) != row["revision"]:
            raise CaptureError("stale")
        os.fsync(staging.fileno())
        os.link(staging.name, output)
    return register(output, details)


def timeline_image(dest, data):
    """Ten bounded seeks, even on a long recording. No full-length decode."""
    path, row = checked_clip(dest, data)
    length = probe(path)
    spans = 10
    samples = bytearray()
    # Skip frames between samples without decoding every second of gameplay.
    for i in range(spans):
        points = min(length * i / spans, max(0, length-.10))
        raw = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-ss", f"{points:.4f}",
            "-protocol_whitelist", "file", "-f", "mov", "-i", str(path), "-an", "-vf",
            "scale=160:90", "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"],
            stderr=subprocess.DEVNULL, timeout=6)
        if len(raw) != 160*90*3:
            raise CaptureError("video")
        samples.extend(raw)
    if revision(path.lstat()) != data["revision"]:
        raise CaptureError("stale")
    # Return a single compressed strip over the existing private pipe. No
    # extra file to keep stale after closing the editor or trashing a clip.
    jpeg = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-f", "rawvideo",
        "-video_size", "160x90", "-pixel_format", "rgb24", "-i", "pipe:0",
        "-vf", "tile=10x1", "-frames:v", "1", "-threads", "1", "-q:v", "3",
        "-f", "image2pipe", "-c:v", "mjpeg", "pipe:1"], input=samples, timeout=8,
        stderr=subprocess.DEVNULL)
    if not jpeg.startswith(b"\xff\xd8") or len(jpeg) > 512*1024:
        raise CaptureError("video")
    return {"key":row["key"], "preview":"data:image/jpeg;base64," + base64.b64encode(jpeg).decode("ascii")}


def edit_clip(dest, data):
    if not isinstance(data, dict):
        raise CaptureError("config")
    path, row = checked_clip(dest, data)
    action = data.get("action")
    if action == "copy":
        return {"exported":str(copy_clip(path, data))}
    if action == "trash":
        if data.get("confirmed") is not True:
            raise CaptureError("config")
        # No unlink fallback. A filesystem without Trash must keep the clip.
        try:
            subprocess.run(["@gio@", "trash", str(path)], check=True, timeout=20,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:
            raise CaptureError("trash") from exc
        # A jpg with a matching basename may belong to the player. Only move
        # a thumbnail whose device, inode, size and timestamp we registered.
        fields = attached_metadata(path, row["revision"])
        cleanup = []
        if fields:
            thumb = path.with_suffix(".jpg")
            try:
                info = thumb.lstat()
                if (stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
                        and revision(info) == fields.get("previewRevision")):
                    cleanup.append(thumb)
            except OSError:
                pass
            cleanup.append(annotation(path))
        if cleanup:
            try:
                subprocess.run(["@gio@", "trash", *map(str, cleanup)], check=True, timeout=20,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError):
                return {"removed":row["key"], "warning":"sidecars"}
        return {"removed":row["key"]}
    if action == "trim":
        return {"saved":trim_clip(path, row, data)}
    fields = {k:row[k] for k in ("height","width","seconds","favorite") if k in row}
    marker = attached_metadata(path, row["revision"]).get("previewRevision")
    if isinstance(marker, str):
        fields["previewRevision"] = marker
    fields["label"] = row["title"]
    if action == "rename":
        label = data.get("label")
        if not isinstance(label, str) or len(label) > 72 or not label.strip():
            raise CaptureError("config")
        fields["label"] = " ".join(label.split())
    elif action == "favorite" and type(data.get("favorite")) is bool:
        fields["favorite"] = data["favorite"]
    elif action == "inspect":
        fields.update(inspect_video(path))
    else:
        raise CaptureError("config")
    if revision(path.lstat()) != data["revision"]:
        raise CaptureError("stale")
    annotate(path, fields)
    return {"updated":row["key"]}


# A manual recording is a user document. Retain its completed segments by
# hard link while encoding, so even a failed export can be resumed without
# saving a second copy of the media. Replay-only segments are never linked.
DRAFT = re.compile("record-[a-f0-9]{32}")
DRAFT_PART = re.compile("run0-[0-9]{7}\\.ts$")


class Draft:
    def __init__(self, directory, lock, title):
        self.directory = directory
        self.lock = lock
        self.title = title
        self.count = 0

    @classmethod
    def create(cls, cache, title):
        directory = cache / ("record-" + secrets.token_hex(16))
        directory.mkdir(mode=0o700)
        try:
            lock = os.open(directory/"title", os.O_CREAT|os.O_EXCL|os.O_RDWR|os.O_NOFOLLOW, 0o600)
            try:
                fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
                os.write(lock, name(title).encode())
                os.fsync(lock)
                return cls(directory,lock,name(title))
            except BaseException:
                os.close(lock)
                raise
        except BaseException:
            (directory/"title").unlink(missing_ok=True)
            directory.rmdir()
            raise

    @classmethod
    def open(cls, cache, key):
        if not DRAFT.fullmatch(key):
            raise CaptureError("video")
        directory = cache / key
        if (directory.is_symlink() or not directory.is_dir() or directory.stat().st_uid != os.getuid()
                or not (directory/"title").is_file()):
            raise CaptureError("video")
        lock = os.open(directory/"title",os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            title = name(os.read(lock,512).decode())
            return cls(directory,lock,title)
        except BaseException:
            os.close(lock)
            raise

    def append(self,path,duration):
        # The buffer and draft are siblings on the same filesystem.
        if not PART.fullmatch(path.name) or path.is_symlink() or not path.is_file():
            raise CaptureError("video")
        os.link(path,self.directory/f"run0-{self.count:07d}.ts",follow_symlinks=False)
        with (self.directory/"times").open("a",encoding="ascii") as times:
            times.write(f"{duration:.6f} {path.stat().st_size}\n")
        self.count += 1

    def parts(self):
        parts = []
        for path in self.directory.iterdir():
            if path.name in ("title","times"):
                continue
            if not DRAFT_PART.fullmatch(path.name) or path.is_symlink() or not path.is_file():
                raise CaptureError("video")
            parts.append(path)
        return sorted(parts)

    def close(self):
        if self.lock is not None:
            os.close(self.lock)
            self.lock = None

    def remove(self):
        try:
            for path in self.parts():
                path.unlink()
            (self.directory/"times").unlink(missing_ok=True)
            (self.directory/"title").unlink()
            self.directory.rmdir()
        finally:
            self.close()


def drafts(cache):
    rows = []
    for directory in sorted(cache.glob("record-*")):
        try:
            item = Draft.open(cache,directory.name)
            try:
                parts = item.parts()
                if parts:
                    rows.append({"draft":directory.name,"title":item.title,"time":int(directory.stat().st_mtime),
                                 "bytes":sum(path.stat().st_size for path in parts)})
            finally:
                item.close()
        except (OSError,ValueError,CaptureError):
            continue
    return sorted(rows,key=lambda r:r["time"],reverse=True)


def complete_draft(cache,dest,key,discard=False):
    item = Draft.open(cache,key)
    try:
        if discard:
            item.remove()
            return {}
        paths = item.parts()
        if not paths:
            raise CaptureError("empty")
        # Use a private working directory so a stale concat file or a link
        # cannot influence the export operation.
        with tempfile.TemporaryDirectory(dir=cache,prefix="recover-") as temp:
            parts = []
            times = item.directory/"times"
            timing = []
            if times.is_file() and not times.is_symlink() and times.stat().st_size<=8*1024**2:
                timing=times.read_text(encoding="ascii").splitlines()
            for i,path in enumerate(paths):
                part = Path(temp)/path.name
                os.link(path,part,follow_symlinks=False)
                if part.is_symlink():
                    raise CaptureError("video")
                if path.name!=f"run0-{i:07d}.ts":
                    raise CaptureError("video")
                seconds = 0
                if i<len(timing):
                    values=timing[i].split()
                    if len(values)==2 and values[1].isdigit():
                        if int(values[1])!=part.stat().st_size:raise CaptureError("video")
                        seconds=float(values[0])
                if not 0<seconds<=SEGMENT+10:seconds=probe(part)
                parts.append((part,seconds))
            if len(timing)>len(paths):raise CaptureError("video")
            row = export(parts,dest,item.title)
        item.remove()
        return row
    finally:
        item.close()
