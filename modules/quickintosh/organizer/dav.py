"""One private vdirsyncer configuration per explicitly connected collection."""

import json
from pathlib import Path
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4


def root():
    return Path.home() / ".local/state/quickintosh/dav"


def add(label, url, user, password):
    target = urlsplit(url)
    if (
        target.scheme != "https"
        or not target.hostname
        or target.username
        or target.password
        or target.fragment
        or target.query
        or not user
        or not password
        or not label
    ):
        raise ValueError("CalDAV")
    name = "qi_" + uuid4().hex
    base = root() / name
    folder = base / "events"
    folder.mkdir(mode=0o700, parents=True)
    secret = ["application", "org.quickintosh.Calendar", "collection", name]
    subprocess.run(
        ["secret-tool", "store", "--label=Quickintosh CalDAV", *secret],
        input=password,
        text=True,
        check=True,
        capture_output=True,
        timeout=60,
    )
    config = base / "config"
    config.write_text(f"""[general]
status_path = {json.dumps(str(base / "status"))}
[pair {name}]
a = "local"
b = "remote"
collections = null
[storage local]
type = "filesystem"
path = {json.dumps(str(folder))}
fileext = ".ics"
[storage remote]
type = "caldav"
url = {json.dumps(url)}
username = {json.dumps(user)}
password.fetch = {json.dumps(["command", "secret-tool", "lookup", *secret])}
""")
    try:
        for action in ("discover", "sync"):
            subprocess.run(
                ["vdirsyncer", "-c", str(config), action, name],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=90,
                check=True,
            )
    except Exception:
        subprocess.run(
            ["secret-tool", "clear", *secret], capture_output=True, timeout=10
        )
        raise
    (base / "enabled").write_text(label)


def remove(base):
    if base.parent != root():
        raise ValueError("CalDAV")
    (base / "enabled").rename(base / "disabled")
    subprocess.run(
        [
            "secret-tool",
            "clear",
            "application",
            "org.quickintosh.Calendar",
            "collection",
            base.name,
        ],
        capture_output=True,
        timeout=15,
        check=True,
    )
