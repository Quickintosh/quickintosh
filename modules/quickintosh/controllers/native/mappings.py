"""Validate and select the Linux subset of the pinned SDL_GameControllerDB."""
from pathlib import Path
import re
import sys

ACTIONS = set(("a b x y back start guide leftshoulder rightshoulder leftstick rightstick "
               "dpup dpdown dpleft dpright lefttrigger righttrigger leftx lefty rightx righty "
               "touchpad paddle1 paddle2 paddle3 paddle4 misc1 misc2 misc3 misc4 misc5 misc6").split())


def linux_database(source):
    seen = set()
    for line in source.splitlines():
        if not line.strip() or line.startswith("#") or ",platform:Linux," not in line:
            continue
        if len(line.encode()) > 1536 or not line.endswith(",") or not line.isprintable():
            raise ValueError("Invalid line")
        guid, name, *bindings = line[:-1].split(",")
        if guid == "xinput":  # Preserve SDL’s generic mapping.
            continue
        if not re.fullmatch("[a-f0-9]{32}",guid) or guid in seen or not 0 < len(name) <= 128:
            raise ValueError("Invalid or duplicate GUID")
        seen.add(guid)
        keys = set()
        for pair in bindings:
            action, _, value = pair.partition(":")
            if action in keys:
                raise ValueError("Duplicate action")
            keys.add(action)
            if pair == "platform:Linux":
                continue
            if action.lstrip("+-") not in ACTIONS or not re.fullmatch(r"[+-]?[a-z0-9]+",action):
                raise ValueError("Unknown action")
            if not re.fullmatch(r"[+-]?[ab][0-9]{1,3}~?|h[0-9]{1,2}\.[1248]",value):
                raise ValueError("Invalid input")
        if len(keys) < 2:
            raise ValueError("No inputs")
        yield line


if __name__ == "__main__":
    rows = list(linux_database(Path(sys.argv[1]).read_text()))
    if len(rows) != 754:
        sys.exit("Re-audit Linux database before updating the pin")
    Path(sys.argv[2]).write_text("# Linux subset, selected by Quickintosh from SDL_GameControllerDB.\n" +
                                "\n".join(rows) + "\n")
