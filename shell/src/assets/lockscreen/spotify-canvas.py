#!/usr/bin/env python3
"""Print a local path for silent Canvas artwork, or leave the cover visible."""
import os
from pathlib import Path
import re
import sys
import time

IDENTIFIER = re.compile(r"(?:^|spotify:track:|track/)([A-Za-z0-9]{22})(?![A-Za-z0-9])")
RETRY_SECONDS = 7 * 24 * 60 * 60


def identify(value):
    match = IDENTIFIER.search(value.strip())
    if match:
        return match[1]

    import subprocess

    def metadata(*args):
        try:
            result = subprocess.run(["playerctl", *args], timeout=3, capture_output=True, text=True)
            return result.stdout if result.returncode == 0 else ""
        except (OSError, subprocess.TimeoutExpired):
            return ""

    for name in metadata("-l").splitlines():
        if "spotify" in name.casefold():
            match = IDENTIFIER.search(metadata("-p", name, "metadata", "xesam:url"))
            if match:
                return match[1]
    return None


def artwork(track, directory):
    """Resolve a positive cache entry before loading any network libraries."""
    path = directory / (track + ".mp4")
    if path.is_file() and path.stat().st_size > 1000:
        return path
    negative = path.with_suffix(".none")
    if negative.is_file() and time.time() < negative.stat().st_mtime + RETRY_SECONDS:
        return None

    from http.client import HTTPException
    from urllib.request import Request, urlopen

    directory.mkdir(parents=True, exist_ok=True)
    try:
        address = visual_address(track)
        if address:
            with urlopen(Request(address, headers={"User-Agent": BROWSER}), timeout=15) as response:
                data = response.read()
            return publish(path, data)
    except HTTPException as error:
        raise OSError("Incomplete HTTP response") from error
    negative.touch()
    return None


def publish(path, data):
    import tempfile

    if len(data) <= 1000:
        return None
    # Multiple screens can request the same artwork concurrently.
    output = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    staged = Path(output.name)
    try:
        with output:
            output.write(data)
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)
    return path


BROWSER = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
SESSION = "https://open.spotify.com/get_access_token?reason=transport&productType=web_player"
VISUALS = "https://spclient.wg.spotify.com/canvaz-cache/v0/canvases"


def visual_address(track):
    from urllib.request import Request, urlopen
    import json

    headers = {"Accept": "application/json", "App-Platform": "WebPlayer", "User-Agent": BROWSER}
    session = os.getenv("SP_DC", "").strip()
    if not session:
        try:
            session = (Path.home() / ".config/maclock/sp_dc").read_text().strip()
        except OSError:
            pass
    if session:
        headers["Cookie"] = "sp_dc=" + session
    with urlopen(Request(SESSION, headers=headers), timeout=8) as response:
        payload = json.load(response)
        token = payload.get("accessToken") if isinstance(payload, dict) else None
    if not isinstance(token, str) or not token:
        raise ValueError("Missing session")

    # A validated ID is always 22 ASCII bytes. The nested protobuf strings
    # are therefore exactly 36 and 38 bytes, both single-byte lengths.
    query = bytes((10, 38, 10, 36)) + b"spotify:track:" + track.encode("ascii")
    lookup = Request(VISUALS, data=query, headers={
        "Accept": "application/protobuf",
        "Content-Type": "application/x-protobuf",
        "Authorization": "Bearer " + token,
        "User-Agent": "Spotify/8.9.0 Android/34 (Pixel 8)",
    })
    with urlopen(lookup, timeout=8) as response:
        match = re.search(rb"https://[\w./-]+\.mp4", response.read())
    return match[0].decode("ascii") if match else None


def resolve(args):
    if not args:
        return
    directory = Path(args[1]) if len(args) > 1 else Path.home() / ".cache/maclock/canvas"
    try:
        key = identify(args[0])
        if key:
            result = artwork(key, directory)
            if result:
                print(result)
    except (OSError, ValueError) as failure:
        # Response text and exceptions may include personal data.
        try:
            with (directory / "last-error.log").open("a") as log:
                print("Canvas", type(failure).__name__, file=log)
        except OSError:
            pass


if __name__ == "__main__":
    resolve(sys.argv[1:])
