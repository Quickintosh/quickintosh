"""Seed only a missing Quickintosh config; preserve all subsequent user edits."""
import json
from pathlib import Path
import sys

home = Path.home()
config = home / '.config/quickintosh/shell-config.json'
if not config.exists():
    wallpaper = Path(sys.argv[1])
    try:
        cached = json.loads((home / '.cache/noctalia-legacy/wallpapers.json').read_text())
        for screen in cached.get('wallpapers', {}).values():
            candidate = Path(screen.get('dark', ''))
            if candidate.is_file():
                wallpaper = candidate
                break
    except (OSError, ValueError, TypeError):
        pass
    # Pin a browser that is really there: the bundle ships none, so a fixed pin would open nothing.
    import shutil
    browsers = [('Ardia', 'ardia', 'ardia'), ('Zen', 'zen', 'zen-browser'), ('Firefox', 'firefox', 'firefox'),
                ('Brave', 'brave', 'brave-browser'), ('Chromium', 'chromium', 'chromium'),
                ('Google Chrome', 'google-chrome-stable', 'google-chrome')]
    browser = next(([entry] for entry in browsers if shutil.which(entry[1])), [])
    pinned = [
        ('Launchpad', '__launchpad__', ''), ('Finder', 'quickintosh-finder', 'system-file-manager'),
        ('App Store', 'quickintosh-app-store', 'app-store'),
        ('Terminal', 'kitty', 'kitty'), *browser,
        ('Settings', '', 'preferences-system'),
    ]
    config.parent.mkdir(parents=True, exist_ok=True)
    with config.open('x') as stream:
        json.dump({'wallpaper': {'path': str(wallpaper)},
                   'dock': {'pinnedApps': [dict(name=name, cmd=cmd, icon=icon, iconPath='', autostart=False)
                                            for name, cmd, icon in pinned]}}, stream)
    config.chmod(0o600)

# Migrate upstream's default spelling while preserving custom directories.
wallpapers = home / 'Pictures/Wallpapers'
if wallpapers.is_dir():
    data = json.loads(config.read_text())
    indexing = data.setdefault('spotlight', {}).setdefault('indexing', {})
    if indexing.get('wallpaperDir', '~/Pictures/wallpapers') in (
        '~/Pictures/wallpapers', '~/Pictures/wallpaper',
        str(home / 'Pictures/wallpapers'), str(home / 'Pictures/wallpaper'),
    ):
        indexing['wallpaperDir'] = '~/Pictures/Wallpapers'
        temporary = config.with_suffix('.json.tmp')
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=4) + '\n')
        temporary.chmod(0o600)
        temporary.replace(config)

# Screenshot defaults moved to the desktop; custom save locations stay intact.
data = json.loads(config.read_text())
capture = data.setdefault('capture', {})
if capture.get('directory', '~/Pictures/Screenshots') in ('~/Pictures/Screenshots', str(home / 'Pictures/Screenshots')):
    capture['directory'] = '~/Desktop'
    temporary = config.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=4) + '\n')
    temporary.chmod(0o600)
    temporary.replace(config)

# Replace only the former default file manager within this shell's private Dock.
for path in [config,home/'.config/quickintosh/dock/dock-state.json']:
    if not path.exists(): continue
    data=json.loads(path.read_text()); changed=False
    apps=data.get('dock',{}).get('pinnedApps',[]) if path==config else data.get('pinnedApps',[])
    # The old Filer pin identifies an upgrade, so a subsequent choice of
    # Quickintosh is left alone. Preserve custom colors, imports and Linux.
    if path == config and any(app.get('cmd') == 'quickintosh-finder' and app.get('name') == 'Filer' for app in apps):
        topbar = data.get('topbar')
        if (isinstance(topbar, dict) and topbar.get('logoType') == 'quickintosh'
                and not topbar.get('logoSource') and topbar.get('logoColorMode', 'follow') == 'follow'):
            topbar['logoType'] = 'mac'
            changed = True
    for app in apps:
        if (app.get('cmd'), app.get('name')) in {('dolphin','Finder'), ('dolphin','Dolphin'), ('lickintosh-finder','Finder'), ('quickintosh-finder','Filer')}:
            app.update(name='Finder',cmd='quickintosh-finder');changed=True
    if changed:
        temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(data,ensure_ascii=False,indent=2));temporary.chmod(0o600);temporary.replace(path)
