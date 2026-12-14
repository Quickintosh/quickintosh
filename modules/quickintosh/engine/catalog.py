"""Offline Wallpaper Engine inventory. Never execute project scripts during discovery."""
import json
import os
from pathlib import Path
import re
import sys

APP = '431960'


def libraries(home):
    roots = [home / p for p in ('.steam/steam', '.steam/root', '.local/share/Steam',
                                 '.var/app/com.valvesoftware.Steam/.local/share/Steam',
                                 'snap/steam/common/.local/share/Steam')]
    roots.append(Path(os.getenv('XDG_DATA_HOME', home / '.local/share')) / 'Steam')
    paths = {}
    for root in roots:
        for file in ('steamapps/libraryfolders.vdf', 'config/libraryfolders.vdf'):
            try:
                text = (root / file).read_text(errors='replace')
            except OSError:
                continue
            for path in re.findall(r'(?im)^\s*"(?:path|\d+)"\s*"([^"]+)"', text):
                if path.startswith('/'):
                    paths[Path(path).resolve()] = None
        if (root / 'steamapps').is_dir():
            paths[root.resolve()] = None
    return [p / 'steamapps' for p in paths]


def children(folder):
    try:
        return [p for p in folder.iterdir() if p.is_dir() and not p.is_symlink()]
    except OSError:
        return []


def metadata(folder):
    try:
        file = folder / 'project.json'
        if file.stat().st_size <= 8_000_000:
            data = json.loads(file.read_text(encoding='utf-8-sig'))
            if isinstance(data, dict):
                return data
    except (OSError, ValueError):
        pass
    return {}


def local(folder, name):
    if not isinstance(name, str) or not name or '\0' in name:
        return ''
    try:
        p = (folder / name).resolve()
        return str(p) if p.is_relative_to(folder) and p.is_file() else ''
    except (RuntimeError, OSError):
        return ''


def scan(extra=(), home=None):
    roots = libraries(home or Path.home())
    folders, assets = {}, ''
    for root in roots:
        base = root / 'common/wallpaper_engine'
        if (base / 'assets').is_dir():
            assets = str(base / 'assets')
        for section, path in [('workshop', root / 'workshop/content' / APP),
                              ('default', base / 'projects/defaultprojects'),
                              ('custom', base / 'projects/myprojects')]:
            for p in children(path):
                folders[p] = section
    for path in extra:
        folder = Path(path).expanduser().resolve()
        for p in [folder] if (folder / 'project.json').exists() else children(folder):
            if (p / 'project.json').is_file() or (p / 'scene.pkg').is_file():
                folders.setdefault(p, 'custom')
    by_id = {p.name: p for p in folders if folders[p] == 'workshop'}
    items = []
    for folder, section in folders.items():
        try:
            version = str(folder.stat().st_mtime_ns)
        except OSError:
            continue
        info = metadata(folder)
        dep = str(info.get('dependency') or '')
        base = by_id.get(dep, folder)
        project = metadata(base) if dep else info
        entry = local(base, project.get('file'))
        kind = str(project.get('type') or '').lower()
        if not kind:
            kind = {'.json':'scene', '.html':'web', '.htm':'web', '.mp4':'video',
                    '.webm':'video'}.get(Path(entry).suffix.lower(), 'scene' if local(base, 'scene.pkg') else '')
        preview = local(folder, info.get('preview')) or next((s for s in (
            local(folder, 'preview.' + ext) for ext in ['jpg','png','gif','webp']) if s), '')
        error = ''
        if dep and not dep.isdecimal():
            error = 'Incomplete metadata'
        elif dep and dep not in by_id:
            error = 'Missing dependency'
        elif not project or kind not in ('scene','video','web'):
            error = 'Incomplete metadata'
        elif entry and not Path(entry).stat().st_size:
            error = 'Empty project file'
        elif not entry and not (kind == 'scene' and local(base, 'scene.pkg')):
            error = 'Missing project file'
        general = project.get('general')
        props = general.get('properties') if isinstance(general, dict) else None
        preset = info.get('preset')
        items.append(dict(id=folder.name, path=str(folder), name=str(info.get('title') or folder.name),
                          section=section, kind='preset' if dep else kind or 'unknown', renderer=kind,
                          dependency=dep, base=str(base), preview=preview, error=error, assets=assets,
                          version=version, rating=info.get('contentrating',''),
                          tags=info.get('tags',[]), properties=props if isinstance(props,dict) else {},
                          preset=preset if isinstance(preset,dict) else {}))
    return sorted(items, key=lambda item:item['name'].casefold())


if __name__ == '__main__':
    print(json.dumps(scan(sys.argv[1:])))
