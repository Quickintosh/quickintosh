import QtQuick
import QtMultimedia
import Quickintosh.Render
import qs.components.glass
import qs.services

Item {
    id: root

    property string source: ""
    signal decodeFailed(string file)
    property bool paused: false

    readonly property bool run: !root.paused
    readonly property bool ready: output.visible && player.position > 0

    onRunChanged: {
        if (root.run) player.play()
        else player.pause()
    }

    MediaPlayer {
        id: player
        onPlaybackStateChanged:if(root.source===ShellConfig.options.wallpaper.videoPath)GlassWallpaper.videoPlaying=playbackState===MediaPlayer.PlayingState
        source:root.source ? "file://"+WallpaperVideo.resolve(root.source):""
        loops: MediaPlayer.Infinite
        videoOutput: output
        audioOutput: null
        onSourceChanged: if (root.run && source != "") player.play()
        onMediaStatusChanged: if (mediaStatus === MediaPlayer.LoadedMedia && root.run) player.play()
        onErrorOccurred: function(error, errorString) { console.warn("[wallpaper video] " + errorString); root.decodeFailed(root.source) }
    }

    function grabFrame() {
        if (!output.visible || output.width <= 0) return
        output.grabToImage(function(result) {
            GlassWallpaper.videoGrab = result
            GlassWallpaper.videoUrl = result.url.toString()
        }, Qt.size(Math.min(1920, output.width), Math.min(1080, output.height)))
    }

    VideoFrameRelay{id:videoTiming;source:WallpaperVideo.measuring ? output.videoSink:null;measuring:WallpaperVideo.measuring && root.run}
    property string registeredPath: ""
    function registerSink(){if(!output)return;if(registeredPath){GlassWallpaper.unregisterVideo(registeredPath,output.videoSink);WallpaperVideo.removeProbe(registeredPath,videoTiming)}registeredPath=root.source;if(registeredPath){GlassWallpaper.registerVideo(registeredPath,output.videoSink);WallpaperVideo.addProbe(registeredPath,videoTiming)}}
    Component.onCompleted:registerSink()
    onSourceChanged: {
        registerSink()
        GlassWallpaper.videoUrl = ""
        grabTimer.restart()
    }

    Timer {
        id: grabTimer
        interval: 900
        repeat: false
        onTriggered: root.grabFrame()
    }

    Connections {
        target: player
        function onPlaybackStateChanged() { if (player.playbackState === MediaPlayer.PlayingState) grabTimer.restart() }
    }

    Component.onDestruction:{WallpaperVideo.removeProbe(registeredPath,videoTiming);GlassWallpaper.unregisterVideo(registeredPath,output.videoSink);GlassWallpaper.videoUrl=""}

    VideoOutput {
        id: output
        anchors.fill: parent
        fillMode: VideoOutput.PreserveAspectCrop
        visible: player.playbackState !== MediaPlayer.StoppedState && player.hasVideo
    }
}
