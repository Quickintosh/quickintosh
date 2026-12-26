"""Exercise the assembled Displays page and speaker against isolated outputs."""
import json
import os
from pathlib import Path
import subprocess
import shutil
import tempfile
import unittest

SOURCE = os.getenv("QUICKINTOSH_TEST_SOURCE")
QS = os.getenv("QUICKINTOSH_TEST_QS")
RUNTIME = os.getenv("QUICKINTOSH_TEST_PRIVATE_RUNTIME")
SOCKET = os.getenv("QUICKINTOSH_TEST_PRIVATE_WAYLAND")


@unittest.skipUnless(all((SOURCE, QS, RUNTIME, SOCKET)), "private Wayland compositor required")
class DisplayPage(unittest.TestCase):
    def test_displays(self):
        runtime = Path(RUNTIME).resolve()
        self.assertTrue(runtime.is_relative_to("/tmp"))
        self.assertNotEqual(runtime, Path(os.environ["XDG_RUNTIME_DIR"]).resolve())
        self.assertEqual(SOCKET, Path(SOCKET).name)
        self.assertTrue((runtime / SOCKET).is_socket())
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            app = home / "app"
            app.mkdir()
            for item in Path(SOURCE).iterdir():
                if item.name != "shell.qml":
                    (app / item.name).symlink_to(item.resolve())
            first = dict(name="DP-1", width=1920, height=1080, x=0, y=0, scale=1,
                         refreshRate=239.997, availableModes=["1920x1080@60Hz", "1920x1080@240Hz",
                                                            "1280x720@60Hz"])
            monitors = [first, dict(first, name="HDMI-1", x=1920)]
            helper = home / "hyprctl"
            helper.write_text("#!/bin/sh\ncase \"$1\" in\n monitors) echo '" +
                              json.dumps(monitors) + "';;\n eval) echo ok;;\n *) echo '[]';;\nesac\n")
            helper.chmod(0o700)
            (home / "hyprsunset").symlink_to(shutil.which("true"))
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                            "color=c=blue:s=320x180:r=10", "-frames:v", "2", "-threads", "1",
                            str(home / "current video.mp4")], check=True, timeout=10)
            subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i",
                            "color=c=red:s=320x180", "-frames:v", "1", "-threads", "1",
                            str(home / "photo #1.png")], check=True, timeout=10)
            (app / "shell.qml").write_text(SCENE)
            env = dict(os.environ, HOME=directory, XDG_CONFIG_HOME=directory+"/config",
                       XDG_DATA_HOME=directory+"/data", XDG_STATE_HOME=directory+"/state",
                       XDG_CACHE_HOME=directory+"/cache", QT_QPA_PLATFORM="wayland",
                       XDG_RUNTIME_DIR=RUNTIME, WAYLAND_DISPLAY=SOCKET, QUICKINTOSH_ISOLATED="0",
                       HYPRLAND_INSTANCE_SIGNATURE="quickintosh-display-test",
                       DBUS_SYSTEM_BUS_ADDRESS="unix:path="+directory+"/none",
                       DBUS_SESSION_BUS_ADDRESS="unix:path="+directory+"/none",
                       PATH=directory+os.pathsep+os.environ["PATH"])
            env.pop("DISPLAY", None)
            result = subprocess.run([QS, "-p", str(app)], env=env, text=True, timeout=20,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode, 0, result.stdout[-2400:])
            self.assertIn("DISPLAYS_OK", result.stdout)
            for error in ("ReferenceError", "TypeError", "Binding loop", "is not a type"):
                self.assertNotIn(error, result.stdout)


SCENE = """
import QtQuick
import Quickshell
import qs.services
import qs.ui.settings.pages
import qs.ui.topbar.statusarea.volume
Scope {
 id: test
 property int phase:-2
 readonly property string photo:Quickshell.env("HOME")+"/photo #1.png"
 readonly property string video:Quickshell.env("HOME")+"/current video.mp4"
 function find(item,name){
  if(item.objectName===name)return item
  for(const child of item.children){
   const match=find(child,name)
   if(match)return match
  }
  return null
 }
 function get(name){
  const c=find(page,name)
  if(!c)throw Error("Missing "+name)
  return c
 }
 function check(value,what){if(!value)throw Error(what)}
 FloatingWindow {
  visible:true;implicitWidth:570;implicitHeight:500
  MonitorsPage {id:page;anchors.fill:parent}
  Volume {visible:false}
 }
 Timer {
  interval:180;running:true;repeat:true
  onTriggered:{
   if(!MonitorState.started || MonitorState.loading || !page.chosen)return
   try {
    check(!MonitorState.error,MonitorState.error)
    const footer=get("display-footer")
    switch(phase++){
    case -2:
     if(!ShellConfig.ready){phase--;return}
     ShellConfig.options.wallpaper.path=photo
     ShellConfig.options.wallpaper.videoPath=video
     WallpaperSettings.set("HDMI-1","path",photo)
     break
    case -1:{
     const first=get("wallpaper-preview-DP-1"), second=get("wallpaper-preview-HDMI-1")
     if(first.status!==Image.Ready || second.status!==Image.Ready){phase--;return}
     check(first.video && first.path===video && String(first.source).endsWith(".jpg"),"video preview")
     check(!second.video && second.path===photo && String(second.source).includes("%23"),"independent photo")
     WallpaperSettings.set("HDMI-1","engine",{path:{path:"test-project",preview:photo}})
     check(second.path===photo && !second.video,"engine preview")
     ShellConfig.options.wallpaper.videoPath=""
     check(first.path===photo && !first.video,"return to photo")
     for(const name of ["advanced-toggle","position-toggle","profiles-toggle"]){
      const row=get(name)
      check(row.contentItem.x>=10 && row.width-row.contentItem.x-row.contentItem.width>=10,name+" padding")
     }
     break
    }
    case 0:
     check(!footer.visible && page.selected==="DP-1","initial")
     get("display-rate").activateModelIndex(1)
     check(page.chosen.mode==="1920x1080@60","rate")
     get("display-rate").activateModelIndex(0)
     check(!MonitorState.dirty,"round trip 239.997 Hz")
     get("display-resolution").activateModelIndex(2)
     check(page.chosen.mode==="1280x720@60","resolution")
     get("scale-1.5").clicked()
     get("scale-down").clicked()
     check(page.chosen.scale===1.45,"scale")
     get("display-rotation").activateModelIndex(1)
     get("display-color").activateModelIndex(2)
     get("advanced-toggle").clicked()
     get("display-vrr").toggled(true)
     get("display-depth").toggled(true)
     check(page.chosen.transform===1 && page.chosen.cm==="dcip3" && page.chosen.vrr && page.chosen.bitdepth===10,"advanced")
     get("night-shift").toggled(true)
     get("display-temperature").moved(3700)
     check(NightShift.enabled && NightShift.temperature===3700,"temperature")
     get("night-shift").toggled(false)
     break
    case 1:
     check(footer.visible && footer.y+footer.height<=page.height+1,"footer")
     get("display-cancel").clicked()
     get("display-selector").activateModelIndex(1)
     get("display-mirror").activateModelIndex(1)
     check(page.chosen.mirror==="DP-1","mirror")
     get("display-mirror").activateModelIndex(0)
     get("display-enabled").toggled(false)
     check(page.chosen.disabled && MonitorState.activeCount===1,"disabled")
     get("display-enabled").toggled(true)
     get("position-toggle").clicked()
     for(const [direction,position] of [["above","0x-1080"],["below","0x1080"],["right","1920x0"],["left","-1920x0"]]){
      get("align-"+direction).clicked()
      check(page.chosen.position===position,direction)
     }
     page.coordinate("y","25")
     check(page.chosen.position==="-1920x25","position")
     get("profiles-toggle").clicked()
     get("profile-name").text="Desk"
     get("profile-save").clicked()
     break
    case 2:
     get("display-cancel").clicked()
     get("profile-load").clicked()
     check(page.chosen.position==="-1920x25","profile")
     get("profile-remove").clicked()
     break
    case 3:
     check(!MonitorState.profiles.Desk,"remove")
     get("display-apply").clicked()
     break
    case 4:
     check(footer.visible && MonitorState.pending && MonitorState.secondsLeft>0,"preview")
     get("display-cancel").clicked()
     break
    case 5:
     check(!MonitorState.pending && !MonitorState.dirty,"revert")
     get("scale-up").clicked()
     get("display-apply").clicked()
     break
    case 6:
     check(MonitorState.pending,"second preview")
     get("display-apply").clicked()
     break
    case 7:
     if(MonitorState.pending || footer.visible){phase--;return} // answered, and faded out
     check(!MonitorState.error,"confirm")
     check(!find(page,"display-refresh"),"unexpected manual refresh")
     MonitorState.refresh()
     break
    default:console.log("DISPLAYS_OK");Qt.quit()
    }
   }catch(e){console.log("DISPLAY_FAILURE",phase,e);Qt.exit(1)}
  }
 }
}
"""

if __name__ == "__main__":
    unittest.main()
