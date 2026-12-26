import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.ui.installer.pages
import qs.ui.installer.widgets
import qs.services

ShellRoot {
    id: review
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 5000; loops: Animation.Infinite }
    readonly property string theme: Quickshell.env("REVIEW_THEME")
    property int index: -1
    PanelWindow {
        anchors { top: true; left: true }
        implicitWidth: 800
        implicitHeight: 680
        Rectangle {
            id: scene
            anchors.fill: parent
            color: Theme.isLight ? "#c2c5d4" : "#1d1e27"
            AboutPage { id: about; anchors.fill: parent; visible: review.index <= 0 }
            DoctorPage { id: doctor; anchors.fill: parent; visible: review.index === 1 || (review.index >= 3 && review.index < 8) }
            UpdatesPage { id: updates; anchors.fill: parent; visible: !about.visible && !doctor.visible }
        }
    }
    function buttons(item) {
        if (item instanceof IButton) return item.visible ? [item] : []
        let found = []
        for (const child of item.children) found = found.concat(buttons(child))
        return found
    }
    function advance() {
        ++index
        if (index === 13) { Qt.quit(); return }
        if (index === 2) InstallerState.installed = true
        if (index === 3 || index === 8) {
            InstallerState.runKind = index === 3 ? "doctor" : "update"
            InstallerState.busy = true
            InstallerState.notice = "Checking files"
            const lines = []
            for (let i = 0; i < 45; ++i)
                lines.push({kind: ["ok","step","warn","dim","info"][i%5],
                            text: i + "  " + (i === 42 ? "long ".repeat(35) : "Checking package")})
            InstallerState.logLines = lines
        }
        driver.step(index < 3 ? 500 : (index === 3 || index === 8 ? 0 : 275))
    }
    function capture() {
        if (index < 0) {
            ShellConfig.options.appearance.mode = theme
            advance()
            return
        }
        const controls = buttons(scene)
        if (Theme.isLight !== (theme === "light") || controls.length !== 2) {
            console.error("Unexpected theme or actions", Theme.mode, controls.length)
            Qt.exit(5)
            return
        }
        const expected = about.visible ? [InstallerState.projectUrl, "/data/backups"]
            : doctor.visible ? ["/state/shell.log", "doctor"] : ["update", "/data/backups"]
        for (let i = 0; i < controls.length; ++i) {
            const button = controls[i]
            if (button.enabled === (button.main && InstallerState.busy)) { Qt.exit(6); return }
            if (button.enabled) {
                InstallerState.action = ""
                button.clicked()
                if (InstallerState.action !== expected[i]) { Qt.exit(7); return }
            }
        }
        const name = index < 3 ? ["about","empty","installed"][index]
            : InstallerState.runKind + "-" + ((index - 3) % 5) * 25
        const path = Quickshell.env("REVIEW_PATH") + "/" + theme + "-" + name + ".png"
        if (!scene.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            advance()
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: driver.step(500)
}
