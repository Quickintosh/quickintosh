import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.topbar.statusarea.spotlight

ShellRoot {
    SpotlightWindow { id: spot; onCloseRequested: opened = false }
    Component.onCompleted: Qt.callLater(() => spot.opened = true)
    TestCase { id: keys; name: "Spotlight"; when: false; parent: spot.surface?.contentItem ?? null }
    readonly property var w: spot.surface
    readonly property var f: w?.testField
    // Interrupt the close animation just as another launcher request would.
    Timer {
        id: burst
        property int remaining: 0
        interval: 45
        repeat: true
        onTriggered: {
            if (remaining % 2 === 0) w.closeGracefully()
            else if (spot.opened) w.reopen()
            else spot.opened = true
            if (--remaining === 0) stop()
        }
    }
    IpcHandler {
        target: "field"
        function state(): string {
            if (!f || !w.visible) return "{}"
            const clip = w.clipboardMode
            const icon = clip ? keys.findChild(w.testClipboard, "clipboard-symbol") : w.testIcon, badge = w.testBadge, hint = w.testHint
            return JSON.stringify({
                remaining: burst.remaining, panelWidth: w.testPanel.width,
                ready: (clip ? w.testClipboard.activeFocus : f.activeFocus) && w.testPanel.opacity >= 0.99 && icon.status === Image.Ready && icon.visible,
                mode: Theme.mode, source: icon.source.toString(), size: icon.width, center: icon.x + icon.width / 2,
                height: clip ? w.testClipboard.height : f.parent.height, text: f.text, preedit: f.preeditText,
                placeholder: w.testPlaceholder.visible, label: w.topHitLabel, badge: badge.visible,
                end: f.x + f.width - f.rightPadding, badgeEnd: badge.x + badge.width,
                hint: hint.visible, hintEnd: hint.x + hint.implicitWidth, selected: f.selectedText
            })
        }
        function theme(mode: string): void { ShellConfig.options.appearance.mode = mode }
        function custom(path: string): void { ShellConfig.options.appearance.appsIconSource = path }
        function reset(): void { w.clickAction("spotlight"); f.forceActiveFocus() }
        function category(n: int): void { keys.keyClick(Qt.Key_1 + n - 1, Qt.ControlModifier) }
        function input(value: string): void { f.text = value }
        function rapid(): void { burst.remaining = 40; burst.start() }
        function pressEscape(): void { keys.keyClick(Qt.Key_Escape) }
        function tab(): void { keys.keyClick(Qt.Key_Tab) }
        function select(): void { f.select(0, 2) }
        function narrow(value: int): void { f.anchors.rightMargin = value }
        function capture(path: string): void {
            // Include all siblings. Grabbing the magnifier alone missed stale artwork underneath it.
            const surface = w.clipboardMode ? w.testClipboard : f.parent
            surface.grabToImage(result => result.saveToFile(path))
        }
    }
}
