import qs.services as RenderPolicy
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Services.Notifications
import qs.components.glass
import qs.components
import qs.services
import qs.ui.topbar.statusarea.notifcenter
import qs.ui.widgets

Scope {
    id: root

    property bool opened: false
    property bool warmed: false
    Timer { interval: 2200; running: true; onTriggered: root.warmed = true }
    property var  notifServer: null
    signal closing()

    onOpenedChanged: NotifService.centerOpened = root.opened
    Connections{target:NotifService;function onNotificationActivated(){if(root.opened)root.closing()}}

    readonly property var displayScreen:Quickshell.screens.find(s=>s.name===Hyprland.focusedMonitor?.name) || Quickshell.screens[0]
    readonly property int panelWidth:   Math.min(344,(root.displayScreen?.width || 1920)-32)
    readonly property int panelMarginR: 16
    readonly property int topOffset:    48

    Presence {
        id: presence
        wanted: root.opened
        exitDuration: ShellMotion.exit(.6)
    }

    Loader {
        active: root.warmed || presence.present
        asynchronous: !root.opened
        sourceComponent: Component {
            PanelWindow {
                id: ncWin
                visible: presence.present

                screen:root.displayScreen

                WlrLayershell.namespace:     "quickshell:notifcenter"
                WlrLayershell.keyboardFocus: root.opened ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
                WlrLayershell.layer:         WlrLayer.Overlay
                color:         "transparent"
                exclusiveZone: -1
                anchors { top: true; right: true; bottom: true; left: true }

                mask: !root.opened ? emptyMask : WidgetState.galleryZone === "notifCenter" ? galleryMask : null
                Region { id: emptyMask }

                Region {
                    id: galleryMask
                    item: panel
                }

                MouseArea {
                    anchors.fill: parent
                    onClicked: root.closing()
                }

                Item {
                    id: panel
                    readonly property bool themed: false
                visible: presence.present
                    width:  root.panelWidth
                    anchors.top:         parent.top
                    anchors.right:       parent.right
                    anchors.bottom:      parent.bottom
                    anchors.topMargin:   root.topOffset
                    anchors.rightMargin: root.panelMarginR

                    readonly property bool vis: root.opened

                    transform: Translate {
                        x: panel.vis ? 0 : root.panelWidth + root.panelMarginR
                        Behavior on x {
                            NumberAnimation {
                                duration: panel.vis ? ShellMotion.enter(.6):ShellMotion.exit(.55)
                                easing.type: panel.vis ? Easing.OutCubic:Easing.InOutCubic
                            }
                        }
                    }
                    opacity: panel.vis ? 1 : 0
                    Behavior on opacity {
                        NumberAnimation { duration: panel.vis ? ShellMotion.enter(.6):ShellMotion.exit(.55); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                    }

                    Keys.onEscapePressed:root.closing()
                    focus:root.opened
                    MouseArea {
                        anchors.fill: parent
                        propagateComposedEvents: false
                        onPressed: panel.forceActiveFocus()
                        onClicked: function(e) { e.accepted = true }
                    }

                    DropArea {
                        anchors.fill: parent
                        keys: ["text/plain"]

                        function parse(drag) {
                            if (!drag.hasText || drag.text.indexOf("widget:") !== 0) return null
                            var parts = drag.text.split(":")
                            return { type: parts[1], size: parts[2], variant: parts[3] || "", theme: parts[4] || "glass" }
                        }

                        onEntered: function(drag) {
                            drag.accepted = WidgetState.galleryZone === "notifCenter" && parse(drag) !== null
                        }
                        onDropped: function(drop) {
                            var spec = parse(drop)
                            if (!spec) return
                            drop.accept(Qt.CopyAction)
                            WidgetState.addWidget("notifCenter", spec.type, spec.size, spec.variant, spec.theme)
                        }
                    }

                    Flickable {
                        id:notificationScroll
                        anchors.fill: parent
                        contentWidth:  width
                        contentHeight: _col.implicitHeight
                        clip: true
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical:ScrollBar{
                            policy:ScrollBar.AsNeeded
                            width:5
                            contentItem:Rectangle{radius:2.5;color:Theme.ink(parent, true);opacity:parent.active ? .55:0;Behavior on opacity{NumberAnimation{duration:ShellMotion.effects(.6)}}}
                        }

                        ColumnLayout {
                            id: _col
                            width: parent.width
                            spacing: 8

                            ColumnLayout {
                                id: _notifsBlock
                                Layout.fillWidth: true
                                spacing: 8

                                SequentialAnimation {
                                    id: _clearAnim
                                    NumberAnimation { target: _notifsBlock; property: "opacity"; to: 0; duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve }
                                    ScriptAction { script: NotifService.dismissAll() }
                                    PauseAnimation { duration: 20 }
                                    NumberAnimation { target: _notifsBlock; property: "opacity"; to: 1; duration:RenderPolicy.ShellMotion.duration(1) }
                                }

                                Repeater {
                                    model: NotifService.systemGroupModel
                                    delegate: NotifStack {
                                        viewportTop:notificationScroll.contentY-y
                                        viewportHeight:notificationScroll.height
                                        Layout.fillWidth: true
                                        Layout.topMargin: index === 0 ? 8 : 0
                                        required property string groupName
                                        required property int index
                                        appName:groupName
                                        items:(NotifService.systemGroupsList.find(group=>group.appName===groupName)?.items || [])
                                    }
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Layout.topMargin:   8
                                    Layout.leftMargin:  2
                                    Layout.rightMargin: 2

                                    Text {
                                        Layout.fillWidth: true
                                        text: I18n.tr("Notification Center")
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
                                        font.family: "SF Pro Text"
                                        color: Theme.ink(parent, false)
                                        renderType: Text.NativeRendering
                                    }

                                    Rectangle {
                                        width:20
                                        height: 20
                                        radius: 10
                                        color:  Qt.rgba(1, 1, 1, 0.18)
                                        visible: NotifService.trackedCount > 0

                                        Image {
                                            objectName: "notification-clear-all-icon"
                                            anchors.centerIn: parent
                                            width: 14
                                            height: 14
                                            source: Quickshell.shellPath('island-shelf/icons/review/close.png')
                                            fillMode: Image.PreserveAspectFit
                                            smooth: true
                                            mipmap: true
                                        }

                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            id:clearPointer
                                            hoverEnabled:true
                                            onClicked: {
                                                _clearAnim.start()
                                            }
                                        }
                                    }
                                }

                                Item {
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 36
                                    visible: NotifService.trackedCount === 0

                                    Text {
                                        anchors.centerIn: parent
                                        text: I18n.tr("No Notifications")
                                        font.pixelSize: 12
                                        font.family: "SF Pro Text"
                                        color: Qt.rgba(1, 1, 1, 0.40)
                                        renderType: Text.NativeRendering
                                    }
                                }

                                Repeater {
                                    model: NotifService.appGroupModel
                                    delegate: NotifStack {
                                        viewportTop:notificationScroll.contentY-y
                                        viewportHeight:notificationScroll.height
                                        Layout.fillWidth: true
                                        required property string groupName
                                        required property int index
                                        appName:groupName
                                        items:(NotifService.appGroupsList.find(group=>group.appName===groupName)?.items || [])
                                    }
                                }

                                Item {
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 10
                                    visible: NotifService.trackedCount > 0
                                }
                            }

                            Flow {
                                id: _widgetFlow
                                Layout.fillWidth: true
                                Layout.preferredHeight: _widgetFlow.childrenRect.height
                                spacing: WidgetState.gap*panel.width/320

                                Repeater {
                                    model: WidgetState.notifCenter

                                    delegate: Item {
                                        id: _wslot
                                        required property var modelData
                                        readonly property var dims: WidgetState.sizeOf(_wslot.modelData.size)
                                        width: _wslot.dims.w*panel.width/320
                                        height: _wslot.dims.h*panel.width/320

                                        WidgetView {
                                            anchors.fill:parent
                                            widgetData: _wslot.modelData
                                        }

                                        MouseArea {
                                            anchors.fill: parent
                                            acceptedButtons: Qt.RightButton
                                            onPressed: function(mouse) {
                                                _widgetMenu.target = _wslot.modelData.id
                                                var p = mapToItem(_widgetMenu, mouse.x, mouse.y)
                                                _widgetMenu.openAt(p.x, p.y, WidgetState.menuEntries("notifCenter", _wslot.modelData))
                                            }
                                        }
                                    }
                                }
                            }

                            Item {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 28

                                Rectangle {
                                    anchors.centerIn: parent
                                    width: _editLabel.implicitWidth + 28
                                    height: 26
                                    radius: 13
                                    color: Qt.rgba(1, 1, 1, 0.18)

                                    Text {
                                        id: _editLabel
                                        anchors.centerIn: parent
                                        text: I18n.tr("Edit Widgets…")
                                        color: Theme.ink(parent, false)
                                        font.pixelSize: 12
                                        font.weight: Font.Medium
                                        font.family: "SF Pro Text"
                                        renderType: Text.NativeRendering
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: WidgetState.openGallery("notifCenter")
                                    }
                                }
                            }

                            Item {
                                Layout.fillWidth: true
                                Layout.preferredHeight: 10
                            }
                        }
                    }
                }

                WidgetContextMenu {
                    id: _widgetMenu

                    property string target: ""

                    onChosen: function(action) {
                        WidgetState.applyAction("notifCenter", _widgetMenu.target, action)
                    }
                }

                GlassBackdrop { element: "notifcenter"; gateEnabled:false }
            }
        }
    }
}
