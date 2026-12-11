import QtQuick
import QtQuick.Window
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Hyprland
import qs.services
import qs.components.glass
import "WorkspacePolicy.js" as Policy

Item {
    id: root
    objectName: 'island-workspace-indicators'
    property var output: null
    property bool compact: true
    property real maximumWidth: 280
    property real displayProgress: compact ? 1 : 0
    property bool inventoryHeld: false
    function syncInventory() {
        if (inventoryHeld === compact) return
        inventoryHeld = compact
        GlassTracker.inventoryUsers = Math.max(0, GlassTracker.inventoryUsers + (inventoryHeld ? 1 : -1))
    }
    onCompactChanged: syncInventory()
    Component.onCompleted: { syncInventory(); syncEntries() }
    Component.onDestruction: if (inventoryHeld) GlassTracker.inventoryUsers = Math.max(0, GlassTracker.inventoryUsers - 1)
    property var workspaceHints: ({})
    function consumeWorkspaceEvent(name, data, focusedOutput) {
        workspaceHints = Policy.workspaceEvent(workspaceHints, name, data, focusedOutput)
    }
    Connections {
        target: Hyprland
        function onRawEvent(event) {
            root.consumeWorkspaceEvent(event.name, event.data, Hyprland.focusedMonitor?.name)
        }
    }
    readonly property var current: workspaceHints[output?.name || Hyprland.focusedMonitor?.name]
        || GlassTracker.monitorSnapshots.find(monitor => monitor.name === output?.name)?.activeWorkspace
        || Hyprland.monitorFor(output)?.activeWorkspace || Hyprland.focusedWorkspace
    readonly property var workspaces: Policy.occupied(GlassTracker.clientsSnapshot)
    readonly property var entries: Policy.model(workspaces, current)
    implicitWidth: Math.min(entries.length * 18, maximumWidth)
    implicitHeight: 28
    opacity: displayProgress
    visible: displayProgress > .005
    enabled: compact && displayProgress > .95
    Behavior on displayProgress { NumberAnimation { duration: ShellMotion.duration(180); easing.type: Easing.InOutCubic } }
    function activate(entry) {
        Hyprland.dispatch(Hyprland.usingLua ? 'hl.dsp.focus({workspace=' + JSON.stringify(entry.target) + '})' : 'workspace ' + entry.target)
    }
    function revealCurrent() {
        const index = entries.findIndex(entry => entry.active)
        if (index < 0) return
        const left = index * 18
        viewport.contentX = Math.max(0, Math.min(viewport.contentWidth - viewport.width, Math.min(left, Math.max(viewport.contentX, left + 18 - viewport.width))))
    }
    // Keep delegates keyed by real workspace: selecting another dot animates
    // only its size instead of recreating the whole strip on each refresh.
    ListModel { id: orderedWorkspaces; dynamicRoles: true }
    function syncEntries() {
        for (let i = 0; i < entries.length; i++) {
            let found = -1
            for (let j = i; j < orderedWorkspaces.count; j++) {
                if (orderedWorkspaces.get(j).entry.key === entries[i].key) { found = j; break }
            }
            if (found < 0) orderedWorkspaces.insert(i, {entry: entries[i]})
            else {
                if (found !== i) orderedWorkspaces.move(found, i, 1)
                orderedWorkspaces.set(i, {entry: entries[i]})
            }
        }
        while (orderedWorkspaces.count > entries.length) orderedWorkspaces.remove(orderedWorkspaces.count - 1)
        Qt.callLater(revealCurrent)
    }
    onEntriesChanged: Qt.callLater(syncEntries)
    onWidthChanged: Qt.callLater(revealCurrent)
    Flickable {
        id: viewport
        anchors.fill: parent
        contentWidth: buttons.width
        contentHeight: height
        flickableDirection: Flickable.HorizontalFlick
        boundsBehavior: Flickable.StopAtBounds
        clip: true
        Row {
            id: buttons
            height: viewport.height
            Repeater {
                model: orderedWorkspaces
                AbstractButton {
                    id: button
                    required property var entry
                    readonly property var modelData: entry
                    objectName: 'workspace-' + modelData.key
                    width: 18; height: buttons.height
                    hoverEnabled: true
                    activeFocusOnTab: true
                    Accessible.name: modelData.gaming ? I18n.tr('Gaming workspace') : I18n.tr('Workspace %1').arg(modelData.name)
                    Accessible.selected: modelData.active
                    readonly property var workspaceTip: numberTooltip
                    WorkspaceTooltip {
                        id: numberTooltip
                        parent: button
                        requested: button.hovered && root.enabled
                        text: button.modelData.gaming ? I18n.tr('Gaming workspace') : button.modelData.name
                    }
                    contentItem: Item {
                        Image {
                            objectName: 'workspace-dot-png'
                            anchors.centerIn: parent
                            // Match the privacy dot: 5px center + 1px black rim per side.
                            width: button.modelData.active ? 8 : 7
                            height: width
                            source: Qt.resolvedUrl('workspace-indicators/' + (button.modelData.gaming ? 'gaming' : 'normal') + '.png')
                            sourceSize: Qt.size(Math.ceil(48 * Screen.devicePixelRatio), Math.ceil(48 * Screen.devicePixelRatio))
                            smooth: true; mipmap: true
                            Behavior on width { NumberAnimation { duration: ShellMotion.duration(150); easing.type: Easing.OutCubic } }
                        }
                    }
                    background: Rectangle {
                        anchors.centerIn: parent
                        width: 16; height: 16; radius: 8
                        color: 'transparent'
                        border.width: button.visualFocus ? 1 : 0
                        border.color: Theme.accent
                    }
                    onClicked: root.activate(modelData)
                }
            }
        }
        WheelHandler {
            target: null
            onWheel: event => {
                const delta = event.pixelDelta.x || event.pixelDelta.y || (event.angleDelta.x || event.angleDelta.y) / 120 * 18
                viewport.contentX = Math.max(0, Math.min(viewport.contentWidth - viewport.width, viewport.contentX - delta))
                event.accepted = true
            }
        }
    }
}
