"""Check a custom logo and store a full-size copy; prints one JSON answer."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageOps

SIZE = 512
RSVG = "@@librsvg@@/bin/rsvg-convert"
# The pixel size is checked before any pixel is decoded.
Image.MAX_IMAGE_PIXELS = None


class TooLarge(Exception):
    pass


def read(path):
    if path.suffix.lower() == ".svg":
        # Vector drawings have no pixel size to reject: draw them at the limit.
        drawn = subprocess.run([RSVG, "-a", "-w", str(SIZE), "-h", str(SIZE), str(path)],
                               capture_output=True, check=True, timeout=10).stdout
        return Image.open(io.BytesIO(drawn)).convert("RGBA")
    with Image.open(path, formats=("PNG", "WEBP", "JPEG")) as image:
        if max(image.size) > SIZE:
            raise TooLarge(*image.size)
        return ImageOps.exif_transpose(image).convert("RGBA")


def fit(image):
    """Enlarge to the full square without changing the proportions."""
    if image.size == (SIZE, SIZE):
        return image
    scale = SIZE / max(image.size)
    size = tuple(max(1, round(side * scale)) for side in image.size)
    canvas = Image.new("RGBA", (SIZE, SIZE))
    canvas.paste(image.resize(size, Image.Resampling.LANCZOS),
                 ((SIZE - size[0]) // 2, (SIZE - size[1]) // 2))
    return canvas


def store(path):
    image = read(path)
    data = io.BytesIO()
    fit(image).save(data, "PNG")
    folder = Path(os.environ["HOME"]) / ".config/quickintosh/logo"
    folder.mkdir(parents=True, exist_ok=True)
    # A new name per picture keeps the image cache from showing the previous one.
    target = folder / (hashlib.sha256(data.getvalue()).hexdigest()[:16] + ".png")
    partial = target.with_suffix(f".{os.getpid()}.tmp")
    partial.write_bytes(data.getvalue())
    partial.replace(target)
    return {"ok": True, "path": str(target), "enlarged": max(image.size) < SIZE,
            "transparent": image.getchannel("A").getextrema()[0] < 250}


def main(path):
    try:
        return store(path)
    except TooLarge as error:
        width, height = error.args
        return {"ok": False, "error": "too-large", "width": width, "height": height, "limit": SIZE}
    except (OSError, SyntaxError, ValueError, subprocess.SubprocessError):
        return {"ok": False, "error": "unreadable"}


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]))))
