"""Mobile Hotspot: share this computer's internet connection over Wi-Fi.

NetworkManager does the work. The hotspot is one NetworkManager profile in
access-point mode with ``ipv4.method shared``, so NetworkManager runs dnsmasq
for DHCP and DNS and adds the NAT rules. The user's choices (name, password,
band, power saving) live in ``$XDG_CONFIG_HOME/quickintosh/hotspot.json``.

    hotspot.py status         print the state as JSON
    hotspot.py start | stop   turn the hotspot on or off, then print the state
    hotspot.py set JSON       change ssid, password, band or autoOff
    hotspot.py watch          turn an idle hotspot off (started by start/status)

Only the standard library is used. Each command prints one JSON object; a
failure carries ``error`` (a stable code) and ``detail``.
"""
from pathlib import Path
import fcntl
import json
import os
import platform
import re
import secrets
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time

CONNECTION = 'Quickintosh Hotspot'
BANDS = {'any': '', '2.4': 'bg', '5': 'a'}
IDLE_SECONDS = int(os.environ.get('QUICKINTOSH_HOTSPOT_IDLE', '300'))
WATCH_INTERVAL = float(os.environ.get('QUICKINTOSH_HOTSPOT_WATCH_INTERVAL', '15'))
DNSMASQ = ('/usr/bin/dnsmasq', '/usr/sbin/dnsmasq', '/bin/dnsmasq', '/sbin/dnsmasq')
PASSWORD_ALPHABET = 'abcdefghijkmnpqrstuvwxyz23456789'
SYS_NET = Path('/sys/class/net')


def config_path():
    base = os.environ.get('XDG_CONFIG_HOME') or str(Path.home() / '.config')
    return Path(base) / 'quickintosh/hotspot.json'


def runtime_dir():
    base = os.environ.get('XDG_RUNTIME_DIR') or tempfile.gettempdir()
    path = Path(base) / f'quickintosh-hotspot-{os.getuid()}'
    path.mkdir(mode=0o700, exist_ok=True)
    return path


class HotspotError(Exception):
    def __init__(self, code, detail=''):
        super().__init__(code)
        self.code = code
        self.detail = detail


def run(args, timeout=12, check=True):
    try:
        result = subprocess.run(args, text=True, capture_output=True, timeout=timeout,
                                env=dict(os.environ, LC_ALL='C'))
    except FileNotFoundError as error:
        if check:
            raise HotspotError('unavailable', f'{args[0]} is not installed') from error
        return ''
    except subprocess.TimeoutExpired as error:
        if check:
            raise HotspotError('failed', f'{args[0]} did not answer') from error
        return ''
    if check and result.returncode:
        raise HotspotError('failed', (result.stderr or result.stdout).strip()[:600])
    return result.stdout


def split_nm(line):
    """Split one line of ``nmcli -t`` output, honoring backslash escapes."""
    fields, current, escaped = [], '', False
    for char in line:
        if escaped:
            current += char
            escaped = False
        elif char == '\\':
            escaped = True
        elif char == ':':
            fields.append(current)
            current = ''
        else:
            current += char
    return fields + [current]


# Configuration

def valid_ssid(value):
    return isinstance(value, str) and 1 <= len(value.encode()) <= 32 and value.strip() == value \
        and not any(ord(c) < 32 or ord(c) == 127 for c in value)


def valid_password(value):
    return isinstance(value, str) and 8 <= len(value) <= 63 and all(32 <= ord(c) < 127 for c in value)


def default_config():
    host = re.sub(r'[^A-Za-z0-9-]', '', platform.node().split('.')[0]) or 'Quickintosh'
    return dict(ssid=f'{host[:24]} {secrets.randbelow(9000) + 1000}',
                password=''.join(secrets.choice(PASSWORD_ALPHABET) for _ in range(10)),
                band='any', autoOff=True, uuid='')


def save_config(config):
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.tmp')
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, 'w') as stream:
        json.dump(config, stream, indent=1)
        stream.write('\n')
    os.replace(temporary, path)


def load_config():
    """The saved choices, with any missing or invalid field replaced and saved."""
    defaults = default_config()
    try:
        saved = json.loads(config_path().read_text())
        if not isinstance(saved, dict):
            saved = {}
    except (OSError, ValueError):
        saved = {}
    config = dict(defaults)
    checks = dict(ssid=valid_ssid, password=valid_password, band=lambda v: v in BANDS,
                  autoOff=lambda v: isinstance(v, bool),
                  uuid=lambda v: isinstance(v, str) and re.fullmatch(r'[0-9a-f-]{0,36}', v) is not None)
    for key, check in checks.items():
        if key in saved and check(saved[key]):
            config[key] = saved[key]
    if config != saved:
        save_config(config)
    return config


# What NetworkManager and the kernel report

def devices():
    result = []
    for line in run(['nmcli', '-t', '-f', 'DEVICE,TYPE,STATE,CONNECTION', 'device']).splitlines():
        fields = split_nm(line)
        if len(fields) == 4:
            result.append(dict(zip(('device', 'type', 'state', 'connection'), fields)))
    return result


def wifi_properties(device):
    values = {}
    output = run(['nmcli', '-t', '-f', 'WIFI-PROPERTIES', 'device', 'show', device], check=False)
    for line in output.splitlines():
        key, _, value = line.partition(':')
        values[key.split('.', 1)[-1]] = value.strip() == 'yes'
    return values


# NetworkManager picks a hotspot channel from these, never a radar (DFS) one.
HOTSPOT_FREQUENCIES = {'2.4': (2412, 2437, 2462), '5': (5180, 5200, 5220, 5745, 5765, 5785, 5805)}


def usable_bands(device, properties):
    """Bands on which this adapter may start an access point here.

    The regulatory domain marks channels where a device may not transmit
    first ("no IR") or must watch for radar; NetworkManager cannot use them.
    """
    bands = {'2.4': properties.get('2GHZ', True), '5': properties.get('5GHZ', False)}
    try:
        phy = (SYS_NET / device / 'phy80211/name').read_text().strip()
    except OSError:
        return bands
    output = run(['iw', 'phy', phy, 'info'], check=False) if shutil.which('iw') else ''
    channels = {}
    for line in output.splitlines():
        match = re.match(r'\s*\* (\d+)(?:\.\d+)? MHz \[\d+\](.*)', line)
        if match:
            flags = match[2].lower()
            channels[int(match[1])] = not any(f in flags for f in ('disabled', 'no ir', 'radar', 'passive'))
    if channels:
        for band, frequencies in HOTSPOT_FREQUENCIES.items():
            bands[band] = bands[band] and any(channels.get(f) for f in frequencies)
    return bands


def default_route_device():
    try:
        routes = json.loads(run(['ip', '-j', 'route', 'show', 'default'], check=False) or '[]')
    except ValueError:
        return ''
    routes = [r for r in routes if r.get('dev')]
    routes.sort(key=lambda r: r.get('metric', 0))
    return routes[0]['dev'] if routes else ''


def profile_exists(uuid):
    if not uuid:
        return False
    output = run(['nmcli', '-t', '-f', 'UUID', 'connection', 'show'], check=False)
    return uuid in output.split()


def active_profile(uuid):
    """(device, state) of the hotspot profile when NetworkManager runs it."""
    output = run(['nmcli', '-t', '-f', 'UUID,DEVICE,STATE', 'connection', 'show', '--active'], check=False)
    for line in output.splitlines():
        fields = split_nm(line)
        if len(fields) == 3 and uuid and fields[0] == uuid:
            return fields[1], fields[2]
    return '', ''


def radio_enabled():
    return run(['nmcli', 'radio', 'wifi'], check=False).strip() == 'enabled'


def dnsmasq_present():
    return any(os.access(path, os.X_OK) for path in DNSMASQ) or bool(shutil.which('dnsmasq'))


def install_command():
    """The distribution's command for the one missing package."""
    if shutil.which('pacman'):
        return ['sudo', 'pacman', '-S', '--needed', 'dnsmasq']
    if shutil.which('dnf'):
        return ['sudo', 'dnf', 'install', 'dnsmasq']
    if shutil.which('apt'):
        return ['sudo', 'apt', 'install', 'dnsmasq-base']
    return []


def kind(device_type):
    return {'ethernet': 'ethernet', 'wifi': 'wifi', 'gsm': 'cellular', 'cdma': 'cellular',
            'modem': 'cellular', 'bt': 'bluetooth', 'bluetooth': 'bluetooth', 'tun': 'vpn',
            'wireguard': 'vpn', 'vpn': 'vpn', 'ip-tunnel': 'vpn'}.get(device_type, 'other')


def device_address(device):
    try:
        data = json.loads(run(['ip', '-j', '-4', 'addr', 'show', 'dev', device], check=False) or '[]')
    except ValueError:
        return ''
    for link in data:
        for address in link.get('addr_info', []):
            if address.get('local'):
                return address['local']
    return ''


def stations(device):
    """MAC addresses associated with the access point, or None without iw."""
    if not shutil.which('iw'):
        return None
    output = run(['iw', 'dev', device, 'station', 'dump'], check=False)
    return [mac.lower() for mac in re.findall(r'^Station ([0-9a-f:]{17})', output, re.M | re.I)]


def neighbours(device):
    try:
        entries = json.loads(run(['ip', '-j', '-4', 'neigh', 'show', 'dev', device], check=False) or '[]')
    except ValueError:
        return {}
    usable = {'REACHABLE', 'STALE', 'DELAY', 'PROBE', 'PERMANENT'}
    return {e['lladdr'].lower(): e['dst'] for e in entries
            if e.get('lladdr') and e.get('dst') and usable & set(e.get('state', []))}


def dns_name(buffer, offset, depth=0):
    labels = []
    while True:
        if offset >= len(buffer) or depth > 20:
            raise ValueError('truncated name')
        length = buffer[offset]
        if length & 0xC0 == 0xC0:
            pointer = struct.unpack('>H', buffer[offset:offset + 2])[0] & 0x3FFF
            name, _ = dns_name(buffer, pointer, depth + 1)
            labels.append(name)
            return '.'.join(filter(None, labels)), offset + 2
        offset += 1
        if not length:
            return '.'.join(labels), offset
        labels.append(buffer[offset:offset + length].decode(errors='replace'))
        offset += length


def ptr_query(ip):
    reverse = '.'.join(reversed(ip.split('.'))) + '.in-addr.arpa'
    ident = secrets.randbelow(65536)
    question = b''.join(bytes([len(p)]) + p.encode() for p in reverse.split('.')) + b'\0'
    return ident, struct.pack('>HHHHHH', ident, 0x0100, 1, 0, 0, 0) + question + struct.pack('>HH', 12, 1)


def ptr_answer(ident, reply):
    if len(reply) < 12:
        return ''
    reply_id, flags, questions, answers = struct.unpack('>HHHH', reply[:8])
    if reply_id != ident or flags & 0x000F or not answers:
        return ''
    offset = 12
    for _ in range(questions):
        _, offset = dns_name(reply, offset)
        offset += 4
    for _ in range(answers):
        _, offset = dns_name(reply, offset)
        record, _, _, length = struct.unpack('>HHIH', reply[offset:offset + 10])
        offset += 10
        if record == 12:
            return dns_name(reply, offset)[0]
        offset += length
    return ''


def client_name(server, ip, timeout=0.4):
    """The name a client gave when it asked for its address (dnsmasq answers for it)."""
    if not server or not ip:
        return ''
    try:
        ident, query = ptr_query(ip)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.sendto(query, (server, 53))
            name = ptr_answer(ident, sock.recv(1024))
    except (OSError, ValueError, struct.error):
        return ''
    name = name.split('.')[0]
    return '' if not name or name == ip or name.endswith('in-addr') else name


def clients(device):
    known = neighbours(device)
    macs = stations(device)
    if macs is None:
        macs = list(known)
    server = device_address(device)
    return [dict(mac=mac, ip=known.get(mac, ''), name=client_name(server, known.get(mac, '')))
            for mac in macs]


# State

def status(include_clients=True):
    config = load_config()
    listing = devices()
    by_name = {d['device']: d for d in listing}
    adapter, state = active_profile(config['uuid'])
    route = default_route_device()
    wifi = [d for d in listing if d['type'] == 'wifi']
    capabilities = {d['device']: wifi_properties(d['device']) for d in wifi}
    capable = [d['device'] for d in wifi if capabilities[d['device']].get('AP') and d['state'] != 'unmanaged']
    reason = ''
    if not adapter:
        spare = [name for name in capable if name != route]
        adapter = spare[0] if spare else capable[0] if capable else ''
        if not wifi:
            reason = 'no-adapter'
        elif not capable:
            reason = 'no-ap'
        elif not route:
            reason = 'no-source'
        elif not spare:
            reason = 'same-adapter'
        elif not dnsmasq_present():
            reason = 'dnsmasq'
    # While the hotspot runs, its adapter has no default route of its own.
    source = by_name.get(route) if route else None
    bands = usable_bands(adapter, capabilities.get(adapter, {})) if adapter else {'2.4': False, '5': False}
    if not reason and adapter and not (bands['2.4'] or bands['5']):
        reason = 'no-channel'
    active = state == 'activated'
    result = dict(
        available=not reason, reason=reason, active=active, starting=state == 'activating',
        adapter=adapter, source=dict(device=source['device'], kind=kind(source['type']),
                                     connection=source['connection']) if source else None,
        ssid=config['ssid'], password=config['password'], band=config['band'], autoOff=config['autoOff'],
        bands=dict(any=bands['2.4'] or bands['5'], **bands),
        clients=clients(adapter) if active and include_clients else [], idleSeconds=IDLE_SECONDS,
        installCommand=install_command() if reason == 'dnsmasq' else [])
    if active and config['autoOff']:
        ensure_watcher()
    return result


# Changes

def remember_radio(was_on):
    (runtime_dir() / 'radio').write_text('on' if was_on else 'off')


def restore_radio():
    marker = runtime_dir() / 'radio'
    try:
        was = marker.read_text().strip()
    except OSError:
        return
    marker.unlink(missing_ok=True)
    if was == 'off':
        run(['nmcli', 'radio', 'wifi', 'off'], check=False)


def wait_until_ready(device, seconds=15):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        state = next((d['state'] for d in devices() if d['device'] == device), '')
        if state and state not in ('unavailable', 'unmanaged'):
            return
        time.sleep(0.3)
    raise HotspotError('failed', f'{device} did not become ready')


def profile_settings(config, device):
    return ['connection.interface-name', device, 'connection.autoconnect', 'no',
            '802-11-wireless.mode', 'ap', '802-11-wireless.ssid', config['ssid'],
            '802-11-wireless.band', BANDS[config['band']], '802-11-wireless.channel', '',
            'ipv4.method', 'shared', 'ipv6.method', 'ignore',
            '802-11-wireless-security.key-mgmt', 'wpa-psk', '802-11-wireless-security.proto', 'rsn',
            '802-11-wireless-security.pairwise', 'ccmp', '802-11-wireless-security.group', 'ccmp',
            # The password reaches NetworkManager through a private file at
            # activation, never through a command line other users can read.
            '802-11-wireless-security.psk-flags', '1']


def write_profile(config, device):
    settings = profile_settings(config, device)
    if profile_exists(config['uuid']):
        run(['nmcli', 'connection', 'modify', 'uuid', config['uuid'], *settings])
        return config['uuid']
    output = run(['nmcli', 'connection', 'add', 'type', 'wifi', 'con-name', CONNECTION,
                  'ifname', device, 'ssid', config['ssid'], *settings])
    match = re.search(r'\(([0-9a-f-]{36})\)', output)
    if not match:
        raise HotspotError('failed', output.strip()[:300])
    config['uuid'] = match[1]
    save_config(config)
    return config['uuid']


def explain(detail):
    text = detail.lower()
    if 'dnsmasq' in text:
        return 'dnsmasq'
    if 'not authorized' in text or 'insufficient privileges' in text:
        return 'denied'
    if 'band' in text or 'channel' in text or 'frequency' in text:
        return 'band'
    return 'failed'


def activate(config, device):
    uuid = write_profile(config, device)
    descriptor, secret = tempfile.mkstemp(dir=runtime_dir(), prefix='psk-')
    try:
        with os.fdopen(descriptor, 'w') as stream:
            stream.write('802-11-wireless-security.psk:' + config['password'] + '\n')
        run(['nmcli', '--wait', '45', 'connection', 'up', 'uuid', uuid, 'ifname', device,
             'passwd-file', secret], timeout=60)
    except HotspotError as error:
        raise HotspotError(explain(error.detail), error.detail) from error
    finally:
        os.unlink(secret)


def start():
    current = status(include_clients=False)
    if current['active']:
        return current
    if not current['available']:
        raise HotspotError(current['reason'])
    config = load_config()
    if not current['bands'].get(config['band']):
        raise HotspotError('band')
    device = current['adapter']
    radio = radio_enabled()
    if radio:
        # A marker left by a hotspot that ended on its own describes an older
        # radio state; the radio is on now, so stopping must leave it on.
        (runtime_dir() / 'radio').unlink(missing_ok=True)
    else:
        remember_radio(False)
        run(['nmcli', 'radio', 'wifi', 'on'])
    try:
        wait_until_ready(device)
        activate(config, device)
    except HotspotError:
        if not radio:
            restore_radio()
        raise
    return status()


def stop():
    config = load_config()
    device, state = active_profile(config['uuid'])
    if device or state:
        run(['nmcli', '--wait', '15', 'connection', 'down', 'uuid', config['uuid']], timeout=25, check=False)
    restore_radio()
    return status(include_clients=False)


def configure(changes):
    if not isinstance(changes, dict) or not changes:
        raise HotspotError('invalid')
    config = load_config()
    checks = dict(ssid=valid_ssid, password=valid_password, band=lambda v: v in BANDS,
                  autoOff=lambda v: isinstance(v, bool))
    for key, value in changes.items():
        if key not in checks or not checks[key](value):
            raise HotspotError('invalid-' + key if key in checks else 'invalid')
        config[key] = value
    if 'band' in changes and not status(include_clients=False)['bands'].get(changes['band']):
        raise HotspotError('band')
    save_config(config)
    device, state = active_profile(config['uuid'])
    if state and any(key in changes for key in ('ssid', 'password', 'band')):
        # Like a router, a changed name or password applies at once: clients reconnect.
        run(['nmcli', '--wait', '15', 'connection', 'down', 'uuid', config['uuid']], timeout=25, check=False)
        activate(config, device)
    return status()


# Power saving

def ensure_watcher():
    if os.environ.get('QUICKINTOSH_HOTSPOT_WATCHER') == '0':
        return
    lock = runtime_dir() / 'watch.lock'
    with open(lock, 'a') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return  # one is running
        fcntl.flock(stream, fcntl.LOCK_UN)
    subprocess.Popen([sys.executable, '-I', str(Path(__file__).resolve()), 'watch'],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)


def watch():
    """Turn the hotspot off after IDLE_SECONDS with no device connected."""
    with open(runtime_dir() / 'watch.lock', 'a') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return dict(watching=False)
        idle_since = time.monotonic()
        while True:
            config = load_config()
            device, state = active_profile(config['uuid'])
            if state != 'activated' or not config['autoOff']:
                return dict(watching=False)
            if clients(device):
                idle_since = time.monotonic()
            elif time.monotonic() - idle_since >= IDLE_SECONDS:
                stop()
                return dict(watching=False, stopped=True)
            time.sleep(WATCH_INTERVAL)


def main(argv):
    command = argv[1] if len(argv) > 1 else 'status'
    try:
        if command == 'status':
            result = status()
        elif command == 'start':
            result = start()
        elif command == 'stop':
            result = stop()
        elif command == 'set':
            result = configure(json.loads(argv[2]) if len(argv) > 2 else None)
        elif command == 'watch':
            result = watch()
        else:
            raise HotspotError('invalid', 'unknown command')
    except HotspotError as error:
        result = dict(error=error.code, detail=error.detail)
        try:
            result['status'] = status(include_clients=False)
        except HotspotError:
            pass
    except ValueError:
        result = dict(error='invalid', detail='')
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
