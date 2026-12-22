#!/usr/bin/env bash
# Uses only the private daemon and synthetic audio. Optional Zam plugins via LADSPA_PATH/LV2_PATH.
set -euo pipefail
script=$(realpath "$0")
cd "$(dirname "$script")/../modules/quickintosh/sound-polish"
if [[ ${1:-} != --session ]]; then
    home=$(mktemp -d)
    mkdir -m700 "$home/run"
    trap 'rm -rf "$home"' EXIT
    QI_AUDIO_TEST="$home" XDG_RUNTIME_DIR="$home/run" dbus-run-session -- bash "$script" --session
    exit
fi
home=${QI_AUDIO_TEST:?}
export HOME="$home" XDG_RUNTIME_DIR="$home/run" XDG_CONFIG_HOME="$home/config"
export XDG_STATE_HOME="$home/state" XDG_CACHE_HOME="$home/cache" DBUS_SYSTEM_BUS_ADDRESS="unix:path=$home/absent"
unset PIPEWIRE_REMOTE PIPEWIRE_RUNTIME_DIR PIPEWIRE_CONFIG_DIR PIPEWIRE_CONFIG_NAME
trap 'kill $(jobs -pr) 2>/dev/null || true; wait || true' EXIT
mkdir -pm700 "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME/wireplumber/wireplumber.conf.d"
echo 'wireplumber.profiles = { main = { monitor.alsa = disabled monitor.bluez = disabled monitor.v4l2 = disabled monitor.libcamera = disabled } }' >"$XDG_CONFIG_HOME/wireplumber/wireplumber.conf.d/test.conf"
pipewire >"$HOME/server" 2>&1 &
sleep .5
pw-cli create-node adapter '{ factory.name=audiotestsrc library.name=audiotestsrc/libspa-audiotestsrc node.name=TestMic media.class=Audio/Source object.linger=true audio.position=[ FL FR ] }'
wireplumber >"$HOME/session" 2>&1 &
sleep .6
pw-loopback -n TestLoop --capture-props='media.class=Audio/Sink node.name=StudioOut audio.position=[ FL FR ]' --playback-props='media.class=Audio/Source node.name=StudioIn audio.position=[ FL FR ]' >"$HOME/loop" 2>&1 &
sleep .6
if [[ -n ${QI_TEST_VST:-} ]];then
    export QUICKINTOSH_VST_WORKERS="$QI_TEST_VST" QUICKINTOSH_VST_PREFIX="$WINEPREFIX"
fi
timeout 100 python3 - <<'PY'
import array,json,math,os,subprocess as sp,threading
import soundfx as fx

def devices():
    return {p['node.name']:(n['id'],str(p['object.serial']))
            for n in json.loads(sp.check_output(['pw-dump']))
            if (p:=(n.get('info') or {}).get('props',{})).get('media.class') in ['Audio/Source','Audio/Sink']}

def save(target,profile):
    i,s=before[target]
    return fx.handle(dict(op="save",id=i,serial=s,profile=profile))

def capture(source, tone=False):
    args=['--raw','--rate','48000','--format','f32','--channels','2','-']
    rec=sp.Popen(['pw-cat','-r','--target',source,*args],stdout=sp.PIPE)
    if tone:
        signal=array.array('f',[.1*math.sin(i*math.pi/24) for i in range(48) for _ in range(2)]*800)
        play=sp.Popen(['pw-cat','-p','--target','StudioOut',*args],stdin=sp.PIPE)
        sender=threading.Thread(target=play.communicate,args=(signal.tobytes(),))
        sender.start()
    data=array.array('f',rec.stdout.read(180000))
    rec.terminate()
    rec.wait()
    if tone: sender.join()
    levels=[max(data[-16000+i::2]) for i in (0,1)]
    print(source,levels,flush=True)
    return levels

fx.BASE.mkdir(parents=True)
before=devices()
assert set(before)=={'TestMic','StudioIn','StudioOut'},before
assert all(abs(v-1)<.002 for v in capture('TestMic'))
profile=fx.parse_apo("Preamp: -3 dB\nFilter 1: ON PK Fc 440 Hz Gain -3 dB Q 1")
profile['enabled']=True
save('TestMic',profile)
assert all(abs(v-.501187)<.002 for v in capture('TestMic'))
save('StudioOut',dict(fx.DEFAULT,enabled=True,bands=[0]*5+[-6]+[0]*4))
assert all(abs(v-.050119)<.002 for v in capture('StudioIn',True))
assert all(abs(v-.501187)<.002 for v in capture('TestMic'))
save('TestMic',dict(fx.DEFAULT,enabled=True,bands=[-1]*10))
capture('TestMic')
i,s=before['TestMic']
assert fx.handle(dict(op='read',id=i,serial=s))['confirmed']
# Simulate loss of the adapter graph, then use the same restoration path as the shell.
fx.apply((i,s),fx.DEFAULT,fx.read(dict(fx.devices())[(i,s)][0]))
assert all(abs(v-1)<.002 for v in capture('TestMic'))
fx.handle(dict(op='restore'))
assert all(.8<v<.9 for v in capture('TestMic'))
for kind,plugin,control in [('ladspa','ZamComp-ladspa',dict(Threshold=-18,Ratio=3)),('lv2','urn:zamaudio:ZamComp',dict(thr=-18,rat=3))]:
    if not os.getenv('QI_TEST_ZAM'):continue
    save('TestMic',dict(fx.DEFAULT,enabled=True,chain=[dict(kind=kind,plugin=plugin,label='ZamComp',control=control)]))
    levels=capture('TestMic')
    read=fx.handle(dict(op='read',id=i,serial=s))
    print(kind,read['controls'],flush=True)
    assert read['confirmed'] and all(.01<v<.8 for v in levels)
if os.getenv('QI_TEST_VST'):
    result=save('StudioOut',dict(fx.DEFAULT,enabled=True,chain=[dict(kind='vst2',plugin=os.environ['QI_TEST_VST']+'/gain.dll',values=[.25])]))
    token=result['profile']['chain'][0]['token']
    assert result['windows'][token]==[dict(name='Gain',display='25',unit='%',value=.25)]
    print('PASS plugin parameter discovery',result['windows'][token],flush=True)
    assert all(abs(v-.025)<.001 for v in capture('StudioIn',True))
    save('StudioOut',fx.DEFAULT)
    assert all(abs(v-.1)<.001 for v in capture('StudioIn',True))
    save('TestMic',dict(fx.DEFAULT,enabled=True,chain=[dict(kind='vst2',plugin=os.environ['QI_TEST_VST']+'/gain.dll',values=[.25])]))
    assert all(abs(v-.25)<.002 for v in capture('TestMic'))
    saved=fx.handle(dict(op='read',id=i,serial=s))
    fx.manager.stop(fx.manager.effects(saved['profile']))
    import time
    time.sleep(.3)
    assert not fx.manager.running(saved['profile'])
    fx.handle(dict(op='restore'))
    assert all(abs(v-.25)<.002 for v in capture('TestMic'))
    restored=fx.handle(dict(op='read',id=i,serial=s))
    assert restored['confirmed'] and restored['windows']==saved['windows'] and restored['windows']
    print('PASS Wine stereo via PipeWire and restored parameter metadata')
    save('TestMic',dict(fx.DEFAULT,enabled=True,chain=[dict(kind='vst2',plugin=os.environ['QI_TEST_VST']+'/gain.dll',values=[])]))
    assert all(abs(v-.75)<.002 for v in capture('TestMic'))
    print('PASS factory gain restored')
save('TestMic',fx.DEFAULT)
assert all(abs(v-1)<.002 for v in capture('TestMic'))
try:
    fx.handle(dict(op='save',id=i,serial='stale',profile=profile))
except KeyError:
    pass
else:
    raise AssertionError("reused node accepted")
for invalid in ["Include: config.txt","VSTPlugin: Library test.dll","Preamp: 90 dB","Filter 1: ON PK Fc 0 Hz Gain 3 dB Q 1"]:
    try:
        fx.parse_apo(invalid)
    except ValueError:
        continue
    raise AssertionError(invalid)
assert devices()==before
print("PASS audio, bypass, device identity")
PY
if [[ -n ${QI_TEST_VST:-} ]]; then sleep .5; test ! -S "$XDG_RUNTIME_DIR/quickintosh-vst/0.ctl"; fi
