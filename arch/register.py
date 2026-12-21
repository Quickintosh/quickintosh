"""Administrative registration only. User activation runs in standalone.py."""
import contextlib
import hashlib
import os
from pathlib import Path
import re
import socket
import stat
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
if [ -e /var/lib/quickintosh/uninstalling ]; then
    echo 'Quickintosh is being uninstalled.' >&2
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


def insert_module(text, module, previous=None):
    # Inline in a tracked configuration to work with Git-backed flakes.
    block = BEGIN + '\n(' + module.rstrip() + '\n)\n' + END
    if BEGIN in text or END in text:
        if text.count(BEGIN) == text.count(END) == 1:
            if block in text:
                return text
            # Only migrate the exact session.nix shipped in 82ab12a9.
            start = text.index(BEGIN)
            stop = text.index(END) + len(END)
            old = text[start:stop]
            if old.startswith(BEGIN + '\n(') and old.endswith(')\n' + END):
                contents = old[len(BEGIN)+2:-(len(END)+2)]
                known = previous is not None and old == BEGIN + '\n(' + previous.rstrip() + '\n)\n' + END
                if known or hashlib.sha256(contents.encode()).hexdigest() == '5ea9bb40626500bd97291b2573daf171c50a9dac1ca188723db28a28d52dd04e':
                    return text[:start] + block + text[stop:]
        raise ValueError('Preserving a modified Quickintosh module')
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


def configuration(path):
    """Resolve /etc/nixos links, keeping all writes in the owner's context."""
    config = path.resolve(strict=True)
    st = config.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid not in (0, os.geteuid()) or st.st_mode & 0o022:
        raise ValueError('NixOS configuration must be private to root or the installing account: '+str(config))
    if config.is_relative_to('/nix/store'):
        raise ValueError('Read-only NixOS configuration. Import arch/session.nix in the source flake.')
    for directory in config.parents:
        parent = directory.stat()
        if parent.st_uid not in (0, st.st_uid) or parent.st_mode & 0o022:
            raise ValueError('Unsafe NixOS configuration directory: '+str(directory))
    return config


def nixos(config, backups=Path("/var/backups/quickintosh"), previous=None):
    st = config.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid != os.geteuid() or st.st_mode & 0o022:
        raise ValueError('Run configuration edits as the owner of '+str(config))
    original = config.read_bytes()
    edited = insert_module(original.decode(), (HERE/'session.nix').read_text(), previous).encode()
    options = []
    if (config.parent/'flake.nix').is_file():
        hostname = socket.gethostname()
        if not re.fullmatch(r'[A-Za-z0-9.-]+', hostname):
            raise ValueError('Cannot determine the NixOS flake output')
        options = ['--flake', str(config.parent)+'#'+hostname, '--no-write-lock-file']
    else:
        options = ['-I', 'nixos-config='+str(config)]
    options += ['--max-jobs','1','--cores','2']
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
            if config.read_bytes() != original:
                raise ValueError('Configuration changed before the build')
            write(config, edited, st.st_mode & 0o777)
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(['nixos-rebuild','build',*options],cwd=work,stderr=subprocess.STDOUT,check=True)
            root = Path(work)/'result'
            require_connect(root/'sw/bin')
            if not (root/'sw/bin/start-quickintosh').is_file() or not (root/'etc/pam.d/quickintosh-lock').is_file():
                raise ValueError('This NixOS generation did not include the session and PAM module')
            if config.read_bytes() != edited:
                raise ValueError('Configuration changed during the build')
            boot = ['nixos-rebuild', 'boot', *options]
            if st.st_uid:
                # Only elevate activation. Never edit a home checkout as root.
                rebuild = '/run/current-system/sw/bin/nixos-rebuild'
                help_text = subprocess.check_output([rebuild, '--help'], stderr=subprocess.STDOUT,
                                                    env=dict(os.environ, PAGER='cat', MANPAGER='cat'))
                # Without --no-reexec, rebuild-ng tries to rebuild itself via
                # <nixpkgs/nixos> even when handed an already built flake.
                if b'--store-path' in help_text and b'--no-reexec' in help_text:
                    system = root.resolve(strict=True)
                    if system.parent != Path('/nix/store'):
                        raise ValueError('Expected a NixOS system in the Nix store')
                    boot = ['sudo', '--', rebuild, 'boot', '--no-reexec', '--store-path', str(system)]
                else:
                    boot.append('--sudo' if b'--sudo' in help_text else '--use-remote-sudo')
            result = subprocess.run(boot, cwd=work, stderr=subprocess.STDOUT,
                                    stdout=subprocess.PIPE, text=True, errors='replace')
            if result.stdout:
                print(result.stdout, flush=True)
            if result.returncode:
                lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
                reason = next((line for line in reversed(lines) if line.startswith('error: ')),
                              lines[-1] if lines else 'See install.log')
                raise RuntimeError(f'nixos-rebuild boot ({result.returncode}) · {reason[:240]}')
    except BaseException:
        if backup and config.read_bytes() == edited:
            write(config, original, st.st_mode & 0o777)
            with contextlib.suppress(OSError):
                Path(backup).unlink()
        raise


def require_connect(directory):
    for command in ('kdeconnect-cli','kdeconnect-app'):
        if not os.access(directory/command,os.X_OK):
            raise ValueError('Missing KDE Connect component '+command)


def arch():
    # KDE Connect is optional since the cross-distro installer: integrate it only when present.
    if os.access('/usr/bin/kdeconnect-cli', os.X_OK):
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
    if os.geteuid() or len(sys.argv) not in (2, 3) or not str(HERE).startswith('/nix/store/'):
        raise SystemExit('Requires the installed Nix bundle and administrator privileges')
    try:
        if sys.argv[1] == 'nixos' and Path('/etc/NIXOS').exists():
            previous = None
            if len(sys.argv) == 3:
                old = Path(sys.argv[2]).resolve(strict=True)
                if not str(old).startswith('/nix/store/') or old.name != 'session.nix':
                    raise ValueError('Expected the previous immutable session module')
                previous = old.read_text()
            nixos(configuration(Path('/etc/nixos/configuration.nix')), previous=previous)
        elif sys.argv[1] == 'arch' and not Path('/etc/NIXOS').exists():  # any non-NixOS host: Arch, Fedora, Debian family
            arch()
        else:
            raise SystemExit('System integration mismatch')
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print('       Quickintosh ·', error, file=sys.stderr)
        raise SystemExit(1)
