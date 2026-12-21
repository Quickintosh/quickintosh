"""Check the installed menu bar without starting screen capture or adjusting hardware."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

shell = Path(os.environ['QUICKINTOSH_TEST_SOURCE'])
qs = os.environ['QUICKINTOSH_TEST_QS']
out = Path(os.environ['QUICKINTOSH_REVIEW_DIR'])
assert all(Path(os.environ[k]).resolve().is_relative_to('/tmp') for k in ['HOME', 'XDG_RUNTIME_DIR'])
out.mkdir(exist_ok=True)
fixture = """import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.topbar.statusarea as Status
import qs.components

ShellRoot {
    id: qa
    PanelWindow {
        id: bar
        anchors {top:true;left:true;right:true}
        implicitHeight:38
        color:"#202437"
        Status.StatusArea {
            id: area
            anchors.centerIn:parent
            hostWindow:bar
            barWidth:bar.width
        }
    }
    function lookup(item) {
        if(item.objectName==="menubar-target-brightness") return item
        for (const child of item.children) {
            const hit=lookup(child)
            if(hit) return hit
        }
        return null
    }
    IpcHandler {
        target:"barQA"
        function simulate(capture:bool,display:bool,light:bool):void {
            ShellConfig.options.topbar.brightnessVisible=true
            Theme.setMode(light ? "light":"dark")
            bar.color=light ? "#eeeeff":"#202437"
            CaptureState.recording=capture
            const monitor=qa.lookup(area)
            if (StatusMenuState.brightnessOpened!==display) monitor.toggle()
        }
        function snapshot():string {
            const monitor=qa.lookup(area)
            const sharing=monitor.parent.children.find(item=>item instanceof Status.ScreenSharingIndicator)
            const highlight=monitor.children.find(item=>item instanceof BarMenuHighlight)
            const glyph=monitor.children.find(item=>item instanceof GalleryPngIcon)
            return JSON.stringify({selected:highlight.visible,monitorHeight:highlight.height,
                size:glyph.size,capture:sharing.visible,shareHeight:sharing.children[0].background.height,
                gap:monitor.x-sharing.x-sharing.width,point:monitor.mapToItem(bar.contentItem,0,0),
                screenWidth:bar.width,hit:[monitor.height,sharing.height]})
        }
    }
}
"""
with tempfile.TemporaryDirectory() as folder:
    app = Path(folder)
    for child in shell.iterdir():
        if child.name != 'shell.qml':
            (app/child.name).symlink_to(child)
    (app/'shell.qml').write_text(fixture)
    log = out/'qml.log'
    with log.open('w') as trace:
        proc = subprocess.Popen([qs,'-p',app],stdout=trace,stderr=trace)
        def call(*args):
            return subprocess.check_output([qs,'-p',app,'ipc','call','barQA',*args],
                                           text=True,stderr=subprocess.DEVNULL,timeout=6)
        try:
            for _ in range(60):
                assert proc.poll() is None,log.read_text()[-1100:]
                try:
                    call('simulate','false','false','false')
                    break
                except subprocess.CalledProcessError:
                    time.sleep(.1)
            time.sleep(.6)
            states = {}
            for key,sharing,selected,light in [('idle',False,False,False),('open',False,True,False),
                                               ('both',True,True,False),('sharing',True,False,False),
                                               ('light',True,True,True),('ended',False,False,True)]:
                call('simulate',*(str(v).lower() for v in (sharing,selected,light)))
                time.sleep(.32)
                state = json.loads(call('snapshot'))
                assert state['selected']==selected and state['capture']==sharing,state
                assert state['size']==17 and state['monitorHeight']==21,state
                if sharing:
                    assert state['shareHeight']==21 and state['hit']==[26,26] and 0<=state['gap']<=4,state
                states[key]=state
                subprocess.run(['grim',str(out/(key+'.png'))],check=True,timeout=6)
            (out/'states.json').write_text(json.dumps(states))
            print('PASS',states['both'])
        finally:
            proc.terminate()
            proc.wait(timeout=6)
