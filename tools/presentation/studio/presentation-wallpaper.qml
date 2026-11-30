import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
import qs.components
ShellRoot {
 id:root
 property string video:""
 IpcHandler{target:"presentationWallpaper";function set(path:string):void{root.video="";Qt.callLater(()=>root.video=path)}}
 PanelWindow{anchors{left:true;right:true;top:true;bottom:true}color:"transparent";exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Background
 VideoWallpaper{anchors.fill:parent;source:root.video}
 }
}
