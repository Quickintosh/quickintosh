pragma ComponentBehavior: Bound
import QtQuick
import QtMultimedia
import qs.services

// Only local files are accepted. No AudioOutput is attached. A failed codec
// leaves the original scene visible, and closing the loader frees the decoder.
Item {
    id: preview
    required property string file
    property bool repeat: false
    property bool wallpaper: false
    property bool received: false
    readonly property bool showing: received && (wallpaper || player.playbackState === MediaPlayer.PlayingState)
    signal complete()
    clip: true
    opacity: showing ? 1 : 0
    Behavior on opacity { NumberAnimation {duration: GameMotion.duration(325); easing.type: Easing.OutCubic} }
    property bool initialized:false
    Component.onCompleted:{initialized=true;start()}
    onFileChanged:if(initialized && wallpaper)start()
    function start(){
        received=false
        if (/^file:\/\/\//.test(file)) {
            player.source = file
            player.play()
        } else complete()
    }
    Component.onDestruction: player.stop()
    MediaPlayer {
        id: player
        videoOutput: frames
        loops: preview.repeat ? MediaPlayer.Infinite : 1
        onMediaStatusChanged: if ((!preview.repeat && player.mediaStatus === MediaPlayer.EndOfMedia) || player.mediaStatus === MediaPlayer.InvalidMedia)
                                  preview.complete()
        onErrorOccurred: preview.complete()
        onPositionChanged: {
            if (!preview.received && player.hasVideo && player.position > 0) preview.received = true
            if (!preview.wallpaper && player.position >= 14500) {
                if (preview.repeat && player.seekable) player.position = 0
                else preview.complete()
            }
        }
    }
    VideoOutput {
        id: frames
        endOfStreamPolicy: preview.wallpaper ? VideoOutput.KeepLastFrame : VideoOutput.ClearOutput
        anchors.fill: parent
        fillMode: VideoOutput.PreserveAspectCrop
        onSourceRectChanged: if (sourceRect.width > 0 && sourceRect.height > 0) preview.received = true
    }
    Timer {
        interval: 4500
        running: !preview.received
        onTriggered: preview.complete()
    }
    Timer {
        interval: 15000
        running: !preview.repeat
        onTriggered: preview.complete()
    }
}
