import QtQuick
import QtQuick.Controls
import qs.services

ScrollBar {
    id: root
    property string thumbObjectName: 'gallery-scroll-thumb'
    width: 12; implicitWidth: 12; padding: 0
    orientation: Qt.Vertical
    hoverEnabled: true; policy: ScrollBar.AsNeeded; minimumSize: .08
    contentItem: Item {
        implicitWidth: 12
        Rectangle {
            objectName: root.thumbObjectName
            anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
            width: root.hovered || root.pressed ? 8 : 5
            height: parent.height; radius: width / 2; antialiasing: true
            color: Theme.ink(parent, true)
            opacity: root.active || root.hovered || root.pressed ? .55 : 0
            Behavior on width { NumberAnimation { duration: ShellMotion.effects(.6) } }
            Behavior on opacity { NumberAnimation { duration: ShellMotion.effects(.6) } }
        }
    }
}
