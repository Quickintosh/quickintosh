import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
Scope {
 id: boot
 readonly property bool restarting: Quickshell.env("QUICKINTOSH_SPLASH_MODE") === "restart"
 property real progress: 0
 IpcHandler {
  target: "startup"
  function finish(): void { Qt.quit() }
 }
 Timer {interval:120000;running:true;onTriggered:Qt.quit()}
 Variants {
  model: Quickshell.screens
  PanelWindow {
   required property var modelData
   screen: modelData
   anchors { top:true; bottom:true; left:true; right:true }
   color: "transparent"
   exclusionMode: ExclusionMode.Ignore
   WlrLayershell.layer: boot.restarting ? WlrLayer.Bottom : WlrLayer.Overlay
   WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
   mask: boot.restarting ? emptyInput : null
   Region { id: emptyInput }
   WlrLayershell.namespace: "quickintosh:startup"
   Rectangle {
    color: "black"
    anchors.fill: parent
    Text { anchors.centerIn:parent; anchors.verticalCenterOffset:-30; text:"\uf179"; color:"white"; font.family:"JetBrainsMono Nerd Font"; font.pixelSize:66 }
    Rectangle {
     anchors.horizontalCenter:parent.horizontalCenter
     anchors.verticalCenter:parent.verticalCenter
     anchors.verticalCenterOffset:75
     width:160; height:5; radius:2.5; color:"#343434"
     Rectangle { width:parent.width*boot.progress; height:parent.height; radius:parent.radius; color:"white" }
    }
   }
  }
 }
 // Also recover if the shell finished before our IPC handler was registered.
 Timer {
  interval: 250
  running: true
  repeat: true
  triggeredOnStart: true
  onTriggered: if (!probe.running) probe.running = true
 }
 Process {
  id: probe
  command: ["timeout", "2", Quickshell.env("QUICKINTOSH_BOOT_QS") || "qs",
            "-p", Quickshell.shellDir, "ipc", "call", "rice", "bootProgress"]
  stdout: StdioCollector {
   onStreamFinished: {
    const stage = text.trim()
    if (stage === "5") Qt.quit()
    else if (/^[0-4]$/.test(stage)) boot.progress = Number(stage) / 5
   }
  }
 }
}
