"""Install verified controller photographs into a private per-user cache.

No controller information is required. A refresh requests the same pinned
catalogue on every system, and processes each file independently. Local input
directories are keyed by model ID, as are the resulting WebP images.
"""

import argparse
import fcntl
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).parent
CATALOG = json.loads((HERE / "catalog.json").read_text())
LIMIT = 16 * 1024 * 1024
VERSION = 1
MAGICK = "magick"


def directory():
    base = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "quickintosh" / "controller-photos" / str(VERSION)


def original(key, spec, source):
    if source is not None:
        stream = (source / key).open("rb")
    else:
        if not spec["url"].startswith("https://"):
            raise ValueError("HTTPS required")
        # The catalog pins source JPEG/PNG bytes, before any negotiated WebP transcode.
        request = urllib.request.Request(spec["url"], headers={
            "User-Agent": "Quickintosh/1.0 (Controller photos)", "Accept": "image/png,image/jpeg"
        })
        stream = urllib.request.urlopen(request, timeout=12)
    with stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != spec["sha256"]:
        raise ValueError("unexpected image digest")
    with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP")) as photo:
        if photo.width * photo.height > 16000000:
            raise ValueError("unexpected image size")
        return photo.convert("RGBA")


def cutout(image, mask):
    # Alpha clipping path for two product shots with dark studio backgrounds.
    width, path = mask
    k = 3 * image.width / width
    size = (3 * image.width, 3 * image.height)
    pixels = subprocess.check_output(
        [MAGICK, "-size", f"{size[0]}x{size[1]}", "xc:black", "-fill", "white",
         "-stroke", "none", "-draw", f"scale {k},{k} path '{path}'", "-depth", "8", "gray:-"],
        timeout=20,
    )
    return Image.frombytes("L", size, pixels).resize(image.size, Image.Resampling.LANCZOS)


def white_background(image):
    # Only remove exterior white. Lettering and bright highlights inside the
    # controller must remain opaque even when the desktop is nearly black.
    r, g, b, _ = image.split()
    value = ImageChops.darker(ImageChops.darker(r, g), b)
    alpha = value.point(lambda x: (247 - x) * 4.4).filter(ImageFilter.MedianFilter(3))
    binary = Image.new("L", (image.width + 2, image.height + 2))
    binary.paste(value.point(lambda x: 255 if x < 211 else 0), (1, 1))
    ImageDraw.floodfill(binary, (0, 0), 128)
    interior = binary.crop((1, 1, image.width + 1, image.height + 1))
    solid = interior.point(lambda x: 255 if x == 0 else 0)
    return ImageChops.lighter(alpha, solid)


def process(key, image, spec):
    if "crop" in spec:
        image = image.crop(spec["crop"])
    mode = spec.get("process", "alpha")
    if mode == "white":
        alpha = white_background(image)
        if key == "gamecube":
            alpha.paste(0, (241, 0, 265, 7))
            alpha.paste(0, (0, 104, 2, 122))
    elif mode == "cutout":
        alpha = cutout(image, spec["mask"])
    elif mode == "panel":
        image = image.crop((327, 264, 629, 396))
        alpha = Image.new("L", image.size)
        ImageDraw.Draw(alpha).rounded_rectangle((0, 0, 301, 131), radius=4, fill=255)
    elif mode in ("alpha", "wired"):
        alpha = image.getchannel("A").point(lambda x: (x - 68) * 255 / 187)
        if mode == "wired":
            alpha.paste(0, (1589, 0, 2000, 173))
            alpha.paste(0, (768, 0, 1232, 24))
    else:
        raise ValueError("unknown operation")
    bounds = alpha.point(lambda x: 255 if x >= 130 else 0).getbbox()
    if not bounds:
        raise ValueError(f"empty photograph for {key}")
    image.putalpha(alpha)
    image = image.crop(bounds)
    image.thumbnail((1500, 1400), Image.Resampling.LANCZOS)
    return image


def pair(left, right):
    gap = round(left.height * .43)
    result = Image.new("RGBA", (left.width + right.width + gap, max(left.height, right.height)))
    result.paste(left, (0, 0))
    result.paste(right, (left.width + gap, 0))
    return result


def atomic(file, data):
    with tempfile.NamedTemporaryFile(dir=file.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.replace(tmp.name, file)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def write_photo(output, key, image):
    buf = io.BytesIO()
    image.save(buf, "WEBP", quality=95, method=5)
    data = buf.getvalue()
    atomic(output / (key + ".webp"), data)
    return hashlib.sha256(data).hexdigest()


def current(output):
    try:
        previous = json.loads((output / "index.json").read_text())
        if previous.get("version") != VERSION:
            return {}
        result = {}
        for key, digest in previous["files"].items():
            if key not in CATALOG and key != "joyPair":
                continue
            path = output / (key + ".webp")
            if path.is_file() and path.stat().st_size <= LIMIT and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
                result[key] = digest
        return result
    except (ValueError, KeyError, AttributeError, OSError):
        return {}


def install(output, source=None, refresh=False):
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (output / "prepare.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        files = current(output)
        failures = []
        for key, spec in CATALOG.items():
            if not refresh and key in files:
                continue
            try:
                image = process(key, original(key, spec, source), spec)
                files[key] = write_photo(output, key, image)
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                print(key, error, file=sys.stderr)
                failures.append(key)
        if "joyLeft" in files and "joyRight" in files and (refresh or "joyPair" not in files):
            with Image.open(output / "joyLeft.webp") as left, Image.open(output / "joyRight.webp") as right:
                files["joyPair"] = write_photo(output, "joyPair", pair(left, right))
        index = dict(version=VERSION, files=files)
        atomic(output / "index.json", json.dumps(index, sort_keys=True).encode())
        return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=directory())
    parser.add_argument("--source", type=Path, help="Offline directory containing the pinned originals by model ID")
    parser.add_argument("--refresh", action="store_true", help="Rebuild existing images, too")
    args = parser.parse_args()
    sys.exit(int(bool(install(args.destination, args.source, args.refresh))))
