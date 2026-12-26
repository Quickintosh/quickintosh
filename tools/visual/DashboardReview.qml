import QtQuick
import QtTest
import Quickshell
import ReviewClock 1.0
import qs.services
import qs.dashboard

ShellRoot {
    id: review
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    property int phase: -1
    property int tick: 0
    property int opened: 0
    property bool disabledClicked: false
    TestCase { id: pointer; when: false }
    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 760
        implicitHeight: 560
        Rectangle {
            id: scene
            anchors.fill: parent
            color: "#080808"
            NotchTabBar { id: tabs; x: 20; y: 25; width: 440 }
            AmbientBadges { x: 20; y: 78 }
            CalendarModule { onActivated: review.opened = 1; x: 20; y: 130; width: 168; height: 152 }
            TasksModule { onActivated: review.opened = 2; x: 246; y: 130; width: 168; height: 152 }
            TasksExpanded { x: 12; y: 322; width: 736; height: 192 }
            FocusModule { id: focusPanel; x: 464; y: 130; width: 128; height: 150 }
            CtrlButton { x: 655; y: 145; size: 14; icon: "notch/minimize-2.svg" }
            CtrlButton { x: 655; y: 190; size: 13; icon: "notch/trash-2.svg" }
            CtrlButton { x: 655; y: 235; active: false; onClicked: review.disabledClicked = true; icon: "music/backward.svg" }
        }
    }

    function controls(item) {
        if (item instanceof CtrlButton) return [item]
        let result = []
        for (const child of item.children) result = result.concat(controls(child))
        return result
    }

    function verifyClicks() {
        pointer.mouseClick(scene, 90, 185)
        if (opened !== 1) { Qt.exit(6); return }
        pointer.mouseClick(scene, 270, 150)
        if (opened !== 2) { Qt.exit(7); return }
        opened = 0
        pointer.mouseClick(scene, 270, 215)
        if (TasksState.toggled !== 7 || opened !== 0) { Qt.exit(8); return }
        pointer.mouseClick(scene, 660, 240)
        if (disabledClicked) { Qt.exit(9); return }
        pointer.mouseClick(scene, 190, 38)
        if (tabs.currentIndex !== 1) { Qt.exit(10); return }
        pointer.mouseClick(scene, 80, 38)
        if (tabs.currentIndex !== 0) { Qt.exit(11); return }
        pointer.mouseClick(scene, 123, 89)
        if (GameMode.enabled) { Qt.exit(12); return }
        Qt.quit()
    }

    function change() {
        ++phase
        tick = 0
        if (phase === 4) { verifyClicks(); return }
        if (phase === 3) {
            GameMode.enabled = true
            clock.step(500)
            return
        }
        tabs.currentIndex = phase === 0 ? 1 : 0
        MediaCaptureState.cameraActive = MediaCaptureState.micActive = phase === 0
        NotifService.dndEnabled = phase === 0
        TimerState.running = StopwatchState.running = phase === 2
        PomodoroState.running = phase === 1
        PomodoroState.phase = phase === 2 ? "break" : "work"
        PomodoroState.remainingMs = [1500000, 60001, 59001][phase]
        PomodoroState.cyclesCompleted = phase * 3
        CalendarState.available = phase > 0
        CalendarState.events = [{time:"09:30",title:"Reunião do projeto Quickintosh"},
                                {time:"12:00",title:"Almoço"}, {time:"14:30",title:"Hidden"}]
        TasksState.pending = phase === 0 ? [] : [{id:7,text:"Preparar apresentação de janeiro"},
            {id:9,text:"Revisar"}, {id:10,text:"Publicar"}, {id:11,text:"Hidden"}].slice(0, phase === 1 ? 4 : 1)
        const actions = controls(focusPanel)
        if (actions.length !== 3 || Theme.mode !== theme) { Qt.exit(4); return }
        for (const [i, action] of ["reset", phase === 1 ? "pause" : "start", "skip"].entries()) {
            actions[i].clicked()
            if (PomodoroState.last !== action) { Qt.exit(5); return }
        }
        clock.step(0)
    }

    ReviewTime {
        id: clock
        onReady: {
            if (review.phase < 0) { review.change(); return }
            const name = review.theme + "-" + ["show","hide","clocks","game"][review.phase] + "-" + review.tick * 25
            const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
            if (!scene.grabToImage(result => {
                if (!result.saveToFile(path)) { Qt.exit(2); return }
                if (review.phase === 3 || ++review.tick === 5) review.change()
                else clock.step(75)
            })) Qt.exit(3)
        }
    }
    Component.onCompleted: {
        ShellConfig.options.appearance.mode = theme
        clock.step(500)
    }
}
