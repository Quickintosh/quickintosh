pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.services
import qs.components.glass

ShellRoot {
    id: review
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    readonly property bool light: theme === "light"
    readonly property string shaders: Quickshell.shellDir + "/assets/shaders/liquidglass/"
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    property int frame: -1
    readonly property real amount: Math.max(0, frame % 5) / 4
    readonly property bool reverse: frame >= 5
    readonly property real progress: reverse ? 1 - amount : amount

    component Pass: ShaderEffect {
        width: 432; height: 104
        property variant u_in
        property vector2d u_direction
        property vector2d u_resolution: Qt.vector2d(width, height)
        property real u_radius: review.progress * (review.reverse ? 5.5 : 2)
        vertexShader: Qt.resolvedUrl(review.shaders + "LiquidGlassBlur.vert.qsb")
        fragmentShader: Qt.resolvedUrl(review.shaders + "LiquidGlassBlur.frag.qsb")
    }

    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480; implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#e0e3ea" : "#161722"
            Rectangle {
                id: pattern
                x: 24; y: 12; width: 432; height: 104
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0; color: "#020308" }
                    GradientStop { position: .5; color: "#626170" }
                    GradientStop { position: 1; color: "#fcfdff" }
                }
                Repeater {
                    model: 17
                    Rectangle {
                        required property int index
                        x: 8 + index * 25; y: 12 + (index * 7) % 25
                        width: index + 1; height: 48
                        color: ["#fa355a", "#2194fe", "#1fea87", "#fafafa"][index % 4]
                    }
                }
                Text {
                    anchors.centerIn: parent
                    text: "Quickintosh   0123456789"
                    color: review.light ? "#222230" : "#eeeeff"
                    font.pixelSize: 23
                }
            }
            ShaderEffectSource {
                id: surface
                sourceItem: pattern
                hideSource: true
                textureSize: Qt.size(432, 104)
                smooth: true
            }
            ShaderEffect {
                x: 24; y: 12; width: 432; height: 104
                property variant source: surface
                property real bgAlpha: review.progress
                property real lumaLow: 0.12
                property real lumaHigh: 0.45
                opacity: review.reverse ? 0.65 : 1
                vertexShader: Qt.resolvedUrl(review.shaders + "WindowAlpha.vert.qsb")
                fragmentShader: Qt.resolvedUrl(review.shaders + "WindowAlpha.frag.qsb")
            }
            Pass {
                id: horizontal
                x: 24; y: 134
                u_in: surface
                u_direction: Qt.vector2d(1, 0)
            }
            ShaderEffectSource {
                id: buffer
                sourceItem: horizontal
                textureSize: Qt.size(432, 104)
                smooth: true
            }
            Pass {
                x: 24; y: 256
                u_in: buffer
                u_direction: Qt.vector2d(0, 1)
            }
            Item {
                id: capturedScreen
                property bool ready: true
                property bool captureSettled: true
                property point windowPosition: Qt.point(0, 0)
                property size screenSize: Qt.size(480, 560)
                property var blurSource: surface
            }
            Repeater {
                model: 2
                SplitGlass {
                    required property int index
                    bar: Qt.rect(38, 392 + index * 86, 132, 46)
                    rightEdge: 446
                    bubbleCenterY: bar.y + 23
                    bubbleRadius: 22
                    barRadius: review.reverse ? 11 : 32
                    neckSmoothing: review.reverse ? 18 : 26
                    progress: review.progress
                    baseColor: review.light ? "#c0ffffff" : "#ad232530"
                    rimColor: review.light ? "#754a5c8d" : "#90ffffff"
                    lightDir: Qt.vector2d(1, review.reverse ? -1 : 1)
                    backdrop: index === 0 ? null : capturedScreen
                }
            }
        }
    }
    ReviewTime {
        id: driver
        onReady: {
            if (review.frame < 0) { review.frame = 0; driver.step(0); return }
            const name = review.theme + "-" + (review.reverse ? "return" : "open") + "-" + review.amount * 100
            const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
            if (!scene.grabToImage(result => {
                if (!result.saveToFile(path)) { Qt.exit(2); return }
                if (++review.frame === 10) Qt.quit()
                else driver.step(100)
            })) Qt.exit(3)
        }
    }
    Component.onCompleted: {
        ShellConfig.options.appearance.mode = theme
        driver.step(500)
    }
}
