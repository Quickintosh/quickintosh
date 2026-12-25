"""Run the assembled Dock menu with Qt pointer input on a private compositor."""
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
import qs.tahoedock
import qs.services
ShellRoot {
    id: root
    TestCase { id: driver; when: false }
    QtObject {
        id: dock
        property var menuScreen: Quickshell.screens[0]
        property var menuEntry: ({kind:'separator'})
        property bool menuVisible: false
        property real menuX: 0
        property real menuY: 0
        property var options: ({position:'bottom', minimizeEffect:'genie', magnificationEnabled:true})
        function closeContextMenu() { menuVisible = false }
    }
    DockMenu { id: popup; controller: dock; surface: dock }
    function panel(nested) {
        return driver.findChild(popup.item.contentItem, nested ? 'dock-submenu' : 'dock-menu')
    }
    function selected(item) {
        const names = []
        function collect(i) {
            if (i.objectName.startsWith('dock-menu-') && i.selected) names.push(i.modelData.id)
            for (const child of i.children) collect(child)
        }
        collect(item)
        return names
    }
    property int duplicateFrames: 0
    FrameAnimation {
        running: !!popup.item
        onTriggered: {
            if (root.selected(root.panel(false)).length > 1 || root.selected(root.panel(true)).length > 1)
                root.duplicateFrames++
        }
    }
    IpcHandler {
        target: 'menuQA'
        function open(side:string, mode:string, offset:int):void {
            Theme.setMode(mode)
            Theme.setAccent(mode === 'light' ? '#24359b' : '#bcc5ff')
            dock.options = ({position:side, minimizeEffect:'genie', magnificationEnabled:true})
            dock.menuX = side === 'bottom' ? offset : side === 'left' ? 80 : dock.menuScreen.width-80
            dock.menuY = side === 'bottom' ? dock.menuScreen.height-80 : offset
            dock.menuVisible = true
        }
        function move(name:string, nested:bool):string {
            const p = root.panel(nested)
            const row = driver.findChild(p,'dock-menu-'+name)
            driver.mouseMove(row, row.width/2, row.height/2, 1)
            const label = Array.from(row.children).find(c => c.text === row.caption)
            return JSON.stringify([root.selected(p), String(label.color), String(p.frame.selectionText)])
        }
        function diagonal():void {
            const from = driver.findChild(root.panel(false), 'dock-menu-effects')
            const to = driver.findChild(root.panel(true), 'dock-menu-minimize-effect')
            const dest = from.mapFromItem(to, to.width/2, to.height/2)
            for (let step = 1; step <= 8; ++step) {
                const t = step/8
                driver.mouseMove(from, from.width/2*(1-t) + dest.x*t, from.height/2*(1-t) + dest.y*t, 5)
            }
        }
        function inspect():string {
            const m = root.panel(false), sub = root.panel(true), f = m.frame
            const actual = f.vertical ? m.y + f.tip : m.x + f.tip
            const target = f.vertical ? dock.menuY : dock.menuX
            return JSON.stringify({main:root.selected(m), nested:root.selected(sub), open:popup.item.openItem?.id,
                tipError:Math.abs(actual-target), side:f.side, subSide:sub.frame.side,
                ink:String(f.selectionText), duplicates:root.duplicateFrames,
                fits:m.x>=0 && m.y>=0 && m.x+m.width<=dock.menuScreen.width && m.y+m.height<=dock.menuScreen.height})
        }
        function close():void { dock.closeContextMenu() }
    }
}
"""

with tempfile.TemporaryDirectory() as tmp, (out/'menus.log').open('w') as log:
    app = Path(tmp)
    for entry in shell.iterdir():
        if entry.name != 'shell.qml':
            (app/entry.name).symlink_to(entry)
    (app/'shell.qml').write_text(fixture)
    process = subprocess.Popen([qs, '-p', app], stdout=log, stderr=log)

    def call(*args):
        return subprocess.check_output([qs, '-p', app, 'ipc', 'call', 'menuQA', *args],
                                       text=True, stderr=subprocess.DEVNULL, timeout=6).strip()

    def inspect():
        return json.loads(call('inspect'))

    def eventually(wanted):
        deadline = time.monotonic() + 3
        while not wanted(state := inspect()) and time.monotonic() < deadline:
            time.sleep(.02)
        return state

    try:
        for _ in range(85):
            if process.poll() is not None:
                raise RuntimeError((out/'menus.log').read_text()[-1200:])
            try:
                call('close')
                break
            except subprocess.CalledProcessError:
                time.sleep(.1)
        for side in ('bottom', 'left', 'right'):
            for mode, offset in [('light', 70), ('dark', 330), ('glass', 450)]:
                call('open', side, mode, str(offset))
                time.sleep(.2)
                state = eventually(lambda state: state['tipError'] <= 1)
                assert state['side'] == side and not state['subSide'] and state['fits'], state
                assert state['tipError'] <= 1, state
                assert state['ink'] == ('#ffffff' if mode == 'light' else '#000000'), state
                for name in ('positions', 'effects', 'positions', 'effects'):
                    # Check the same event turn, before the submenu delay can expire.
                    selected, ink, expected = json.loads(call('move', name, 'false'))
                    assert selected == [name] and ink == expected, (selected, ink, expected)
                    if name == 'positions':
                        assert eventually(lambda state: state.get('open') == name).get('open') == name
                assert eventually(lambda state: state.get('open') == 'effects').get('open') == 'effects'
                time.sleep(.18)
                call('diagonal')
                state = eventually(lambda state: state['nested'])
                assert state['main'] == ['effects'] and state['nested'] == ['minimize-effect'], state
                assert not state['duplicates'], state
                call('close')
                print('PASS', side, mode, flush=True)
    finally:
        process.terminate()
        process.wait(timeout=6)
