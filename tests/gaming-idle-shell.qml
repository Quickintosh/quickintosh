import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower
import qs.services
import qs.rosa.overlays as Rosa
import qs.ui.topbar.statusarea.controlcenter

// Compare the same shell components on both trees. No startup tasks, production
// shortcuts, compositor configuration, lock or user session are needed here.
ShellRoot {
    id: window
    property bool ccOpened:false
    property bool notifCenterOpened:false
    property bool appleMenuOpened:false
    property bool spotlightOpened:false
    readonly property bool warmed:SettingsPreferences.ready && I18n.ready && !!Theme.textPrimary &&
                                    !!AppRegistry.entries && BluetoothState.devices.length>=0 &&
                                    (UPower.devices?.values.length || 0)>=0
    Component.onCompleted: {
        if(Quickshell.env("WLR_BACKENDS")!=="headless" || Quickshell.env("QUICKINTOSH_ISOLATED")!=="1") Quickshell.exit(2)
    }
    Rosa.Island {}
    ControlCenter {opened:window.ccOpened}
    ControlGallery {}
    // BEGIN GAMING
    Gaming {active:true;locked:false}
    ControllerDesktop {shell:window}
    // END GAMING
    IpcHandler {
        target:"probe"
        function status():string {
            if(!window.warmed)return ""
            // BEGIN GAMING
            if(!Controllers.connected || !Controllers.status.ready || Controllers.remote!=="observe")return ""
            if(Controllers.devices.some(p=>p.origin!=="SDL Virtual" || p.motion || p.accelerometerActive))return "unexpected"
            return Quickshell.processId+","+Controllers.devices.length
            // END GAMING
            return Quickshell.processId+",0"
        }
    }
}
