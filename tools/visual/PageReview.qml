import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.components
import qs.services
import qs.ui.topbar.notch.activities as Activities
import qs.ui.topbar.notch.dashboard as Dashboard

ShellRoot {
    id: review
    property int run: 0
    property int frame: -1
    readonly property bool light: run >= 2
    readonly property bool reverse: run % 2 === 1
    // Both individual phases and the combined transition at quarter intervals.
    readonly property var times: [0, 30, 60, 90, 120, 180, 240, 270, 300, 360]
    Component { id: focusPage; Dashboard.FocusModule {} }
    Component { id: timerPage; Activities.TimerActivity {} }
    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#fafafa" : "#1c1c1e"
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                y: 110
                color: review.light ? "black" : "white"
                text: review.reverse ? "Timer to Focus" : "Focus to Timer"
            }
            Rectangle {
                anchors.centerIn: parent
                width: 320; height: 235; radius: 28
                color: review.light ? "#454549" : "#151515"
                PageLoader {
                    id: page
                    anchors.centerIn: parent
                    width: 228; height: 170
                    pages: [focusPage, timerPage]
                }
            }
        }
    }
    function prepare() {
        ShellConfig.options.appearance.mode = light ? "light" : "dark"
        frame = -1
        driver.step(500)
    }
    function capture() {
        if (frame < 0) {
            page.index = reverse ? 0 : 1
            frame = 0
            driver.step(0)
            return
        }
        const view = page.children[0]
        const ms = times[frame]
        if (!view.item || (ms === 120 && view.opacity > 0.001)
                || ((ms === 0 || ms === 360) && (view.opacity !== 1 || view.x !== 0))) {
            console.error("Page transition failed", ms, view.opacity, view.x)
            Qt.exit(4)
            return
        }
        const name = (light ? "light" : "dark") + (reverse ? "-back-" : "-next-") + ms
        console.log("Page frame", name, view.x, view.opacity)
        const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            if (++frame < times.length) driver.step(times[frame] - times[frame - 1])
            else if (++run === 4) Qt.quit()
            else prepare()
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: {
        TimerState.remainingAtPauseMs = 180000
        prepare()
    }
}
