import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.ui.widgets as Widgets
import qs.ui.lockscreen.mac as Lock

// Exercise the existing components with the same inputs as their consumers.
// Use one capture of the entire panel per state, never export individual assets.
ShellRoot {
    id: review
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    readonly property color ink: theme === "light" ? "#202020" : "white"
    property int frame: -1
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 3000; loops: Animation.Infinite }

    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.theme === "light" ? "#fafafa" : "#1c1c1e"
            Column {
                anchors.centerIn: parent
                spacing: 36
                Repeater {
                    model: [0.85, 1, 1.5]
                    delegate: Column {
                        id: group
                        required property real modelData
                        readonly property real unit: modelData
                        spacing: 12
                        Row {
                            anchors.horizontalCenter: parent.horizontalCenter
                            spacing: 12
                            Repeater {
                                model: ["prev", "play", "pause", "next", "note"]
                                delegate: Lock.Glyph {
                                    required property string modelData
                                    kind: modelData
                                    color: review.ink
                                    width: group.unit * (kind === "play" || kind === "pause" ? 26 : 22)
                                    height: width
                                }
                            }
                        }
                        Row {
                            anchors.horizontalCenter: parent.horizontalCenter
                            spacing: 12
                            Repeater {
                                model: ["laptop", "headphones", "mouse", "bluetooth", "device", "reset", "speaker", "speaker", "speaker"]
                                delegate: Widgets.ExtraAGlyph {
                                    required property int index
                                    required property string modelData
                                    kind: modelData
                                    level: Math.max(0, index - 6)
                                    flag: review.frame > 1
                                    color: review.ink
                                    width: group.unit * 24
                                    height: width
                                }
                            }
                        }
                        Row {
                            anchors.horizontalCenter: parent.horizontalCenter
                            spacing: 12
                            Repeater {
                                model: ["stopwatch", "timer", "quote"]
                                delegate: Widgets.ExtraBClockGlyph {
                                    required property string modelData
                                    kind: modelData
                                    color: kind === "quote" ? "#bf5af2" : "#ff9f0a"
                                    width: group.unit * 15
                                    height: width
                                }
                            }
                        }
                    }
                }
                opacity: 1
                Behavior on opacity { NumberAnimation { duration: 400 } }
                id: panel
            }
        }
    }

    ReviewTime {
        id: driver
        onReady: {
            if (review.frame < 0) {
                review.frame = 0
                panel.opacity = 0.35
                driver.step(0)
                return
            }
            const file = review.theme + "-" + review.frame * 25 + ".png"
            if (!scene.grabToImage(result => {
                if (!result.saveToFile(Quickshell.env("REVIEW_PATH") + "/" + file)) { Qt.exit(2); return }
                if (++review.frame > 4) Qt.quit()
                else driver.step(100)
            })) Qt.exit(3)
        }
    }
    Component.onCompleted: driver.step(500)
}
