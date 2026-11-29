#!/usr/bin/env python3
"""Preserve a local Spotify/Spicetify wrapper while enabling working Wayland startup."""
from pathlib import Path
import os,re,shutil

def repair(home):
    home=Path(home);wrapper=home/'.local/bin/spotify'
    text=wrapper.read_text()
    if '--ozone-platform=wayland --disable-gpu-sandbox "$@"' in text:return False
    updated,count=re.subn(r'^(exec -a "\$0" "[^"\n]+"\s+)"\$@"\s*$',r'\1--ozone-platform=wayland --disable-gpu-sandbox "$@"',text,flags=re.M)
    if count!=1:raise ValueError('Unrecognized Spotify wrapper; original preserved')
    backup=home/'.local/state/quickintosh/launcher-backups/spotify.before-wayland'
    backup.parent.mkdir(parents=True,exist_ok=True)
    if not backup.exists():shutil.copy2(wrapper,backup)
    temporary=wrapper.with_name('spotify.repair-tmp');temporary.write_text(updated+'\n');temporary.chmod(wrapper.stat().st_mode);os.replace(temporary,wrapper)
    return True

if __name__=='__main__':
    print('Spotify launcher repaired' if repair(Path.home()) else 'Spotify launcher already configured')
