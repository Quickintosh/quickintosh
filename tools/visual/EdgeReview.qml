import QtQuick
import Quickshell
import ReviewClock 1.0

// Synthetic text exercises the installed layer without a player or a lock session.
ShellRoot {
    id: review
    property int sample: -1
    property bool light: false
    readonly property color ink: light ? "#101010" : "white"
    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#fafafa" : "#1c1c1e"
            Item {
                id: viewport
                x: 30; y: 20; width: 420; height: 520
                clip: true
                layer.enabled: true
                layer.effect: ShaderEffect {
                    fragmentShader: Qt.resolvedUrl("ui/lockscreen/mac/fade.frag.qsb")
                    property real fadeTop: 0.24
                    property real fadeBottom: 0.30
                }
                Rectangle {
                    anchors.right: parent.right
                    width: 8; height: parent.height
                    color: review.ink
                }
                Column {
                    id: rows
                    Repeater {
                        model: 21
                        Text {
                            required property int index
                            height: 40
                            text: "Quickintosh   /   " + index
                            color: review.ink
                            font.pixelSize: 24
                        }
                    }
                }
            }
        }
    }
    NumberAnimation {
        id: scroll
        target: rows; property: "y"; from: 0; to: -320
        duration: 800; easing.type: Easing.InOutCubic
    }
    function capture() {
        if (sample === -1) {
            sample = 0
            scroll.restart()
            driver.step(0)
            return
        }
        if (Math.abs(rows.y - [0,-20,-160,-300,-320][sample]) > 0.001) {
            console.error("Unexpected scroll position", rows.y)
            Qt.exit(4)
            return
        }
        const name = (light ? "light" : "dark") + "-" + sample * 25
        const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            if (++sample < 5) driver.step(200)
            else if (light) Qt.quit()
            else { light = true; sample = -1; driver.step(500) }
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: driver.step(500)
}
