import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.components.glass

ShellRoot {
    id: review
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    readonly property string folder: Quickshell.env("REVIEW_PATH")
    readonly property bool light: Quickshell.env("REVIEW_THEME") === "light"
    property int phase: -1
    property int sample: 0
    readonly property var modes: ["forward", "return", "interrupted"]
    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#fafafa" : "#1c1c1e"
            WallpaperCrossfade {
                id: background
                x: 24; y: 24; width: 432; height: 300
                path: review.folder + "/a.png"
                targetSize: Qt.size(width, height)
                duration: 400
            }
            Loader {
                id: preview
                x: 80; y: 350; width: 320; height: 180
                source: "components/VideoFrame.qml"
                onLoaded: item.source = review.folder + "/preview clip.mp4"
            }
        }
    }
    function capture() {
        if (phase < 0) {
            phase = 0
            background.path = folder + "/b.png"
            driver.step(0)
            return
        }
        const stem = (light ? "light-" : "dark-") + modes[phase] + "-" + sample * 25
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(folder + "/" + stem + ".png")) { Qt.exit(2); return }
            if (++sample <= 4) {
                if (phase === 2 && sample === 3) background.path = folder + "/c.png"
                driver.step(100)
            } else if (++phase < modes.length) {
                sample = 0
                background.path = folder + (phase === 1 ? "/a.png" : "/b.png")
                driver.step(0)
            } else Qt.quit()
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: driver.step(600)
}
