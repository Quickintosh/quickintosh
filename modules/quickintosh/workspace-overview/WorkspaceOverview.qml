import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.components
import qs.components.glass
import qs.services
import qs.rosa.services as Rosa
import qs.startup as Startup
import "OverviewModel.js" as Model

// Composite client previews without moving or resizing the underlying windows.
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
    Timer { id: vanish; interval: root.state.transitionMs + 16; onTriggered: root.presented = false }

    Loader {
        active: root.presented && !Startup.Gate.pending
        sourceComponent: PanelWindow {
            id: win
            screen: Quickshell.screens.find(screen => screen.name === root.state.output) ?? Quickshell.screens[0]
            anchors { top: true; bottom: true; left: true; right: true }
            exclusionMode: ExclusionMode.Ignore
            color: "transparent"
            WlrLayershell.namespace: "quickintosh:workspace-overview"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: root.state.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

            Item {
                id: page
                objectName: "workspace-overview"
                anchors.fill: parent
                focus: true
                enabled: root.state.opened

                property bool entered: false
                Component.onCompleted: {
                    shownKey = ""
                    forceActiveFocus()
                    Rosa.IslandBus.watch++
                }
                Component.onDestruction: Rosa.IslandBus.watch--
                readonly property real islandBottom: Rosa.IslandBus.isleScreen === root.state.output
                    && Rosa.IslandBus.isleY < height / 2
                    ? Math.max(32, Rosa.IslandBus.isleY + Rosa.IslandBus.isleH) : 32

                FrameAnimation {
                    running: root.state.opened && !page.entered
                    onTriggered: {
                        page.entered = true
                        // Raise the Dock after the fullscreen layer has mapped.
                        raiseDock.restart()
                    }
                }
                Timer { id: raiseDock; interval: 50; onTriggered: if (root.state.opened) root.state.raiseDock = true }
                Connections {
                    target: root.state
                    function onOpenedChanged() {
                        if (root.state.opened) {
                            page.selectedAddress = ""
                            pointer.previous = null
                            pointer.moved = false
                            page.nearTop = false
                            page.shownKey = ""
                            page.entered = false
                        } else {
                            page.entered = false
                            page.draggingWindow = false
                            page.dropKey = ""
                            page.reordering = ""
                        }
                    }
                }
                property bool draggingWindow: false
                property string reordering: ""
                property bool nearTop: false
                readonly property bool spread: draggingWindow || !!reordering || nearTop
                readonly property real reservedTop: Math.max(0, islandBottom - 32)
                property real band: reservedTop + 40 + (spread ? strip.tileHeight : 0)
                Behavior on band { NumberAnimation { duration: ShellMotion.duration(200); easing.type: Easing.OutCubic } }
                readonly property bool expanded: entered && root.state.opened
                opacity: expanded ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: root.state.transitionMs; easing.type: Easing.OutCubic } }

                // Frozen on dismissal, so the content does not collapse while fading out.
                property var desktops: []
                Binding on desktops { when: root.state.opened; value: root.state.desktops; restoreMode: Binding.RestoreNone }
                readonly property var monitors: GlassTracker.monitorSnapshots
                readonly property var monitor: monitors.find(item => item.name === root.state.output) ?? null
                readonly property string wallpaper: {
                    const path = WallpaperSettings.pictureFor(root.state.output, shown?.owner || shown?.key) || GlassWallpaper.stillPath
                    return WallpaperSettings.isVideo(path) || !path.startsWith("/") ? "" : path
                }
                function createDesktop(address) {
                    const key = root.state.addDesktop(address)
                    Qt.callLater(() => strip.reveal(key))
                }

                // The previewed workspace follows the pointer without switching to it.
                property string shownKey: ""
                readonly property var shown: desktops.find(desktop => desktop.key === shownKey)
                    ?? desktops.find(desktop => desktop.active) ?? null
                readonly property var windows: Model.spatial((shown?.windows ?? []).filter(c =>
                    (!root.state.filterClass || c.class === root.state.filterClass)
                    && (!root.state.filterAddresses.length || root.state.filterAddresses.includes(c.address))))
                readonly property bool previewing: !!shown && !shown.active
                property real progress: expanded ? 1 : 0
                Behavior on progress { NumberAnimation { duration: root.state.transitionMs; easing.type: Easing.OutCubic } }
                readonly property var dock: ShellConfig.options.dockAppearance
                readonly property real dockExtent: (dock.iconSize || 48) + 48
                readonly property real leftInset: dock.position === "left" ? dockExtent : 20
                readonly property real rightInset: dock.position === "right" ? dockExtent : 20
                readonly property real bottomInset: Math.max(dock.position === "bottom" ? dockExtent : 8, monitor?.reserved?.[3] ?? 0) + 12
                readonly property var arranged: Model.arrange(windows.map(c => c.size || [800,600]),
                    width - leftInset - rightInset, Math.max(1, height - band - bottomInset - 16), 18, 0)
                readonly property var rects: windows.map((client,i) => {
                    const owner = monitors.find(m => m.id === client.monitor) ?? monitor
                    const start = owner && client.at ? Model.miniature(client, owner, page.width, page.height)
                        : {x: 0, y: 0, width: 0, height: 0}
                    const end = arranged[i] || start
                    const t = previewing ? 1 : progress
                    return {x: start.x*(1-t) + (end.x+leftInset)*t, y: start.y*(1-t) + (end.y+band+16)*t,
                        width: start.width*(1-t) + end.width*t, height: start.height*(1-t) + end.height*t}
                })
                property string selectedAddress: ""
                // Track movement in the stationary page, not the animated cards.
                HoverHandler {
                    id: pointer
                    property var previous: null
                    property bool moved: false
                    onPointChanged: {
                        const pos = point.position
                        const last = previous
                        previous = Qt.point(pos.x, pos.y)
                        if (!page.expanded || !last || (last.x === pos.x && last.y === pos.y)) return
                        moved = true
                        page.nearTop = pos.y <= header.height + 8
                        // Selection is keyboard-only. Hover still previews desktop tiles.
                        page.selectedAddress = ""
                    }
                    onHoveredChanged: if (!hovered) {
                        previous = null
                        page.nearTop = false
                        page.selectedAddress = ""
                    }
                }
                readonly property int selectedIndex: windows.findIndex(client => client.address === selectedAddress)
                property string dropKey: ""
                // After a drop the pointer rests on that tile; keep the view where it
                // was so several windows can be moved in a row.
                property string quietKey: ""

                function preview(key) {
                    if (!root.state.opened || shown?.key === key) return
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
                    else root.state.selectDesktop(desktop)
                }
                // Scene position -> workspace under a dragged window; "new" is the extra slot.
                function tileAt(position) {
                    const local = addButton.mapFromItem(null, position.x, position.y)
                    if (addButton.enabled && addButton.contains(local)) return "new"
                    if (!strip.contains(strip.mapFromItem(null, position.x, position.y))) return ""
                    const point = strip.contentItem.mapFromItem(null, position.x, position.y)
                    const tile = tiles.childAt(point.x - tiles.x, point.y - tiles.y)
                    return tile?.dropKey ?? ""
                }
                function drop(address, position) {
                    if (!root.state.opened) return
                    const key = tileAt(position)
                    draggingWindow = false
                    dropKey = ""
                    quietKey = key
                    const target = desktops.find(d => d.key === key)
                    if (key !== "new" && (!target || target.full || key === shown?.key)) return
                    if (shown?.full) root.state.exitFull(address)
                    if (key === "new") createDesktop(address)
                    else root.state.moveWindow(address, target.target)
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


                // Build the preview in two layers. Glass can only sample the
                // selected desktop, never the active output or its own surface.
                Item {
                    id: tiledScene
                    anchors.fill: parent
                }
                Loader {
                    id: wallpaperLayer
                    parent: tiledScene
                    z: -1000000
                    objectName: "overview-preview-backdrop"
                    anchors.fill: parent
                    active: page.windows.length > 0 || page.previewing
                    visible: active
                    sourceComponent: Rectangle {
                        color: "#1c1c1e"
                        Image {
                            anchors.fill: parent
                            source: page.wallpaper ? "file://" + page.wallpaper : ""
                            sourceSize.width: Math.ceil(page.width)
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                        }
                        AnimatedBackdrop {
                            anchors.fill: parent
                            path: WallpaperSettings.itemFor(root.state.output, page.shown?.owner || page.shown?.key).videoPath ?? (GlassWallpaper.videoActive ? ShellConfig.options.wallpaper.videoPath : "")
                            visible: hasFrame
                        }
                    }
                }
                component PreviewBackdrop: Loader {
                    id: sampler
                    property Item scene
                    visible: false
                    sourceComponent: LiquidGlassBackdrop {
                        frozenSource: sampler.scene
                        screenSize: Qt.size(page.width, page.height)
                        blurRadius: Theme.glassValue(element, "blurRadius") * 2.5
                        captureWindows: false
                        showDesktopItems: false
                        showDesktopWidgets: false
                    }
                }
                PreviewBackdrop {
                    id: tiledGlass
                    active: !SettingsPreferences.accessibility.reduceTransparency && RenderingState.glassEnabled && page.windows.some(c => !c.floating && !c.fullscreen)
                    scene: wallpaperLayer
                }
                PreviewBackdrop {
                    id: floatingGlass
                    active: !SettingsPreferences.accessibility.reduceTransparency && RenderingState.glassEnabled && page.windows.some(c => c.floating && !c.fullscreen)
                    scene: tiledScene
                }
                MouseArea { anchors.fill: parent; onClicked: root.state.close() }

                Loader {
                    z: 1
                    width: header.width
                    height: header.height
                    clip: true
                    active: wallpaperLayer.active && !SettingsPreferences.accessibility.reduceTransparency
                    sourceComponent: MultiEffect {
                        source: ShaderEffectSource {
                            sourceItem: wallpaperLayer
                            sourceRect: Qt.rect(0, 0, page.width, header.height)
                            textureSize: Qt.size(Math.ceil(page.width / 3), Math.ceil(header.height / 3))
                            live: true
                        }
                        blurEnabled: true
                        blur: .85
                        blurMax: 32
                        autoPaddingEnabled: false
                        saturation: .18
                    }
                }
                Rectangle {
                    id: header
                    objectName: "overview-header"
                    z: 1
                    width: parent.width
                    height: page.band
                    color: SettingsPreferences.accessibility.reduceTransparency ? Theme.isLight ? "#e7ebf1" : "#272b34"
                        : Theme.isLight ? "#48e8f5ff" : "#56112339"
                    border.width: 1
                    border.color: "#26ffffff"
                    MouseArea { anchors.fill: parent; onClicked: root.state.close() }
                }
                Flickable {
                    id: strip
                    z: 2
                    readonly property real tileHeight: Math.max(52, Math.min(116, page.height * .092))
                    anchors { top: parent.top; left: parent.left; right: parent.right; topMargin: page.reservedTop; leftMargin: 84; rightMargin: 84 }
                    height: header.height - y
                    clip: true
                    transform: Translate {
                        y: page.expanded ? 0 : 16
                        Behavior on y { NumberAnimation { duration: root.state.transitionMs; easing.type: Easing.OutCubic } }
                    }
                    contentWidth: Math.max(width, tiles.width + 64)
                    contentHeight: height
                    flickableDirection: Flickable.HorizontalFlick
                    boundsBehavior: Flickable.StopAtBounds
                    interactive: contentWidth > width
                    function reveal(key) {
                        const tile = tiles.children.find(item => item.dropKey === (key || page.shown?.key))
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
                        y: 9
                        spacing: 18
                        move: Transition { NumberAnimation { properties: "x"; duration: ShellMotion.duration(260); easing.type: Easing.OutCubic } }
                        Behavior on x { NumberAnimation { duration: ShellMotion.duration(260); easing.type: Easing.OutCubic } }
                        Repeater {
                            model: ScriptModel { values: page.desktops.map(desktop => desktop.key) }
                            DesktopTile {
                                id: desktopTile
                                Component.onCompleted: if (page.entered && root.state.reserved.includes(desktop.id)) arrive.start()
                                transform: Translate { id: slideIn }
                                ParallelAnimation {
                                    id: arrive
                                    NumberAnimation {
                                        target: slideIn; property: "x"
                                        from: Math.max(0, addButton.x + addButton.width / 2 - strip.x
                                            + strip.contentX - tiles.x - desktopTile.x - desktopTile.width / 2)
                                        to: 0; duration: ShellMotion.duration(290); easing.type: Easing.OutCubic
                                    }
                                    NumberAnimation { target: desktopTile; property: "opacity"; from: 0; to: 1; duration: ShellMotion.duration(220) }
                                    NumberAnimation { target: desktopTile; property: "scale"; from: .65; to: 1; duration: ShellMotion.duration(290); easing.type: Easing.OutCubic }
                                }
                                required property string modelData
                                readonly property string dropKey: modelData
                                objectName: "overview-workspace-" + modelData
                                // Keeps its last value while the delegate is being removed.
                                desktop: page.desktops.find(item => item.key === modelData) ?? ({key: modelData, name: "", windows: [], active: false, gaming: false})
                                monitor: page.monitors.find(item => item.id === desktop.windows[0]?.monitor) ?? page.monitor
                                wallpaper: WallpaperSettings.pictureFor(root.state.output, desktop.owner || modelData) || GlassWallpaper.stillPath
                                tileHeight: Math.max(0, strip.height - 40)
                                expanded: page.spread
                                onSorting: pos => {
                                    page.reordering = modelData
                                    page.dropKey = page.tileAt(pos)
                                }
                                onSorted: pos => {
                                    if (page.reordering) root.state.reorder(modelData, page.tileAt(pos))
                                    page.reordering = ""
                                    page.dropKey = ""
                                }
                                previewed: page.shown?.key === modelData && !desktop.active
                                dropTarget: page.dropKey === modelData && page.shown?.key !== modelData
                                onHovered: if (pointer.moved && !page.draggingWindow && !page.reordering && !page.dropKey && page.quietKey !== modelData) page.preview(modelData)
                                onDeparted: if (page.quietKey === modelData) page.quietKey = ""
                                removable: !!desktop.full || !!Model.neighbor(page.desktops, modelData)
                                onRemoved: exitTile.start()
                                SequentialAnimation {
                                    id: exitTile
                                    ParallelAnimation {
                                        NumberAnimation { target: desktopTile; property: "opacity"; to: 0; duration: ShellMotion.duration(180) }
                                        NumberAnimation { target: desktopTile; property: "scale"; to: .68; duration: ShellMotion.duration(180) }
                                    }
                                    ScriptAction { script: root.state.removeDesktop(desktopTile.desktop) }
                                }
                                onActivated: page.show(desktop)
                            }
                        }
                    }
                }
                Rectangle {
                    id: addButton
                    z: 2
                    objectName: "overview-workspace-new"
                    anchors.right: parent.right
                    anchors.rightMargin: 20
                    y: Math.round((header.height - height) / 2)
                    enabled: root.state.canAdd
                    opacity: enabled ? 1 : .4
                    width: 34; height: 34; radius: 17
                    readonly property bool highlighted: addArea.containsMouse || page.dropKey === "new"
                    color: highlighted ? "#62ffffff" : "#24ffffff"
                    Behavior on color { ColorAnimation { duration: ShellMotion.duration(140) } }
                    border.color: "#86ffffff"
                    scale: addArea.pressed ? .92 : highlighted ? 1.06 : 1
                    Behavior on scale { NumberAnimation { duration: ShellMotion.duration(140); easing.type: Easing.OutCubic } }
                    Accessible.role: Accessible.Button
                    readonly property string caption: I18n.tr("New Workspace")
                    Accessible.name: caption
                    Accessible.onPressAction: page.createDesktop("")
                    GalleryPngIcon {
                        objectName: "overview-add-symbol"
                        anchors.centerIn: parent
                        iconName: "plus"
                        size: 19
                        foreground: Theme.isLight ? "#101923" : "#f5f8ff"
                    }
                    MouseArea {
                        id: addArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: page.createDesktop("")
                    }
                }

                Item {
                    id: stage
                    objectName: "overview-stage"
                    enabled: page.expanded
                    anchors.fill: parent
                    Repeater {
                        id: cards
                        model: ScriptModel { values: page.windows.map(client => client.address) }
                        WindowCard {
                            id: card
                            required property string modelData
                            readonly property int position: page.windows.findIndex(item => item.address === modelData)
                            objectName: "overview-window-" + modelData
                            address: modelData
                            client: page.windows[position] ?? null
                            readonly property var geometry: page.rects[position]
                            slot: geometry ? Qt.rect(geometry.x, geometry.y, geometry.width, geometry.height) : Qt.rect(0, 0, 0, 0)
                            previewing: true
                            tiledLayer: tiledScene
                            backdrop: client?.floating ? floatingGlass.item : tiledGlass.item
                            selected: page.selectedAddress === modelData
                            onActivated: root.state.showWindow(modelData)
                            onCloseRequested: root.state.closeWindow(modelData)
                            onDragMoved: position => { page.draggingWindow = true; page.dropKey = page.tileAt(position) }
                            onDragCanceled: { page.draggingWindow = false; page.dropKey = "" }
                            onDropped: position => page.drop(modelData, position)
                        }
                    }
                    Text {
                        anchors.centerIn: parent
                        visible: page.previewing && !page.windows.length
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
