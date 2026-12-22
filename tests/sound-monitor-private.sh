#!/usr/bin/env bash
# Uses only the private daemon and synthetic audio. Optional Zam plugins via LADSPA_PATH/LV2_PATH.
set -euo pipefail
script=$(realpath "$0")
cd "$(dirname "$script")/../modules/quickintosh/sound-polish"
if [[ ${1:-} != --session ]]; then
    home=$(mktemp -d)
    mkdir -m700 "$home/run"
    trap 'rm -rf "$home"' EXIT
    for pass in setup login; do
        QI_AUDIO_TEST="$home" XDG_RUNTIME_DIR="$home/run" dbus-run-session -- bash "$script" --session "$pass"
    done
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
timeout 15 python3 - "$2" <<'PY'
import array,json,subprocess as sp,sys,time
import monitor_audio as m
import soundfx as fx

def invoke(program,**req):
    run=sp.run(['python3',program+'.py'],input=json.dumps(req),capture_output=True,text=True,check=True)
    return json.loads(run.stdout or '{}')

def graph():
    return {n['id']:n['info']['props']['node.name'] for n in json.loads(sp.check_output(['pw-dump']))
            if n['type'].endswith(':Node')}

def capture():
    app=sp.Popen(['pw-cat','-r','--raw','--target','StudioIn','--rate','48000',
                  '--format','f32','--channels','2','-'],stdout=sp.PIPE)
    data=array.array('f',app.stdout.read(240000))
    app.terminate()
    app.wait()
    return [max(data[-16000+i::2]) for i in (0,1)]

before=graph()
nodes,ports,links=m.snapshot()
source,serial,_=nodes['TestMic']
dest,target_serial,_=nodes['StudioOut']
req=dict(source='TestMic',id=source,serial=serial,sink=dest,sinkSerial=target_serial)
if sys.argv[1]=='setup':
    invoke('soundfx',op='save',id=source,serial=serial,profile=dict(fx.DEFAULT,enabled=True,preamp=-6))
    invoke('soundfx',op='save',id=dest,serial=target_serial,profile=dict(fx.DEFAULT,enabled=True,preamp=-6))
    result=invoke('monitor_audio',op='set',target='StudioOut',**req)
    assert result.get('active'), result
else:
    invoke('soundfx',op='restore')
    invoke('monitor_audio',op='restore')
    invoke('monitor_audio',op='restore')
    assert invoke('monitor_audio',op='get',**req)['active']
assert graph()==before
nodes,ports,links=m.snapshot()
owned=[pair for tag,pair in links.values() if tag==m.key("TestMic")]
assert len(owned)==2 and set(owned)==m.routes(source,dest,ports)
levels=capture()
print(sys.argv[1],levels,'same nodes, two direct links',flush=True)
assert all(abs(v-.25119)<.002 for v in levels)
if sys.argv[1]=='login':
    assert not invoke('monitor_audio',op='set',target='',**req)['active']
    assert not any(tag for tag,_ in m.snapshot()[2].values())
    assert all(v<.001 for v in capture())
    invoke('monitor_audio',op='restore')
    assert not invoke('monitor_audio',op='get',**req)['active']
    assert not m.routes(99,98,{})
    assert m.routes(1,2,{(1,"out"):{"MONO":7},(2,"in"):{"FL":8,"FR":9,"LFE":10}})=={(7,8),(7,9)}
    out,inp=owned[0]
    sp.run(["pw-link",str(out),str(inp)],check=True)
    conflict=invoke("monitor_audio",op="set",target="StudioOut",**req)
    assert conflict.get("error") and not invoke("monitor_audio",op="get",**req)["active"]
    assert (None,(out,inp)) in m.snapshot()[2].values()
    print("PASS monitoring off, no reconnect, external link preserved")
PY
