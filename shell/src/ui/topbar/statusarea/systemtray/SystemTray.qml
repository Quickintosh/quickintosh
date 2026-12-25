import qs.services as RenderPolicy
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.SystemTray as TrayService
import qs.components
import qs.services

RowLayout {
    id: root
    spacing: 8

    property var hostWindow: null
    property int maxVisibleItems: 3
    property bool expanded: false
    readonly property bool revealOnArrowOnly:ShellConfig.options.topbar.trayOnArrowOnly
    onRevealOnArrowOnlyChanged:expanded=false
    onHasOverflowChanged:if(!hasOverflow)expanded=false
    property real maxWidth: 200

    readonly property int iconSlotWidth: 30
    readonly property var allItems: TrayService.SystemTray.items.values.filter(item=>!/kde.?connect/i.test([item.id,item.title,item.iconName].join(' ')))
    readonly property bool hasOverflow: root.allItems.length>0 && (root.revealOnArrowOnly || root.allItems.length>root.maxVisibleItems)
    readonly property var visibleItems: root.hasOverflow ? [] : root.allItems
    readonly property int maxOverflowCount: Math.max(1, Math.floor(root.maxWidth / root.iconSlotWidth))
    readonly property var overflowItems: root.hasOverflow ? root.allItems.slice(0, root.maxOverflowCount) : []

    Repeater {
        // Keeps the icons that stay. A new list would build all of them again, for every title that changes.
        model: ScriptModel { values: root.visibleItems }
        delegate: SysTrayItem {
            required property var modelData
            item: modelData
            hostWindow: root.hostWindow
        }
    }

    Item {
        id: overflowClip
        clip: true
        visible: root.expanded || overflowClip.Layout.preferredWidth > 0
        Layout.alignment: Qt.AlignVCenter
        implicitHeight: overflowRow.implicitHeight
        Layout.preferredWidth: root.expanded ? Math.min(overflowRow.implicitWidth, root.maxWidth) : 0

        Behavior on Layout.preferredWidth {
            NumberAnimation {
                duration:RenderPolicy.ShellMotion.duration(220)
                easing.type: Easing.OutCubic
            }
        }

        RowLayout {
            id: overflowRow
            spacing: 8
            height: parent.height

            Repeater {
                model: ScriptModel { values: root.overflowItems }
                delegate: SysTrayItem {
                    required property var modelData
                    item: modelData
                    hostWindow: root.hostWindow
                }
            }
        }
    }

    Item {
        id: chevronBtn
        objectName:"system-tray-chevron"
        visible: root.hasOverflow
        width: 16
        height: 16
        Layout.alignment: Qt.AlignVCenter

        CFVI {
            anchors.centerIn: parent
            icon: "chevron-left.svg"
            color:TopBarStyle.colorFor(root.hostWindow?.screen || QsWindow.window?.screen,"right")
            size: 14
            objectName:"system-tray-direction"
            rotation: root.expanded ? 180 : 0


        }

        MouseArea {
            anchors.fill: parent
            anchors.margins: -4
            cursorShape: Qt.PointingHandCursor
            onClicked: root.expanded = !root.expanded
        }
    }
}
