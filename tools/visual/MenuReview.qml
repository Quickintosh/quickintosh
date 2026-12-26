import QtQuick
import Quickshell
import ReviewClock 1.0
import qs.services
import qs.ui.topbar.menubar.globalmenu

ShellRoot {
    id: review
    property int index: -1
    // Keep the Qt animation driver active between the cold start and the popup.
    property real pulse: 0
    NumberAnimation on pulse { from: 0; to: 1; duration: 10000; loops: Animation.Infinite }
    readonly property bool light: Quickshell.env("REVIEW_THEME") === "light"
    readonly property var cases: ["browser", "chat", "design", "fallback", "ide", "imageviewer",
                                   "mail", "media", "office", "pdf", "texteditor", "zathura", "vscode"]
    PopupMenu { id: menu; xPos: 30; yPos: 56 }
    property Component canvas: Component { Rectangle { anchors.fill: parent; color: review.light ? "#f0f0f0" : "#192436" } }
    property Item surface
    function next() {
        if (++index === cases.length + 4) {
            Qt.quit()
            return
        }
        if (index === 0) {
            menu.items = GlobalMenuService.menusFor("browser")[0].items
            menu.opened = true
            driver.step(0)
        } else if (index <= 4) {
            driver.step(40)
        } else {
            menu.items = GlobalMenuService.menusFor(cases[index - 4])[0].items
            driver.step(400)
        }
    }
    function capture() {
        if (index < 0) {
            if (!surface) {
                const item = menu.keyboardViewport.parent
                surface = canvas.createObject(item.parent)
                item.parent = surface
            }
            next()
            return
        }
        const panel = menu.keyboardViewport.parent
        const expected = index < 4 ? 1 - Math.pow(1 - index / 4, 3) : 1
        if (Math.abs(panel.opacity - expected) > 0.0001 || !menu.items.length) {
            console.error("Unexpected menu", index, panel.opacity, expected)
            Qt.exit(4)
            return
        }
        const name = (light ? "light" : "dark") + "-" + (index < 4 ? index * 25 : cases[index - 4])
        const path = Quickshell.env("REVIEW_PATH") + "/" + name + ".png"
        if (!panel.parent.grabToImage(result => {
            if (!result.saveToFile(path)) { Qt.exit(2); return }
            next()
        })) Qt.exit(3)
    }
    ReviewTime { id: driver; onReady: review.capture() }
    Component.onCompleted: {
        ShellConfig.options.appearance.mode = light ? "light" : "dark"
        driver.step(600)
    }
}
