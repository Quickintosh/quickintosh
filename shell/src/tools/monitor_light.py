"""Select only the DDC bus exposed by the requested DRM connector."""
import json
from pathlib import Path
import re
import sys
import subprocess


def bus_for(output, drm=Path('/sys/class/drm')):
    if not re.fullmatch(r'[A-Za-z0-9-]{1,60}', output):
        raise ValueError('Invalid output')
    matches = []
    for device in drm.glob('card[0-9]*-' + output):
        if device.name.partition('-')[2] != output or (device/'status').read_text().strip() != 'connected':
            continue
        bus = (device/'ddc').resolve().name
        if re.fullmatch('i2c-[0-9]+', bus):
            matches.append(bus[4:])
    if len(matches) != 1:
        raise ValueError('No unique brightness endpoint')
    return matches[0]


def control(output, request=None):
    from brightness import run
    command = ['ddcutil', '--bus', bus_for(output)]
    data = run(command + ['getvcp', '10', '--brief']).split()
    if data[:3] != ['VCP', '10', 'C'] or int(data[4]) <= 0:
        raise ValueError('Brightness unavailable')
    level, maximum = map(int, data[3:5])
    if request is not None:
        level = max(1, min(maximum, round(float(request)*maximum)))
        run(command + ['setvcp', '10', str(level)])
    return {'value':level/maximum, 'available': True}


if __name__ == '__main__':
    try:
        print(json.dumps(control(*sys.argv[1:])))
    except (OSError, ValueError, RuntimeError, IndexError, subprocess.SubprocessError):
        print(json.dumps({'available':False}))
