import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.components.glass
import qs.services
import qs.startup as Startup
import "OverviewModel.js" as Model

// Every workspace in a strip, with the windows of one of them shown large.
Scope {
    id: root
    readonly property var state: WorkspaceOverviewState

    IpcHandler {
        target: "workspaces"
        function toggle(): void { WorkspaceOverviewState.toggle() }
        function open(): void { WorkspaceOverviewState.open() }
        function close(): void { WorkspaceOverviewState.close() }
        function current(): string { return WorkspaceOverviewState.label }
    }

    property bool presented: false
    Connections {
        target: WorkspaceOverviewState
        function onOpenedChanged() {
            if (root.state.opened) { vanish.stop(); root.presented = true }
            else vanish.restart()
        }
    }
    Timer { id: vanish; interval: ShellMotion.duration(140); onTriggered: root.presented = false }

    Loader {
        active: root.presented && !Startup.Gate.pending
        sourceComponent: PanelWindow {
            id: win
            screen: Quickshell.screens.find(screen => screen.name === root.state.output) ?? Quickshell.screens[0]
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            color: "transparent"
            WlrLayershell.namespace: "quickintosh:workspace-overview"
            WlrLayershell.layer: WlrLayer.Top
            WlrLayershell.keyboardFocus: root.state.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

            Item {
                id: page
                objectName: "workspace-overview"
                anchors.fill: parent
                focus: true
                enabled: root.state.opened

                property bool entered: false
                Component.onCompleted: {
                    shownKey = desktops.find(desktop => desktop.active)?.key ?? ""
                    forceActiveFocus()
                    entered = true
                }
                opacity: entered && root.state.opened ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: ShellMotion.duration(140); easing.type: Easing.OutCubic } }

                // Frozen on dismissal, so the content does not collapse while fading out.
                property var desktops: []
                Binding on desktops { when: root.state.opened; value: root.state.desktops; restoreMode: Binding.RestoreNone }
                readonly property var monitors: GlassTracker.monitorSnapshots
                readonly property var monitor: monitors.find(item => item.name === root.state.output) ?? null
                readonly property string wallpaper: {
                    const path = WallpaperSettings.pathFor(root.state.output) || GlassWallpaper.stillPath
                    return WallpaperSettings.isVideo(path) || !path.startsWith("/") ? "" : path
                }
                readonly property int nextNumber: Model.freeNumber(desktops)

                // The previewed workspace follows the pointer without switching to it.
                property string shownKey: ""
                readonly property var shown: desktops.find(desktop => desktop.key === shownKey)
                    ?? desktops.find(desktop => desktop.active) ?? null
                readonly property var windows: shown?.windows ?? []
                readonly property var rects: Model.arrange(windows.map(client => client.size), stage.width, stage.height, 36, 40)
                property string selectedAddress: ""
                readonly property int selectedIndex: windows.findIndex(client => client.address === selectedAddress)
                property string dropKey: ""
                // After a drop the pointer rests on that tile; keep the view where it
                // was so several windows can be moved in a row.
                property string quietKey: ""

                function preview(key) {
                    if (shown?.key === key) return
                    shownKey = key
                    selectedAddress = ""
                }
                function choose(dx, dy) {
                    const index = Model.move(rects, selectedIndex, dx, dy)
                    if (index >= 0) selectedAddress = windows[index].address
                }
                function cycle(step) {
                    if (!desktops.length) return
                    const index = desktops.indexOf(shown)
                    preview(desktops[(index + step + desktops.length) % desktops.length].key)
                }
                function show(desktop) {
                    if (desktop.active) root.state.close()
                    else root.state.showWorkspace(desktop.target)
                }
                // Scene position -> workspace under a dragged window; "new" is the extra slot.
                function tileAt(position) {
                    const point = strip.contentItem.mapFromItem(null, position.x, position.y)
                    const tile = tiles.childAt(point.x - tiles.x, point.y - tiles.y)
                    return tile?.dropKey ?? ""
                }
                function drop(address, position) {
                    const key = tileAt(position)
                    dropKey = ""
                    quietKey = key
                    if (key === "new") root.state.moveWindow(address, nextNumber)
                    else if (key && key !== shown?.key)
                        root.state.moveWindow(address, desktops.find(desktop => desktop.key === key).target)
                }

                Keys.onPressed: event => {
                    if (event.key === Qt.Key_Escape) root.state.close()
                    else if (event.key === Qt.Key_Left) choose(-1, 0)
                    else if (event.key === Qt.Key_Right) choose(1, 0)
                    else if (event.key === Qt.Key_Up) choose(0, -1)
                    else if (event.key === Qt.Key_Down) choose(0, 1)
                    else if (event.key === Qt.Key_Tab) cycle(1)
                    else if (event.key === Qt.Key_Backtab) cycle(-1)
                    else if (event.key === Qt.Key_Return || event.key === Qt.Key_Enter) {
                        if (selectedIndex >= 0) root.state.showWindow(selectedAddress)
                        else if (shown) show(shown)
                    }
                    else if (event.key === Qt.Key_Delete && selectedIndex >= 0) root.state.closeWindow(selectedAddress)
                    else if (event.key >= Qt.Key_1 && event.key <= Qt.Key_9 && !event.modifiers)
                        root.state.showWorkspace(event.key - Qt.Key_0)
                    else return
                    event.accepted = true
                }

                Rectangle { anchors.fill: parent; color: "#1c1c1e" }
                Image {
                    id: backdrop
                    anchors.fill: parent
                    source: page.wallpaper ? "file://" + page.wallpaper : ""
                    // The result is blurred; a small decode is indistinguishable.
                    sourceSize.width: 960
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    layer.enabled: status === Image.Ready
                    layer.effect: MultiEffect { blurEnabled: true; blur: .32; blurMax: 24; autoPaddingEnabled: false }
                }
                Rectangle { anchors.fill: parent; color: "#37000000" }
                MouseArea { anchors.fill: parent; onClicked: root.state.close() }

                Rectangle {
                    width: parent.width
                    height: strip.y + strip.height + 12
                    color: "#40171f29"
                }
                Flickable {
                    id: strip
                    readonly property real tileHeight: Math.max(72, Math.min(150, page.height * .125))
                    anchors { top: parent.top; left: parent.left; right: parent.right; topMargin: 36 }
                    height: tileHeight + 40
                    contentWidth: Math.max(width, tiles.width + 64)
                    contentHeight: height
                    flickableDirection: Flickable.HorizontalFlick
                    boundsBehavior: Flickable.StopAtBounds
                    interactive: contentWidth > width
                    function reveal() {
                        const tile = tiles.children.find(item => item.dropKey === page.shown?.key)
                        if (!tile || !interactive) return
                        const left = tiles.x + tile.x - 32, right = left + tile.width + 64
                        contentX = Math.max(0, Math.min(contentWidth - width, left < contentX ? left : Math.max(contentX, right - width)))
                    }
                    Connections { target: page; function onShownChanged() { Qt.callLater(strip.reveal) } }
                    WheelHandler {
                        target: null
                        onWheel: event => {
                            const delta = event.pixelDelta.x || event.pixelDelta.y || (event.angleDelta.x || event.angleDelta.y) / 2
                            strip.contentX = Math.max(0, Math.min(strip.contentWidth - strip.width, strip.contentX - delta))
                        }
                    }
                    // Empty space beside the tiles dismisses like the rest of the page.
                    MouseArea { width: strip.contentWidth; height: strip.height; onClicked: root.state.close() }
                    Row {
                        id: tiles
                        x: (strip.contentWidth - width) / 2
                        y: 6
                        spacing: 22
                        Repeater {
                            model: ScriptModel { values: page.desktops.map(desktop => desktop.key) }
                            DesktopTile {
                                required property string modelData
                                readonly property string dropKey: modelData
                                objectName: "overview-workspace-" + modelData
                                // Keeps its last value while the delegate is being removed.
                                desktop: page.desktops.find(item => item.key === modelData) ?? ({key: modelData, name: "", windows: [], active: false, gaming: false})
                                monitors: page.monitors
                                monitor: page.monitors.find(item => item.id === desktop.windows[0]?.monitor) ?? page.monitor
                                wallpaper: page.wallpaper
                                tileHeight: strip.tileHeight
                                previewed: page.shown?.key === modelData && !desktop.active
                                dropTarget: page.dropKey === modelData && page.shown?.key !== modelData
                                onHovered: if (page.quietKey !== modelData) page.preview(modelData)
                                onDeparted: if (page.quietKey === modelData) page.quietKey = ""
                                removable: page.desktops.length > 1 && desktop.id > 0 && !desktop.gaming
                                onRemoved: root.state.removeDesktop(desktop)
                                onActivated: page.show(desktop)
                            }
                        }
                        DesktopTile {
                            readonly property string dropKey: "new"
                            objectName: "overview-workspace-new"
                            monitor: page.monitor
                            tileHeight: strip.tileHeight
                            dropTarget: page.dropKey === "new"
                            onActivated: root.state.showWorkspace(page.nextNumber)
                        }
                    }
                }

                Item {
                    id: stage
                    anchors { top: strip.bottom; left: parent.left; right: parent.right; bottom: parent.bottom
                        topMargin: 24; leftMargin: 64; rightMargin: 64; bottomMargin: 102 }
                    scale: page.entered ? 1 : .96
                    Behavior on scale { NumberAnimation { duration: ShellMotion.duration(200); easing.type: Easing.OutCubic } }
                    Repeater {
                        model: ScriptModel { values: page.windows.map(client => client.address) }
                        WindowCard {
                            id: card
                            required property string modelData
                            readonly property int position: page.windows.findIndex(item => item.address === modelData)
                            objectName: "overview-window-" + modelData
                            address: modelData
                            client: page.windows[position] ?? null
                            slot: page.rects[position] ? Qt.rect(page.rects[position].x, page.rects[position].y,
                                page.rects[position].width, page.rects[position].height) : Qt.rect(0, 0, 0, 0)
                            live: root.state.opened
                            selected: page.selectedAddress === modelData
                            onHovered: page.selectedAddress = modelData
                            onActivated: root.state.showWindow(modelData)
                            onCloseRequested: root.state.closeWindow(modelData)
                            onDragMoved: position => page.dropKey = page.tileAt(position)
                            onDropped: position => page.drop(modelData, position)
                        }
                    }
                    Text {
                        anchors.centerIn: parent
                        visible: !page.windows.length
                        text: I18n.tr("No windows in this workspace")
                        color: "#b3ffffff"
                        font.family: "SF Pro Text"
                        font.pixelSize: 17
                    }
                }
            }
        }
    }
}
