import QtQuick
import QtQuick.Effects
import Quickshell.Widgets
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.services
import qs.tahoedock as Dock

Scope {
    id: manager
    readonly property var state: StageManagerState
    Binding { target: manager.state; property: "overview"; value: WorkspaceOverviewState.opened }
    GlobalShortcut {
        appid: "quickintosh"
        name: "stage-manager"
        description: "Stage Manager"
        onPressed: if (!SettingsPreferences.locked) manager.state.prefs.enabled = !manager.state.prefs.enabled
    }
    GlobalShortcut {
        appid: "quickintosh"
        name: "mission-control"
        description: "Mission Control"
        onPressed: WorkspaceOverviewState.toggle()
    }
    IpcHandler {
        target: "stageManager"
        function enable(): void { manager.state.prefs.enabled = true }
        function disable(): void { manager.state.prefs.enabled = false }
        function toggle(): void { manager.state.prefs.enabled = !manager.state.prefs.enabled }
        function status(): string { return manager.state.enabled ? "enabled" : "disabled" }
    }
    // Keep a bounded, memory-only last frame for clients whose compositor stops
    // supplying frames after they have moved to a special workspace.
    property var frames: ({})
    function remember(addr, frame) {
        if (!state.enabled || SettingsPreferences.locked || !frame || !state.clients.some(c => c.address === addr)) return
        const copy = Object.assign({}, frames)
        delete copy[addr]
        copy[addr] = frame
        const keys = Object.keys(copy)
        if (keys.length > 40) delete copy[keys[0]]
        frames = copy
    }
    Connections {
        target: manager.state
        function onClientsChanged() {
            const copy = Object.assign({}, manager.frames)
            for (const addr in copy) if (!manager.state.clients.some(c => c.address === addr)) delete copy[addr]
            manager.frames = copy
        }
        function onEnabledChanged() { if (!manager.state.enabled) manager.frames = ({}) }
    }
    Connections {
        target: SettingsPreferences
        function onLockedChanged() { if (SettingsPreferences.locked) manager.frames = ({}) }
    }
    Loader {
        active: manager.state.enabled && !manager.state.overview && !SettingsPreferences.locked
        sourceComponent: PanelWindow {
            implicitWidth: 1; implicitHeight: 1
            color: "transparent"
            mask: Region {}
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "quickintosh:stage-frame-cache"
            Repeater {
                model: ScriptModel { values: manager.state.clients.filter(c => c.workspace?.id > 0 && c.mapped && !c.hidden && !c.pinned && !c.fullscreen && c.focusHistoryID >= 0).sort((a,b) => a.focusHistoryID - b.focusHistoryID).slice(0,8).map(c => c.address) }
                WindowPreview {
                    id: warm
                    required property string modelData
                    address: modelData
                    x: -512; y: -512; width: 244; height: 176
                    onCapturedChanged: if (captured) {
                        const addr = address
                        grabToImage(result => manager.remember(addr, result))
                    }
                }
            }
        }
    }
    Variants {
        model: manager.state.enabled && !manager.state.overview && !SettingsPreferences.locked ? Quickshell.screens : []
        delegate: PanelWindow {
            id: rail
            required property var modelData
            screen: modelData
            readonly property var monitor: Hyprland.monitors.values.find(m => m.name === modelData.name)
            readonly property int space: monitor?.activeWorkspace?.id ?? 0
            readonly property var groups: manager.state.groups(space)
            readonly property var parked: groups.filter(r => !r.active)
            readonly property var front: groups.find(r => r.active)
            readonly property bool covered: !!front?.windows.some(c => c.fullscreen || c.at[0] < screen.x + 144)
            readonly property bool expanded: hover.hovered || (manager.state.prefs.recents && !covered)
            readonly property var members: (front?.windows.length ?? 0) > 1 ? front.windows : []
            anchors.left: true
            implicitWidth: 156
            implicitHeight: Math.max(1, Math.min(screen.height - 140, list.contentHeight + 32 + (members.length ? 52 : 0)))
            visible: space > 0 && (parked.length > 0 || (front?.windows.length ?? 0) > 1) && !front?.windows.some(c => c.fullscreen)
            color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "quickintosh:stage-manager"
            WlrLayershell.layer: WlrLayer.Top
            mask: Region { width: rail.expanded ? 156 : 8; height: rail.height }
            Item { anchors.fill: parent
                HoverHandler { id: hover }
                // Drag a member of the current group back to the left edge.
                ListView {
                    orientation: ListView.Horizontal
                    x: list.x + 8
                    width: 140; height: 44; y: list.y + list.height + 4
                    visible: rail.members.length > 0
                    clip: true
                    model: rail.members
                    delegate: Item {
                        required property var modelData
                        width: 46; height: 42
                        WindowPreview {
                            anchors.centerIn: parent
                            width: 40; height: 32
                            address: parent.modelData.address
                            appId: parent.modelData.class
                        }
                        TapHandler { onTapped: manager.state.detach(parent.modelData) }
                        DragHandler {
                            target: null
                            yAxis.enabled: false
                            onActiveChanged: if (!active && persistentTranslation.x < -18) manager.state.detach(parent.modelData)
                        }
                    }
                }
                ListView {
                    id: list
                    y: 16
                    width: 156
                    height: Math.max(0, rail.height - 32 - (rail.members.length ? 52 : 0))
                    x: rail.expanded ? 0 : -156
                    Behavior on x { NumberAnimation { duration: ShellMotion.duration(180); easing.type: Easing.OutCubic } }
                    boundsBehavior: Flickable.StopAtBounds
                    model: ScriptModel { values: rail.parked.map(r => r.key) }
                    add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: ShellMotion.duration(180) } }
                    displaced: Transition { NumberAnimation { property: "y"; duration: ShellMotion.duration(190) } }
                    delegate: Item {
                        id: card
                        required property string modelData
                        readonly property var row: rail.parked.find(r => r.key === modelData)
                        readonly property var client: row?.windows[0]
                        width: 156
                        height: 116
                        Accessible.role: Accessible.Button
                        Accessible.name: client?.title || client?.class || ""
                        Accessible.onPressAction: manager.state.activate(rail.space, row, false)
                        Item {
                            id: tile
                            x: 14 + Math.min(22, Math.max(0, drag.activeTranslation.x / 4))
                            y: 8
                            width: 122
                            height: 92
                            scale: pointer.hovered ? 1.07 : 1
                            Behavior on scale { NumberAnimation { duration: ShellMotion.duration(130) } }
                            transform: Rotation {
                                origin.x: 61; origin.y: 46
                                axis.y: 1; axis.z: 0
                                angle: pointer.hovered ? 0 : 26
                                Behavior on angle { NumberAnimation { duration: ShellMotion.duration(160) } }
                            }
                            Repeater {
                                model: Math.min(3,card.row?.windows.length ?? 0)
                                ClippingRectangle {
                                    required property int index
                                    readonly property var win: card.row?.windows[index]
                                    readonly property real ratio: (win?.size[0] || 4) / (win?.size[1] || 3)
                                    width: Math.min(118, 86 * ratio)
                                    height: width / ratio
                                    x: (122-width)/2 + index*5
                                    y: (92-height)/2 - index*4
                                    z: -index
                                    radius: 6
                                    color: "transparent"
                                    layer.enabled: rail.expanded
                                    layer.effect: MultiEffect { shadowEnabled: true; shadowBlur: .45; shadowVerticalOffset: 3; shadowOpacity: .48 }
                                    WindowPreview {
                                        anchors.fill: parent
                                        address: parent.win?.address ?? ""
                                        appId: parent.win?.class ?? ""
                                        live: rail.expanded && pointer.hovered
                                        property var cached: manager.frames[address] ?? null
                                        Image {
                                            anchors.fill: parent
                                            visible: !parent.captured && !!parent.cached
                                            source: visible ? parent.cached.url : ""
                                            fillMode: Image.PreserveAspectFit
                                            mipmap: true
                                        }
                                    }
                                }
                            }
                        }
                        Image {
                            x: 10; y: 76; width: 32; height: 32
                            source: Dock.DockIcons.forAppId(card.client?.class || "") || IconResolver.generic()
                            mipmap: true; fillMode: Image.PreserveAspectFit
                        }
                        HoverHandler { id: pointer; cursorShape: Qt.PointingHandCursor }
                        TapHandler {
                            onTapped: manager.state.activate(rail.space,card.row,false)
                        }
                        DragHandler {
                            id: drag
                            target: null
                            yAxis.enabled: false
                            onGrabChanged: (transition,point) => { if (transition === PointerDevice.GrabExclusive) persistentTranslation = Qt.vector2d(0,0) }
                            onActiveChanged: if (!active && persistentTranslation.x > 55) manager.state.activate(rail.space,card.row,true)
                        }
                    }
                }
            }
        }
    }
}
