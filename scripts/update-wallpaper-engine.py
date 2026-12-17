#!/usr/bin/env python3
"""Move the wallpaper engine to its newest release. CI runs this every day.

Only pin.json changes. The engine's own recipe carries every other checksum, and
frame-demand.patch is applied by the build, which fails if it no longer fits.
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import urllib.request

REPOSITORY = 'WallpaperEngineLover/linux-wallpaperengine-kde'
ASSET = 'linux-wallpaperengine-generic-portable-x86_64.tar.gz'
PIN = Path(__file__).resolve().parents[1]/'packages/wallpaper-engine/pin.json'


def number(version):
    return tuple(int(part) for part in version.split('.'))


def newest(releases):
    """Finished releases with a plain version number and the ready-made build."""
    found = [release['tag_name'][1:] for release in releases
             if not release['draft'] and not release['prerelease']
             and re.fullmatch(r'v\d+(\.\d+)+',release['tag_name'])
             and any(asset['name']==ASSET for asset in release['assets'])]
    return max(found,key=number,default=None)


def fetch_releases():
    request = urllib.request.Request('https://api.github.com/repos/'+REPOSITORY+'/releases?per_page=20',
                                     headers={'Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(request,timeout=30) as response:
        return json.load(response)


def resolve(version):
    """The commit of the tag (the peeled one for an annotated tag) and the archive's checksum."""
    tag = 'refs/tags/v'+version
    lines = subprocess.check_output(['git','ls-remote','https://github.com/'+REPOSITORY+'.git',tag,tag+'^{}'],text=True)
    commits = dict(reversed(line.split('\t')) for line in lines.splitlines())
    prefetch = subprocess.check_output(['nix','--extra-experimental-features','nix-command','store','prefetch-file','--json',
                                        'https://github.com/'+REPOSITORY+'/releases/download/v'+version+'/'+ASSET],text=True)
    return commits.get(tag+'^{}') or commits[tag], json.loads(prefetch)['hash']


def update(pin, releases=fetch_releases, resolve=resolve):
    """Returns the new version, or None when the pinned one is the newest."""
    current = json.loads(pin.read_text())
    version = newest(releases())
    if not version or number(version) <= number(current['version']):
        return None
    rev, ready_made = resolve(version)
    pin.write_text(json.dumps({'version':version,'rev':rev,'readyMade':ready_made},indent=2)+'\n')
    return version


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pin',type=Path,default=PIN)
    print(update(parser.parse_args().pin) or '')
