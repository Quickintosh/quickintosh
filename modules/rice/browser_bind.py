"""Migrate only the obsolete stock Zen shortcut; preserve custom key bindings."""
import json
import os
from pathlib import Path
import re


def migrate(text, launcher):
    pattern = r'hl\.bind\(m \.\. " \+ H", hl\.dsp\.exec_cmd\("zen"\), \{ description = "Zen browser" \}\)'
    replacement = 'hl.bind(m .. " + H", hl.dsp.exec_cmd(' + json.dumps(str(launcher) + ' browser') + '), { description = "Default browser" })'
    return re.sub(pattern, lambda _: replacement, text)


def repair(launcher):
    config = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'hypr/hyprland.lua'
    if not config.is_file() or config.is_symlink():
        return False
    before = config.read_text()
    after = migrate(before, launcher)
    if after == before:
        return False
    backup = config.with_name('hyprland.lua.before-default-browser')
    if not backup.exists():
        backup.write_text(before)
    temporary = config.with_name('.hyprland.lua.browser-migration')
    temporary.write_text(after)
    temporary.chmod(config.stat().st_mode & 0o777)
    temporary.replace(config)
    return True
