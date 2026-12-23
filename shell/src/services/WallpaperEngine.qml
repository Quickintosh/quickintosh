import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.components.glass

Scope {
    id: root
    required property string output
    readonly property var project: WallpaperSettings.projectFor(output)
    readonly property bool enabled: !!project && !project.error && WallpaperSettings.options.videoEnabled && ShellConfig.ready
    readonly property bool paused: enabled && WallpaperVideo.pauseReason(output)!==""
    property string failedVideo: ""
    readonly property string request: enabled ? JSON.stringify({project,paused,shareVideo:failedVideo!==project.path,options:WallpaperSettings.controls(output,project.path)}) : ""
    readonly property var profile: WallpaperSettings.profile(output)
    readonly property bool independent: WallpaperSettings.independent(output)
    Timer {
        interval: Math.max(15,root.profile.duration || 900)*1000
        repeat: true
        running: ShellConfig.ready && root.profile.cycling===true && !root.paused &&
            (root.independent || Quickshell.screens.find(s=>!WallpaperSettings.independent(s.name))?.name===root.output)
        onTriggered: WallpaperSettings.advance(root.independent ? root.output:"",new Date())
    }
    property bool showing: false
    property bool waiting: false
    function begin() {
        waiting=enabled
        debounce.restart()
    }
    property bool registered: false
    function sync() {
        if (enabled!==registered) {
            GlassTracker.inventoryUsers += enabled ? 1 : -1
            registered = enabled
            if (enabled) GlassTracker.refreshMonitorSnapshot()
        }
        if (enabled) WorkshopWallpapers.prepare()
        else { waiting=false; showing=false; WallpaperSettings.frame(output,""); WallpaperSettings.shareVideo(output,""); player.running=false }
    }
    // JsonAdapter updates the preview and project separately. Reconcile only
    // after both have settled, or a valid switch briefly stops the process.
    Component.onCompleted: debounce.restart()
    Component.onDestruction: if (registered) GlassTracker.inventoryUsers--
    onEnabledChanged: debounce.restart()
    onRequestChanged: debounce.restart()
    readonly property string selectedPath: project?.path || ""
    onSelectedPathChanged: { failedVideo=""; begin() }
    Connections {
        target: WorkshopWallpapers
        function onPreparedChanged() { debounce.restart() }
        function onStatusChanged() {
            if (!WorkshopWallpapers.prepared && !WorkshopWallpapers.installing && WorkshopWallpapers.status) root.waiting=false
        }
    }
    Timer {
        id: debounce
        interval: 160
        onTriggered: {
            root.sync()
            if (!root.enabled || !WorkshopWallpapers.prepared) return
            if (player.running) { player.sent=root.request; player.write(player.sent+"\n") }
            else player.running=true
        }
    }
    Process {
        id: player
        command: ["@@quickLookPython@@/bin/python3",WorkshopWallpapers.tools+"player.py",root.output]
        stdinEnabled:true
        onStarted: { sent=root.request; write(sent+"\n") }
        property string sent: ""
        onExited: {
            root.waiting=false
            root.showing=false
            WallpaperSettings.frame(root.output,"")
            WallpaperSettings.shareVideo(root.output,"")
            if (root.enabled && sent!==root.request) debounce.restart()
        }
        stdout: SplitParser {
            onRead: line => {
                const event=JSON.parse(line)
                if (event.error) console.warn("Wallpaper Engine",root.output,event.error)
                if (event.path && event.path!==root.project?.path) return
                root.waiting=!event.ready && !event.error
                WallpaperSettings.shareVideo(root.output,event.video || "")
                root.showing=!!event.ready && !event.video
                if (event.still) WallpaperSettings.frame(root.output,event.still)
            }
        }
    }
}
