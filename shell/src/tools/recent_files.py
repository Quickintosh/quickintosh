"""Read the desktop's XBEL history for the system menu."""
import json
from pathlib import Path
from urllib.parse import unquote
import xml.etree.ElementTree as ET


def recent(path):
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError, LookupError):
        return []
    rows = ((node.get("visited", ""), node.get("href")) for node in root.findall("bookmark")
            if node.get("href"))
    return [unquote(uri.removeprefix("file://")) for _, uri in sorted(rows, reverse=True)]


if __name__ == "__main__":
    print(json.dumps(recent(Path.home() / ".local/share/recently-used.xbel")))
