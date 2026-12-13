"""Software Update uses the host package manager, never a shell alias."""
import datetime
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile

BIN = Path('/run/current-system/sw/bin')
HELPER = BIN/'nix-helper'
CONFIG = Path('/etc/nixos')
CHECKUPDATES = Path('/usr/bin/checkupdates')


def provider():
    if os.environ.get('QUICKINTOSH_PLATFORM') == 'arch':
        return 'arch'
    return 'nix-helper' if os.access(HELPER, os.X_OK) else 'flake'


def invoke(args, allowed=(0,)):
    proc = subprocess.run(args, text=True, capture_output=True, timeout=600,
                          env=dict(os.environ, LC_ALL='C.UTF-8'))
    if proc.returncode not in allowed:
        raise RuntimeError((proc.stderr or proc.stdout or 'Update check failed').strip()[-900:])
    return proc.stdout


def remote_inputs(root):
    # Never pass an empty list to flake update. That means *all* inputs,
    # including local worktrees which can be dirty, unavailable or private.
    data = json.loads((root/'flake.lock').read_text())
    nodes = data['nodes']
    inputs = nodes[data.get('root','root')].get('inputs', {})
    names = []
    for key, node in inputs.items():
        if not isinstance(node, str) or not re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_-]*', key):
            continue
        source = nodes[node].get('original', {})
        url = source.get('url','')
        if source.get('type') in ('github','gitlab','sourcehut') or url.startswith(
                ('https://','http://','ssh://','git://','git+https://','git+ssh://')):
            names.append(key)
    return sorted(names)


def flake_changes(root):
    lock = root/'flake.lock'
    inputs = remote_inputs(root)
    if not inputs:
        return []
    before = json.loads(lock.read_text())['nodes']
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)/'flake.lock'
        invoke([BIN/'nix','--extra-experimental-features','nix-command flakes',
                'flake','update',*inputs,'--flake',str(root),'--reference-lock-file',str(lock),
                '--output-lock-file',str(output)])
        if not output.exists():
            return []
        after = json.loads(output.read_text())['nodes']
    def version(nodes, name):
        value = nodes.get(name, {}).get('locked', {})
        return value.get('rev') or value.get('narHash') or value.get('lastModified')
    return [dict(input=name, before=version(before,name), after=version(after,name))
            for name in sorted(set(before) | set(after)) if version(before,name) != version(after,name)]


def check():
    kind = provider()
    if kind == 'arch':
        if CHECKUPDATES.is_file():
            rows = invoke([CHECKUPDATES], allowed=(0,2))
        else:
            rows = invoke(['/usr/bin/pacman','-Qu'], allowed=(0,1))
        changes = []
        for row in rows.splitlines():
            left, arrow, new = row.partition(' -> ')
            if arrow and len(left.split()) == 2:
                package, old = left.split()
                changes.append(dict(input=package, before=old, after=new))
    else:
        root = CONFIG.resolve()
        if not (root/'flake.lock').is_file() or not (root/'flake.nix').is_file():
            raise RuntimeError('Software Update requires a NixOS flake with a lock file in /etc/nixos.')
        changes = flake_changes(root)
    if not isinstance(changes, list) or not all(isinstance(x,dict) and 'input' in x for x in changes):
        raise RuntimeError('Unexpected update list from '+kind)
    return dict(provider=kind, changes=changes, checkedAt=datetime.datetime.now().isoformat(timespec='minutes'))


def install():
    kind = provider()
    if kind == 'arch':
        return subprocess.call(['/usr/bin/sudo','--','/usr/bin/pacman','-Syu'])
    root = CONFIG.resolve(strict=True)
    inputs = remote_inputs(root)
    if not inputs:
        raise RuntimeError('No remote NixOS inputs to upgrade.')
    if kind == 'nix-helper':
        return subprocess.call([HELPER,'upgrade',*inputs],
                               env=dict(os.environ,NIX_HELPER_CONFIG_ROOT=str(root)))
    # Keep the lock file and its backup under the same account as the flake.
    lock = root/'flake.lock'
    if lock.is_symlink() or lock.stat().st_uid != os.getuid() or not os.access(root,os.W_OK):
        raise RuntimeError('The administrator must update this NixOS flake.')
    original = lock.read_bytes()
    with tempfile.NamedTemporaryFile(dir=root,prefix='.quickintosh-lock-',delete=False) as backup:
        backup.write(original)
        os.fchmod(backup.fileno(),lock.stat().st_mode & 0o777)
    print('Backup ·',backup.name,flush=True)
    subprocess.run([BIN/'nix','--extra-experimental-features','nix-command flakes',
                    'flake','update',*inputs,'--flake',str(root)],check=True)
    updated = lock.read_bytes()
    try:
        subprocess.run(['sudo','--',BIN/'nixos-rebuild','boot','--flake',
                        str(root)+'#'+socket.gethostname(),'--no-write-lock-file'],check=True)
    except BaseException:
        if lock.read_bytes() == updated:
            os.replace(backup.name,lock)
        raise
    print('Updates prepared. Restart when ready.')
    return 0


if __name__ == '__main__':
    if sys.argv[1:] != ['--install'] or not sys.stdin.isatty() or os.geteuid() == 0:
        raise SystemExit('Review updates in Settings as the desktop user.')
    raise SystemExit(install())
