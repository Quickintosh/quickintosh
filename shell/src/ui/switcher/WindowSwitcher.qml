import qs.startup as Startup
import qs as PadUI
import qs.services as PadServices
import qs.services as RenderPolicy
import QtQuick
import qs.tahoedock as Dock
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.components.glass
import qs.components
import qs.services

Scope {
    id: root

property bool individual:false
    property bool fromController:false
    Connections {
        target: PadServices.Controllers
        function onShowSwitcher(individual) {
            if(root.opened)root.cancel()
            root.individual=individual
            root.fromController=true
            root.step(1)
            if(!root.opened) {root.fromController=false;root.individual=false}
        }
        function onLockedChanged() {if(PadServices.Controllers.locked) root.cancel()}
    }
    onOpenedChanged:if(!opened){fromController=false;individual=false}
    readonly property var appCatalog: AppRegistry.entries

    property bool opened: false
    // The panel takes the keyboard, so it only exists once a tap became a hold.
    property bool shown: false
    property var apps: []
    property int index: 0
    property var mru: []
    property string pending: ""
    readonly property bool titled: root.apps.some(entry => entry.caption !== entry.name)

    function normalize(address) {
        const value = String(address || "").toLowerCase()
        return value === "" || value.startsWith("0x") ? value : "0x" + value
    }

    function hyprFor(handle) {
        return Hyprland.toplevels.values.find(item => item.wayland === handle) || null
    }

    function track() {
        const active = ToplevelManager.activeToplevel
        if (active) root.mru = [active].concat(root.mru.filter(item => item && item !== active)).slice(0, 80)
    }

    // One entry per window: last used first, minimized ones after the visible.
    function build() {
        // Windows older than this shell are only ordered by the compositor.
        const used = handle => root.hyprFor(handle)?.lastIpcObject?.focusHistoryID ?? 999999
        const all = Array.from(ToplevelManager.toplevels.values).sort((a, b) => used(a) - used(b))
        const active = ToplevelManager.activeToplevel
        const order = Array.from(new Set([active].concat(root.mru, all))).filter(item => item && all.includes(item))
        const list = []
        for (const handle of order) {
            const native = root.hyprFor(handle)
            const ipc = native?.lastIpcObject || {}
            const game = [handle.appId, ipc.class, ipc.initialClass].find(id => /^steam_app_\d+$/i.test(id || ""))
            const process = AppRegistry.clients[String(ipc.pid)]
            const studio = [handle.appId, ipc.class, ipc.initialClass].find(id => Dock.DockIcons.isStudio(id))
            const cls = game || studio || handle.appId || ipc.class || ""
            if (cls === "") continue
            const steam = !!game || /^steam_app_/i.test(process?.key || "")
            const entry = (game && root.appCatalog[game.toLowerCase()]) || process || AppRegistry.lookup(cls)
            const fallback = (steam && Dock.DockIcons.byName("steam")) || IconResolver.generic()
            list.push({
                cls: cls,
                name: studio && !game ? "Roblox Studio" : entry?.name || cls,
                title: handle.title || "",
                entry: entry,
                fallback: fallback,
                rank: WindowManager.rank(ipc.workspace?.name),
                handle: handle,
                addr: root.normalize(native?.address)
            })
        }
        list.sort((a, b) => a.rank && b.rank ? b.rank - a.rank : Number(!!a.rank) - Number(!!b.rank))
        // The title only helps when the icon and name are not enough.
        for (const item of list)
            item.caption = item.title && list.some(other => other !== item && other.cls === item.cls) ? item.title : item.name
        if (root.fromController && !root.individual) {
            const seen = new Set()
            return list.filter(window => {
                if (seen.has(window.cls)) return false
                seen.add(window.cls)
                window.caption = window.name
                return true
            })
        }
        return list
    }

    function step(direction) {
        const forward = direction >= 0
        if (!root.opened) {
            const list = root.build()
            if (list.length === 0) return
            root.pending = ""
            root.apps = list
            const active = ToplevelManager.activeToplevel
            root.index = active && list[0].handle === active ? 0 : forward ? -1 : list.length
            root.opened = true
            if(root.fromController) root.shown=true; else revealTimer.restart()
        }
        const count = root.apps.length
        root.index = (root.index + (forward ? 1 : count - 1)) % count
        if(!root.fromController) idleTimer.restart()
    }

    function select(position) {
        if (!root.opened || position < 0 || position >= root.apps.length) return
        root.index = position
        if(!root.fromController) idleTimer.restart()
    }

    function cancel() {
        idleTimer.stop()
        revealTimer.stop()
        root.opened = false
        root.shown = false
    }

    function commit() {
        if (!root.opened) return
        const target = root.apps[root.index], grabbed = root.shown
        root.cancel()
        if (!target) return
        if (target.addr === "") { target.handle?.activate(); return }
        if (!grabbed) { root.activate(target.addr); return }
        root.pending = target.addr
        settleTimer.restart()
        expiryTimer.restart()
    }

    function activate(address) {
        if (StageManagerState.selectAddress(address)) return
        const value = JSON.stringify(address), selector = JSON.stringify("address:" + address)
        // The plain dispatches serve a compositor still running an older policy.
        Quickshell.execDetached(["hyprctl", "eval",
            "local wm=hl._quickintoshWM;if wm and wm.activate then wm.activate(" + value + ") else " +
            "hl.dispatch(hl.dsp.focus({window=" + selector + "}));" +
            "hl.dispatch(hl.dsp.window.alter_zorder({mode=\"top\",window=" + selector + "})) end"])
    }

    // Hyprland refuses window focus while a layer holds the keyboard exclusively,
    // and hands it to the previous window when that layer closes. Go after that.
    function layerClosed(namespace) {
        if (namespace !== "quickshell:switcher" || root.pending === "") return
        const address = root.pending
        root.pending = ""
        settleTimer.stop()
        root.activate(address)
    }

    function activeChanged() {
        root.track()
        // Once the switch was attempted, a newer choice by the user wins.
        if (!settleTimer.running) root.pending = ""
    }

    Timer { id: revealTimer; interval: 100; onTriggered: root.shown = root.opened }
    // The panel may close before the compositor ever mapped it: no event then.
    Timer { id: settleTimer; interval: 150; onTriggered: if (root.pending !== "") root.activate(root.pending) }
    Timer { id: expiryTimer; interval: 1500; onTriggered: root.pending = "" }

    Timer {
        id: idleTimer
        interval: 6000
        onTriggered: root.commit()
    }

    Connections {
        target: ToplevelManager
        function onActiveToplevelChanged() { root.activeChanged() }
    }

    Connections {
        target: Hyprland
        function onRawEvent(event) { if (event.name === "closelayer") root.layerClosed(event.data) }
    }

    IpcHandler {
        target: "switcher"
        function next(): void { root.step(1) }
        function prev(): void { root.step(-1) }
        function commit(): void { root.commit() }
        function cancel(): void { root.cancel() }
    }

    Component.onCompleted: root.track()

    GlobalShortcut {
        name: "switcher-next"
        description: I18n.tr("Next application")
        onPressed: root.step(1)
    }

    GlobalShortcut {
        name: "switcher-prev"
        description: I18n.tr("Previous application")
        onPressed: root.step(-1)
    }

    // The compositor reports the modifier going up, whoever has the keyboard.
    GlobalShortcut {
        name: "switcher-release"
        onPressed: root.commit()
        onReleased: root.commit()
    }
    Loader {
        active: root.shown

        sourceComponent: PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

            id: win

            screen: {
                var focused = Hyprland.focusedMonitor
                if (focused) {
                    var s = Quickshell.screens.find(function(sc) { return sc.name === focused.name })
                    if (s) return s
                }
                return Quickshell.screens[0]
            }

            readonly property int count: root.apps.length
            readonly property real maxWidth: Math.max(240, (screen ? screen.width : 1200) - 120)
            readonly property real cell: Math.max(1, Math.min(116, (maxWidth - 48) / Math.max(1, count)))
            readonly property real iconSize: cell * (108/116)

            WlrLayershell.namespace: "quickshell:switcher"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            exclusionMode: ExclusionMode.Ignore
            color: "transparent"
            implicitWidth: Math.min(maxWidth,Math.max(root.titled ? 420:0,count * cell + 48))
            implicitHeight: cell + 48

            GlassBackdrop { id: backdrop; element: "osd" }

            Item {
                id: panel

PadUI.ControllerScope {
        area: "switcher"
        scope: panel
        priority: 90
        active: root.opened
        onDismissed: { root.cancel() }
        autoSelect:false
        handler: code=>{
            if(code===1) root.cancel()
            else if(code===0) root.commit()
            else if(code===2 || code===6) {
                const next=!root.individual
                root.cancel()
                PadServices.Controllers.showSwitcher(next)
            } else if([9,10,11,12,13,14].includes(code)) root.step([9,11,13].includes(code)?-1:1)
            return true
        }
    }
                anchors.fill: parent
                focus: true
                opacity: 0
                scale: 0.96

                Component.onCompleted: {
                    forceActiveFocus()
                    opacity = 1
                    scale = 1
                }

                Behavior on opacity { NumberAnimation { duration:RenderPolicy.ShellMotion.duration(120); easing.type: Easing.OutCubic } }
                Behavior on scale { NumberAnimation { duration:RenderPolicy.ShellMotion.duration(140); easing.type: Easing.OutCubic } }

                Keys.onPressed: function(event) {
                    if (event.key === Qt.Key_Tab) root.step(1)
                    else if (event.key === Qt.Key_Backtab) root.step(-1)
                    else if (event.key === Qt.Key_Right) root.step(1)
                    else if (event.key === Qt.Key_Left) root.step(-1)
                    else if (event.key === Qt.Key_Escape) root.cancel()
                    else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) root.commit()
                    else return
                    event.accepted = true
                }

                Keys.onReleased: function(event) {
                    if (event.key === Qt.Key_Alt || event.key === Qt.Key_Meta) {
                        if(event.key===Qt.Key_Alt && (event.modifiers & Qt.MetaModifier)) return
                        root.commit()
                        event.accepted = true
                    }
                }

                BoxGlass {
                    anchors.fill: parent
                    backdrop: backdrop
                    radius: 30
                    color: "#30000000"
                    light: "#55ffffff"
                    rimSize: 0.014
                    rimStrength: 1.1
                }

                Row {
                    id: row
                    anchors.top: parent.top
                    anchors.topMargin: 20
                    anchors.horizontalCenter: parent.horizontalCenter

                    HoverHandler {
                        // The panel often opens under a resting pointer: only a movement chooses.
                        property var last: null
                        onPointChanged: {
                            if (!hovered) return
                            const at = point.scenePosition, before = last
                            last = Qt.point(at.x, at.y)
                            if (before && (before.x !== at.x || before.y !== at.y)) root.select(Math.floor(point.position.x / win.cell))
                        }
                    }

                    Repeater {
                        model: root.apps

                        Item {
                            id: cellItem
                            required property var modelData
                            required property int index
                            width: win.cell
                            height: win.cell

                            Rectangle {
                                anchors.fill: parent
                                anchors.margins: 5
                                radius: Math.min(28,win.cell*.25)
                                color: Theme.isLight ? "#30000000":"#3fffffff"
                                visible: cellItem.index === root.index
                            }

                            Image {
                                anchors.centerIn: parent
                                width: win.iconSize
                                height: win.iconSize
                                property bool failed: false
                                // Keep asynchronous renders and theme changes live while switching.
                                readonly property string candidate: cellItem.modelData.icon || Dock.DockIcons.forWindow(cellItem.modelData.cls, cellItem.modelData.entry)
                                onCandidateChanged: failed = false
                                source: failed || !candidate ? cellItem.modelData.fallback : candidate
                                onStatusChanged: if (status === Image.Error) failed = true
                                mipmap: true
                                sourceSize: Qt.size(Math.ceil(win.iconSize*(win.screen?.devicePixelRatio || 1)),Math.ceil(win.iconSize*(win.screen?.devicePixelRatio || 1)))
                                fillMode: Image.PreserveAspectFit
                                smooth: true
                            }

                            MouseArea {
                                anchors.fill: parent
                                onClicked: {
                                    root.index = cellItem.index
                                    root.commit()
                                }
                            }
                        }
                    }
                }

                Text {
                    id:selectedCaption;objectName:"switcher-selected-label"
                    x:Math.max(8,Math.min(parent.width-width-8,row.x+root.index*win.cell+(win.cell-width)/2))
                    y:row.y+win.cell+3
                    width:Math.min(parent.width-16,Math.max(win.cell,labelMetrics.advanceWidth+8))
                    horizontalAlignment:Text.AlignHCenter
                    elide:Text.ElideRight
                    color:Theme.textPrimary
                    font.family:"SF Pro Text";font.pixelSize:13;font.weight:Font.DemiBold
                    text:root.apps[root.index]?.caption || ""
                    textFormat:Text.PlainText
                    TextMetrics{id:labelMetrics;font:selectedCaption.font;text:selectedCaption.text}
                }
            }
        }
    }
}
