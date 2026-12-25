import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.topbar.statusarea.spotlight

ShellRoot {
    SpotlightWindow { id: spot; onCloseRequested: opened = false }
    readonly property var w: spot.surface
    readonly property var nav: w?.browser
    TestCase { id: keys; name: "Browser"; when: false; parent: w?.contentItem ?? null }
    Component.onCompleted: {
        ShellConfig.options.general.language = "pt_BR"
        ShellConfig.options.wallpaper.path = Quickshell.shellPath("assets/wallpapers/daniel-leone.jpg")
        ShellConfig.options.appearance.mode = "light"
        AppearanceState.palette = {light: {primary:"#2164cd"}, dark: {primary:"#b1e38c"}}
        Qt.callLater(() => spot.opened = true)
    }
    IpcHandler {
        target: "testBrowser"
        function state(): string {
            if (!w || !nav) return "{}"
            const p = keys.findChild(w.contentItem, "file-preview")
            const divider = keys.findChild(w.contentItem, "results-divider")
            const button = keys.findChild(w.contentItem, "show-results")
            return JSON.stringify({theme:Theme.mode, ink:String(w.testIcon.color), label:button.text,
                gap: button.y - divider.y - divider.height, section:w.selectedAction, count:w.answers.length, filter:nav.filter,
                caption:nav.current?.name || nav.current?.title, preview:nav.previewPath, ready:p?.kind, rendered:p?.visible && p.children.length > 0 && p.width > 0 && p.height > 0,
                page:p?.metadata.page, failed:p?.failed, expanded:nav.expanded, calc:nav.calculation?.title,
                index:w.currentIdx, menu:nav.menuOpen, layout:nav.prefs.layoutMode, rows:nav.visibleRows,
                columns:w.testGrid.columns, gridColumns:nav.gridColumns,
                query:w.testField.text, focus:w.testField.activeFocus, visible: w.visible && (w.presented || w.width > 1), grid:w.gridMode,
                favorites:nav.favorites.length, width:w.testPanel.width, height:w.testPanel.height,
                x:w.testPanel.x, y:w.testPanel.y})
        }
        function key(name: string, control: bool): void { keys.keyClick(Qt["Key_"+name],control ? Qt.ControlModifier : Qt.NoModifier) }
        function query(text: string): void { w.testField.text = text }
        function filter(value: string): void { nav.filter = value }
        function theme(value: string): void { ShellConfig.options.appearance.mode = value }
        function menu(): void { nav.options() }
        function favorites(): void { w.clickAction("favorites") }
        function ask(): void { LauncherState.pendingAction = "ask"; LauncherState.requested() }
        function classic(): void { spot.askMode=false; w.clickAction("spotlight") }
        function split(): void { w.actionsShown = true }

    }
}
