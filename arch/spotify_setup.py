"""Install the supported Spotify Flatpak for this account once Flatpak is available."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

APP = 'com.spotify.Client'
REF = 'https://dl.flathub.org/repo/appstream/com.spotify.Client.flatpakref'


def ensure(home):
    pending = home/'.local/state/quickintosh-arch/spotify-pending'
    pending.parent.mkdir(parents=True,exist_ok=True)
    pending.touch(mode=0o600)
    flatpak = shutil.which('flatpak')
    if not flatpak:
        print('Spotify setup will resume when Flatpak is available at login.')
        return False
    try:
        if subprocess.run([flatpak,'info',APP],capture_output=True,timeout=30).returncode:
            subprocess.run([flatpak,'install','--user','--noninteractive','-y',REF],check=True,timeout=1800)
            subprocess.run([flatpak,'info',APP],capture_output=True,check=True,timeout=30)
    except (OSError,subprocess.SubprocessError) as error:
        print('Spotify installation pending. Retrying at next Quickintosh login.',error,file=sys.stderr)
        return False
    pending.unlink(missing_ok=True)
    return True


if __name__=='__main__':
    if os.geteuid()==0:
        raise SystemExit('Use the desktop account.')
    sys.exit(0 if ensure(Path.home()) else 1)
