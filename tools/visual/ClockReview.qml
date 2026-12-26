import QtQuick
import ReviewClock 1.0
import Quickshell
import qs.services
import qs.ui.widgets.types as Widgets

// Use fixed times, not the host's clock, when comparing the three real widgets.
ShellRoot {
    id: review
    property int sample: 0
    property int frame: -1
    readonly property var times: [0, 125, 250, 375, 500, 750, 1000]
    readonly property real fraction: sample >= 10 ? 0 : (sample % 5) / 4
    readonly property bool light: sample >= 5 && sample < 10 || sample === 11
    readonly property var palette: ({
        light: review.light, track: review.light ? "#16000000" : "#29ffffff", primary: light ? "#202020" : "#ffffff",
        secondary: light ? "#606060" : "#bcbcbc"
    })

    function stage() {
        ShellConfig.options.appearance.mode = light ? "light" : "dark"
        StopwatchState.accumulatedMs = 4200000 * fraction
        TimerState.totalMs = 300000
        TimerState.remainingAtPauseMs = 300000 * (1 - fraction)
        TimerState.firing = fraction === 1
        PomodoroState.remainingAtPauseMs = 1500000 * (1 - fraction)
        driver.step(1450)
    }

    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#fafafa" : "#1c1c1e"
            Widgets.StopwatchWidget { x: 75; y: 8; width: 330; height: 140; size: "m"; look: review.palette }
            Widgets.TimerWidget { id: timerWidget; x: 75; y: 192; width: 330; height: 140; size: "m"; look: review.palette }
            Widgets.FocusWidget { id: focusWidget; x: 40; y: 358; width: 400; height: 181; size: "m"; look: review.palette }
        }
    }
    function ring(item, key) {
        if (key in item) return item[key]
        for (const child of item.children) {
            const found = ring(child, key)
            if (found !== undefined) return found
        }
    }
    function capture() {
        console.log("sample", sample, frame, ring(timerWidget, "f"), ring(focusWidget,"shown"), ShellMotion.duration(1000))
        let name = (light ? "light" : "dark") + "-"
        if (sample < 10) {
            name += fraction * 100
        } else {
            if (frame < 0) {
                TimerState.remainingAtPauseMs = 60000
                PomodoroState.remainingAtPauseMs = 0
                frame = 0
                driver.step(0)
                return
            }
            const ms = times[frame]
            const timer = ring(timerWidget, "f")
            const focus = ring(focusWidget, "shown")
            const expectedFocus = 100 * (1 - Math.pow(1 - Math.min(1, ms / 500), 3))
            if (!(Math.abs(timer - (1 - 0.8 * ms / 1000)) < 0.00001
                  && Math.abs(focus - expectedFocus) < 0.00001)) {
                console.error("Unexpected animation", ms, timer, focus, expectedFocus)
                Qt.exit(4)
                return
            }
            name += "motion-" + ms
        }
        const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            if (sample >= 10 && ++frame < times.length) {
                driver.step(times[frame] - times[frame - 1])
                return
            }
            frame = -1
            if (++sample === 12) Qt.quit()
            else stage()
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: stage()
}
