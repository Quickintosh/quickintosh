"""Read saved Wi-Fi profiles without secrets and manage opt-in personal hotspots."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

NM = 'org.freedesktop.NetworkManager'
ROOT = '/org/freedesktop/NetworkManager'


def snapshot():
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

    def call(path, interface, method, args=None):
        return bus.call_sync(NM, path, interface, method, args, None,
                             Gio.DBusCallFlags.NONE, 4000, None).unpack()[0]

    def properties(path, interface):
        return call(path, 'org.freedesktop.DBus.Properties', 'GetAll',
                    GLib.Variant('(s)', (NM + interface,)))

    active = {properties(path, '.Connection.Active')['Uuid']
              for path in properties(ROOT, '')['ActiveConnections']}
    available = set()
    blocked = False
    for path in call(ROOT, NM, 'GetDevices'):
        dev = properties(path, '.Device')
        # Never compete with a working link, activation, or local hotspot.
        if dev['DeviceType'] in (1, 2, 8) and 40 <= dev['State'] <= 110:
            blocked = True
        if dev['DeviceType'] == 2 and dev['State'] == 30 and dev['Autoconnect']:
            available.update(dev['AvailableConnections'])
    profiles = []
    for path in call(ROOT + '/Settings', NM + '.Settings', 'ListConnections'):
        profile = call(path, NM + '.Settings.Connection', 'GetSettings')
        wifi = profile.get('802-11-wireless')
        if not wifi or wifi.get('mode', 'infrastructure') != 'infrastructure':
            continue
        conn = profile['connection']
        profiles.append(dict(uuid=conn['uuid'], name=conn['id'],
                             ssid=bytes(wifi['ssid']).decode('utf-8', 'replace'),
                             auto=conn.get('autoconnect', True), active=conn['uuid'] in active,
                             available=path in available and not blocked))
    return profiles


def save(path, marks):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        json.dump(marks, f)
    os.replace(f.name, path)


def set_auto(uuid, enabled):
    subprocess.run(['nmcli', '--wait', '8', 'connection', 'modify', 'uuid', uuid,
                    'connection.autoconnect', 'yes' if enabled else 'no'],
                   check=True, timeout=12, capture_output=True)


def mark(path, profiles, marks, uuid, personal):
    profile = next(p for p in profiles if p['uuid'] == uuid)
    if personal == (uuid in marks):
        return
    # Save the original value before modifying NetworkManager. Roll back on
    # denial. An external change to "yes" takes precedence when unmarking.
    if personal:
        save(path, {**marks, uuid: profile['auto']})
        try:
            if profile['auto']:
                set_auto(uuid, False)
        except Exception:
            save(path, marks)
            raise
        marks[uuid] = profile['auto']
    else:
        if marks[uuid] and not profile['auto']:
            set_auto(uuid, True)
        del marks[uuid]
        save(path, marks)


def main(args):
    directory = Path(os.getenv('XDG_STATE_HOME') or Path.home() / '.local/state') / 'quickintosh'
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / 'personal-networks.json'
    with (directory / 'personal-networks.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        marks = json.loads(path.read_text()) if path.exists() else {}
        profiles = snapshot()
        if args:
            action, uuid = args
            if action == 'join':
                if uuid not in marks or not any(p['uuid'] == uuid and p['available'] for p in profiles):
                    raise ValueError('unavailable')
                if any(p['available'] and p['auto'] and p['uuid'] not in marks for p in profiles):
                    raise ValueError('known network available')
                # Release the reader lock before waiting for association.
                fcntl.flock(lock, fcntl.LOCK_UN)
                subprocess.run(['nmcli', '--wait', '25', 'connection', 'up', 'uuid', uuid],
                               check=True, timeout=30, capture_output=True)
                return
            if action not in ('mark', 'unmark'):
                raise ValueError('unknown operation')
            mark(path, profiles, marks, uuid, action == 'mark')
        print(json.dumps([dict(p, personal=p['uuid'] in marks) for p in profiles]))


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Exception:
        # Never forward profile data, command output or credentials to shell logs.
        sys.exit(1)
