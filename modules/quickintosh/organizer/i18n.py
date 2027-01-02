"""The shell's translation catalogs, for the organizer apps and the reminder service.

Keys are the English text. An "organizer::" entry wins where the shell already
uses that English text with another meaning. Qt is not imported here, so the
reminder service stays small.
"""

import functools
import json
import os
from pathlib import Path

LANGUAGES = ("en", "pt_BR", "es")


def language():
    """general.language from the shell settings; "auto" follows the login locale."""
    config = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    try:
        data = json.loads((Path(config) / "quickintosh/shell-config.json").read_text())
        setting = data["general"]["language"]
    except (OSError, ValueError, KeyError, TypeError):
        setting = "auto"
    if setting == "auto":
        values = (os.environ.get(k) for k in ("LC_ALL", "LC_MESSAGES", "LANG"))
        code = next(filter(None, values), "en")[:2]
        return {"pt": "pt_BR", "es": "es"}.get(code, "en")
    return setting if setting in LANGUAGES else "en"


@functools.lru_cache(maxsize=None)
def catalog():
    root = os.environ.get("QI_ROOT") or Path(__file__).resolve().parents[3] / "shell/src"
    try:
        return json.loads((Path(root) / f"assets/i18n/{language()}.json").read_text())
    except (OSError, ValueError):
        return {}


def tr(text):
    table = catalog()
    return table.get("organizer::" + text, table.get(text, text))
