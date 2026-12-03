"""Animated lock backgrounds; authentication and session-lock ownership stay intact."""
from pathlib import Path
import shutil
import sys

root=Path(sys.argv[1]);here=Path(__file__).parent
shutil.copy2(here/'LockVideoPlayer.qml',root/'ui/lockscreen/LockVideoPlayer.qml')
qmldir=root/'ui/lockscreen/qmldir'
qmldir.write_text(qmldir.read_text()+'\nLockVideoPlayer LockVideoPlayer.qml\n')
shutil.copy2(here/'poster.py',root/'tools/lock-video-poster.py')

def edit(relative,old,new):
    p=root/relative;s=p.read_text()
    if s.count(old)!=1:raise ValueError(f'Lock video anchor changed: {relative}: {old[:60]}')
    p.write_text(s.replace(old,new,1))

edit('ui/lockscreen/LockContext.qml','import qs.services','import qs.services\nimport Quickshell.Services.UPower')
edit('ui/lockscreen/LockContext.qml','return Qt.url("file://" + encodeURI(path))','return Qt.url("file://" + path.split("/").map(encodeURIComponent).join("/"))')
edit('ui/lockscreen/LockContext.qml','    readonly property string wallpaperCacheDir:', '''    readonly property bool wallpaperIsVideo: WallpaperSettings.isVideo(wallpaperRawPath)
    readonly property string wallpaperVideoPath: wallpaperIsVideo ? wallpaperRawPath : ""
    property bool videoActive: false
    property var videoOutputs: ({})
    readonly property var primaryVideoOutput: Object.values(videoOutputs).find(output=>!!output) || null
    readonly property var videoSink: primaryVideoOutput?.videoSink || null
    readonly property bool videoReady: videoLoader.item?.ready || false
    readonly property bool videoFailed: videoLoader.item?.failed || false
    readonly property real videoPosition: videoLoader.item?.position || 0
    function registerVideoOutput(name, output) {
        const next=Object.assign({},videoOutputs);next[name]=output;videoOutputs=next
    }
    function unregisterVideoOutput(name, output) {
        if(videoOutputs[name]!==output)return
        const next=Object.assign({},videoOutputs);delete next[name];videoOutputs=next
    }
    Loader {
        id: videoLoader
        active: root.videoActive && root.wallpaperIsVideo && ShellConfig.options.wallpaper.videoEnabled &&
            !ShellConfig.options.appearance.reduceMotion && !SettingsPreferences.accessibility.reduceMotion &&
            !(ShellConfig.options.wallpaper.videoPauseBattery && UPower.onBattery)
        sourceComponent: LockVideoPlayer {path: root.wallpaperVideoPath;output: root.primaryVideoOutput}
    }

    readonly property string wallpaperCacheDir:''')
edit('ui/lockscreen/LockContext.qml','                    wallpaperConvertProc.running = true','                    if(root.wallpaperIsVideo)videoPosterProc.running=true\n                    else wallpaperConvertProc.running = true')
edit('ui/lockscreen/LockContext.qml','    readonly property url wallpaperSource:', '''    Process {
        id: videoPosterProc
        command: ["@PYTHON@", Quickshell.shellDir + "/tools/lock-video-poster.py",root.wallpaperRawPath,
                  root.wallpaperCachePath,String(root.wallpaperTargetWidth),String(root.wallpaperTargetHeight)]
        stdout: StdioCollector { id: videoPosterOutput }
        onExited: code => {
            let data
            try { data=JSON.parse(videoPosterOutput.text) } catch (_) { data={} }
            if(data.path!==root.wallpaperCachePath){root.triggerWallpaperCache();return}
            root.wallpaperCacheMtime=code===0 ? data.mtime || "" : ""
            root.wallpaperCacheReady=code===0
            root.wallpaperCacheAttempted=true
        }
    }

    readonly property url wallpaperSource:'''.replace('@PYTHON@',sys.executable))
edit('ui/lockscreen/LockContext.qml',': root.toFileUrl(root.wallpaperRawPath)',': root.toFileUrl(root.wallpaperIsVideo ? ShellConfig.options.wallpaper.path : root.wallpaperRawPath)')
# The desktop is fully covered by the native lock; retain its decoder position
# but stop decoding invisible frames while the independent lock video plays.
edit('services/WallpaperVideo.qml','function pauseReason(name){return Playback.pauseReason',
     'function pauseReason(name){if(GlassTracker.sessionLocked)return "locked";return Playback.pauseReason')
# This binding follows the native session lock, including its unlock animation.
edit('ui/lockscreen/LockScreen.qml','captureBlocked:GlassTracker.captureBlocked,pending:root.lockPending}',
     'captureBlocked:GlassTracker.captureBlocked,pending:root.lockPending,videoReady:lockContext.videoReady,videoPosition:lockContext.videoPosition,desktopVideoPaused:WallpaperVideo.pauseReason("")==="locked"}')
edit('ui/lockscreen/LockScreen.qml','    WlSessionLock {','    Binding { target: lockContext; property: "videoActive"; value: root.locked }\n\n    WlSessionLock {')
edit('ui/lockscreen/LockSurface.qml','import QtQuick.Effects','import QtQuick.Effects\nimport QtMultimedia\nimport Quickintosh.Render')
edit('ui/lockscreen/LockSurface.qml','        Rectangle {\n            anchors.fill: parent\n            gradient: Gradient {', '''        VideoOutput {
            id: lockVideoOutput
            anchors.fill: wallpaperImage
            scale: wallpaperImage.scale
            fillMode: VideoOutput.PreserveAspectCrop
            visible: root.context.videoReady
            property string registrationKey: ""
            readonly property string outputName: root.screen?.name || ""
            function registerOutput() {
                if(!root.context || registrationKey===outputName)return
                if(registrationKey)root.context.unregisterVideoOutput(registrationKey, lockVideoOutput)
                registrationKey=outputName
                if(registrationKey)root.context.registerVideoOutput(registrationKey, lockVideoOutput)
            }
            onOutputNameChanged: registerOutput()
            Component.onCompleted: registerOutput()
            Component.onDestruction: if(root.context)root.context.unregisterVideoOutput(registrationKey, lockVideoOutput)
        }
        VideoFrameRelay {
            source: root.context.primaryVideoOutput===lockVideoOutput ? null : root.context.videoSink
            destination: lockVideoOutput.videoSink
        }
        Connections {
            target: root.context
            function onVideoReadyChanged(){if(root.context.videoReady)background.opacity=1}
        }
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {''')
