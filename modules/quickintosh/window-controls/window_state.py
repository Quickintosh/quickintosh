"""On-demand registry for unmapped shell windows; no background watcher."""
import json
import math
import os
from pathlib import Path
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time

# Both installed entry points share the existing Finder/compositor API.
_dock = Path(__file__).resolve().parent.parent / 'tahoedock'
if _dock.is_dir() and str(_dock) not in sys.path:
    sys.path.append(str(_dock))

PREFIX = 'shell-minimized:'
TOKEN = re.compile(r'[a-zA-Z0-9_-]+\Z')
ADDRESS = re.compile(r'0x[0-9a-fA-F]+\Z')


def identifier(value):
    if not isinstance(value, str) or not TOKEN.fullmatch(value):
        raise ValueError('Invalid window token or IPC target')
    return value


def provider(record):
    value = record.get('provider', 'quickshell')
    if value not in ('quickshell', 'qtlocal'):
        raise ValueError('Invalid window control provider')
    if value == 'qtlocal' and identifier(record.get('target')) != identifier(record.get('token')):
        raise ValueError('Qt local target must match its window token')
    return value


def registry():
    return Path(os.environ.get('XDG_STATE_HOME', Path.home() / '.local/state')) / 'quickintosh/window-controls'


def process_identity(pid):
    if type(pid) is not int or pid <= 0:
        raise ValueError('Invalid window PID')
    proc = Path('/proc') / str(pid)
    uid = proc.stat().st_uid
    fields = (proc / 'stat').read_text().rsplit(')', 1)[1].split()
    if uid != os.getuid() or fields[0] in ('Z', 'X'):
        raise ValueError('Window process is not available for this user')
    return {'uid': uid, 'starttime': fields[19], 'sid': fields[3]}


def session_identity():
    return {
        'boot': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
        **{key: os.environ.get(key, '') for key in
           ('HYPRLAND_INSTANCE_SIGNATURE', 'WAYLAND_DISPLAY', 'XDG_SESSION_ID')},
    }


def remember(record):
    if not isinstance(record, dict):
        raise ValueError('Expected a window record')
    token, target = identifier(record.get('token')), identifier(record.get('target'))
    transport = provider(record)
    pid, title = record.get('pid'), record.get('title')
    identity = process_identity(pid)
    if not isinstance(title, str) or not title:
        raise ValueError('A window title is required')
    client = record.get('client') or {}
    if not isinstance(client, dict) or ('pid' in client and client['pid'] != pid):
        raise ValueError('Client does not belong to the window process')
    address = client.get('address', '')
    if address and (not isinstance(address, str) or not ADDRESS.fullmatch(address)):
        raise ValueError('Invalid native window address')
    normal = record.get('normalClient')
    if normal is not None and (not isinstance(normal, dict) or normal.get('pid') != pid):
        raise ValueError('Normal client does not belong to the window process')
    data = {'token': token, 'target': target, 'provider': transport, 'pid': pid, 'title': title,
            'identity': identity, 'session': session_identity(), 'client': client,
            'originalAddress': client.get('address', '')}
    if normal is not None:
        data['normalClient'] = normal
    directory = registry()
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temporary = tempfile.mkstemp(prefix='.', dir=directory)
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(data, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, directory / (token + '.json'))
    finally:
        Path(temporary).unlink(missing_ok=True)


def forget(token):
    (registry() / (identifier(token) + '.json')).unlink(missing_ok=True)


def hidden_records():
    records = {}
    for path in registry().glob('*.json'):
        try:
            token = identifier(path.stem)
            if path.is_symlink() or path.stat().st_uid != os.getuid():
                continue
            data = json.loads(path.read_text())
            if not isinstance(data, dict) or data.get('token') != token:
                continue
            identifier(data['target'])
            provider(data)
            if (not isinstance(data.get('title'), str) or not data['title'] or
                    not isinstance(data.get('client'), dict) or
                    not isinstance(data.get('originalAddress'), str)):
                continue
            normal = data.get('normalClient')
            if normal is not None and (not isinstance(normal, dict) or normal.get('pid') != data['pid']):
                continue
            if (data['identity'] != process_identity(data['pid']) or
                    data['session'] != session_identity()):
                continue
            records[PREFIX + token] = data
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            continue
    return records


def native_clients():
    # Imported lazily: remember/forget work from root/window-controls too.
    import finder_windows
    return json.loads(finder_windows.command('clients', '-j'))


def client_inventory():
    import finder_windows
    clients = finder_windows.client_inventory()
    mapped = {str(c.get('address', '')).lower() for c in clients if c.get('mapped', True)}
    for address, record in hidden_records().items():
        if record['originalAddress'] and record['originalAddress'].lower() in mapped:
            continue
        client = dict(record.get('client') or {})
        cls = client.get('class') or client.get('initialClass') or 'org.quickshell'
        client.update(address=address, pid=record['pid'], title=record['title'],
                      initialTitle=client.get('initialTitle') or record['title'],
                      initialClass=client.get('initialClass') or cls,
                      workspace={'id': -1, 'name': 'special:hidden_' + re.sub('[^a-zA-Z0-9]', '', cls)},
                      mapped=False, hidden=True)
        client['class'] = cls
        clients.append(client)
    return clients


def ipc(record, action):
    # Validate immediately before IPC too; never address a reused PID.
    if (record['identity'] != process_identity(record['pid']) or
            record['session'] != session_identity()):
        raise ValueError('Minimized window process or session has changed')
    if action not in ('restore', 'close'):
        raise ValueError('Invalid window control action')
    if provider(record) == 'qtlocal':
        local_ipc(record, action)
        return
    subprocess.run([os.environ.get('QUICKINTOSH_QS', 'qs'), 'ipc', '--pid', str(record['pid']),
                    'call', identifier(record['target']), action],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=5)


def local_ipc(record, action):
    """QLocalServer protocol: one action line, then an 'ok\\n' acknowledgement."""
    runtime = os.environ.get('XDG_RUNTIME_DIR')
    if not runtime or not Path(runtime).is_absolute():
        raise ValueError('Qt local window controls require XDG_RUNTIME_DIR')
    metadata = Path(runtime).stat()
    if metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
        raise ValueError('Qt local window runtime directory must be user-only')
    path = Path(runtime) / ('quickintosh-window-' + identifier(record['target']))
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(5)
        connection.connect(str(path))
        # Linux peer credentials bind this socket to the validated process too.
        pid, uid, _ = struct.unpack('3i', connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize('3i')))
        if pid != record['pid'] or uid != os.getuid():
            raise ValueError('Qt local window server identity does not match')
        connection.sendall((action + '\n').encode('ascii'))
        reply = b''
        while b'\n' not in reply and len(reply) < 1024:
            chunk = connection.recv(1024 - len(reply))
            if not chunk:
                break
            reply += chunk
        if reply.strip().lower() != b'ok':
            raise RuntimeError('Qt local window server did not acknowledge ' + action)


def get_record(address):
    if not isinstance(address, str) or not address.startswith(PREFIX):
        raise ValueError('Invalid minimized window address')
    identifier(address[len(PREFIX):])
    record = hidden_records().get(address)
    if record is None:
        raise ValueError('Minimized shell window is no longer available')
    return record


def restore_geometry(record, address, remapped):
    """Apply saved logical Hyprland geometry to the exact remapped address."""
    import finder_windows
    client = record.get('client') or {}
    if not client:
        return
    selector = json.dumps('address:' + address)
    commands = []

    def dispatch(name, fields):
        commands.append('hl.dispatch(hl.dsp.window.' + name + '({' + fields + ',window=' + selector + '}))')

    modes = {1: 'maximized', 2: 'fullscreen'}
    current_mode = modes.get(remapped.get('fullscreen'))
    if current_mode:
        dispatch('fullscreen', 'mode=' + json.dumps(current_mode) + ',action="unset"')
    workspace = client.get('workspace') or {}
    wid, name = workspace.get('id'), workspace.get('name')
    if type(wid) is int and wid > 0:
        dispatch('move', 'workspace=' + str(wid) + ',follow=false')
    elif isinstance(name, str) and name:
        dispatch('move', 'workspace=' + json.dumps(name, ensure_ascii=False) + ',follow=false')
    # Maximized client.size/at describe the work area. Seed the original normal
    # rectangle before enabling maximization, so the next green click restores it.
    geometry = (record.get('normalClient') or client) if client.get('fullscreen') == 1 else client
    floating = geometry.get('floating', client.get('floating'))
    if isinstance(floating, bool):
        dispatch('float', 'action="' + ('enable' if floating else 'disable') + '"')

    def pair(value, positive=False):
        if (not isinstance(value, (list, tuple)) or len(value) != 2 or
                any(type(v) not in (int, float) or not math.isfinite(v) or
                    (positive and v <= 0) for v in value)):
            return None
        return [round(v) for v in value]

    # Tiled geometry belongs to the compositor layout; never turn a tiled shell
    # into a floating window merely to enforce its old pixel coordinates.
    if floating is not False:
        size, at = pair(geometry.get('size'), True), pair(geometry.get('at'))
        if size:
            dispatch('resize', 'x=' + str(max(1, size[0])) + ',y=' + str(max(1, size[1])))
        if at:
            dispatch('move', 'x=' + str(at[0]) + ',y=' + str(at[1]))
    saved_mode = modes.get(client.get('fullscreen'))
    if saved_mode:
        dispatch('fullscreen', 'mode=' + json.dumps(saved_mode) + ',action="set"')
    if commands:
        result = finder_windows.command('eval', ';'.join(commands))
        if 'error' in result.lower():
            raise RuntimeError('Compositor rejected restored window geometry')


def restore_hidden(address):
    record = get_record(address)
    before = {c.get('address') for c in native_clients() if c.get('mapped', True)}
    ipc(record, 'restore')
    for _ in range(40):
        candidates = [c for c in native_clients()
                      if c.get('pid') == record['pid'] and c.get('title') == record['title']
                      and c.get('mapped', True) and ADDRESS.fullmatch(str(c.get('address', '')))]
        new = [c for c in candidates if c['address'] not in before]
        # An existing same-title sibling must never win over the remapped window.
        selected = new if new else [c for c in candidates if c['address'] == record['originalAddress']]
        if len(selected) == 1:
            if process_identity(record['pid']) != record['identity']:
                raise ValueError('Window process changed during restoration')
            restore_geometry(record, selected[0]['address'], selected[0])
            forget(record['token'])
            return selected[0]['address']
        time.sleep(.05)
    raise RuntimeError('Shell window did not remap unambiguously')


def close_hidden(address):
    record = get_record(address)
    ipc(record, 'close')
    forget(record['token'])


def main(args):
    if args == ['clients']:
        print(json.dumps(client_inventory()))
    elif len(args) == 2 and args[0] == 'remember':
        remember(json.loads(args[1]))
    elif len(args) == 2 and args[0] == 'forget':
        forget(args[1])
    elif len(args) == 2 and args[0] == 'restore-hidden':
        print(restore_hidden(args[1]))
    elif len(args) == 2 and args[0] == 'close-hidden':
        close_hidden(args[1])
    else:
        raise ValueError('Unknown shell window request')


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit('Shell window controls: ' + str(error))
