import QtQuick
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.services

// Attribute the elapsed interval to the previous foreground app, then switch.
// Wayland idle notifications stop active time; suspension gaps are discarded.
Item {
    id: root
    required property bool enabled
    required property bool locked
    required property bool workerReady
    signal sample(var value)
    readonly property var prefs: SettingsPreferences.activity
    readonly property bool collecting: enabled && workerReady && SettingsPreferences.ready && prefs.enabled && !prefs.paused && !locked
    readonly property string foreground: Hyprland.activeToplevel?.wayland?.appId || Hyprland.activeToplevel?.lastIpcObject?.class || ""
    readonly property string windowTitle: prefs.recordTitles ? (Hyprland.activeToplevel?.wayland?.title || Hyprland.activeToplevel?.lastIpcObject?.title || "") : ""
    property string previousApp: ""
    property string previousTitle: ""
    property bool previousIdle: false
    property double since: 0

    function checkpoint() {
        const now=Date.now()/1000
        if(since>0 && now>since && now-since<=30)
            sample({start:since,end:now,app:previousApp,title:previousTitle,status:previousIdle ? 'idle':'active'})
        since=collecting ? now:0
        previousApp=foreground
        previousTitle=windowTitle
        previousIdle=idle.isIdle
    }
    onForegroundChanged: checkpoint()
    onWindowTitleChanged: checkpoint()
    onCollectingChanged: checkpoint()
    Component.onCompleted: checkpoint()
    Timer { interval:10000; repeat:true; running:root.collecting; onTriggered:root.checkpoint() }
    IdleMonitor {
        id: idle
        enabled:root.collecting
        timeout:Math.max(30,root.prefs.idleSeconds)
        respectInhibitors:false
        onIsIdleChanged:root.checkpoint()
    }
}
