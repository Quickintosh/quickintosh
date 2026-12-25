import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.topbar.statusarea.spotlight

ShellRoot {
    SpotlightWindow { id: spot; onCloseRequested: opened = false }
    readonly property var w: spot.surface
    readonly property var panel: w?.testClipboard
    TestCase { id: keys; name: "Clipboard"; when: false; parent: w?.contentItem ?? null }
    Component.onCompleted: {
        ShellConfig.options.general.language = "pt_BR"
        ShellConfig.options.wallpaper.path = Quickshell.shellPath("assets/wallpapers/daniel-leone.jpg")
        ShellConfig.options.appearance.mode = "light"
        AppearanceState.palette = {light: {primary:"#2164cd"}, dark: {primary:"#b1e38c"}}
        LauncherState.pendingAction = "clipboard"
        spot.opened = true
    }
    IpcHandler {
        target: "testClipboard"
        function state(): string {
            if (!panel) return "{}"
            return JSON.stringify({visible: w.visible && (w.presented || w.width > 1), focus: panel.activeFocus, count: panel.rows.length,
                width: panel.width, height: panel.height, index: panel.selection,
                title: panel.current?.preview, accent: String(panel.accent), mode: Theme.mode,
                x: w.testPanel.x, y: w.testPanel.y, itemOpen: keys.findChild(panel, "clipboard-item-menu")?.opened ?? false,
                moreOpen: keys.findChild(panel, "clipboard-more-menu")?.opened ?? false,
                confirming: keys.findChild(panel, "clipboard-confirmation")?.opened ?? false})
        }
        function theme(mode: string): void { ShellConfig.options.appearance.mode = mode }
        function search(value: string): void { keys.findChild(panel, "clipboard-field").text = value }
        function click(x: int, y: int, right: bool): void {
            keys.mouseClick(panel, x, y, right ? Qt.RightButton : Qt.LeftButton)
        }
        function press(key: string): void {
            if (key === "copy") keys.keyClick(Qt.Key_C, Qt.ControlModifier)
            else keys.keyClick(Qt["Key_" + key])
        }
        function reopen(): void { LauncherState.pendingAction = "clipboard"; spot.opened = true }
    }
}
