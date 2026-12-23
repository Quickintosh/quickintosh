"""Report the physical link carrying the default route without collecting names."""
import json
import subprocess


def link_kind(devices, routes):
    connected = {}
    for line in devices.splitlines():
        parts = line.split(':')
        if len(parts) >= 3 and parts[2] == 'connected' and parts[1] in ('ethernet', 'wifi'):
            connected[parts[0]] = parts[1]
    physical = [r for r in routes if r.get('dev') in connected and r.get('type', 'unicast') == 'unicast']
    if physical:
        route = min(physical, key=lambda r: r.get('metric', 0))
        return connected[route['dev']]
    # VPN/tunnel defaults must not turn the underlying physical connection into Wi-Fi.
    return next((kind for kind in ('ethernet', 'wifi') if kind in connected.values()), 'offline')


def query(command):
    try:
        return subprocess.check_output(command, encoding='utf-8', errors='replace', timeout=3, stderr=subprocess.DEVNULL, env={'PATH': __import__('os').environ.get('PATH', ''), 'LC_ALL': 'C'})
    except (OSError, subprocess.SubprocessError):
        return ''


def main():
    devices = query(['nmcli', '-t', '-f', 'DEVICE,TYPE,STATE', 'device', 'status'])
    routes = []
    for family in ('-4', '-6'):
        try:
            routes.extend(json.loads(query(['ip', '-j', family, 'route', 'show', 'default']) or '[]'))
        except (ValueError, TypeError):
            pass
    print(json.dumps({'kind': link_kind(devices, routes)}))


if __name__ == '__main__':
    main()
