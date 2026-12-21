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
    readonly property string colorMode: ShellConfig.options.topbar.workspaceColorMode
    property color ink: colorMode === "light" ? "#fafafa"
        : colorMode === "dark" ? "#17171a"
        : colorMode === "custom" ? ShellConfig.options.topbar.workspaceCustomColor
        : TopBarStyle.colorFor(output, "right")
    // Pick the higher contrast text color from the actual rendered foreground.
    function linear(c) { return c <= .04045 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4) }
    readonly property bool lightInk: .2126*linear(ink.r) + .7152*linear(ink.g) + .0722*linear(ink.b) > .179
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
                    readonly property color accent: root.ink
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
                                Qt.alpha(root.ink, root.numbered ? (button.hovered ? .29 : .16) : (button.hovered ? .75 : .49))
                            border.color: button.visualFocus ? Theme.accent : Qt.alpha(root.lightInk ? "black" : "white", .26)
                            border.width: button.visualFocus ? 2 : (root.colorMode !== "bar" && button.selected ? 1 : 0)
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
                            (root.lightInk ? "black" : "white")
                        style: !button.selected && root.colorMode !== "bar" ? Text.Outline : Text.Normal
                        styleColor: Qt.alpha(root.lightInk ? "black" : "white", .55)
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
