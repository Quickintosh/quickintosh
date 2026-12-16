"""Open the App Store with Flathub available to the current account."""
import os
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


if __name__ == '__main__':
    flatpak, descriptor, store, *args = sys.argv[1:]
    ensure_flathub(flatpak, descriptor)
    os.execv(store, [store, *args])
