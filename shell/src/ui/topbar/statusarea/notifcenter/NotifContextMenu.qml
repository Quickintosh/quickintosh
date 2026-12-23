import qs as PadUI
import qs.services as PadServices
import QtQuick.Effects
import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.components.glass
import qs.components
import qs.services

Item {
    id: root

    property bool  visible_: false

    Connections {
        target: WorkspaceWatcher

        function onChanged() {
            root.close()
        }
    }
    property real  menuX: 0
    property real  menuY: 0
    property var   notification: null
    property var   stackItems: []
    property bool  isStack: false

    signal clearRequested()
    signal remindRequested(int minutes)
    signal optionsRequested()

    property bool _remindMode: false
    property real _remindMinutes: 15

    visible: root.visible_
    z: 9999

    function openAt(x, y) {
        root._remindMode = false
        root.menuX = x
        root.menuY = y
        root.visible_ = true
    }

    function close() {
        root.visible_ = false
        root._remindMode = false
    }

    MouseArea {
        anchors.fill: parent
        visible: root.visible_
        onClicked: padActivate()
function padActivate() { root.close() }

        onPressed: function(e) { e.accepted = true }
    }

    Rectangle {
        id: _menuBox

PadUI.ControllerScope {
        area: "notificationMenu"
        scope: _menuBox
        priority: 88
        active: root.visible_
        onDismissed: { root.close() }
        
    }
        x: Math.max(4, Math.min(root.menuX, root.parent ? root.parent.width - width - 4 : root.menuX))
        y: root.menuY
        width: 220
        height: _menuContent.implicitHeight + 16
        radius: 12
        color:MenuBarMetrics.menuFill;border.width:1;border.color:MenuBarMetrics.menuBorder
                        RectangularShadow { visible:!MenuBarMetrics.glassEnabled; anchors.fill:parent; z:-1; radius:parent.radius; blur:22; offset.y:6; color:'#59000000' }


        visible: root.visible_

        MouseArea {
            anchors.fill: parent
            onClicked: function(e) { e.accepted = true }
        }

        ColumnLayout {
            id: _menuContent
            anchors.left:  parent.left
            anchors.right: parent.right
            anchors.top:   parent.top
            anchors.margins: 8
            spacing: 2

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 34
                radius: 6
                color:  _clearMa.containsMouse ? MenuBarMetrics.menuHighlight : "transparent"
                visible: root.isStack

                Text {
                    anchors.left: parent.left
                    anchors.leftMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    text: I18n.tr("Effacer")
                    font.pixelSize: 13
                    font.family: "SF Pro Text"
                    color: Theme.ink(parent, false)
                    renderType: Text.NativeRendering
                }

                MouseArea {
                    id: _clearMa
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: padActivate()
function padActivate() {
                        root.clearRequested()
                        root.close()
                    }
                }
            }

            Item {
                visible: !root._remindMode && !root.isStack
                Layout.fillWidth: true
                Layout.preferredHeight: childrenRect.height

                ColumnLayout {
                    width: parent.width
                    spacing: 2

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 34
                        radius: 6
                        color:  _remindMa.containsMouse ? MenuBarMetrics.menuHighlight : "transparent"

                        Text {
                            anchors.left: parent.left
                            anchors.leftMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            text: I18n.tr("Rappeler plus tard")
                            font.pixelSize: 13
                            font.family: "SF Pro Text"
                            color: Theme.ink(parent, false)
                            renderType: Text.NativeRendering
                        }

                        MouseArea {
                            id: _remindMa
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: padActivate()
function padActivate() { root._remindMode = true }

                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 34
                        radius: 6
                        color:  _optMa.containsMouse ? MenuBarMetrics.menuHighlight : "transparent"

                        Text {
                            anchors.left: parent.left
                            anchors.leftMargin: 10
                            anchors.verticalCenter: parent.verticalCenter
                            text: I18n.tr("Options")
                            font.pixelSize: 13
                            font.family: "SF Pro Text"
                            color: Theme.ink(parent, false)
                            renderType: Text.NativeRendering
                        }

                        MouseArea {
                            id: _optMa
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: padActivate()
function padActivate() {
                                root.optionsRequested()
                                root.close()
                            }
                        }
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.margins: 6
                spacing: 8
                visible: root._remindMode

                Text {
                    Layout.fillWidth: true
                    text: I18n.tr("Rappeler dans ") + Math.round(root._remindMinutes) + " min"
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                    font.family: "SF Pro Text"
                    color: Theme.ink(parent, false)
                    renderType: Text.NativeRendering
                }

                Rectangle {
                    id: _sliderTrack
                    Layout.fillWidth: true
                    Layout.preferredHeight: 6
                    radius: 3
                    color: Qt.rgba(1, 1, 1, 0.18)

                    Rectangle {
                        height: parent.height
                        radius: 3
                        color: Theme.ink(parent, false)
                        width: parent.width * ((root._remindMinutes - 1) / 119)
                    }

                    MouseArea {
                        anchors.fill: parent
                        anchors.margins: -8
                        onPressed: function(mouse) {
                            var ratio = Math.max(0, Math.min(1, mouse.x / _sliderTrack.width))
                            root._remindMinutes = 1 + ratio * 119
                        }
                        onPositionChanged: function(mouse) {
                            if (!pressed) return
                            var ratio = Math.max(0, Math.min(1, mouse.x / _sliderTrack.width))
                            root._remindMinutes = 1 + ratio * 119
                        }
                    }
                }

                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 30
                    radius: 6
                    color:  _confirmMa.containsMouse ? Qt.rgba(1, 1, 1, 0.22) : Qt.rgba(1, 1, 1, 0.14)

                    Text {
                        anchors.centerIn: parent
                        text: I18n.tr("Confirmer")
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                        font.family: "SF Pro Text"
                        color: Theme.ink(parent, false)
                        renderType: Text.NativeRendering
                    }

                    MouseArea {
                        id: _confirmMa
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: padActivate()
function padActivate() {
                            root.remindRequested(Math.round(root._remindMinutes))
                            root.close()
                        }
                    }
                }
            }
        }
    }
}
