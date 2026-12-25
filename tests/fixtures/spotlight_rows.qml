import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.components.glass
import qs.services
import qs.ui.topbar.statusarea.spotlight

ShellRoot {
    SpotlightWindow { id: spot; onOpenRequested: opened = true; onCloseRequested: opened = false }
    readonly property var w: spot.surface
    readonly property var field: w?.testField
    TestCase { id: keys; name: "Rows"; when: false; parent: w?.contentItem ?? null }
    Component.onCompleted: {
        ShellConfig.options.general.language = "en"
        ShellConfig.options.appearance.mode = "dark"
        ShellConfig.options.wallpaper.path = Quickshell.shellPath("assets/wallpapers/daniel-leone.jpg")
    }
    IpcHandler {
        target: "rows"
        function state(): string {
            if (!w) return "{}"
            const wallpaper = ShellConfig.options.wallpaper
            return JSON.stringify({visible: w.visible && (w.presented || w.width > 1), opaque: w.testPanel.opacity === 1, focus: field.activeFocus,
                section: w.selectedAction, text: field.text, index: w.currentIdx, count: w.answers.length,
                label: w.topHitLabel, placeholder: w.testPlaceholder.text, hint: w.testHint.text, grid: w.gridMode, split: w.splitProgress,
                shell: w.showingShellOutput, width: w.testPanel.width, height: w.testPanel.height,
                files: RecentFiles.files.length, wallpapers: WallpaperLibrary.personal.length,
                wallpaper: wallpaper.path, video: wallpaper.videoPath,
                preview: GlassWallpaper.preview, power: PowerState.action,
                recent: Array.from(ShellConfig.options.spotlight.recentIds)})
        }
        function rows(): string {
            return JSON.stringify(w.answers.map(row => Object.assign({}, row, {execute: undefined, launches: row.execute ? true : undefined})))
        }
        function request(action: string): void { LauncherState.pendingAction = action; LauncherState.requested() }
        function close(): void { w.closeGracefully() }
        function query(text: string): void { field.text = text }
        function split(shown: bool): void { w.actionsShown = shown }
        function key(name: string, control: bool): void { keys.keyClick(Qt["Key_" + name], control ? Qt.ControlModifier : Qt.NoModifier) }
        function point(x: int, y: int): void { keys.mouseMove(w.contentItem, x, y) }
        function click(x: int, y: int): void { keys.mouseClick(w.contentItem, x, y) }
        function language(code: string): void { ShellConfig.options.general.language = code }
        function option(name: string, value: string): void {
            let target = ShellConfig.options.spotlight
            const path = name.split(".")
            while (path.length > 1) target = target[path.shift()]
            target[path[0]] = JSON.parse(value)
        }
    }
}
