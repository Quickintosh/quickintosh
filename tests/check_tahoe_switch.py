"""Exercise the packaged indicator on a private Wayland display with real Qt input."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

assert all(Path(os.environ[k]).resolve().is_relative_to('/tmp') for k in ('HOME', 'XDG_RUNTIME_DIR'))
shell = Path(os.environ['QUICKINTOSH_TEST_SOURCE'])
qs = os.environ['QUICKINTOSH_TEST_QS']
out = Path(os.environ['QUICKINTOSH_REVIEW_DIR'])
out.mkdir(exist_ok=True)
fixture = """import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.components
ShellRoot {
    id: qa
    property int changes: 0
    property var frames: []
    TestCase { id: input; when:false }
    FloatingWindow {
        visible: true
        implicitWidth: 220; implicitHeight: 76
        color: Theme.isLight ? "#f2f2f4" : "#19191b"
        TahoeSwitch {
            id: toggle
            anchors.centerIn:parent
            onToggled: qa.changes++
        }
        WifiSwitch {
            id: radio
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            enabled: false
        }
    }
    function geometry(control) {
        const track = control.indicator
        const thumb = input.findChild(track, "tahoe-switch-thumb")
        return [track.width, track.height, thumb.width, thumb.height,
                track.y + track.height / 2 - control.height / 2,
                control.opacity * track.opacity]
    }
    function snapshot() {
        const track = toggle.indicator
        const thumb = track.children.find(item=>item instanceof Rectangle)
        return [toggle.checked, toggle.down, toggle.position, track.progress,
                thumb.x, thumb.width, thumb.height, thumb.color.a, qa.changes]
    }
    FrameAnimation {
        running: qa.frames.length<100
        onTriggered: qa.frames.push(qa.snapshot())
    }
    IpcHandler {
        target: "switchQA"
        function action(name:string):void {
            if (name==="click") { qa.frames=[]; input.mouseClick(toggle, 20, 12) }
            if (name==="press") input.mousePress(toggle, 11, 12)
            if (name==="drag") { input.mouseMove(toggle, 25, 12, 15); input.mouseMove(toggle, 28, 12, 15) }
            if (name==="release") input.mouseRelease(toggle, 41, 12)
            if (name==="reduce") SettingsPreferences.accessibility.reduceMotion=true
            if (name==="disable") toggle.enabled=false
            if (name==="space") { toggle.forceActiveFocus(); input.keyClick(Qt.Key_Space) }
        }
        function sizes():string {
            return JSON.stringify([qa.geometry(toggle), qa.geometry(radio)])
        }
        function state():string { return JSON.stringify({now:qa.snapshot(),frames:qa.frames}) }
    }
}
"""
with tempfile.TemporaryDirectory() as folder, (out/'switch.log').open('w') as log:
    app = Path(folder)
    for entry in shell.iterdir():
        if entry.name != 'shell.qml':
            (app/entry.name).symlink_to(entry)
    (app/'shell.qml').write_text(fixture)
    proc = subprocess.Popen([qs, '-p', app], stdout=log, stderr=log)
    def call(*args):
        return subprocess.check_output([qs, '-p', app, 'ipc', 'call', 'switchQA', *args],
                                       text=True, stderr=subprocess.DEVNULL, timeout=6)
    def state():
        return json.loads(call('state'))
    def act(name, delay=.35):
        call('action',name)
        time.sleep(delay)
        return state()['now']
    try:
        for _ in range(85):
            try:
                if state(): break
            except subprocess.CalledProcessError:
                time.sleep(.1)
        time.sleep(.45)
        standard, unavailable = json.loads(call('sizes'))
        assert standard[:2] == [46, 21] and standard[4] == 0, standard
        assert unavailable[:-1] == standard[:-1], (standard, unavailable)
        start = state()['now']
        end = act('click')
        frames = state()['frames']
        assert end[0] and end[-1]==1 and end[3]==1, end
        assert max(row[5] for row in frames)>start[5]+1, frames
        assert all(row[7]>.99 for row in frames), frames
        assert any(row[3]>1 for row in frames), frames
        assert not act('click')[0]
        held = act('press')
        assert held[1] and held[7]<.5 and held[6]>start[6], held
        drag = act('drag',.06)
        assert 0<drag[2]<1 and abs(drag[2]-drag[3])<.001, drag
        assert act('release')[0]
        assert not act('space')[0]
        act('reduce',.12)
        reduced = act('click',.04)
        assert reduced[0] and reduced[3]==1 and abs(reduced[5]-start[5])<.01, reduced
        act('disable',.05)
        disabled, radio = json.loads(call('sizes'))
        assert disabled == radio == unavailable, (disabled, radio, unavailable)
        assert 0 < disabled[-1] < standard[-1], disabled
        assert act('click',.05)[-1]==reduced[-1]
        print('PASS click, stretch, hold, drag, keyboard, reduced motion and disabled state')
    finally:
        proc.terminate()
        proc.wait(timeout=6)
