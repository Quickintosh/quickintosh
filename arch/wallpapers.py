#!/usr/bin/env python3
"""Keep bundled wallpapers in the user's home, outside any single version.

Run at login and never during a live update: the updater verifies that the
selected wallpaper did not change while it restarts the shell.
"""
import filecmp
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

STORE = '/nix/store'
SLOTS = ('path', 'videoPath', 'pathLight', 'pathDark', 'lockscreenPath')


def copy(source, folder):
    """Copy once. A different image with the same name gets its own file."""
    target = folder / source.name
    if target.exists() and not filecmp.cmp(source, target, shallow=False):
        digest = hashlib.sha256(source.read_bytes()).hexdigest()[:8]
        target = folder / (source.stem + '-' + digest + source.suffix)
    if not target.exists():
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            shutil.copyfile(source, temporary)
            temporary.chmod(0o644)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
    return str(target)


def keep(home, assets):
    config = home / '.config/quickintosh/shell-config.json'
    if config.is_symlink() or not config.is_file():
        return
    try:
        data = json.loads(config.read_text())
    except ValueError:
        return
    wallpaper = data.get('wallpaper') if isinstance(data, dict) else None
    if not isinstance(wallpaper, dict):
        return
    displays = wallpaper.get('perDisplay')
    profiles = [wallpaper] + [p for p in (displays.values() if isinstance(displays, dict) else ()) if isinstance(p, dict)]
    bundled = re.compile(re.escape(STORE) + r'/[^/]+-quickintosh-source-[^/]+/assets/((?:wallpapers|colors)/[^/]+)')
    changed = False
    for profile in profiles:
        for slot in SLOTS:
            match = bundled.fullmatch(profile[slot]) if isinstance(profile.get(slot), str) else None
            if not match:
                continue
            # The version that provided it may already be gone. Try the current one.
            source = next((p for p in (Path(profile[slot]), assets / match[1]) if p.is_file()), None)
            if source:
                profile[slot] = copy(source, home / '.local/share/quickintosh/wallpapers')
                changed = True
    if not changed:
        return
    with tempfile.NamedTemporaryFile('w', dir=config.parent, delete=False) as stream:
        json.dump(data, stream, ensure_ascii=False, indent=4)
        stream.write('\n')
        temporary = Path(stream.name)
    temporary.chmod(config.stat().st_mode & 0o777)
    os.replace(temporary, config)


if __name__ == '__main__':
    try:
        keep(Path.home(), Path(sys.argv[1]))
    except OSError as error:
        print('Quickintosh: could not keep the bundled wallpaper:', error, file=sys.stderr)
