"""Run a complete private Quickintosh under capture-native's nested compositor."""
from pathlib import Path
import json, re, subprocess, time


def studio(e, r, start):
    here = Path(__file__).parent
    repo = here.parents[1]
    assert r.parent == Path('/tmp') and e['XDG_RUNTIME_DIR'] == str(r/'runtime')
    media = Path(e['QUICKINTOSH_TOUR'])
    src = r/'source'
    home = r/'home'
    qs = e['QUICKINTOSH_TEST_QS']
    e.update(XDG_CONFIG_HOME=str(home/'.config'), XDG_CACHE_HOME=str(home/'.cache'),
             XDG_DATA_HOME=str(home/'.local/share'), XDG_STATE_HOME=str(home/'.local/state'),
             QT_FFMPEG_DECODING_HW_DEVICE_TYPES='vaapi', PULSE_SERVER='unix:/nonexistent',
             DBUS_SESSION_BUS_ADDRESS='unix:path='+str(r/'bus'), XDG_CURRENT_DESKTOP='Hyprland',
             HTTP_PROXY='http://127.0.0.1:9', HTTPS_PROXY='http://127.0.0.1:9')
    for key in ('SSH_AUTH_SOCK','XAUTHORITY','DBUS_STARTER_ADDRESS','PIPEWIRE_REMOTE'):
        e.pop(key,None)
    start(['dbus-daemon','--session','--nofork','--address='+e['DBUS_SESSION_BUS_ADDRESS']],'bus.log')
    def call(*args):
        return subprocess.check_output(args,env=e,text=True,timeout=12).strip()
    call('python3',here/'prepare_profile.py','--home',home,'--theme',
         repo/'upstream/quickintosh/assets/icons_desktop/MacTahoe/apps/scalable','--ardia-icon',e['TOUR_ICON'])
    call('python3',here/'prepare_source.py','--source',Path(e['QUICKINTOSH_REVIEW_SOURCE']).parent,'--destination',src)
    call('python3',here/'prepare_samples.py','--home',home,'--logo',repo/'website/assets/quickintosh.png')
    fonts=home/'.local/share/fonts'
    fonts.parent.mkdir(parents=True,exist_ok=True)
    fonts.symlink_to(Path(e['TOUR_FONTS']).resolve())
    apps=home/'.local/share/applications'
    apps.mkdir(exist_ok=True)
    for name in ('kitty','discord','discord-canary','btop','gvim','org.kde.kdeconnect.app','steam','spotify','obs','org.gnome.Nautilus','org.gnome.Calculator'):
        item=Path('/run/current-system/sw/share/applications')/(name+'.desktop')
        if item.is_file():(apps/item.name).symlink_to(item)
    settings = home/'.local/state/quickintosh/settings'
    settings.mkdir(parents=True, exist_ok=True)
    (settings/'native-glass-runtime.json').write_text(json.dumps(dict(instance=e['HYPRLAND_INSTANCE_SIGNATURE'],
        targets=['cc','notifications','banners','spotlight','menus','island','dock'])))
    prefs=home/'.config/quickintosh/core/settings-preferences.json'
    prefs.parent.mkdir(parents=True,exist_ok=True)
    prefs.write_text(json.dumps({'profile':{'displayName':'Alex'}}))
    wrapper=(Path(e['QUICKINTOSH_REVIEW_PACKAGE'])/'bin/quickintosh').read_text()
    for key in ['PATH','QML_IMPORT_PATH','QT_PLUGIN_PATH','XDG_DATA_DIRS']:
        for match in re.finditer(r'^\s*export '+key+r'="([^"]+)"',wrapper,re.M):
            e[key]=match[1].replace('${'+key+':-}',e.get(key,'')).replace('$'+key,e.get(key,''))
    e['XDG_DATA_DIRS']=e['XDG_DATA_DIRS'].split(':${')[0]+':/run/current-system/sw/share'
    e['PIPEWIRE_RUNTIME_DIR']=e['XDG_RUNTIME_DIR']
    start(['pipewire'],'pw.log')
    time.sleep(.7)
    start(['pw-cat','--playback','--target','0','--properties','{ application.name = "Music" }','--raw','--rate','48000','--channels','2','/dev/zero'],'stream.log')
    start(['mpv','--no-config','--ao=null','--no-video','--loop-file=inf',
           '--input-ipc-server='+str(r/'mpv.sock'),media/'song.mp3'],'mpv.log')
    time.sleep(.6)
    start([e['TOUR_GIO'],here/'music_bridge.py','--socket',r/'mpv.sock','--art',media/'song.jpg'],'music.log')
    start([qs,'-p',src/'presentation-wallpaper.qml'],'wall.log')
    start([qs,'-p',src],'shell.log')
    time.sleep(5)
    call(qs,'-p',src/'presentation-wallpaper.qml','ipc','call','presentationWallpaper','set',e['TOUR_VIDEO'])
    call(qs,'-p',src,'ipc','call','presentation','init')
    call(qs,'-p',src,'ipc','call','presentation','seedNotes')
    time.sleep(3)
    # Only the studio's isolated PipeWire socket and silent stream are eligible.
    nodes=json.loads(call('pw-dump'))
    for node in nodes:
        props=node.get('info',{}).get('props',{})
        if node['type']=='PipeWire:Interface:Node' and props.get('application.name')=='Music' and props.get('node.name')=='pw-cat':
            call('pw-cli','set-param',str(node['id']),'Props','{ channelVolumes: [ 0.51 0.51 ] }')
    call('hyprctl','dismissnotify','-1')
    call('grim',r/'desktop.png')
    keys='PATH HOME WAYLAND_DISPLAY HYPRLAND_INSTANCE_SIGNATURE XDG_RUNTIME_DIR XDG_STATE_HOME XDG_DATA_HOME XDG_DATA_DIRS XDG_CONFIG_HOME XDG_CACHE_HOME QT_PLUGIN_PATH QML_IMPORT_PATH QT_QPA_PLATFORM DBUS_SESSION_BUS_ADDRESS QUICKINTOSH_TEST_QS PULSE_SERVER LANG HTTP_PROXY HTTPS_PROXY'
    (r/'env.json').write_text(json.dumps({k:e[k] for k in keys.split() if k in e}))
    print('READY',r,flush=True)
    for _ in range(1200):
        if (r/'stop').exists():break
        time.sleep(1)
