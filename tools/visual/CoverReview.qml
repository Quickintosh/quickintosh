import QtQuick
import Quickshell
import ReviewClock 1.0

ShellRoot {
    id: review
    property int sample: -1
    property bool light: false
    property real elapsed: 0
    property real eased: 0
    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#fafafa" : "#1c1c1e"
            Rectangle {
                id: first
                width: 384; height: 384
                gradient: Gradient {
                    GradientStop { position: 0; color: "#fc4281" }
                    GradientStop { position: 1; color: "#e55821" }
                }
            }
            Rectangle {
                id: second
                width: 384; height: 384
                gradient: Gradient {
                    GradientStop { position: 0; color: "#083765" }
                    GradientStop { position: 1; color: "#0984ff" }
                }
            }
            ShaderEffectSource { id: a; sourceItem: first; hideSource: true; visible: false; mipmap: true }
            ShaderEffectSource { id: b; sourceItem: second; hideSource: true; visible: false; mipmap: true }
            Repeater {
                model: 3
                ShaderEffect {
                    required property int index
                    width: index === 0 ? 384 : 58
                    height: width
                    x: [48, 128, 294][index]
                    y: index === 0 ? 32 : 460
                    fragmentShader: Qt.resolvedUrl("ui/lockscreen/mac/burn.frag.qsb")
                    property variant oldTex: a
                    property variant newTex: b
                    property real progress: index === 1 ? review.elapsed : review.eased
                    property vector2d itemSize: Qt.vector2d(width, height)
                    property real radius: index === 0 ? 28 : 11
                    property real seed: [0.183, 0, 0.997][index]
                }
            }
        }
    }
    ParallelAnimation {
        id: change
        NumberAnimation { target: review; property: "elapsed"; from: 0; to: 1; duration: 1100 }
        NumberAnimation { target: review; property: "eased"; from: 0; to: 1; duration: 1100; easing.type: Easing.InOutCubic }
    }
    function capture() {
        if (sample === -1) {
            sample = 0
            change.restart()
            driver.step(0)
            return
        }
        if (elapsed !== sample / 4 || eased !== [0,0.0625,0.5,0.9375,1][sample]) {
            Qt.exit(4)
            return
        }
        const name = (light ? "light" : "dark") + "-" + sample * 25
        const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            if (++sample < 5) driver.step(275)
            else if (light) Qt.quit()
            else { light = true; sample = -1; driver.step(500) }
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: driver.step(500)
}
