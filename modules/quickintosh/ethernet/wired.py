"""Read physical Ethernet interfaces and their per-link connectivity."""
import json
import os
from pathlib import Path
import subprocess


def snapshot():
    fields = ('GENERAL.DEVICE,GENERAL.TYPE,GENERAL.STATE,GENERAL.CONNECTION,'
              'GENERAL.CON-UUID,GENERAL.IP4-CONNECTIVITY,GENERAL.IP6-CONNECTIVITY,'
              'GENERAL.HWADDR,WIRED-PROPERTIES.CARRIER,IP4.ADDRESS,IP4.GATEWAY,'
              'IP4.DNS,IP6.ADDRESS,IP6.DNS')
    text = subprocess.check_output(['nmcli', '-t', '-e', 'no', '-f', fields, 'device', 'show'],
                                   env=dict(os.environ, LC_ALL='C'), text=True, timeout=6)
    result = []
    for block in text.split('GENERAL.DEVICE:')[1:]:
        name, *lines = block.splitlines()
        fields = {}
        for line in lines:
            key, _, value = line.partition(':')
            if value and value != '--':
                fields.setdefault(key.split('[')[0], []).append(value)
        def get(key):
            return ', '.join(fields.get(key, []))
        path = Path('/sys/class/net') / name
        if get('GENERAL.TYPE') != 'ethernet' or not (path / 'device').exists():
            continue
        try:
            speed = int((path / 'speed').read_text())
        except (OSError, ValueError):
            speed = 0
        state = int(get('GENERAL.STATE').split()[0])
        connectivity = [get('GENERAL.IP4-CONNECTIVITY')[:1], get('GENERAL.IP6-CONNECTIVITY')[:1]]
        result.append(dict(device=name, profile=get('GENERAL.CONNECTION'), uuid=get('GENERAL.CON-UUID'),
                           carrier=get('WIRED-PROPERTIES.CARRIER') == 'on', connected=state == 100,
                           busy=40 <= state <= 90 or state == 110, managed=state >= 30,
                           limited='4' not in connectivity and any(c in ('1','2','3') for c in connectivity),
                           mac=get('GENERAL.HWADDR'), ip=get('IP4.ADDRESS'), ipv6=get('IP6.ADDRESS'),
                           gateway=get('IP4.GATEWAY'), dns=', '.join(filter(None,[get('IP4.DNS'),get('IP6.DNS')])),
                           speed=f'{speed} Mbps' if speed > 0 else ''))
    return sorted(result, key=lambda d: (not d['connected'], not d['carrier'], d['device']))


if __name__ == '__main__':
    print(json.dumps(snapshot()))
