import QtQuick
import ReviewClock 1.0
import Quickshell
import qs.services
import qs.ui.widgets
import qs.ui.widgets.types as Widgets
import qs.ui.topbar.notch.dashboard as Dashboard

ShellRoot {
    id: review
    property bool light: false
    property int frame: -1
    // Opacity, height and rotation finish at 220, 280 and 320 ms.
    readonly property var times: [0, 55, 70, 80, 110, 140, 160, 165, 210, 220, 240, 280, 320]
    WidgetPalette { id: taskPalette; theme: review.light ? "light" : "dark" }

    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 480
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: review.light ? "#fafafa" : "#1c1c1e"
            Widgets.TasksWidget {
                id: widget
                x: 75; y: 12; width: 330; height: 326
                size: "l"; look: taskPalette
            }
            Rectangle {
                x: 140; y: 358; width: 200; height: 180
                color: "#252525"
                Dashboard.TasksModule { anchors.fill: parent; anchors.margins: 16 }
            }
        }
    }

    function prepare() {
        ShellConfig.options.appearance.mode = light ? "light" : "dark"
        widget.adding = false
        frame = -1
        driver.step(900)
    }

    function capture() {
        if (frame < 0) {
            if (TasksState.pending.length !== 2 || TasksState.done.length !== 1) {
                console.error("Missing task fixture")
                Qt.exit(4)
                return
            }
            widget.adding = true
            frame = 0
            driver.step(0)
            return
        }
        const name = (light ? "light" : "dark") + "-motion-" + times[frame]
        const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            if (++frame < times.length) driver.step(times[frame] - times[frame - 1])
            else if (light) Qt.quit()
            else { light = true; prepare() }
        })) Qt.exit(3)
    }

    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: prepare()
}
