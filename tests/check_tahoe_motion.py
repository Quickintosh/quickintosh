"""Exercise the actual controls under a private Wayland compositor."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

assert Path(os.environ["XDG_RUNTIME_DIR"]).resolve().is_relative_to("/tmp")
shell = Path(os.environ["QUICKINTOSH_TEST_SOURCE"])
qs = os.environ["QUICKINTOSH_TEST_QS"]
out = Path(os.environ["QUICKINTOSH_REVIEW_DIR"])
out.mkdir(exist_ok=True)
qml = """import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.components
import qs.services
import qs.ui.topbar.statusarea as Status
import qs.ui.desktop as Desktop
import qs.ui.topbar.statusarea.volume as Audio
import qs.ui.widgets as Widgets
import qs.ui.topbar.statusarea.controlcenter as Center

ShellRoot {
    id: fixture
    Center.ControlCenter { id: center; onClosing: opened=false }
    property var timeline: []
    FrameAnimation {
        running: center._ccAnimating
        onTriggered: fixture.timeline.push([Date.now(), center.tileZoom, center.edgeReveal, center.panelVisibility])
    }
    Desktop.DesktopLayer {id: desktop}
    Widgets.WidgetGallery { id: gallery }
    function find(item,name) {
        if (!item || item.objectName===name) return item
        for (const child of item.children) {
            const hit=find(child,name)
            if (hit) return hit
        }
        return null
    }
    TestCase {id: input; when: false}
    PanelWindow {
        anchors {top: true; left: true}
        implicitWidth: 160; implicitHeight: 61
        TahoeSwitch {id: toggle; anchors.centerIn: parent}
    }
    Status.StatusSubMenuWindow {
        id: audio; xPos: 500
        onCloseRequested: opened=false
        contentComponent: Component {Audio.VolumePanel {}}
    }
    Status.StatusSubMenuWindow {
        id: brightness; xPos: 300
        onCloseRequested: opened=false
        contentComponent: Component {DisplayPanel {}}
    }
    IpcHandler {
        target: "motionQA"
        function select(which:string):void {
            if (which==="reduce") SettingsPreferences.accessibility.reduceMotion=true
            else if (which==="center") center.opened=true
            else if (which==="dismiss") center.opened=false
            else if (which==="audio") audio.opened=true
            else if (which==="display") brightness.opened=true
            else if (which==="close") { audio.opened=false;brightness.opened=false }
            else if (which==="press") input.mousePress(toggle,10,12)
            else if (which==="move") input.mouseMove(toggle,34,12,20)
            else if (which==="release") input.mouseRelease(toggle,43,12)
            else if (which==="gallery") {
                WidgetState.desktop=[]
                WidgetState.openGallery("desktop")
            } else if (which==="add") {
                const face=fixture.find(gallery.qaWindow.contentItem,"widget-add-symbol").parent.parent
                input.mouseClick(face,face.width/2,face.height/2)
            } else if (which==="done") WidgetState.closeGallery()
        }
        function panel():string {
            return JSON.stringify({zoom:center.tileZoom,rim:center.edgeReveal,opacity:center.panelVisibility,
                active:center._ccLoaderActive,animating:center._ccAnimating,frames:fixture.timeline})
        }
        function status():string {
            const menu=StatusMenuState.activeMenu
            return JSON.stringify({audio:audio.opened,display:brightness.opened,x:menu?.surface?.x,
                height:menu?.surface?.height,width:menu?.surface?.width,progress:menu?.progress,
                checked:toggle.checked,down:toggle.down,position:toggle.visualPosition,
                windowVisible:gallery.qaWindow?.visible,zone:WidgetState.galleryZone,editing:WidgetState.editingId,ww:gallery.qaWindow?.width,
                brightnessVisible:ShellConfig.options.topbar.brightnessVisible,
                flying:!!fixture.find(gallery.qaWindow?.contentItem,"qa-flight"),
                widgets:WidgetState.desktop.length,pending:Object.keys(WidgetState.insertOrigins).length})
        }
    }
}
"""
with tempfile.TemporaryDirectory() as temp:
    app = Path(temp)
    for p in shell.iterdir():
        if p.name != "shell.qml":
            (app / p.name).symlink_to(p)
    # Expose the gallery window in the isolated fixture only.
    for folder in [app/"ui", app/"ui/widgets"]:
        source=folder.resolve()
        folder.unlink()
        folder.mkdir()
        for child in source.iterdir():
            (folder/child.name).symlink_to(child)
    gallery=app/"ui/widgets/WidgetGallery.qml"
    content=gallery.read_text()
    gallery.unlink()
    gallery.write_text(content.replace(" id:root"," id:root\n property var qaWindow:null",1)
                       .replace("id:win;visible:", "id:win;Component.onCompleted:root.qaWindow=win;visible:")
                       .replace("required property var ownerSlot",'objectName:"qa-flight";required property var ownerSlot'))
    (app / "shell.qml").write_text(qml)
    with (out / "qml.log").open("w") as log:
        proc = subprocess.Popen([qs, "-p", app], stdout=log, stderr=log)
    def call(*args):
        return subprocess.check_output([qs,"-p",app,"ipc","call","motionQA",*args],
                                       stderr=subprocess.DEVNULL,timeout=5,text=True)
    def state():
        return json.loads(call("status"))
    def select(value):
        call("select", value)
    def capture(name):
        subprocess.run(["grim",str(out/(name+".png"))],check=True,timeout=6)
    try:
        for _ in range(100):
            assert proc.poll() is None, (out/"qml.log").read_text()[-1800:]
            try:
                if state():break
            except subprocess.CalledProcessError:
                time.sleep(.1)
        time.sleep(1)
        assert not state()["brightnessVisible"]
        select("press")
        assert state()["down"]
        select("move")
        assert 0 < state()["position"] < 1
        capture("switch")
        select("release")
        assert state()["checked"]
        select("audio")
        time.sleep(.3)
        capture("volume")
        select("display")
        midpoint=state()
        assert midpoint["display"] and not midpoint["audio"] and 0 < midpoint["progress"] < 1,midpoint
        capture("transition")
        deadline=time.monotonic()+3
        while state()["progress"]!=1 and time.monotonic()<deadline:
            time.sleep(.05)
        time.sleep(.25)
        capture("display")
        final=state()
        assert final["height"]>=180 and final["width"]==312 and final["x"]==144,final
        select("audio")
        select("display")
        select("audio")
        time.sleep(.3)
        assert state()["audio"] and not state()["display"]
        select("close")
        select("gallery")
        time.sleep(3)
        assert state()["windowVisible"] and state()["zone"]=="desktop"
        capture("gallery")
        select("add")
        time.sleep(.15)
        assert state()["flying"],state()
        capture("arrival")
        after=state()
        assert after["widgets"]==1 and after["pending"]==0,after
        time.sleep(.45)
        assert not state()["flying"]
        select("done")
        time.sleep(.3)
        capture("settled")
        def panel():
            return json.loads(call("panel"))
        def still():
            deadline = time.monotonic() + 3
            time.sleep(.25)
            while (seen := panel())["animating"] and time.monotonic() < deadline:
                time.sleep(.05)
            return seen
        select("center")
        opened = still()
        assert opened["active"] and opened["zoom"] == opened["rim"] == opened["opacity"] == 1, opened
        assert any(1 < frame[1] < 1.08 for frame in opened["frames"]), opened
        capture("control-center")
        select("dismiss")
        time.sleep(.04)
        select("center")
        opened = still()
        assert opened["active"] and opened["zoom"] == 1, opened
        select("dismiss")
        closed = still()
        assert not closed["active"] and closed["opacity"] == 0 and abs(closed["zoom"]-1.08)<.001, closed
        (out/"control-motion.json").write_text(json.dumps(closed))
        select("reduce")
        select("center")
        assert not panel()["animating"] and panel()["zoom"] == 1
        select("dismiss")
        assert not panel()["active"]
        select("audio")
        select("display")
        reduced=state()
        assert reduced["progress"]==1 and reduced["display"] and not reduced["audio"],reduced
        select("close")
        print("PASS",midpoint,final,after)
    finally:
        proc.terminate()
        proc.wait(timeout=8)
