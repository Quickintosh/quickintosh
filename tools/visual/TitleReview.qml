import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.components
import qs.ui.lockscreen.mac as Lock

ShellRoot {
    id: review
    property int index: -1
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 10000; loops: Animation.Infinite }
    readonly property bool light: Quickshell.env("REVIEW_THEME") === "light"
    readonly property color ink: light ? "#191923" : "#fafafa"
    readonly property var samples: [0,105,210,315,420,650,2400,2650,2900,3150,3400,3505,3610,3715,3820]
    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#fafafa" : "#1c1c1e"
            Lock.MorphText {
                id: title
                x: 42; y: 50; width: 396
                font.pixelSize: 24; font.weight: Font.DemiBold
                text: "Estação central"; color: review.ink
                elide: Text.ElideRight; animateWidth: false
            }
            Lock.MorphText {
                id: status
                anchors.horizontalCenter: parent.horizontalCenter
                y: 130; font.pixelSize: 20; horizontalAlignment: Text.AlignHCenter
                text: "Carregando…"; color: review.ink
            }
            Lock.MorphText {
                id: digits
                x: 42; y: 204; width: 396; height: 90
                font.pixelSize: 66; renderType: Text.CurveRendering
                text: "09:59"; color: review.ink
                animateWidth: false; stretch: false; scaleIn: 1; scaleOut: 1
            }
            Lock.MorphText {
                id: instant
                x: 42; y: 326; width: 396; font.pixelSize: 18
                text: "Pausa"; color: review.ink
                duration: 0; useBlur: false
            }
            MarqueeText {
                id: ticker
                x: 42; y: 390; width: 396; pixelSize: 21; startPad: 17; fade: 20
                color: review.ink; text: "Quickintosh   /   Estúdio da cidade   /   Programação de domingo"
                speed: measure.implicitWidth + gap
                animate: review.index >= 0
            }
            Text {
                id: measure
                visible: false; text: ticker.text
                font.family: ticker.fam; font.pixelSize: ticker.pixelSize; font.weight: ticker.weight
            }
            MarqueeText {
                id: shortLabel
                x: 42; y: 470; width: 396; color: review.ink; text: "Som ambiente"
            }
        }
    }
    function advance() {
        if (index < 0) {
            title.text = "Programação especial para o fim de semana"
            title.horizontalAlignment = Text.AlignHCenter
            digits.text = "10:00"
            digits.horizontalAlignment = Text.AlignRight
            status.text = "Instrumental"
            instant.text = "Reproduzindo"
            index = 0
            driver.step(0)
            return
        }
        const t = samples[index]
        const fraction = Math.max(0, Math.min(1, (t - 2400) / 1000))
        const distance = measure.implicitWidth + ticker.gap
        console.log("TITLE", t, ticker.scrollX, distance, title.morphBlur, status.implicitWidth)
        if (!ticker.overflow || shortLabel.overflow || shortLabel.scrollX !== 0 ||
            (t < 3400 && Math.abs(ticker.scrollX + fraction * distance) > 1) ||
            (t === 210 && !(title.morphBlur > 0 && title.morphBlur < 1))) {
            Qt.exit(4)
            return
        }
        const path = Quickshell.env("REVIEW_PATH") + "/" + (light ? "light" : "dark") + "-" + t + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            if (t === 3150) { title.text = "Noite"; status.text = "Aguardando" }
            if (t === 3400) { title.text = "Retorno"; status.text = "Disponível"; digits.text = "10:01" }
            if (++index === samples.length) Qt.quit()
            else driver.step(samples[index] - t)
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.advance() }
    Component.onCompleted: driver.step(500)
}
