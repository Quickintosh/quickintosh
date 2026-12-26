pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.ui.lockscreen.mac as Lock

// Local playback states only. No player, session lock or media is involved.
ShellRoot {
    id: review
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    property string state: "play"
    property int phase: -1
    property int tick: 0

    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.theme === "light" ? "#abaec4" : "#141722"
            Repeater {
                model: [0.85, 1, 1.25, 1.5, 2]
                delegate: Row {
                    required property real modelData
                    required property int index
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 43 + index * 100
                    spacing: 40
                    Repeater {
                        model: ["prev", "play", "next"]
                        delegate: Lock.MorphGlyph {
                            required property string modelData
                            anchors.verticalCenter: parent.verticalCenter
                            width: (modelData === "play" ? 26 : 22) * parent.modelData
                            height: width
                            kind: modelData === "play" ? review.state : modelData
                            opacity: parent.index === 0 ? 0.35 : 1
                            scale: parent.index === 3 ? 0.84 : 1
                        }
                    }
                }
            }
        }
    }

    function next() {
        ++phase
        tick = 0
        if (phase === 3) { Qt.quit(); return }
        state = phase === 1 ? "play" : "pause"
        driver.step(0)
    }
    ReviewTime {
        id: driver
        onReady: {
            if (review.phase < 0) { review.next(); return }
            const label = ["pause", "resume", "interrupt"][review.phase]
            const file = review.theme + "-" + label + "-" + review.tick * 25 + ".png"
            if (!scene.grabToImage(result => {
                if (!result.saveToFile(Quickshell.env("REVIEW_PATH") + "/" + file)) { Qt.exit(2); return }
                if (review.phase === 2 && review.tick === 2) review.state = "play"
                if (++review.tick > 4) review.next()
                else driver.step(90)
            })) Qt.exit(3)
        }
    }
    Component.onCompleted: driver.step(500)
}
