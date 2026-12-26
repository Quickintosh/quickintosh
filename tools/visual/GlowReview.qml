import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.ui.lockscreen.mac as Lock
import qs.services

// Exercise the password-field highlight without loading authentication or user data.
ShellRoot {
    id: review
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    readonly property bool light: Quickshell.env("REVIEW_THEME") === "light"
    property int phase: -1
    property int step: 0
    readonly property var names: ["enter", "press", "exit"]
    readonly property var levels: [0, 1, 1.6, 0]
    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#c2c5d4" : "#1d1e27"
            Repeater {
                id: fields
                model: 4
                Rectangle {
                    required property int index
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 66 + index * 120
                    width: [210, 236, 189, 295][index]
                    height: [36, 36, 36, 45][index]
                    radius: height / 2
                    color: review.light ? "#838897" : "#343746"
                    readonly property real intensity: highlight.amount
                    Lock.ContourGlow {
                        id: highlight
                        cornerR: parent.height / 2
                        hovered: review.phase === 0 || review.phase === 1
                        boost: review.phase >= 1 ? 1.6 : 1
                        at: Qt.point([1, parent.width / 2, parent.width - 1, 30.25][parent.index],
                                     [18, 0, 22, 42.5][parent.index])
                    }
                }
            }
        }
    }
    function capture() {
        if (phase < 0) {
            if (ShellMotion.duration(320) !== 320) { Qt.exit(5); return }
            phase = 0
            driver.step(0)
            return
        }
        const target = levels[phase + 1]
        const expected = target + (levels[phase] - target) * Math.pow(1 - step / 4, 5)
        for (let i = 0; i < fields.count; ++i) {
            if (Math.abs(fields.itemAt(i).intensity - expected) > 0.00001) {
                console.error("Unexpected highlight", phase, step, fields.itemAt(i).intensity, expected)
                Qt.exit(4)
                return
            }
        }
        const name = (light ? "light-" : "dark-") + names[phase] + "-" + step * 25
        const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            if (++step <= 4) driver.step(80)
            else if (++phase === names.length) Qt.quit()
            else { step = 0; driver.step(0) }
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: driver.step(500)
}
