"""The installing user's side of install and uninstall.

  home.py before            record what already exists, at the start of an install
  home.py after             record what the install created, at its end
  home.py purge SETUP       uninstall: restore managed files and remove what Quickintosh created

Removed on purge: entries the install created, and Quickintosh's own folders created after it. Anything
that existed before the install, or that another app created later, is kept.
"""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HOME = Path.home()
STATE = HOME/'.local/state/quickintosh-install'
WATCHED = ('', '.config', '.local/share', '.local/state', '.cache', '.local/bin', '.var/app', '.config/systemd/user',
           '.local/share/applications', '.local/share/dbus-1/services', '.local/share/wayland-sessions',
           '.local/share/xdg-desktop-portal', '.local/share/xdg-desktop-portal/portals', '.config/xdg-desktop-portal',
           '.config/autostart', '.config/fontconfig/conf.d', '.local/share/icons', '.local/share/themes',
           'Pictures',  # the desktop makes Pictures/Screenshots, also inside a Pictures folder that was there
           '.local/share/flatpak',  # listed before anything asks Flatpak: asking turns it into a repository
           '.local/share/nautilus', '.local/share/nautilus/scripts')  # Finder's actions, also in a Nautilus folder that was there
# Quickintosh's own paths, also when created after the install by the running desktop.
OWNED = ('.local/share/quickintosh', '.local/state/quickintosh', '.local/state/quickintosh-arch', '.local/state/nixos-rice',
         '.local/state/quickintosh-install', '.config/quickintosh', '.cache/quickintosh', '.cache/quickshell',
         '.cache/nix', '.local/state/nix', '.nix-profile', '.nix-defexpr', '.nix-channels', '.local/state/home-manager')
OWNED_PREFIX = ('quickintosh', 'start-quickintosh', 'rice-', 'org.quickintosh.')
# Nix's own folders: a person may have had Nix before, so these follow the picture of the home folder.
NIX_OWNED = ('.cache/nix', '.local/state/nix', '.nix-profile', '.nix-defexpr', '.nix-channels', '.local/state/home-manager')
# The installer lists these folders before it creates anything (QUICKINTOSH_EARLY): the install's own folders
# and Nix's appear before the full picture of the home folder can be taken.
EARLY_SCOPE = ('', '.local', '.local/share', '.local/state', '.cache', '.config')
# What the running desktop leaves behind: state of the programs it ships (Finder, Hyprland, the shell, the theme
# generator), the session's settings and audio state, and caches. Removed only when it did not exist before.
SESSION_TRACES = ('.cache', '.local/share/nautilus', '.config/nautilus', '.local/share/hyprland', '.local/state/infinite-desktop',
                  '.config/macos-shell', '.config/matugen', '.config/noctalia-legacy', '.local/state/noctalia',
                  '.local/state/wireplumber', '.config/pulse', '.config/dconf', '.config/glib-2.0',
                  '.config/user-dirs.dirs', '.config/user-dirs.locale', '.xsession-errors', '.xsession-errors.old')
WATCHED_ROOTS = ('', '.', '.local', '.local/share', '.config')
# Pictures taken by releases before these were listed: what is in them is the person's.
LISTED_LATER = ('Pictures', '.local/share/flatpak', '.local/share/nautilus', '.local/share/nautilus/scripts')
# Launchers and service files the desktop generates point into the Nix store.
GENERATED_IN = ('.local/share/applications', '.local/share/dbus-1/services', '.config/autostart', '.config/systemd/user',
                '.local/share/nautilus/scripts')
FLATPAKS = ('com.spotify.Client',)
# Shared folders: removed only when empty, never with contents.
CONTAINERS = {w for w in WATCHED if w} | {str(p) for w in WATCHED if w for p in Path(w).parents if str(p) != '.'}


def entries():
    found = set()
    for folder in WATCHED:
        base = HOME/folder
        try:
            for child in base.iterdir():
                found.add(str(child.relative_to(HOME)))
        except OSError:
            continue
    return found


def flatpaks():
    """Installed Flatpak apps and remotes. Asking must not create Flatpak's own folders in the home."""
    if not shutil.which('flatpak'):
        return {}
    out = {}
    with tempfile.TemporaryDirectory() as cache:
        env = dict(os.environ, XDG_CACHE_HOME=cache)
        for scope in ('--user', '--system'):
            if scope == '--user' and not (HOME/'.local/share/flatpak').is_dir():
                out[scope], out[scope+'-remotes'] = [], []
                continue
            result = subprocess.run(['flatpak', 'list', scope, '--app', '--columns=application'],
                                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env)
            out[scope] = sorted(set(result.stdout.split()))
            result = subprocess.run(['flatpak', 'remotes', scope, '--columns=name'], stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, text=True, env=env)
            out[scope+'-remotes'] = sorted(set(result.stdout.split()))
    return out


def save(name, data):
    STATE.mkdir(parents=True, exist_ok=True)
    (STATE/name).write_text(json.dumps(data, indent=1))


def load(name):
    try:
        return json.loads((STATE/name).read_text())
    except (OSError, ValueError):
        return None


def made_by_install(entry, early):
    """True when `entry`, or a folder above it, was missing from the installer's first listing."""
    parts = entry.split('/')
    for depth in range(1, len(parts)+1):
        path, parent = '/'.join(parts[:depth]), '/'.join(parts[:depth-1])
        if parent in EARLY_SCOPE and path not in early:
            return True
    return False


def before():
    if load('before.json') is None:  # a reinstall keeps the first picture of the home folder
        found = entries()
        listing = os.environ.get('QUICKINTOSH_EARLY', '')
        if listing:
            try:
                early = set(Path(listing).read_text().splitlines())
                found = {entry for entry in found if not made_by_install(entry, early)}
            except OSError:
                pass
        save('before.json', {'entries': sorted(found), 'flatpaks': flatpaks(), 'watched': list(WATCHED)})


def after():
    first = load('before.json') or {'entries': [], 'flatpaks': {}}
    created = sorted(entries() - set(first['entries']))
    previous = load('after.json') or {'created': []}
    save('after.json', {'created': sorted(set(created) | set(previous['created'])), 'time': time.time()})


def owned(relative):
    name = Path(relative).name
    return relative in OWNED or any(relative.startswith(o+'/') for o in OWNED) or name.startswith(OWNED_PREFIX)


def owned_by_nix(relative):
    return any(relative == o or relative.startswith(o+'/') for o in NIX_OWNED)


def remove(path):
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def unchanged_since(path, moment):
    """Delete what was not touched after `moment`; True when nothing newer is left."""
    if path.is_symlink() or path.is_file():
        if path.lstat().st_mtime <= moment:
            path.unlink()
            return True
        return False
    clean = True
    for child in list(path.iterdir()):
        clean &= unchanged_since(child, moment)
    if clean:
        path.rmdir()
    return clean


def session_trace(relative, path):
    """Something the running desktop made, never the person's own files (those are kept)."""
    generated_folder = Path(relative).parent.as_posix() in GENERATED_IN
    # Beside the person's own scripts and launchers only what points at Quickintosh goes (below), even in a trace folder.
    if not generated_folder and any(relative == t or relative.startswith(t+'/') for t in SESSION_TRACES):
        return True
    if path.is_symlink():
        return os.readlink(path).startswith('/nix/store/')
    if path.is_file() and generated_folder and path.stat().st_size < 65536:
        text = path.read_text(errors='replace')
        return '/nix/store/' in text or 'quickintosh' in text.lower()
    return False


def prune(path):
    """Remove folders that hold nothing but empty folders; True when `path` itself went."""
    if path.is_symlink() or not path.is_dir():
        return False
    empty = all([prune(child) for child in list(path.iterdir())])
    if empty:
        path.rmdir()
    return empty


def bundle_path():
    try:
        return json.loads((HOME/'.local/state/quickintosh-arch/installation.json').read_text())['bundle']
    except (OSError, ValueError, KeyError, TypeError):
        return ''


def closure(bundle):
    tool = shutil.which('nix-store') or '/nix/var/nix/profiles/default/bin/nix-store'
    try:
        out = subprocess.run([tool, '-qR', bundle], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return {bundle}
    return set(out.stdout.split()) | {bundle} if out.returncode == 0 else {bundle}


def strays(store_paths, bundle, processes, protected):
    """Processes of the desktop still running: a program from its files, started by it (the bundle in
    their environment or command line). The person's own Nix programs do not carry the bundle."""
    found = []
    for pid, (exe, text) in processes.items():
        top = '/'.join(exe.split('/')[:4])
        if pid not in protected and (top == bundle or top in store_paths and bundle in text):
            found.append(pid)
    return sorted(found)


def own_processes():
    found = {}
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            if entry.stat().st_uid != os.getuid():
                continue
            exe = os.readlink(entry/'exe')
            text = (entry/'environ').read_bytes().decode(errors='replace') + (entry/'cmdline').read_bytes().decode(errors='replace')
            found[int(entry.name)] = (exe, text)
        except OSError:
            continue
    return found


def ancestors():
    pids, pid = set(), os.getpid()
    while pid > 1:
        pids.add(pid)
        try:
            pid = int((Path('/proc')/str(pid)/'stat').read_text().rsplit(')', 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return pids


def desktop_units(shown, bundle):
    """Units from `systemctl show` blocks that run the desktop's programs or are named after it."""
    units = []
    for block in shown:
        fields = dict(line.split('=', 1) for line in block.splitlines() if '=' in line)
        name = fields.get('Id', '')
        if name and (bundle in block or name.startswith(('quickintosh', 'rice-'))):
            units.append(name)
    return units


def stop_desktop():
    """End what the desktop left running (its user services, background setup, helpers): it would
    otherwise write into the home folder while it is being cleaned."""
    bundle = bundle_path()
    if not bundle.startswith('/nix/store/'):
        return []
    paths = closure(bundle)
    if shutil.which('systemctl'):
        listed = subprocess.run(['systemctl', '--user', 'list-units', '--all', '--plain', '--no-legend'],
                                capture_output=True, text=True).stdout.split('\n')
        units = [line.split()[0] for line in listed if line.strip()]
        if units:
            shown = subprocess.run(['systemctl', '--user', 'show', '-p', 'Id', '-p', 'FragmentPath', '-p', 'ExecStart', *units],
                                   capture_output=True, text=True).stdout.split('\n\n')
            for unit in desktop_units(shown, bundle):
                subprocess.run(['systemctl', '--user', 'stop', unit], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    protected = ancestors()
    for signal_number, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 2)):
        pids = strays(paths, bundle, own_processes(), protected)
        for pid in pids:
            try:
                os.kill(pid, signal_number)
            except OSError:
                pass
        end = time.time() + wait
        while pids and time.time() < end and strays(paths, bundle, own_processes(), protected):
            time.sleep(0.2)
    left = strays(paths, bundle, own_processes(), protected)
    return [f'still running: {", ".join(map(str, left))}'] if left else []


def leave_profile():
    if not (HOME/'.local/state/quickintosh/desktop-profile/active.json').exists():
        return []
    try:
        bundle = Path(json.loads((HOME/'.local/state/quickintosh-arch/installation.json').read_text())['bundle'])
        tool = bundle/'runtime/bin/quickintosh-desktop-profile'
        env = dict(os.environ, PATH=f'{bundle}/runtime/bin:'+os.environ.get('PATH', '/usr/bin:/bin'))
        if subprocess.run([str(tool), 'leave'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          timeout=60).returncode == 0:
            return []
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
        pass
    return ['desktop profile: could not restore the settings Quickintosh took over']


def purge(setup):
    notes = []
    sys.path.insert(0, str(Path(setup)/'arch'))
    # 1. A session that ended without its own cleanup (crash, power loss) still holds the settings it took
    #    over: give them back with the desktop's own tool while the bundle is still there.
    notes += leave_profile()
    notes += stop_desktop()
    #    Files the activation manages are restored to what they were (edited ones are kept and listed).
    try:
        from install import Activation
        activation = Activation(HOME, 'arch')
        if activation.data.get('files'):
            activation.uninstall()
    except Exception as error:  # keep going: the rest is independent
        notes.append(f'activation: {error}')
    first = load('before.json') or {'entries': [], 'flatpaks': {}}
    existed = set(first['entries'])
    # Folders an older picture did not list: when the folder (or one it is in) was there, all in it counts as there.
    unlisted = {w for w in LISTED_LATER if w not in first.get('watched', [w for w in WATCHED if w not in LISTED_LATER])}
    was_there = {w for w in unlisted if any(a in existed for a in [w, *map(str, Path(w).parents)] if a not in WATCHED_ROOTS)}
    existed |= {e for e in entries() if os.path.dirname(e) in was_there}
    finished = load('after.json')
    # An install that failed midway never wrote after.json: what is new since before.json came from it.
    created = set(finished['created']) if finished else (set(entries()) - existed if load('before.json') else set())
    # 2. Flatpak apps and remotes added by the install. Flatpak creates its folders when asked anything,
    #    so the user scope is only touched when its folder exists, and its cache goes to a temporary place.
    if shutil.which('flatpak'):
        with tempfile.TemporaryDirectory() as cache:
            def flatpak(scope, *args):
                prefix = ['sudo', '-n', '--'] if scope == '--system' else []
                return subprocess.run(prefix+['env', f'XDG_CACHE_HOME={cache}', 'flatpak', args[0], scope, *args[1:]],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
            now = flatpaks()
            for scope in ('--user', '--system'):
                if scope == '--user' and not (HOME/'.local/share/flatpak').is_dir():
                    continue
                for app in FLATPAKS:
                    if app in now.get(scope, []) and app not in first['flatpaks'].get(scope, []):
                        if flatpak(scope, 'uninstall', '-y', '--noninteractive', '--delete-data', app):
                            notes.append('kept flatpak '+app)
                if now.get(scope, []) != first['flatpaks'].get(scope, []):
                    flatpak(scope, 'uninstall', '-y', '--noninteractive', '--unused')
                    for remote in now.get(scope+'-remotes', []):
                        if remote not in first['flatpaks'].get(scope+'-remotes', []):
                            flatpak(scope, 'remote-delete', '--force', remote)
        # A Flatpak folder the install created goes once no app of the user is left in it; in one that was there,
        # what appeared in it since (the repository any --user question creates).
        if not flatpaks().get('--user'):
            if '.local/share/flatpak' in created:
                shutil.rmtree(HOME/'.local/share/flatpak', ignore_errors=True)
            elif (HOME/'.local/share/flatpak').is_dir():
                for child in list((HOME/'.local/share/flatpak').iterdir()):
                    if '.local/share/flatpak/'+child.name not in existed:
                        shutil.rmtree(child) if child.is_dir() and not child.is_symlink() else child.unlink()
    # 3. Quickintosh's own folders go entirely. Other things the install created go only if untouched
    #    since then (a fresh home's ~/Documents keeps the user's files). Nothing that existed before.
    moment = (finished or {}).get('time', 0)  # without it nothing counts as untouched
    for relative in sorted(entries(), key=len, reverse=True):
        path = HOME/relative
        if relative in CONTAINERS or not (path.exists() or path.is_symlink()):
            continue
        # Quickintosh's own folders are never the person's; anything else that existed before stays.
        if relative in existed and not (owned(relative) and not owned_by_nix(relative)):
            continue
        try:
            if owned(relative) or session_trace(relative, path):
                remove(path)
            elif relative in created and not unchanged_since(path, moment):
                notes.append(f'kept ~/{relative}: changed after install')
            elif path.is_dir() and not path.is_symlink():
                # New since the install, made by the session or the person: only empty folders go.
                for child in list(path.rglob('*')):
                    if child.is_symlink() and os.readlink(child).startswith('/nix/store/'):
                        child.unlink()
                prune(path)
        except OSError as error:
            notes.append(f'kept ~/{relative}: {error}')
    # 4. Shared folders the install created, only when they are empty now.
    for relative in sorted(CONTAINERS | created, key=len, reverse=True):
        path = HOME/relative
        if relative not in existed and path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
            path.rmdir()
    if shutil.which('systemctl'):
        subprocess.run(['systemctl', '--user', 'daemon-reload'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(json.dumps({'notes': notes}, indent=1))
    return 0


if __name__ == '__main__':
    command = sys.argv[1] if len(sys.argv) > 1 else ''
    if command == 'before':
        before()
    elif command == 'after':
        after()
    elif command == 'purge':
        sys.exit(purge(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
