"""Drag and resize displays on the real page with a simulated pointer.

Runs in a private headless compositor with a fake hyprctl, never on the user's
outputs. Needs QUICKINTOSH_TEST_SOURCE (assembled shell) and sway/grim/qs.
"""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest

from private_screen import AVAILABLE, PrivateScreen

SOURCE = os.getenv("QUICKINTOSH_TEST_SOURCE")


@unittest.skipUnless(SOURCE and AVAILABLE, "assembled shell, sway, grim and qs required")
class DisplayDrag(unittest.TestCase):
    def test_drag_and_resize(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            app = home / "app"
            app.mkdir()
            for item in Path(SOURCE).iterdir():
                if item.name != "shell.qml":
                    (app / item.name).symlink_to(item.resolve())
            base = dict(width=1920, height=1080, y=0, scale=1, refreshRate=60,
                        availableModes=["1920x1080@60Hz", "1280x720@60Hz"])
            monitors = [dict(base, name="eDP-1", x=0, height=1200, scale=1.5),
                        dict(base, name="HDMI-A-1", x=1280), dict(base, name="DP-1", x=3200)]
            helpers = home / "bin"
            helpers.mkdir()
            (helpers / "hyprctl").write_text(
                "#!/bin/sh\ncase \"$1\" in\n monitors) echo '" + json.dumps(monitors) +
                "';;\n eval) echo ok;;\n *) echo '[]';;\nesac\n")
            (helpers / "hyprctl").chmod(0o700)
            (app / "shell.qml").write_text(SCENE)
            with PrivateScreen(home, "640x560", {"HYPRLAND_INSTANCE_SIGNATURE": "quickintosh-display-test",
                                                 "QUICKINTOSH_ISOLATED": "0",
                                                 "QT_QUICK_BACKEND": "software"}) as screen:
                screen.env["PATH"] = str(helpers) + os.pathsep + screen.env["PATH"]
                process = screen.shell(app)
                log = home / "qs.log"
                deadline = time.monotonic() + 40
                while time.monotonic() < deadline and process.poll() is None:
                    if "DRAG_OK" in log.read_text():
                        break
                    time.sleep(.1)
                output = log.read_text()
                if "DRAG_OK" in output and os.getenv("QUICKINTOSH_TEST_CAPTURE"):
                    screen.capture(os.environ["QUICKINTOSH_TEST_CAPTURE"])
            self.assertIn("DRAG_OK", output, output[-3000:])
            for error in ("ReferenceError", "TypeError", "Binding loop", "is not a type"):
                self.assertNotIn(error, output)


SCENE = """
import QtQuick
import QtTest
import Quickshell
import qs.services
import qs.ui.settings.pages
Scope {
 id: test
 property int phase:0
 property var failures:[]
 function find(item,name){
  if(item.objectName===name)return item
  for(const child of item.children){const match=find(child,name);if(match)return match}
  return null
 }
 function get(name){const c=find(page,name);if(!c)throw Error("Missing "+name);return c}
 function check(value,what){if(!value){failures=failures.concat(what);console.log("DRAG_FAILURE",phase,what,JSON.stringify(layout()))}}
 function layout(){const all={};for(const s of MonitorState.drafts)all[s.output]=s.position;return all}
 function overlaps(){
  const boxes=MonitorState.drafts.filter(s=>!s.disabled && !s.mirror).map(s=>Object.assign(MonitorState.position(s),MonitorState.dimensions(s)))
  return boxes.some((a,i)=>boxes.slice(i+1).some(b=>a.x<b.x+b.w-.01 && b.x<a.x+a.w-.01 && a.y<b.y+b.h-.01 && b.y<a.y+a.h-.01))
 }
 // Small steps, as a hand would do; this is what lets a Flickable steal a drag.
 function drag(name,lx,ly){
  const card=get("display-"+name),f=card.width/card.dims.w
  const from=card.mapToItem(page,card.width/2,card.height/2),dx=lx*f,dy=ly*f
  pointer.mousePress(page,from.x,from.y,Qt.LeftButton)
  for(let i=1;i<=20;i++)pointer.mouseMove(page,from.x+dx*i/20,from.y+dy*i/20,5,Qt.LeftButton)
  pointer.mouseRelease(page,from.x+dx,from.y+dy,Qt.LeftButton)
 }
 TestCase{id:pointer;when:false;name:"PrivateDisplayPointer"}
 FloatingWindow {
  visible:true;implicitWidth:640;implicitHeight:560;color:Theme.isLight ? "#f2f2f4":"#242426"
  MonitorsPage {id:page;anchors.fill:parent}
 }
 Timer {
  interval:350;running:true;repeat:true
  onTriggered:{
   if(!MonitorState.started || MonitorState.loading || !page.chosen)return
   // Without rendered frames the layout is stale and clicks hit other controls.
   if(get("scale-1.25").mapToItem(page,0,0).y<get("display-selector").mapToItem(page,0,0).y)return
   try {
    switch(phase){
    case 0:
     drag("DP-1",-1920,1180)
     check(layout()["DP-1"]==="1280x1080","vertical drag with magnet")
     check(!overlaps(),"overlap after vertical drag")
     MonitorState.reset();break
    case 1:
     drag("DP-1",700,500)
     const free=MonitorState.position(MonitorState.drafts.find(s=>s.output==="DP-1"))
     check(Math.abs(free.x-3900)<40 && Math.abs(free.y-500)<40,"free position")
     MonitorState.reset();break
    case 2:
     drag("DP-1",-1500,100)
     check(layout()["DP-1"]!=="3200x0" && !overlaps(),"drop on top of another display")
     MonitorState.reset();break
    case 3:
     page.selection="eDP-1"
     page.update({scale:1})
     check(layout()["HDMI-A-1"]==="1920x0" && layout()["DP-1"]==="3840x0","neighbours follow growth")
     page.update({scale:1.5})
     check(layout()["HDMI-A-1"]==="1280x0" && !MonitorState.dirty,"neighbours return")
     page.update({transform:1})
     check(!overlaps(),"rotation")
     MonitorState.reset()
     page.selection="HDMI-A-1"
     page.update({scale:.85})
     check(!overlaps() && layout()["DP-1"]==="3584x0","scale corrected by Hyprland")
     MonitorState.reset()
     page.update({disabled:true})
     page.selection="DP-1";page.update({position:"1280x0"})
     page.selection="HDMI-A-1";page.update({disabled:false})
     check(!overlaps(),"re-enabled display finds room")
     MonitorState.reset();page.selection="DP-1";page.coordinate("x","2000")
     check(!overlaps(),"typed coordinates")
     MonitorState.reset()
     drag("DP-1",-1920,1180)
     break
    case 4:
     console.log(failures.length ? "DRAG_FAILED":"DRAG_OK")
     if(failures.length)Qt.exit(1)
    }
    phase++
   }catch(e){console.log("DRAG_FAILURE",phase,e);Qt.exit(1)}
  }
 }
}
"""

if __name__ == "__main__":
    unittest.main()
