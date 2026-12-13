"""Administrative registration only. User activation runs in standalone.py."""
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BEGIN = '# BEGIN Quickintosh login'
END = '# END Quickintosh login'
START = """#!/bin/sh
# Quickintosh login
if [ "$(id -u)" = 0 ] || [ ! -x "$HOME/.local/bin/start-quickintosh" ]; then
    echo 'Install Quickintosh for this account first.' >&2
    exit 1
fi
exec "$HOME/.local/bin/start-quickintosh"
"""
ENTRY = """[Desktop Entry]
Name=Quickintosh
Type=Application
Exec=/usr/local/bin/start-quickintosh
DesktopNames=Quickintosh;Hyprland;
"""


def insert_module(text, module):
    # Inline in a tracked configuration to work with Git-backed flakes.
    block = BEGIN + '\n(' + module.rstrip() + '\n)\n' + END
    if BEGIN in text or END in text:
        if text.count(BEGIN) != 1 or text.count(END) != 1 or block not in text:
            raise ValueError('Preserving a modified Quickintosh module')
        return text
    matches = list(re.finditer(r'(?m)^[ \t]*imports\s*=\s*\[', text))
    if len(matches) != 1:
        raise ValueError('Expected one literal imports list in configuration.nix')
    pos = matches[0].end()
    return text[:pos] + '\n' + block + '\n' + text[pos:]


def write(path, data, mode):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
        os.fchmod(tmp.fileno(), mode)
        tmp.flush()
        os.fsync(tmp.fileno())
    os.replace(tmp.name, path)


def nixos(config, backups=Path("/var/backups/quickintosh")):
    st = config.lstat()
    if config.is_symlink() or not config.is_file() or st.st_uid or st.st_mode & 0o022:
        raise ValueError('Expected an administrator-owned NixOS configuration')
    original = config.read_bytes()
    edited = insert_module(original.decode(), (HERE/'session.nix').read_text()).encode()
    options = []
    if (config.parent/'flake.nix').is_file():
        hostname = socket.gethostname()
        if not re.fullmatch(r'[A-Za-z0-9.-]+', hostname):
            raise ValueError('Cannot determine the NixOS flake output')
        options = ['--flake', str(config.parent)+'#'+hostname, '--no-write-lock-file']
    else:
        options = ['-I', 'nixos-config='+str(config)]
    backup = None
    if edited != original:
        directory = backups
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=directory, prefix='configuration-', suffix='.nix', delete=False) as f:
            f.write(original)
            f.flush()
            os.fsync(f.fileno())
            backup = f.name
        print('       Backup ·', backup, file=sys.stderr, flush=True)
    try:
        if backup:
            write(config, edited, st.st_mode & 0o777)
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(['nixos-rebuild','build',*options],cwd=work,stderr=subprocess.STDOUT,check=True)
            root = Path(work)/'result'
            require_connect(root/'sw/bin')
            if not (root/'sw/bin/start-quickintosh').is_file() or not (root/'etc/pam.d/quickintosh-lock').is_file():
                raise ValueError('This NixOS generation did not include the session and PAM module')
            if config.read_bytes() != edited:
                raise ValueError('Configuration changed during the build')
            subprocess.run(['nixos-rebuild','boot',*options],cwd=work,stderr=subprocess.STDOUT,check=True)
    except BaseException:
        if backup and config.read_bytes() == edited:
            write(config, original, st.st_mode & 0o777)
        raise


def require_connect(directory):
    for command in ('kdeconnect-cli','kdeconnect-app'):
        if not os.access(directory/command,os.X_OK):
            raise ValueError('Missing KDE Connect component '+command)


def arch():
    require_connect(Path('/usr/bin'))
    files = [(Path('/usr/local/bin/start-quickintosh'),START.encode(),0o755),
             (Path('/usr/share/wayland-sessions/quickintosh.desktop'),ENTRY.encode(),0o644)]
    for path, data, _ in files:
        if path.is_symlink() or (path.exists() and path.read_bytes() != data):
            raise ValueError('Preserving conflicting entry '+str(path))
    for service in ('quickintosh-lock','quickintosh-lock-fprint'):
        policy = Path('/etc/pam.d')/service
        if policy.is_symlink() or (policy.exists() and not policy.read_text().startswith('# Quickintosh Arch host policy\n')):
            raise ValueError('Preserving administrator PAM policy '+str(policy))
    subprocess.run(['/usr/bin/python3','-I',HERE/'pam_setup.py'],check=True)
    subprocess.run(['/usr/bin/python3','-I',HERE/'pam_setup.py','--doctor'],check=True)
    for path,data,mode in files:
        write(path,data,mode)


if __name__ == '__main__':
    os.environ['PATH']='/run/wrappers/bin:/run/current-system/sw/bin:/usr/bin:/bin'
    if os.geteuid() or len(sys.argv) != 2 or not str(HERE).startswith('/nix/store/'):
        raise SystemExit('Requires the installed Nix bundle and administrator privileges')
    if sys.argv[1] == 'nixos' and Path('/etc/NIXOS').exists():
        nixos(Path('/etc/nixos/configuration.nix'))
    elif sys.argv[1] == 'arch' and Path('/usr/bin/pacman').is_file():
        arch()
    else:
        raise SystemExit('System integration mismatch')
