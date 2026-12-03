import QtQuick
import QtMultimedia
import Quickintosh.Render

// One decoder feeds the primary lock surface; other displays relay its frames.
// The owning Loader destroys this object as soon as the session unlocks.
Item {
    id: root
    property string path: ""
    property var output: null
    readonly property bool ready: probe.hasFrame && player.error === MediaPlayer.NoError
    readonly property real position: player.position
    readonly property bool failed: player.error !== MediaPlayer.NoError
    visible: false

    MediaPlayer {
        id: player
        source: root.output && root.path ? Qt.url("file://" + root.path.split("/").map(encodeURIComponent).join("/")) : ""
        videoOutput: root.output
        audioOutput: null
        loops: MediaPlayer.Infinite
        onSourceChanged: if (source.toString()) play()
        onMediaStatusChanged: if (mediaStatus === MediaPlayer.LoadedMedia) play()
    }
    VideoFrameRelay {
        id: probe
        source: root.output?.videoSink || null
    }
}
