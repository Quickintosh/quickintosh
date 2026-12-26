pragma ComponentBehavior: Bound
import QtQuick
import QtTest
import Quickshell
import ReviewClock 1.0
import qs.components as Components

ShellRoot {
    id: review
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    readonly property var times: [0, 85, 103, 110, 170, 205, 255, 308, 340, 410]
    property int sample: -1
    property int phase: 0
    property bool playing: false
    property int clicks: 0
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    TestCase { id: pointer; when: false; name: "MediaPointer" }
    PanelWindow {
        implicitWidth: 480
        implicitHeight: 560
        anchors { top: true; left: true }
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.theme === "light" ? "#fafafa" : "#1c1c1e"
            Column {
                anchors.centerIn: parent
                spacing: 46
                Repeater {
                    id: rows
                    model: [16, 22, 30, 34, 40]
                    delegate: Row {
                        id: row
                        required property int modelData
                        required property int index
                        property alias buttons: buttons
                        spacing: 12
                        Repeater {
                            id: buttons
                            model: ["lyrics", "shuffle", "prev", "play", "next", "repeat"]
                            delegate: Components.PlayerBtn {
                                required property string modelData
                                width: 50
                                height: 50
                                gw: row.modelData
                                gh: gw
                                dark: review.theme === "dark"
                                col: dark ? "white" : "black"
                                kind: modelData === "play" && review.playing ? "pause" : modelData
                                badge: kind === "repeat" ? "1" : ""
                                hasPlayer: row.index !== 0
                                locked: row.index === 1
                                idleFill: row.index === 3
                                on: kind === "shuffle" && review.playing
                                onClicked: ++review.clicks
                            }
                        }
                    }
                }
            }
        }
    }
    function next() {
        sample = 0
        playing = phase !== 1
        for (let row = 0; row < rows.count; ++row) {
            for (const i of [2, 4]) {
                const button = rows.itemAt(row).buttons.itemAt(i)
                pointer.mouseClick(button, 25, 25)
            }
        }
        if (clicks !== 6 * (phase + 1)) { Qt.exit(5); return }
        driver.step(0)
    }
    ReviewTime {
        id: driver
        onReady: {
            if (review.sample < 0) { review.next(); return }
            const label = ["pause", "resume", "interrupt"][review.phase]
            const path = Quickshell.env("REVIEW_PATH") + "/" + review.theme + "-" + label + "-" + review.times[review.sample] + ".png"
            if (!scene.grabToImage(result => {
                if (!result.saveToFile(path)) { Qt.exit(2); return }
                if (review.phase === 2 && review.times[review.sample] === 170) review.playing = false
                if (++review.sample < review.times.length) driver.step(review.times[review.sample] - review.times[review.sample - 1])
                else if (++review.phase === 3) Qt.quit()
                else { review.sample = -1; driver.step(500) }
            })) Qt.exit(3)
        }
    }
    Component.onCompleted: driver.step(750)
}
