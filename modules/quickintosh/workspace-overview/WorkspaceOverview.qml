import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.components
import qs.components.glass
import qs.services
import qs.rosa.services as Rosa
import qs.startup as Startup
import "OverviewModel.js" as Model

// Every workspace in a strip, over the actual desktop. Only inactive workspaces need a preview.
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
            WlrLayershell.layer: WlrLayer.Top
            WlrLayershell.keyboardFocus: root.state.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

            // A separate, input-transparent edge surface lets Hyprland reflow
            // tiled clients while the full-output interaction layer stays fixed.
            PanelWindow {
                id: inset
                screen: win.screen
                anchors { top: true; left: true; right: true }
                implicitHeight: 1
                color: "transparent"
                mask: Region {}
                WlrLayershell.namespace: "quickintosh:overview-inset"
                WlrLayershell.layer: WlrLayer.Top
                exclusiveZone: root.state.opened ? Math.max(0, Math.ceil(header.height) - root.state.menuBarZone) : 0
                onExclusiveZoneChanged: refreshBounds.restart()
            }
            Timer {
                id: refreshBounds
                interval: 90
                onTriggered: if (root.state.opened) {
                    GlassTracker.refreshMonitorSnapshot()
                    GlassTracker.clientsUpdated = 0
                    GlassTracker.captureSnapshot()
                }
            }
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
                // No capture or snapshot barrier: the active desktop is already on screen.
                FrameAnimation {
                    running: root.state.opened && !page.entered
                    onTriggered: page.entered = true
                }
                Connections {
                    target: root.state
                    function onOpenedChanged() {
                        if (root.state.opened) {
                            page.selectedAddress = ""
                            pointer.previous = null
                            pointer.moved = false
                            page.shownKey = ""
                            fitTimer.restart()
                        } else page.restoreFloating()
                    }
                }
                property var originals: ({})
                function place(client, x, y, width, height) {
                    const selector = Model.selector(client.address)
                    if (!selector) return
                    const window = JSON.stringify(selector)
                    if (width !== client.size[0] || height !== client.size[1])
                        root.state.dispatch('hl.dsp.window.resize({x=' + width + ',y=' + height + ',window=' + window + '})',
                            'resizewindowpixel exact ' + width + ' ' + height + ',' + selector)
                    root.state.dispatch('hl.dsp.window.move({x=' + x + ',y=' + y + ',window=' + window + '})',
                        'movewindowpixel exact ' + x + ' ' + y + ',' + selector)
                }
                function fitFloating() {
                    if (!root.state.opened || !monitor || !entered) return
                    const top = monitor.y + Math.ceil(header.height + height * .045)
                    const bottom = monitor.y + height - (monitor.reserved?.[3] ?? 0) - 14
                    if (bottom <= top) return
                    for (const c of desktops.find(d => d.active)?.windows ?? []) {
                        if (!c.floating || c.fullscreen || c.monitor !== monitor.id || !c.at || !c.size) continue
                        const original = originals[c.address] ?? c
                        const scale = Math.min(1, (bottom - top) / original.size[1])
                        const w = Math.max(1, Math.round(original.size[0] * scale))
                        const h = Math.max(1, Math.round(original.size[1] * scale))
                        const x = Math.round(original.at[0] + (original.size[0] - w) / 2)
                        const y = Math.max(top, Math.min(original.at[1], bottom - h))
                        if (y === c.at[1] && h === c.size[1]) continue
                        originals[c.address] = original
                        place(c, x, y, w, h)
                    }
                }
                function restoreFloating() {
                    for (const c of GlassTracker.clientsSnapshot) {
                        const original = originals[c.address]
                        if (original && c.floating && c.monitor === original.monitor)
                            place(c, original.at[0], original.at[1], original.size[0], original.size[1])
                    }
                    originals = ({})
                }
                Timer { id: fitTimer; interval: 140; onTriggered: page.fitFloating() }
                onMonitorChanged: fitTimer.restart()
                onEnteredChanged: fitTimer.restart()
                onWindowsChanged: if (entered && !previewing && !Object.keys(originals).length) fitTimer.restart()
                readonly property bool expanded: entered && root.state.opened
                opacity: expanded ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: root.state.transitionMs; easing.type: Easing.OutCubic } }

                // Frozen on dismissal, so the content does not collapse while fading out.
                property var desktops: []
                Binding on desktops { when: root.state.opened; value: root.state.desktops; restoreMode: Binding.RestoreNone }
                readonly property var monitors: GlassTracker.monitorSnapshots
                readonly property var monitor: monitors.find(item => item.name === root.state.output) ?? null
                readonly property string wallpaper: {
                    const path = WallpaperSettings.pictureFor(root.state.output, shown?.key) || GlassWallpaper.stillPath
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
                readonly property var windows: Model.spatial(shown?.windows ?? [])
                readonly property bool previewing: !!shown && !shown.active
                readonly property var rects: windows.map(client => {
                    const owner = monitors.find(m => m.id === client.monitor) ?? monitor
                    return owner && client.at ? Model.miniature(client, owner, page.width, page.height)
                        : {x: 0, y: 0, width: 0, height: 0}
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
                        // Selection is keyboard-only. Hover still previews desktop tiles.
                        page.selectedAddress = ""
                    }
                    onHoveredChanged: if (!hovered) {
                        previous = null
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
                    else root.state.showWorkspace(desktop.target)
                }
                // Scene position -> workspace under a dragged window; "new" is the extra slot.
                function tileAt(position) {
                    const local = addButton.mapFromItem(null, position.x, position.y)
                    if (addButton.contains(local)) return "new"
                    if (!strip.contains(strip.mapFromItem(null, position.x, position.y))) return ""
                    const point = strip.contentItem.mapFromItem(null, position.x, position.y)
                    const tile = tiles.childAt(point.x - tiles.x, point.y - tiles.y)
                    return tile?.dropKey ?? ""
                }
                function drop(address, position) {
                    const key = tileAt(position)
                    dropKey = ""
                    quietKey = key
                    if (key === "new") createDesktop(address)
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

                // Never cover the current output with a still or a copy of its windows.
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
                    active: page.previewing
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
                            path: WallpaperSettings.itemFor(root.state.output, page.shown?.key).videoPath ?? (GlassWallpaper.videoActive ? ShellConfig.options.wallpaper.videoPath : "")
                            visible: hasFrame
                        }
                    }
                }
                // Cards can outlive the source texture during a workspace change.
                // Keep their full-screen sampling interface alive until page teardown.
                component PreviewBackdrop: Loader {
                    id: sampler
                    property Item scene
                    visible: false
                    readonly property string element: ""
                    readonly property size screenSize: Qt.size(page.width, page.height)
                    readonly property point windowPosition: Qt.point(0, 0)
                    readonly property bool ready: !!item?.captureSettled
                    readonly property bool captureSettled: ready
                    readonly property bool instantReveal: true
                    readonly property bool captureWindows: false
                    readonly property Item blurSource: item?.blurSource ?? null
                    // The region is always the whole preview, independent of its cards.
                    function registerQuad(quad) {}
                    function unregisterQuad(quad) {}
                    function invalidateRegion() {}
                    sourceComponent: LiquidGlassBackdrop {
                        frozenSource: sampler.scene
                        screenSize: sampler.screenSize
                        blurRadius: Theme.glassValue(element, "blurRadius") * 2.5
                        captureWindows: false
                        showDesktopItems: false
                        showDesktopWidgets: false
                    }
                }
                PreviewBackdrop {
                    id: tiledGlass
                    active: page.previewing && RenderingState.glassEnabled && page.windows.some(c => !c.floating && !c.fullscreen)
                    scene: wallpaperLayer
                }
                PreviewBackdrop {
                    id: floatingGlass
                    active: page.previewing && RenderingState.glassEnabled && page.windows.some(c => c.floating && !c.fullscreen)
                    scene: tiledScene
                }
                MouseArea { anchors.fill: parent; onClicked: root.state.close() }

                Rectangle {
                    id: header
                    onHeightChanged: fitTimer.restart()
                    objectName: "overview-header"
                    z: 1
                    width: parent.width
                    height: strip.y + strip.height + 6
                    color: "#50132132"
                    MouseArea { anchors.fill: parent; onClicked: root.state.close() }
                }
                Flickable {
                    id: strip
                    z: 2
                    readonly property real tileHeight: Math.max(52, Math.min(116, page.height * .078))
                    anchors { top: parent.top; left: parent.left; right: parent.right; topMargin: Math.ceil(page.islandBottom) + 6; leftMargin: 84; rightMargin: 84 }
                    height: tileHeight + 32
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
                        y: 6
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
                                wallpaper: WallpaperSettings.pictureFor(root.state.output, modelData) || GlassWallpaper.stillPath
                                tileHeight: strip.tileHeight
                                previewed: page.shown?.key === modelData && !desktop.active
                                dropTarget: page.dropKey === modelData && page.shown?.key !== modelData
                                onHovered: if (pointer.moved && !page.dropKey && page.quietKey !== modelData) page.preview(modelData)
                                onDeparted: if (page.quietKey === modelData) page.quietKey = ""
                                removable: page.desktops.length > 1 && desktop.id > 0 && !desktop.gaming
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
                    y: Math.round((strip.y + strip.height + 6 - height) / 2)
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
                            previewing: page.previewing
                            tiledLayer: tiledScene
                            backdrop: !RenderingState.glassEnabled ? null : client?.floating ? floatingGlass : tiledGlass
                            selected: page.selectedAddress === modelData
                            onActivated: root.state.showWindow(modelData)
                            onCloseRequested: root.state.closeWindow(modelData)
                            onDragMoved: position => page.dropKey = page.tileAt(position)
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
