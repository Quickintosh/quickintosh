import QtQuick
import QtMultimedia

// A Spotlight result is a still preview. Keep the decoded frame in the
// video output and never attach an audio sink.
VideoOutput {
    id: preview
    property string source: ""
    readonly property url localUrl: source ? "file://" + source.split("/").map(encodeURIComponent).join("/") : ""
    fillMode: VideoOutput.PreserveAspectCrop

    MediaPlayer {
        videoOutput: preview
        source: preview.localUrl
        autoPlay: true
        onPositionChanged: timestamp => {
            if (playing && timestamp > 0) pause()
        }
        onErrorOccurred: (code, reason) => console.warn("Spotlight video preview", reason)
    }
}
