pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Bluetooth
import Quickshell.Services.Pipewire
import qs.components
import qs.components.glass
import qs.services
import qs.ui.topbar.statusarea.notifcenter

Item {
    id: root

    property Item glassBackdrop: null
    property bool open: false

    readonly property int box: ControlCatalog.box
    readonly property int boxMargin: ControlCatalog.boxMargin
    readonly property int cols: 4
    readonly property int rows: hasBacklight ? 3 : 2

    readonly property bool wired: NetworkManager.primaryLinkKind === "ethernet"
    readonly property bool wifiOn: NetworkManager.wifiEnabled
    readonly property bool btOn: Bluetooth.defaultAdapter ? Bluetooth.defaultAdapter.enabled : false
    readonly property bool focusOn: NotifService.dndEnabled

    property bool hasBacklight: BrightnessController.available
    property real brtValue: BrightnessController.value

    implicitWidth: box * cols + boxMargin * (cols + 1)
    implicitHeight: box * rows + boxMargin * (rows + 1)
    width: implicitWidth
    height: implicitHeight

    visible: opacity > 0
    opacity: root.open ? 1 : 0
    scale: root.open ? 1 : 0.95
    transformOrigin: Item.TopRight
    Behavior on opacity { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
    Behavior on scale   { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }

    function gridX(c) { return c * (root.box + root.boxMargin) + root.boxMargin }
    function gridY(r) { return r * (root.box + root.boxMargin) + root.boxMargin }

    PwObjectTracker { objects: [Pipewire.defaultAudioSink] }

    Timer{id:_brtT;interval:120;onTriggered:BrightnessController.set(root.brtValue)}
    Loader { active: root.open; sourceComponent: Viewing { of: BrightnessController } }

    component BoxButton: BoxGlass {
        id: boxbutton
        radius: 40
        backdrop: root.glassBackdrop
        property bool selected: false
        property bool isPressed: false
        property int xPos: 0
        property int yPos: 0

        x: root.gridX(boxbutton.xPos)
        y: root.gridY(boxbutton.yPos)
        scale: boxbutton.isPressed ? 0.93 : 1.0
        transformOrigin: Item.Top
        Behavior on scale {
            NumberAnimation { duration: ShellMotion.spatial(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.spatialCurve }
        }

        light: "transparent"
        rimStrength: boxbutton.selected ? 0 : 1.0
        color: "transparent"
        Behavior on color { ColorAnimation { duration: ShellMotion.fade(); easing.type: Easing.BezierSpline; easing.bezierCurve: ShellMotion.effectsCurve } }
    }

    BoxButton {
        id: wifiBox
        xPos: 0
        yPos: 0
        width: root.box * 2 + root.boxMargin
        height: root.box

        PanelToggle {
            id: wifiFace
            anchors.fill: parent
            kind: PanelToggle.Network
            active: root.wifiOn
            wired: root.wired
        }

        MouseArea {
            anchors.fill: parent
            enabled: !root.wired
            onClicked: wifiFace.activate()
            onPressed: wifiBox.isPressed = true
            onReleased: wifiBox.isPressed = false
            onCanceled: wifiBox.isPressed = false
        }
    }

    BoxButton {
        id: btBox
        xPos: 2
        yPos: 0
        width: root.box
        height: root.box
        selected: root.btOn

        PanelToggle {
            id: btFace
            anchors.fill: parent
            kind: PanelToggle.BluetoothRadio
            active: root.btOn
        }

        MouseArea {
            anchors.fill: parent
            onClicked: btFace.activate()
            onPressed: btBox.isPressed = true
            onReleased: btBox.isPressed = false
            onCanceled: btBox.isPressed = false
        }
    }

    BoxButton {
        id: focusBox
        xPos: 3
        yPos: 0
        width: root.box
        height: root.box
        selected: root.focusOn

        PanelToggle {
            id: focusFace
            anchors.fill: parent
            kind: PanelToggle.Focus
            active: root.focusOn
        }

        MouseArea {
            anchors.fill: parent
            onClicked: focusFace.activate()
            onPressed: focusBox.isPressed = true
            onReleased: focusBox.isPressed = false
            onCanceled: focusBox.isPressed = false
        }
    }

    BoxButton {
        xPos: 0
        yPos: 1
        width: root.box * 4 + root.boxMargin * 3
        height: root.box
        radius: 26
        visible: root.hasBacklight

        PanelLevel {
            anchors.fill: parent
            sound: false
            backdrop: root.glassBackdrop
            restricted: true
        }
    }

    BoxButton {
        xPos: 0
        yPos: root.hasBacklight ? 2 : 1
        width: root.box * 4 + root.boxMargin * 3
        height: root.box
        radius: 26

        PanelLevel {
            anchors.fill: parent
            sound: true
            backdrop: root.glassBackdrop
            restricted: true
        }
    }
}
