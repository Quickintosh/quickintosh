"""Seed a new Quickintosh installation; never replace existing settings."""
from pathlib import Path
import json, sys
def hardware_indicators(root=Path('/sys/class')):
    def battery(path):
        try:
            return (path/'type').read_text().strip() == 'Battery' and (
                not (path/'scope').exists() or (path/'scope').read_text().strip() != 'Device')
        except OSError:
            return False
    return {
        'batteryVisible': any(battery(p) for p in (root/'power_supply').glob('*')),
        'showWifi': any((p/'wireless').exists() or (p/'phy80211').exists()
                        for p in (root/'net').glob('*')),
        'showBluetooth': any((root/'bluetooth').glob('hci[0-9]*')),
    }


source=Path(sys.argv[1]); home=Path.home()
for file,target in [('shell-config.json',home/'.config/quickintosh/shell-config.json'),('island.json',home/'.config/quickintosh/rosa/island.json')]:
    if target.exists(): continue
    data=json.loads((source/file).read_text())
    if file=='shell-config.json':
        data['topbar'].update(hardware_indicators())
        data['wallpaper']={'path':sys.argv[2]}
        data['capture']['directory']='~/Desktop'
        data['dock']={'pinnedApps':[
            {'name':name,'cmd':cmd,'icon':icon,'iconPath':'','autostart':False}
            for name,cmd,icon in [('Launchpad','__launchpad__',''),('Finder','quickintosh-finder','system-file-manager'),('Terminal','kitty','kitty'),('Settings','','preferences-system')]]}
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x') as out:json.dump(data,out,indent=2)
    target.chmod(0o600)
