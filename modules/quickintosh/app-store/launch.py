"""Open the App Store with Flathub available to the current account."""
import json
import os
import re
from pathlib import Path
import subprocess
import sys


def ensure_flathub(flatpak, descriptor):
    """The descriptor is bundled, so this needs neither network nor administrator."""
    try:
        remotes = subprocess.run([flatpak, 'remotes', '--user', '--show-disabled', '--columns=name'],
                                 stdout=subprocess.PIPE, text=True, check=True, timeout=30).stdout
        if 'flathub' not in remotes.split():
            subprocess.run([flatpak, 'remote-add', '--user', '--if-not-exists', 'flathub', descriptor],
                           check=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as error:
        # The store offers its own Flathub setup, so it remains the better place to recover.
        print('Flathub setup failed.', error, file=sys.stderr)


def custom_icon(config):
    try:
        path = Path(json.loads(config.read_text())['appearance']['appStoreIconSource'])
        if (path.parent == config.parent/'logo' and re.fullmatch(r'[0-9a-f]{16}\.png', path.name)
                and path.is_file() and not path.is_symlink()):
            return path.stem
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return 'app-store'


def store_locale(config):
    """Follow an explicit shell language, leaving automatic mode to the host."""
    try:
        code = json.loads(config.read_text())['general']['language']
        return {'en': 'en_US', 'en_US': 'en_US', 'pt_BR': 'pt_BR',
                'es': 'es_ES', 'es_ES': 'es_ES'}.get(code)
    except (OSError, ValueError, KeyError, TypeError):
        return None


if __name__ == '__main__':
    config = Path.home()/'.config/quickintosh/shell-config.json'
    os.environ['QUICKINTOSH_STORE_ICON'] = custom_icon(config)
    language = store_locale(config)
    if language:
        os.environ.pop('LC_ALL', None)
        os.environ['LC_MESSAGES'] = language + '.UTF-8'
        os.environ['LANGUAGE'] = language
    flatpak, descriptor, store, *args = sys.argv[1:]
    ensure_flathub(flatpak, descriptor)
    os.execv(store, [store, *args])
