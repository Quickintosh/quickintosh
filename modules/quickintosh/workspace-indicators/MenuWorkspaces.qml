import QtQuick
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Hyprland
import qs.services
import qs.components.glass
import "WorkspacePolicy.js" as Policy

Item {
    id: root
    objectName: "menu-workspaces"
    property var output
    property bool numbered: true
    property bool preview: false
    property int previewIndex: 1
    property color ink: preview ? Theme.textPrimary : TopBarStyle.colorFor(output, "right")
    readonly property var current: preview ? null : (WorkspaceOverviewState.currentOn(output?.name)
        || GlassTracker.monitorSnapshots.find(m => m.name === output?.name)?.activeWorkspace
        || Hyprland.monitorFor(output)?.activeWorkspace)
    readonly property var entries: preview
        ? [1, 2, 3, 4].map((id, i) => ({key: String(id), id, name:String(id), active:i === previewIndex}))
        : Policy.forOutput(Hyprland.workspaces.values, current, output?.name,
                           WorkspaceOverviewState.reserved, WorkspaceOverviewState.order)
    readonly property int speed: ShellMotion.duration(205)
    implicitHeight: 30
    implicitWidth: buttons.width
    property string pendingKey: ""
    property real accumulated: 0
    Timer { id: resetWheel; interval: 220; onTriggered: { root.pendingKey = ""; root.accumulated = 0 } }

    function select(entry) {
        if (!enabled || !entry) return
        if (preview) { previewIndex = entry.id - 1; return }
        pendingKey = entry.key
        resetWheel.restart()
        Hyprland.dispatch(Hyprland.usingLua
            ? 'hl.dsp.focus({workspace=' + JSON.stringify(entry.target) + '})'
            : 'workspace ' + entry.target)
    }
    // Key delegates by identity so a change in selection never restarts the strip.
    ListModel { id: slotsModel; dynamicRoles: true }
    function updateRows() {
        for (let i = 0; i < entries.length; ++i) {
            const row = entries[i]
            let j = i
            while (j < slotsModel.count && slotsModel.get(j).entry.key !== row.key) ++j
            if (j === slotsModel.count) slotsModel.insert(i, {entry:row})
            else {
                if (j !== i) slotsModel.move(j, i, 1)
                slotsModel.set(i, {entry:row})
            }
        }
        while (slotsModel.count > entries.length) slotsModel.remove(slotsModel.count - 1)
        Qt.callLater(reveal)
    }
    onEntriesChanged: Qt.callLater(updateRows)
    Component.onCompleted: updateRows()
    onWidthChanged: Qt.callLater(reveal)
    function reveal() {
        const currentItem = items.itemAt(entries.findIndex(e => e.active))
        if (!currentItem || !width) return
        const max = Math.max(0, buttons.width - width)
        viewport.contentX = Math.min(max, Math.max(0, Math.min(currentItem.x,
            Math.max(viewport.contentX, currentItem.x + currentItem.width - width))))
    }

    Flickable {
        id: viewport
        anchors.fill: parent
        contentWidth: buttons.width
        contentHeight: height
        interactive: false
        clip: true
        Row {
            id: buttons
            height: viewport.height
            onWidthChanged: Qt.callLater(root.reveal)
            Repeater {
                id: items
                model: slotsModel
                AbstractButton {
                    id: button
                    required property var entry
                    objectName: "menu-workspace-" + entry.key
                    readonly property string title: entry.gaming ? I18n.tr("Gaming workspace") :
                        entry.id > 0 ? String(entry.id) : entry.name
                    readonly property bool selected: !!entry.active
                    readonly property real thickness: root.numbered ? 18 : 10
                    readonly property color accent: entry.gaming ? "#ffbd37" : Theme.accent
                    width: Math.max(root.numbered ? caption.implicitWidth + 13 : 0,
                                    thickness * (selected ? 2.2 : 1.24)) + 4
                    height: buttons.height
                    hoverEnabled: true
                    Accessible.name: entry.gaming ? title : I18n.tr("Workspace %1").arg(title)
                    Accessible.selected: selected
                    Behavior on width { NumberAnimation { duration: root.speed; easing.type: Easing.OutCubic } }
                    onClicked: { pulse.restart(); root.select(entry) }
                    SequentialAnimation {
                        id: pulse
                        NumberAnimation { target: button; property: "scale"; to: 0.89; duration: ShellMotion.duration(55) }
                        NumberAnimation { target: button; property: "scale"; to: 1; duration: ShellMotion.duration(205); easing.type: Easing.OutBack }
                    }
                    WorkspaceTooltip {
                        parent: button
                        requested: button.hovered && root.enabled && root.visible &&
                                   (!root.numbered || button.entry.gaming || !(button.entry.id > 0))
                        text: button.title
                    }
                    background: Item {
                        Rectangle {
                            anchors.centerIn: parent
                            width: Math.max(0, parent.width - 4)
                            height: button.thickness
                            radius: height * 0.42
                            color: button.selected ? button.accent :
                                Qt.alpha(root.ink, button.hovered ? 0.44 : root.numbered ? 0.17 : 0.54)
                            border.color: Qt.alpha(root.ink, 0.7)
                            border.width: button.visualFocus ? 1 : 0
                            Behavior on color { ColorAnimation { duration: ShellMotion.duration(145) } }
                            Behavior on height { NumberAnimation { duration: root.speed; easing.type: Easing.OutCubic } }
                        }
                    }
                    contentItem: Text {
                        id: caption
                        text: button.entry.id > 0 ? button.title : button.title.slice(0, 1).toUpperCase()
                        font.family: "SF Pro Text"
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        opacity: root.numbered ? 1 : 0
                        color: !button.selected ? root.ink :
                            (button.accent.r*.299 + button.accent.g*.587 + button.accent.b*.114 > .6 ? "#101013" : "white")
                        Behavior on opacity { NumberAnimation { duration: ShellMotion.duration(100) } }
                    }
                }
            }
        }
        WheelHandler {
            target: null
            acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
            onWheel: event => {
                event.accepted = true
                const pixels = event.pixelDelta.y || event.pixelDelta.x
                root.accumulated += pixels ? pixels / 36 : (event.angleDelta.y || event.angleDelta.x) / 120
                resetWheel.restart()
                const steps = Math.trunc(root.accumulated)
                if (steps) {
                    root.accumulated -= steps
                    root.select(Policy.step(root.entries, root.pendingKey, -steps))
                }
            }
        }
    }
}
