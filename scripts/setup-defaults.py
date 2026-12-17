"""Seed a new Quickintosh installation; never replace existing settings."""
from pathlib import Path
import json, os, sys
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
profile={}
if os.environ.get('QUICKINTOSH_ISOLATED')=='1' and (source/'appearance.json').is_file():
    profile=json.loads((source/'appearance.json').read_text())['files']
    # Only seed appearance. Leave account, session security and hardware preferences alone.
    for name, keys in [('core/widgets.json',None),('rosa/config.json',('barPosition','cornerRadius','design','dockEnabled','fontDisplay'))]:
        path=home/'.config/quickintosh'/name
        visual=profile.get(str(path.relative_to(home)),{}).get('json',{})
        if keys:visual={k:visual[k] for k in keys if k in visual}
        if visual and not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('x') as f:json.dump(visual,f,indent=2)
            path.chmod(0o600)
    for filename in ['kitty.conf','current-theme.conf']:
        path=home/'.config/quickintosh/kitty'/filename
        original=profile['.config/kitty/'+filename]['text']
        content=original
        if filename=='kitty.conf':
            # The seed is a fallback until the wallpaper palette is rendered.
            content=original.replace('include current-theme.conf\n',
                'include current-theme.conf\nglobinclude themes/noctalia.conf\n')
        if path.resolve()!=path:continue
        if path.exists():
            if content!=original and path.is_file() and path.read_text()==original:
                path.write_text(content)
            continue
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x') as f:f.write(content)
for file,target in [('shell-config.json',home/'.config/quickintosh/shell-config.json'),('island.json',home/'.config/quickintosh/rosa/island.json')]:
    if target.exists(): continue
    data=json.loads((source/file).read_text())
    visual=profile.get(str(target.relative_to(home)),{}).get('json',{})
    for key in ('appearance','dockAppearance','glass','menuBar','topbar','style'):
        if key in visual:
            if isinstance(visual[key],dict) and isinstance(data.get(key),dict):data[key].update(visual[key])
            else:data[key]=visual[key]
    if file=='shell-config.json':
        data['topbar'].update(hardware_indicators())
        data['wallpaper']={'path':sys.argv[2]}
        if len(sys.argv)>3:
            data['wallpaper'].update(videoPath=sys.argv[3],videoEnabled=True)
        data['capture']['directory']='~/Desktop'
        data['dock']={'pinnedApps':[
            {'name':name,'cmd':cmd,'icon':icon,'iconPath':'','autostart':False}
            for name,cmd,icon in [('Launchpad','__launchpad__',''),('Finder','quickintosh-finder','system-file-manager'),('Terminal','kitty','kitty'),('Settings','','preferences-system')]]}
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('x') as out:json.dump(data,out,indent=2)
    target.chmod(0o600)
