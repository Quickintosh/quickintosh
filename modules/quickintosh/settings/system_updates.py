"""Software Update uses the host package manager, never a shell alias."""
from concurrent.futures import ThreadPoolExecutor
import datetime
import fcntl
import hashlib
import time
from urllib.parse import quote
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
PROFILE = Path('/nix/var/nix/profiles/system')
CHECKUPDATES = Path('/usr/bin/checkupdates')


def provider():
    if os.environ.get('QUICKINTOSH_PLATFORM') == 'arch':
        return 'arch'
    # A background boot build keeps the running session and its drivers intact.
    if (BIN/'nixos-rebuild').is_file():
        return 'flake'
    return 'nix-helper' if os.access(HELPER, os.X_OK) else 'flake'


def invoke(args, allowed=(0,), timeout=45):
    proc = subprocess.run(args, text=True, capture_output=True, timeout=timeout,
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
        if source.get('rev'):
            continue
        url = source.get('url','')
        if source.get('type') in ('github','gitlab','sourcehut') or url.startswith(
                ('https://','http://','ssh://','git://','git+https://','git+ssh://')):
            names.append(key)
    return sorted(names)


def fingerprint():
    if provider() == 'arch':
        return ''
    try:
        digest = hashlib.sha256()
        for name in ('flake.nix', 'flake.lock'):
            digest.update((CONFIG/name).read_bytes())
        digest.update(str(PROFILE.resolve()).encode())
        return digest.hexdigest()
    except OSError:
        return ''


def reusable(result):
    return (result.get('provider') == provider() and
            (provider() == 'arch' or bool(result.get('fingerprint')) and
             result['fingerprint'] == fingerprint()))


def pending_build():
    try:
        return provider() == 'flake' and (CONFIG/'flake.lock').stat().st_mtime_ns > PROFILE.lstat().st_mtime_ns
    except OSError:
        return False


def github_head(source):
    ref = quote(source.get('ref') or 'HEAD', safe='')
    url = f"https://api.github.com/repos/{source['owner']}/{source['repo']}/commits/{ref}"
    # Ask for the SHA alone. Never send local credentials or download a source tree.
    try:
        value = invoke(['curl','-q','-fsSL','--proto','=https','--http1.1','--max-time','6',
                        '-H','Accept: application/vnd.github.sha',url],timeout=8).strip()
        if re.fullmatch('[0-9a-f]{40}',value):
            return value
    except (OSError, RuntimeError, subprocess.TimeoutExpired):
        pass
    # GitHub's anonymous API quota can be shared by an entire network.
    ref = source.get('ref') or 'HEAD'
    refs = [ref] if ref == 'HEAD' or ref.startswith('refs/') else ['refs/heads/'+ref,'refs/tags/'+ref,'refs/tags/'+ref+'^{}']
    url = f"https://github.com/{source['owner']}/{source['repo']}.git"
    try:
        git = subprocess.run([BIN/'git','-c','http.version=HTTP/1.1','-c','credential.helper=',
                              'ls-remote','--exit-code',url,*refs],timeout=9,capture_output=True,
                             text=True,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
        tips = {name:sha for sha,name in (row.split() for row in git.stdout.splitlines())}
        if git.returncode == 0:
            for name in refs:
                sha = tips.get(name+'^{}',tips.get(name,''))
                if re.fullmatch('[0-9a-f]{40}',sha):
                    return sha
    except (OSError, subprocess.TimeoutExpired, ValueError):
        pass
    raise RuntimeError(f"Could not check {source['owner']}/{source['repo']}. Try again later.")


def flake_changes(root):
    lock = root/'flake.lock'
    inputs = remote_inputs(root)
    if not inputs:
        return []
    data = json.loads(lock.read_text())
    before = data['nodes']
    direct = before[data.get('root','root')]['inputs']
    nodes = [before[direct[key]] for key in inputs]
    sources = [node['original'] for node in nodes]
    if all(src.get('type') == 'github' and src.get('host','github.com') == 'github.com'
           and all(re.fullmatch(r'[A-Za-z0-9_.-]+',src.get(k,'')) for k in ('owner','repo'))
           for src in sources):
        with ThreadPoolExecutor(max_workers=4) as pool:
            heads = list(pool.map(github_head,sources))
        return [dict(input=key,before=node['locked']['rev'],after=head)
                for key,node,head in zip(inputs,nodes,heads) if node['locked']['rev'] != head]
    # Non-GitHub flakes use Nix's own resolver with a temporary output lock.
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


def check(cached=None):
    kind = provider()
    stamp = fingerprint()
    if cached and reusable(cached) and 0 <= time.time()-cached.get('timestamp',0) < 120:
        return cached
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
    if stamp != fingerprint():
        raise RuntimeError('Configuration changed during the check. Check again.')
    return dict(provider=kind, changes=changes, fingerprint=stamp, pending=pending_build(),
                timestamp=time.time(), checkedAt=datetime.datetime.now().isoformat(timespec='minutes'))


def prepare_boot(root):
    print('Preparing the next boot. Downloaded packages are reused. You can keep working.',flush=True)
    # Network settings are restricted by the Nix daemon. Pass them to the privileged
    # rebuild only, never change global nix.conf or the current system profile.
    subprocess.run(['sudo','--',BIN/'nixos-rebuild','boot','--flake',
                    str(root)+'#'+socket.gethostname(),'--no-write-lock-file',
                    '--max-jobs','1','--cores','2','--option','http2','false',
                    '--option','max-substitution-jobs','3','--option','http-connections','5'],
                   check=True)
    print('Updates prepared. Restart when ready.')
    return 0


def install(resume=False):
    kind = provider()
    if resume:
        if not pending_build():
            raise RuntimeError('The pending configuration changed. Check again.')
        return prepare_boot(CONFIG.resolve(strict=True))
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
    stat = lock.stat()
    original = lock.read_bytes()
    with tempfile.TemporaryDirectory(dir=root, prefix='.quickintosh-lock-') as work:
        candidate = Path(work)/'flake.lock'
        print('Updating remote inputs…',flush=True)
        subprocess.run([BIN/'nix','--extra-experimental-features','nix-command flakes',
                        'flake','update',*inputs,'--flake',str(root),
                        '--reference-lock-file',str(lock),'--output-lock-file',str(candidate)],check=True)
        if lock.is_symlink() or lock.read_bytes() != original:
            raise RuntimeError('flake.lock changed during update. Check again.')
        if not candidate.exists() or candidate.read_bytes() == original:
            print('Already up to date.')
            return 0
        updated = candidate.read_bytes()
        json.loads(updated)['nodes']
        candidate.chmod(stat.st_mode & 0o777)
        backup = Path(work)/'original'
        backup.write_bytes(original)
        backup.chmod(stat.st_mode & 0o777)
        os.utime(backup,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        candidate.replace(lock)
        try:
            return prepare_boot(root)
        except BaseException:
            if not lock.is_symlink() and lock.read_bytes() == updated:
                backup.replace(lock)
            raise


if __name__ == '__main__':
    if sys.argv[1:] not in (['--install'],['--resume']) or not sys.stdin.isatty() or os.geteuid() == 0:
        raise SystemExit('Review updates in Settings as the desktop user.')
    os.nice(10)
    try:
        with (Path(os.environ['XDG_RUNTIME_DIR'])/'quickintosh-update.lock').open('a') as guard:
            try:
                fcntl.flock(guard,fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise SystemExit('An update is already running.')
            raise SystemExit(install(resume=sys.argv[1]=='--resume'))
    except (RuntimeError,OSError,subprocess.CalledProcessError) as error:
        raise SystemExit('Update failed. '+str(error))
