"""Separate profile for native Discord under the portable Quickintosh session."""
import json
import os
from pathlib import Path
import shutil
import sys

CHANNELS = {'discord': 'discord', 'discord-canary': 'discordcanary', 'discord-ptb': 'discordptb'}


def profile():
    if os.environ.get('QUICKINTOSH_PORTABLE') != '1':
        raise RuntimeError('A portable session is required')
    base = Path.home().resolve()/'.local/share/quickintosh/discord'
    if base.resolve() != base:
        raise RuntimeError('Refusing redirected profile')
    marker = base/'.quickintosh-profile'
    if not base.exists():
        base.mkdir(parents=True, mode=0o700)
        marker.write_text('1\n')
    if marker.is_symlink() or marker.read_text() != '1\n' or base.stat().st_uid != os.getuid():
        raise RuntimeError('Unmanaged profile')
    for path in ('.config', '.cache', '.local/share', '.local/state',
                 '.local/share/quickintosh/discord-voice', *('.config/'+c for c in CHANNELS.values())):
        directory = base/path
        if directory.resolve() != directory:
            raise RuntimeError('Refusing redirected directory')
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return base


def select_profile():
    root = profile()
    os.umask(0o077)
    os.environ.update(HOME=str(root), XDG_CONFIG_HOME=str(root/'.config'),
                      XDG_CACHE_HOME=str(root/'.cache'), XDG_DATA_HOME=str(root/'.local/share'),
                      XDG_STATE_HOME=str(root/'.local/state'))
    return root


def launch(client):
    program = shutil.which(client) if client in CHANNELS else None
    if not program:
        raise RuntimeError('Native Discord client unavailable')
    prefs = Path.home()/'.config/quickintosh/core/settings-preferences.json'
    if json.loads(prefs.read_text())['integrations']['discord'] is not True:
        raise RuntimeError('Enable Discord in Settings first')
    root = select_profile()
    os.execv(program, [program, '--user-data-dir='+str(root/'.config'/CHANNELS[client])])


if __name__ == '__main__':
    launch(sys.argv[1])
