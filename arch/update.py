#!/usr/bin/env python3
"""Quickintosh generations shared by the installer, Settings and login launcher."""
import argparse
from contextlib import contextmanager, suppress
import datetime
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HOME = Path.home()
ROOT = HOME / '.local/share/quickintosh'
STATE = HOME / '.local/state/quickintosh-arch'
UPDATES = STATE / 'updates'
RECORD = STATE / 'installation.json'
REPOSITORY = 'https://github.com/Quickintosh/quickintosh.git'
NIX = ['nix', '--extra-experimental-features', 'nix-command flakes']
BUSY = ('checking', 'downloading', 'validating', 'applying')
CACHE_URL = 'https://quickintosh.cachix.org'
CACHE_KEY = 'quickintosh.cachix.org-1:B04vWXj0jhmDGZ+w3MRFzVxnrEScH+x6uO9GyOlHp6A='
RELEASES = 'https://github.com/Quickintosh/quickintosh/releases/download/arch-'
STORE = Path('/nix/store')
NIX_CONF_DIR = Path('/etc/nix')
# The trusted cache file, its include in nix.conf and a daemon reload, as root.
CACHE_SCRIPT = '''set -eu
dir=$1
mkdir -p "$dir"
printf '%s' "$2" >"$dir/quickintosh.conf.new"
chmod 644 "$dir/quickintosh.conf.new"
mv -f "$dir/quickintosh.conf.new" "$dir/quickintosh.conf"
grep -qxF '!include quickintosh.conf' "$dir/nix.conf" 2>/dev/null || printf '\\n!include quickintosh.conf\\n' >>"$dir/nix.conf"
systemctl try-restart nix-daemon.service || true
'''


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text())
    except FileNotFoundError:
        return {} if default is None else default


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(value, stream)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def revision(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{40}', value):
        raise ValueError('Invalid Quickintosh revision.')
    return value


def installed():
    data = read(RECORD)
    if data.get('platform') not in ('arch', 'nixos') or not data.get('bundle'):
        raise RuntimeError('Install Quickintosh with the official installer first.')
    return data


def metadata(bundle):
    return read(Path(bundle) / 'update.json')


def phase(name, **values):
    data = read(UPDATES / 'status.json')
    if name != 'downloading':
        data.pop('step', None)
    data.update(phase=name, pid=os.getpid(), changedAt=time.time(), error='', **values)
    write(UPDATES / 'status.json', data)
    print(name, file=sys.stderr, flush=True)


def status():
    data = installed()
    current = metadata(data['bundle'])
    job = read(UPDATES / 'status.json')
    if job.get('phase') in BUSY:
        try:
            os.kill(int(job['pid']), 0)
        except (OSError, KeyError, ValueError):
            job.update(phase='error', error='The update was interrupted. Try again.')
    pending = read(UPDATES / 'pending.json')
    if not complete(pending, data):
        if job.get('phase') not in BUSY:
            job.update(phase='error', error='Incomplete Quickintosh update. Download it again.',
                       available=job.get('available') or pending.get('revision', ''))
        pending = {}
    pending_policy={}
    if pending.get('bundle') and Path(pending['bundle']).is_dir() and not pending.get('systemSetup'):
        pending_policy=application_plan(pending,data)
    can_apply=bool(pending) and not pending.get('systemSetup') and (not pending_policy.get('reasons',pending.get('reasons')) or pending_policy.get('partial') and not pending.get('partiallyApplied'))
    check_error = read(UPDATES / 'check-error.json')
    if check_error and job.get('phase') not in BUSY:
        job['error'] = check_error['error']
    active = current.get('revision') or data.get('revision', '')
    # A locally tested generation has no matching release on the public branch.
    # Its selection is separate from the user's regular download preference.
    local_build = bool(active and data.get('localRevision') == active)
    return dict(provider='quickintosh', installed=active, localBuild=local_build,
                pending=pending, autoDownload=read(UPDATES / 'preferences.json').get('autoDownload', True),
                supported=True, canApplyPrepared=can_apply,pendingPolicy=pending_policy, needsLogin=bool(pending_policy.get('reasons',pending.get('reasons'))), partiallyApplied=bool(pending.get('partiallyApplied')), **job)


def remote_revision():
    # Only the upstream branch can select a revision.
    import urllib.request  # The settings service also loads this file, and most of the time for nothing else.
    request = urllib.request.Request('https://api.github.com/repos/Quickintosh/quickintosh/commits/main',
                                     headers={'Accept': 'application/vnd.github.sha', 'User-Agent': 'Quickintosh-Updater'})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            return revision(response.read(128).decode('ascii').strip())
    except Exception:
        result = subprocess.run(['git', '-c', 'credential.helper=', 'ls-remote', '--exit-code',
                                 REPOSITORY, 'refs/heads/main'], capture_output=True, text=True, timeout=20,
                                env=dict(os.environ, GIT_TERMINAL_PROMPT='0'))
        if result.returncode == 0:
            return revision(result.stdout.split()[0])
        raise RuntimeError('Could not check Quickintosh. Check your connection and try again.')


def pinned_outputs(target):
    # CI publishes the exact store paths of each revision; any doubt means evaluation.
    import urllib.request
    request = urllib.request.Request(RELEASES + revision(target) + '/outputs.json',
                                     headers={'Accept': 'application/json', 'User-Agent': 'Quickintosh-Updater'})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            body = response.read(65537)
        if len(body) > 65536:
            return None
        data = json.loads(body)
        result = {key: data[key] for key in ('bundle', 'arch-mesa')}
    except Exception:
        return None
    patterns = {'bundle': '/nix/store/[a-z0-9]{32}-quickintosh-arch-bundle', 'arch-mesa': '/nix/store/[a-z0-9]{32}-nixGL[A-Za-z]+'}
    if not all(isinstance(result[key], str) and re.fullmatch(pattern, result[key]) for key, pattern in patterns.items()):
        return None
    # Optional apps are path hints only. They need not be distributed by CI.
    for key, name in (("ardia", "quickintosh-ardia"), ("discord", "discord")):
        value = data.get(key)
        if isinstance(value, str) and re.fullmatch(r"/nix/store/[a-z0-9]{32}-" + name + r"-[0-9]+(?:[.][0-9]+)+", value):
            result[key] = value
    return result


def cache_config():
    return 'extra-substituters = ' + CACHE_URL + '\nextra-trusted-public-keys = ' + CACHE_KEY + '\n'


def ensure_binary_cache():
    """Trust the Quickintosh cache on Arch. NixOS configures it in its module."""
    if installed()['platform'] == 'nixos':
        return
    try:
        if (NIX_CONF_DIR / 'quickintosh.conf').read_text() == cache_config():
            return
    except OSError:
        pass
    run(['sudo', '--', 'sh', '-c', CACHE_SCRIPT, 'quickintosh-cache', NIX_CONF_DIR, cache_config()])


def check(force=False):
    before = status()
    if not force and not before.get('error') and 0 <= time.time() - before.get('checkedAtEpoch', 0) < 300:
        return before
    try:
        target = remote_revision()
    except Exception as error:
        write(UPDATES / 'check-error.json', dict(error=str(error), timestamp=time.time()))
        raise
    job = read(UPDATES / 'status.json')
    job.update(available=target if target != before['installed'] else '',
               checkedAt=datetime.datetime.now().isoformat(timespec='minutes'), checkedAtEpoch=time.time())
    write(UPDATES / 'status.json', job)
    (UPDATES / 'check-error.json').unlink(missing_ok=True)
    return status()


@contextmanager
def guard():
    (ROOT / 'builds').mkdir(parents=True, exist_ok=True)
    with (ROOT / 'builds/install.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('Another Quickintosh installation or update is running.')
        yield


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def run(args, **options):
    return subprocess.run([str(arg) for arg in args], check=True, **options)


def remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def source_ref(target, stream):
    """Use committed Git objects only. Never fetch into the user's checkout."""
    target = revision(target)
    fallback = "github:Quickintosh/quickintosh/" + target
    git = shutil.which("git")
    if not git:
        return fallback
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="https:file",
               # A fetch would otherwise detach "git maintenance run --auto", which keeps writing
               # after this returns, outside the update lock. The cache is compacted below instead.
               GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="maintenance.auto", GIT_CONFIG_VALUE_0="false",
               GIT_CONFIG_KEY_1="gc.auto", GIT_CONFIG_VALUE_1="0")
    repo = HOME / "quickintosh"
    cache = ROOT / "updates" / "source.git"

    def command(directory, *args, timeout=8):
        return subprocess.run([git, "-C", str(directory), *args], env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=stream, timeout=timeout, check=True)

    def contains(directory, commit=target):
        if not directory.is_dir():
            return False
        try:
            command(directory, "cat-file", "-e", commit + "^{commit}")
            return True
        except (OSError, subprocess.SubprocessError):
            return False

    try:
        if (repo / ".git").is_dir() and contains(repo):
            stream.write("Source: local commit (working tree excluded)\n")
            return "git+" + repo.as_uri() + "?shallow=1&rev=" + target
        if not contains(cache):
            cache.mkdir(mode=0o700, parents=True, exist_ok=True)
            if not (cache / "HEAD").exists():
                command(cache, "init", "--bare", "--quiet", "--initial-branch=snapshot")
                # Seed the first delta locally if the last installed revision is
                # present. Never write refs, locks or config into the checkout.
                previous = installed().get("revision", "")
                if re.fullmatch("[0-9a-f]{40}", previous or "") and contains(repo, previous):
                    try:
                        command(cache, "fetch", "--quiet", "--no-tags", "--depth=1",
                                repo.as_uri(), "+" + previous + ":refs/heads/snapshot", timeout=120)
                    except (OSError, subprocess.SubprocessError):
                        stream.write("Local seed unavailable; fetching directly.\n")
            stream.write("Source: incremental fetch of upstream commit\n")
            stream.flush()
            command(cache, "-c", "fetch.fsckObjects=true", "fetch", "--quiet", "--no-tags",
                    "--depth=1", "--no-recurse-submodules", REPOSITORY,
                    "+" + target + ":refs/heads/snapshot", timeout=3600)
            # Compact only the private shallow mirror, under the update lock.
            # Never run GC in the developer checkout or the system Nix store.
            with suppress(OSError, subprocess.SubprocessError):
                packs = (cache / 'objects/pack').glob('*.pack')
                if sum(pack.stat().st_size for pack in packs) > 512 * 1024**2:
                    if shutil.disk_usage(cache).free > 1024**3:
                        command(cache, 'gc', '--prune=now', '--quiet', timeout=180)
        return "git+" + cache.as_uri() + "?shallow=1&rev=" + target
    except (OSError, subprocess.SubprocessError) as error:
        stream.write("Git source unavailable, using GitHub archive: " + str(error) + "\n")
        return fallback


def build_tail(path):
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 4096))
        return stream.read().decode(errors="replace")[-1800:]


def check_space(*paths):
    # A floor for transaction metadata and rollback, not a build-size estimate.
    for path in paths:
        if shutil.disk_usage(path).free < 512 * 1024**2:
            raise RuntimeError(f'Low disk space on {path}. Free space before updating Quickintosh.')


def release_links(folder):
    # Never recurse through arbitrary directories or delete Nix outputs.
    if folder.is_symlink():
        if folder.readlink().parent == STORE:
            folder.unlink()
    elif folder.is_dir():
        for name in ('bundle', 'graphics', 'ardia', 'discord'):
            link = folder / name
            if link.is_symlink() and link.readlink().parent == STORE:
                link.unlink()
        with suppress(OSError):
            folder.rmdir()


def retire_updates(current, previous, pending):
    root = ROOT / 'updates'
    if root.is_symlink() or not root.is_dir():
        return
    keep = set()
    for record in (current, previous, pending):
        keep.add(record.get('revision'))
        keep.add(record.get('desktopRevision'))
        for value in record.values():
            if isinstance(value, str) and value.startswith(str(root) + '/'):
                keep.add(Path(value).relative_to(root).parts[0])
    for stage in root.iterdir():
        if (stage.name in keep or not re.fullmatch('[0-9a-f]{40}', stage.name)
                or stage.is_symlink() or not stage.is_dir()):
            continue
        for item in stage.iterdir():
            if re.fullmatch(r'closure(?:-[0-9a-f]{16})?', item.name):
                release_links(item)
            elif item.name == 'live-bundle' and item.is_symlink() and item.readlink().parent == STORE:
                item.unlink()
        (stage / 'candidate.json').unlink(missing_ok=True)
        with suppress(OSError):
            stage.rmdir()


def complete(candidate, data):
    if 'selection' not in candidate:
        return True  # Local builds have their own activation checks.
    selection = {key: bool(data.get(key)) for key in ('graphics', 'ardia', 'discord')}
    required = ['bundle'] + [key for key in selection if selection[key]]
    return (candidate['selection'] == selection and
            all(selected or key not in candidate for key, selected in selection.items()) and
            all(isinstance(candidate.get(k), str) and Path(candidate[k]).is_dir()
                and Path(candidate[k]).resolve().parent == STORE for k in required)
            and metadata(candidate['bundle']).get('revision') == candidate.get('revision'))


def prepare(target):
    target = revision(target)
    data = installed()
    stage = ROOT / 'updates' / target
    saved = read(stage / 'candidate.json')
    selection = {key: bool(data.get(key)) for key in ('graphics', 'ardia', 'discord')}
    if saved.get('revision') == target and 'selection' in saved and complete(saved, data):
        return saved
    stage.mkdir(parents=True, exist_ok=True)
    check_space(stage, STORE)
    closure = stage / 'closure'
    if closure.exists() or closure.is_symlink():
        closure = stage / ('closure-' + os.urandom(8).hex())
    try:
        return build_candidate(target, stage, selection, closure)
    except BaseException:
        with suppress(OSError):
            release_links(closure)
        raise


def build_candidate(target, stage, selection, closure):
    data = selection
    phase('downloading', target=target, step='metadata')
    packages = {'bundle': 'p.arch'}
    for key, package in (('ardia', 'ardia'), ('discord', 'discord-client')):
        if data.get(key):
            packages[key] = 'p.' + package
    if data.get('graphics'):
        packages['graphics'] = 'p.arch-mesa'
    cores = str(max(1,min(4,(os.cpu_count() or 2)//2)))
    started = time.monotonic()
    pinned = pinned_outputs(target)
    # Reuse optional packages only when their exact output already exists.
    if pinned and any(key not in pinned or not Path(pinned[key]).is_dir()
                      for key in ('ardia', 'discord') if key in packages):
        pinned = None
    log = UPDATES / 'build.log'
    log.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    def mark(stream, message):
        stream.write(f'[{time.monotonic()-started:.2f}s] {message}\n')
        stream.flush()

    with log.open('w') as stream:
        stream.write('Quickintosh ' + target + '\n')
        stream.flush()
        if pinned:
            phase('downloading', target=target, step='binary')
            mark(stream, 'Pinned outputs: installing exact store paths')
            # Exact paths from CI: substitute only, never build locally.
            remove(closure)
            closure.mkdir()
            try:
                for key in packages:
                    path = pinned['arch-mesa' if key == 'graphics' else key]
                    run(NIX + ['build', '--max-jobs', '0', '--out-link', str(closure / key), path], stdout=stream, stderr=stream)
            except subprocess.CalledProcessError as error:
                stream.write('Cached Quickintosh is unavailable (' + str(error) + '). Building from source.\n')
                stream.flush()
                remove(closure)
                pinned = None
            else:
                if not all((closure / key).resolve().parent == STORE for key in packages):
                    raise RuntimeError('Incomplete Quickintosh build result.')
        if not pinned:
            if closure.is_dir() and not closure.is_symlink():
                shutil.rmtree(closure)
            phase('downloading', target=target, step='source')
            mark(stream, 'Preparing source')
            ref = source_ref(target, stream)
            phase('downloading', target=target, step='build')
            mark(stream, 'Nix evaluation and build')
            entries = ' '.join('{ name = "' + key + '"; path = ' + value + '; }' for key, value in packages.items())
            expression = ('let f = builtins.getFlake ' + json.dumps(ref) + '; p = f.packages.x86_64-linux; in '
                          'f.inputs.nixpkgs.legacyPackages.x86_64-linux.linkFarm "quickintosh-update" [ ' + entries + ' ]')
            # One evaluation and one GC root cover the complete desktop and selected apps.
            command = NIX + ['build', '--json', '--out-link', str(closure), '--no-write-lock-file',
                             '--max-jobs', cores, '--cores', cores, '--expr', expression]
            try:
                result = run(command, stdout=subprocess.PIPE, stderr=stream, text=True)
            except subprocess.CalledProcessError as error:
                tail = build_tail(log)
                raise RuntimeError('Quickintosh build failed. ' + tail + '\nLog: ' + str(log)) from error
            outputs = json.loads(result.stdout)
            if len(outputs) != 1 or closure.resolve().parent != STORE:
                raise RuntimeError('Incomplete Quickintosh build result.')
        mark(stream, 'Store paths ready')
    candidate = dict(revision=target, selection=selection, **{key: str(closure / key) for key in packages})
    if not complete(candidate, selection):
        raise RuntimeError('The downloaded Quickintosh revision does not match the requested version.')
    phase('validating')
    bundle = Path(candidate['bundle']).resolve()
    # This is the same validation used during the initial installation.
    sys.path.insert(0, str(bundle / 'arch'))
    standalone = module(bundle / 'arch/standalone.py', 'quickintosh_standalone')
    standalone.validate(bundle, candidate.get('graphics'))
    with log.open('a') as stream:
        mark(stream, 'Validation complete')
    write(stage / 'candidate.json', candidate)
    return candidate


def session_running():
    runtime = os.environ.get('XDG_RUNTIME_DIR')
    if not runtime:
        return False
    with (Path(runtime) / 'quickintosh-session.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            return False
        except BlockingIOError:
            return True


def login_lock_held():
    """Only the login supervisor can apply while holding the session lock."""
    try:
        fd = int(os.environ.get('QUICKINTOSH_LOGIN_LOCK_FD', '-1'))
        expected = (Path(os.environ['XDG_RUNTIME_DIR']) / 'quickintosh-session.lock').stat()
        actual = os.fstat(fd)
        if (actual.st_dev, actual.st_ino) != (expected.st_dev, expected.st_ino):
            return False
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except (OSError, KeyError, ValueError):
        return False


def tree_contents(path):
    return {str(p.relative_to(path)): p.read_bytes() for p in path.rglob('*') if p.is_file()}


def restart_reasons(candidate, data):
    before, after = Path(data['bundle']), Path(candidate['bundle'])
    checks = [('runtime/bin/Hyprland', 'Compositor'), ('geometry', 'Compositor plugins'),
              ('glass', 'Glass plugin'), ('window-frames', 'Window frame capture plugin'), ('runtime/bin/start-hyprland', 'Session launcher'),
              ('runtime/libexec/xdg-desktop-portal-hyprland', 'Desktop portal'),
              ('runtime/lib/xdg-desktop-portal-hyprland', 'Desktop portal')]
    reasons = [label for part, label in checks
               if ((before / part).exists() or (after / part).exists())
               and (before / part).resolve() != (after / part).resolve()]
    if ((before/'hypr').resolve() != (after/'hypr').resolve() and
            tree_contents(before / 'hypr') != tree_contents(after / 'hypr')):
        reasons.append('Desktop configuration')
    if candidate.get('graphics') and Path(candidate['graphics']).resolve() != Path(data.get('graphics') or candidate['graphics']).resolve():
        reasons.append('Graphics wrapper')
    return sorted(set(reasons))


def application_plan(candidate, data):
    reasons=restart_reasons(candidate,data)
    hard=[reason for reason in reasons if reason not in ('Desktop configuration','Window frame capture plugin')]
    if 'Compositor' in hard and 'Window frame capture plugin' in reasons:hard.append('Window frame capture plugin')
    return dict(reasons=hard,reloadConfig=bool(set(reasons)&{'Desktop configuration','Window frame capture plugin'}) and not hard,
                partial=bool(hard) and 'Compositor' not in hard and 'Graphics wrapper' not in hard)


def partial_candidate(candidate, data):
    """Immutable hybrid: new shell/apps with the currently running desktop files."""
    with tempfile.TemporaryDirectory(prefix='quickintosh-live-') as directory:
        root=Path(directory)
        new,old=Path(candidate['bundle']),Path(data['bundle'])
        desktop={'hypr','geometry','glass','window-frames','window-controls'}
        for entry in new.iterdir():
            source=old/entry.name if entry.name in desktop else entry
            if source.exists():(root/entry.name).symlink_to(source.resolve())
        for name in desktop:
            if not (root/name).exists() and (old/name).exists():(root/name).symlink_to((old/name).resolve())
        result=run(NIX+['store','add-path',str(root)],capture_output=True,text=True)
        bundle=result.stdout.strip()
        rootlink=ROOT/'updates'/candidate['revision']/'live-bundle'
        rootlink.parent.mkdir(parents=True,exist_ok=True)
        run(NIX+['build','--out-link',str(rootlink),'--expr','builtins.storePath '+json.dumps(bundle),'--impure'],stdout=subprocess.DEVNULL)
        if Path(bundle).parent!=Path('/nix/store'):raise RuntimeError('Invalid prepared live generation.')
        return dict(candidate,bundle=bundle)


def mapped_window_plugins(cli):
    # Hyprland requires the exact load path. Older updaters sometimes left the
    # minimize listener loaded from a previous, byte-identical Nix generation.
    instances = query([cli, 'instances', '-j'])
    pid = next((i['pid'] for i in instances if i['instance'] == os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')), None)
    if not pid:
        return set()
    try:
        maps = Path('/proc', str(int(pid)), 'maps').read_text(errors='replace')
    except OSError:
        return set()
    return {Path(line.split()[-1]) for line in maps.splitlines()
            if '/nix/store/' in line and '-quickintosh-window-frames-' in line and line.endswith('.so')}


def sync_window_plugins(before, after):
    """Both the frame command and minimize listeners detach on plugin exit."""
    old_dir, new_dir = [(Path(bundle)/'window-frames/lib').resolve() for bundle in (before, after)]
    if old_dir == new_dir:
        return
    cli = ROOT/'bin/hyprctl'
    plugins = query([cli, 'plugins', 'list', '-j'])
    loaded = {p['name'] for p in plugins}
    mapped = mapped_window_plugins(cli)
    for name in ('quickintosh-window-frames', 'quickintosh-minimize'):
        old, new = old_dir/(name+'.so'), new_dir/(name+'.so')
        if name in loaded:
            paths = {p for p in mapped if p.name == old.name}
            if paths == {new}:
                continue
            if old not in paths and len(paths) == 1:
                actual = next(iter(paths))
                if not old.is_file() or actual.read_bytes() != old.read_bytes():
                    raise RuntimeError(f'Unexpected loaded version of {name}.')
                old = actual
            result = run([cli, 'plugin', 'unload', old], capture_output=True, text=True, timeout=8)
            if result.stdout.strip() != 'ok':
                raise RuntimeError(f'Unable to unload {name}.')
        if new.is_file():
            result = run([cli, 'plugin', 'load', new], capture_output=True, text=True, timeout=8)
            if result.stdout.strip() != 'ok':
                raise RuntimeError(f'Unable to load {name}.')


def reload_desktop():
    result=run([ROOT/'bin/hyprctl','reload'],capture_output=True,text=True,timeout=15)
    errors=run([ROOT/'bin/hyprctl','configerrors'],capture_output=True,text=True,timeout=10).stdout.strip()
    if 'error' in result.stdout.lower() or errors:raise RuntimeError(errors or result.stdout)


def system_setup_required(candidate, data):
    """A changed NixOS login module requires administrator preparation."""
    if data['platform'] != 'nixos':
        return False
    old = Path(data['bundle']) / 'arch/session.nix'
    new = Path(candidate['bundle']) / 'arch/session.nix'
    if old.read_bytes() == new.read_bytes():
        return False
    bundle = Path(candidate['bundle']).resolve()
    result = subprocess.run([bundle/'runtime/bin/python3', '-I', bundle/'arch/standalone.py',
                             '--check-registered'], timeout=15, stdout=subprocess.DEVNULL)
    return result.returncode != 0


def setup_system(candidate):
    data = installed()
    if not complete(candidate, data):
        raise RuntimeError('Incomplete Quickintosh update. Download it again.')
    bundle = Path(candidate['bundle']).resolve(strict=True)
    previous = (Path(data['bundle']) / 'arch/session.nix').resolve(strict=True)
    sys.path.insert(0, str(bundle / 'arch'))
    registration = module(bundle / 'arch/register.py', 'quickintosh_registration')
    try:
        config = registration.configuration(Path('/etc/nixos/configuration.nix'))
    except PermissionError:
        config = None
    if config is not None and config.stat().st_uid == os.geteuid():
        registration.nixos(config, STATE/'nixos-backups', previous=previous.read_text())
    else:
        run(['sudo', '--', bundle/'runtime/bin/python3', '-I', bundle/'arch/register.py', 'nixos', previous])
    write(UPDATES/'pending.json', dict(candidate, systemSetup=True, rebootRequired=True, applyAt='login', reasons=['System integration']))
    phase('ready', target=candidate['revision'], reasons=['System integration'])
    print('Quickintosh system integration is prepared. Restart the computer when convenient.', flush=True)


def install_login_hook(candidate):
    """Bootstrap deferred updates even when the installed launcher predates them."""
    data = installed()
    bundle = Path(candidate['bundle']).resolve(strict=True)
    activation_module = module(bundle/'arch/install.py', 'quickintosh_login_bootstrap')
    activation = activation_module.Activation(HOME, data['platform'])
    # The new launcher may need this unit before the first full activation.
    target = HOME/'.config/systemd/user/quickintosh-graphical-session.target'
    if not target.exists() and not target.is_symlink() and hasattr(activation_module, 'GRAPHICAL_TARGET'):
        activation.put(target, activation_module.GRAPHICAL_TARGET)
    # Install the helper before its caller. Keep the selected desktop, compositor
    # and all their paths unchanged until the next complete activation.
    activation.put(ROOT/'update.py', (bundle/'arch/update.py').read_text(), True)
    activation.put(ROOT/'launcher.py', (bundle/'arch/launcher.py').read_text(), True)


def query(args, missing=None):
    """JSON from a desktop command. Clients can report errors on stdout and exit 0."""
    reply = run(args, capture_output=True, text=True, timeout=8).stdout.strip()
    if missing is not None and reply == 'Target not found.':
        return missing
    try:
        return json.loads(reply)
    except ValueError:
        raise RuntimeError('Unexpected reply from ' + ' '.join([Path(args[0]).name, *args[1:]]) + ': ' + (reply[:200] or 'empty'))


def wallpaper_state(command):
    """The wallpaper the user chose, without what changes on its own."""
    config = read(HOME / '.config/quickintosh/shell-config.json').get('wallpaper', {})
    choices = ['lockscreenPath', 'videoHeight', 'videoFps']
    displays = config.get('perDisplay') or {}
    slideshow = config.get('shuffleEnabled') or any(x.get('cycling') for x in (config, *displays.values()))
    if not slideshow:
        choices += ['path', 'pathLight', 'pathDark', 'videoPath', 'perDisplay', 'engine']
    # A new version can write its default options. Only choices are compared.
    wallpaper = {key: config[key] for key in choices if config.get(key)}
    # The shell loads its video service on demand, so a still image has none.
    video = query(command + ['wallpaperVideo', 'state'], missing={'streams': []})
    # A failed conversion keeps playing the original file and needs no waiting.
    if video.get('busy'):
        raise RuntimeError('Wait for the wallpaper operation to finish before updating.')
    return dict(wallpaper=wallpaper, streams=[] if slideshow else sorted(x['path'] for x in video['streams']))


def shell_state():
    data = installed()
    command = [ROOT / 'bin/quickintosh', 'ipc', 'call']
    state = run(command + ['rice', 'status'], capture_output=True, text=True, timeout=8).stdout.strip()
    if state != 'ready':
        raise RuntimeError('Quickintosh is not ready.')
    processes = query([ROOT / 'bin/quickintosh', 'list', '--all', '-j'])
    shell = (Path(data['bundle']) / 'shell/shell.qml').resolve()
    mains = [p for p in processes if p['config_path'].endswith('/shell.qml') and '-quickintosh-source-' in p['config_path']]
    if len(mains) != 1 or Path(mains[0]['config_path']).resolve() != shell:
        raise RuntimeError('The selected Quickintosh generation is not running.')
    monitors = query([ROOT / 'bin/hyprctl', '-j', 'monitors'])
    return dict(monitors=sorted((x['name'], x['width'], x['height'], x['scale'], x['refreshRate']) for x in monitors),
                **wallpaper_state(command))


def restart_shell():
    # setsid alone leaves the desktop in the transient updater's cgroup.
    # A scope inherits the live Wayland environment and outlives the launcher.
    # The default app.slice lets systemd-oomd kill the whole desktop when memory
    # runs out; session.slice is where systemd keeps the session's own parts.
    run(['systemd-run', '--user', '--scope', '--slice=session.slice', '--collect', '--quiet',
         ROOT / 'bin/rice-shell', 'restart'], timeout=100)


def preflight_shell_state():
    try:
        return shell_state()
    except subprocess.TimeoutExpired as error:
        # Only recover a stalled shell IPC endpoint, never an unrelated
        # compositor or wallpaper query. Do not restart during verification.
        if list(error.cmd)[-3:] != ['call', 'rice', 'status']:
            raise
    print('Quickintosh is not responding. Restarting the shell before activation.', flush=True)
    restart_shell()
    return shell_state()


def activate(candidate, live=False, reload_config=False):
    data = installed()
    revision(candidate['revision'])
    if not complete(candidate, data):
        raise RuntimeError('Incomplete Quickintosh update. Download it again.')
    check_space(ROOT, STATE)
    bundle = Path(candidate['bundle']).resolve(strict=True)
    if bundle.parent != Path('/nix/store'):
        raise RuntimeError('Prepared Quickintosh package is no longer available.')
    if metadata(bundle).get('revision') not in (None, candidate['revision']):
        raise RuntimeError('Prepared Quickintosh revision changed.')
    sys.path.insert(0, str(bundle / 'arch'))
    activation_module = module(bundle / 'arch/install.py', 'quickintosh_activation')
    activation = activation_module.Activation(HOME, data['platform'])
    expected = preflight_shell_state() if live else None
    original = RECORD.read_bytes()
    backup = activation.backup
    backup.mkdir(parents=True, exist_ok=True, mode=0o700)
    (backup / 'installation.json').write_bytes(original)
    config = HOME / '.config/quickintosh/shell-config.json'
    if config.exists():
        shutil.copy2(config, backup / config.name)
    extras = {'QUICKINTOSH_ARDIA_PACKAGE': candidate.get('ardia', data.get('ardia', '')),
              'QUICKINTOSH_DISCORD_PACKAGE': candidate.get('discord', data.get('discord', ''))}
    def verify():
        activation.data['revision'] = candidate['revision']
        if (ROOT/'updates'/candidate['revision']/'live-bundle').resolve() == bundle:
            activation.data['desktopRevision'] = data.get('desktopRevision') or data.get('revision')
        else:
            activation.data.pop('desktopRevision', None)
        if candidate.get('localBuild') is True:
            activation.data['localRevision'] = candidate['revision']
        else:
            activation.data.pop('localRevision', None)
        activation.save()
        if not live:
            return
        if reload_config:
            sync_window_plugins(Path(data['bundle']).resolve(),bundle)
            reload_desktop()
        restart_shell()
        deadline = time.monotonic() + 50
        while True:
            try:
                if shell_state() != expected:
                    raise RuntimeError('Display or wallpaper changed during activation.')
                break
            except Exception:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(1)
        time.sleep(2)
        if shell_state() != expected:
            raise RuntimeError('The updated shell is unstable.')
    previous_env = {key: os.environ.get(key) for key in extras}
    os.environ.update(extras)
    phase('applying', target=candidate['revision'])
    try:
        activation.activate(bundle, Path(candidate['graphics']) if candidate.get('graphics') else None,
                            finalize=verify, source=Path(candidate['bundle']))
    except BaseException:
        if live:
            if reload_config:
                sync_window_plugins(bundle,Path(data['bundle']).resolve())
                reload_desktop()
            restart_shell()
        raise
    finally:
        for key, value in previous_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
    (UPDATES / 'pending.json').unlink(missing_ok=True)
    phase('installed', available='', target=candidate['revision'], reasons=[])
    # Only after a verified full activation. A hybrid still needs its old desktop.
    if 'selection' in candidate and Path(candidate['bundle']).parent.parent == ROOT/'updates'/candidate['revision']:
        with suppress(OSError, ValueError):
            retire_updates(installed(), data, read(UPDATES/'pending.json'))
    # New timer units are picked up without restarting host services or apps.
    subprocess.run(['systemctl', '--user', 'daemon-reload'], check=False)
    subprocess.run(['systemctl', '--user', 'start', 'quickintosh-update.timer'], check=False)
    print('Quickintosh updated successfully.' if live else 'Quickintosh installed. The new version will start at login.', flush=True)


def apply(candidate, next_login=False):
    data = installed()
    if not complete(candidate, data):
        raise RuntimeError('Incomplete Quickintosh update. Download it again.')
    if system_setup_required(candidate, data):
        install_login_hook(candidate)
        previous = read(UPDATES/'pending.json')
        prepared = previous.get('revision') == candidate['revision'] and previous.get('rebootRequired', False)
        write(UPDATES/'pending.json', dict(candidate, systemSetup=True, rebootRequired=prepared, applyAt='login', reasons=['System integration']))
        phase('ready', target=candidate['revision'], reasons=['System integration'])
        print('Quickintosh is downloaded. Prepare system integration before applying it.', flush=True)
        return
    running = session_running()
    plan=application_plan(candidate,data) if running else dict(reasons=[],reloadConfig=False,partial=False)
    reasons=plan['reasons']
    own_session = bool(os.environ.get('HYPRLAND_INSTANCE_SIGNATURE') and os.environ.get('WAYLAND_DISPLAY'))
    if next_login or reasons or running and not own_session:
        previous_pending=read(UPDATES/'pending.json')
        already_partial=previous_pending.get('revision')==candidate['revision'] and previous_pending.get('partiallyApplied',False)
        install_login_hook(candidate)
        write(UPDATES / 'pending.json', dict(candidate, reasons=reasons, applyAt='login',partiallyApplied=already_partial))
        if running and own_session and not next_login and plan['partial'] and not already_partial:
            live_candidate=partial_candidate(candidate,data)
            previous_session=os.environ.get('QUICKINTOSH_SESSION')
            os.environ['QUICKINTOSH_SESSION']='1'
            try:activate(live_candidate,live=True)
            finally:
                if previous_session is None:os.environ.pop('QUICKINTOSH_SESSION',None)
                else:os.environ['QUICKINTOSH_SESSION']=previous_session
            write(UPDATES/'pending.json',dict(candidate,reasons=reasons,applyAt='login',partiallyApplied=True))
        phase('ready', target=candidate['revision'], reasons=reasons)
        print('Quickintosh is ready for your next login. Sign out when convenient. A full reboot is not required.', flush=True)
        return
    if running:
        # D-Bus launched terminals can lose QUICKINTOSH_SESSION. Exact shell
        # generation and compositor probes below verify the active session.
        previous = os.environ.get('QUICKINTOSH_SESSION')
        os.environ['QUICKINTOSH_SESSION'] = '1'
        try:
            if plan['reloadConfig']:activate(candidate,live=True,reload_config=True)
            else:activate(candidate,live=True)
        finally:
            if previous is None:
                os.environ.pop('QUICKINTOSH_SESSION', None)
            else:
                os.environ['QUICKINTOSH_SESSION'] = previous
    else:
        # A login can begin while packages are downloading. Serialize the short
        # activation, then let its launcher select the completed generation.
        runtime = os.environ.get('XDG_RUNTIME_DIR')
        if not runtime:
            raise RuntimeError('A systemd login session is required to apply Quickintosh.')
        with (Path(runtime) / 'quickintosh-session.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                install_login_hook(candidate)
                write(UPDATES / 'pending.json', dict(candidate, reasons=[], applyAt='login'))
                phase('ready', target=candidate['revision'])
                return
            activate(candidate)


def perform(command, target=None):
    with guard():
        try:
            if command == 'auto':
                state = status()
                if (not state['autoDownload'] or state.get('localBuild') or
                        state.get('pending', {}).get('localBuild') is True):
                    return
                pending = state.get('pending', {})
                if pending.get('revision') and complete(pending, installed()) and pending.get('bundle') and Path(pending['bundle']).is_dir() and not target:
                    target = check(True).get('available')
                    if not target or target == pending['revision']:
                        return
            if command == 'login':
                candidate = read(UPDATES / 'pending.json')
                if candidate and complete(candidate, installed()) and (login_lock_held() or not session_running()) and not system_setup_required(candidate, installed()):
                    activate(candidate)
                return
            if command in ('apply', 'setup'):
                candidate = read(UPDATES / 'pending.json')
                if not candidate:
                    raise RuntimeError('No prepared Quickintosh update.')
                if command == 'setup':
                    setup_system(candidate)
                    return
            else:
                prepared=read(UPDATES/'pending.json')
                if command == 'install' and prepared and not complete(prepared, installed()):
                    target = target or prepared['revision']
                    prepared = None
                if command=='install' and prepared and (not target or prepared.get('revision')==target):
                    apply(prepared)
                    return
                if not target:
                    recent = status()
                    phase('checking')
                    # Reuse a positive check from Settings only for the brief
                    # interval between showing the offer and clicking Install.
                    if (command != 'auto' and recent.get('available') and not recent.get('error')
                            and 0 <= time.time()-recent.get('checkedAtEpoch', 0) < 60):
                        target = revision(recent['available'])
                    else:
                        target = check(True).get('available')
                if not target or target == status()['installed']:
                    phase('installed', available='')
                    return
                if command == 'install' and sys.stdin.isatty():
                    try:
                        ensure_binary_cache()
                    except (OSError, subprocess.CalledProcessError) as error:
                        print('Could not enable the Quickintosh binary cache (' + str(error) + '). The update will be slower.', file=sys.stderr, flush=True)
                candidate = prepare(target)
            apply(candidate, next_login=command in ('download', 'auto'))
            pending = read(UPDATES/'pending.json')
            if command == 'install' and sys.stdin.isatty() and pending.get('systemSetup') and not pending.get('rebootRequired'):
                setup_system(candidate)
        except BaseException as error:
            phase('error')
            job = read(UPDATES / 'status.json')
            job['error'] = str(error) or 'The update was interrupted. Try again.'
            write(UPDATES / 'status.json', job)
            raise


def launch(command):
    if command not in ('download', 'install', 'apply'):
        raise ValueError('Unknown update action.')
    # This process survives the Settings window and the shell being restarted.
    args = ['systemd-run', '--user', '--collect', '--unit=quickintosh-update-job',
            '--property=Nice=10', '--property=CPUWeight=20', '--property=IOWeight=20',
            '--property=IOSchedulingClass=idle', '--property=CPUQuota=200%']
    for name in ('QUICKINTOSH_SESSION', 'HYPRLAND_INSTANCE_SIGNATURE', 'WAYLAND_DISPLAY',
                 'DBUS_SESSION_BUS_ADDRESS', 'XDG_RUNTIME_DIR', 'PATH'):
        if name in os.environ:
            args.append('--setenv=' + name)
    run(args + [sys.executable, '-I', str(Path(__file__).resolve()), command])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['status', 'check', 'download', 'install', 'apply', 'login', 'auto', 'configure', 'launch', 'setup'])
    parser.add_argument('action', nargs='?')
    parser.add_argument('--revision')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--auto-download', choices=['true', 'false'])
    args = parser.parse_args(argv)
    def interrupted(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    if os.geteuid() == 0:
        raise RuntimeError('Run Quickintosh updates as your desktop user.')
    if args.command == 'status':
        result = status()
    elif args.command == 'check':
        result = check(True)
    elif args.command == 'configure':
        if args.auto_download is None:
            parser.error('--auto-download is required')
        write(UPDATES / 'preferences.json', dict(autoDownload=args.auto_download == 'true'))
        result = status()
    elif args.command == 'launch':
        launch(args.action)
        result = dict(started=True)
    else:
        perform(args.command, args.revision)
        result = status()
    if args.json:
        print(json.dumps(result))
    elif args.command in ('check', 'status', 'configure'):
        print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (Exception, KeyboardInterrupt) as error:
        print('Quickintosh update failed. ' + str(error), file=sys.stderr)
        raise SystemExit(1)
