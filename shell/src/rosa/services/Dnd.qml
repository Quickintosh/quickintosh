pragma Singleton
import Quickshell
import qs.ui.topbar.statusarea.notifcenter as Native
Singleton {
 readonly property bool active: Native.NotifService.dndEnabled
 function toggle() { Native.NotifService.dndEnabled = !Native.NotifService.dndEnabled }
 function sync() {}
}
