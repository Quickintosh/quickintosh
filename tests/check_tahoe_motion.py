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

ShellRoot {
    id: fixture
    Desktop.DesktopLayer {id: desktop}
    TestCase {id: input; when: false}
    PanelWindow {
        anchors {top: true; left: true}
        implicitWidth: 160; implicitHeight: 61
        TahoeSwitch {id: toggle; anchors.centerIn: parent}
    }
    Status.StatusSubMenuWindow {
        id: audio; xPos: 500
        onCloseRequested: opened=false
        contentComponent: Component {Item{signal closeRequested();implicitHeight:160}}
    }
    Status.StatusSubMenuWindow {
        id: brightness; xPos: 300
        onCloseRequested: opened=false
        contentComponent: Component {Item{signal closeRequested();implicitHeight:74;property int panelWidth:292}}
    }
    IpcHandler {
        target: "motionQA"
        function select(which:string):void {
            if (which==="audio") audio.opened=true
            else if (which==="display") brightness.opened=true
            else if (which==="close") { audio.opened=false;brightness.opened=false }
            else if (which==="press") input.mousePress(toggle,10,12)
            else if (which==="move") input.mouseMove(toggle,34,12,20)
            else if (which==="release") input.mouseRelease(toggle,43,12)
            else if (which==="add") {
                WidgetState.desktop=[]
                WidgetState.addWidget("desktop","clock","s","","auto",{x:690,y:550,scale:.66,screen:Quickshell.screens[0].name})
            }
        }
        function status():string {
            const menu=StatusMenuState.activeMenu
            return JSON.stringify({audio:audio.opened,display:brightness.opened,x:menu?.surface?.x,
                height:menu?.surface?.height,width:menu?.surface?.width,progress:menu?.progress,
                checked:toggle.checked,down:toggle.down,position:toggle.visualPosition,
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
        select("press")
        assert state()["down"]
        select("move")
        assert 0 < state()["position"] < 1
        capture("switch")
        select("release")
        assert state()["checked"]
        select("audio")
        time.sleep(.3)
        select("display")
        midpoint=state()
        assert midpoint["display"] and not midpoint["audio"] and 0 < midpoint["progress"] < 1,midpoint
        capture("transition")
        time.sleep(.25)
        final=state()
        assert final["height"]==74 and final["width"]==292 and final["x"]==280,final
        select("audio")
        select("display")
        select("audio")
        time.sleep(.3)
        assert state()["audio"] and not state()["display"]
        select("close")
        select("add")
        time.sleep(.08)
        capture("arrival")
        after=state()
        assert after["widgets"]==1 and after["pending"]==0,after
        time.sleep(.45)
        capture("settled")
        print("PASS",midpoint,final,after)
    finally:
        proc.terminate()
        proc.wait(timeout=8)
