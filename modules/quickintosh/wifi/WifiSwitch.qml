import QtQuick
import QtQuick.Controls
import qs.services

AbstractButton {
    id: control
    implicitWidth: 40
    implicitHeight: 30
    Accessible.role: Accessible.CheckBox
    Accessible.name: "Wi-Fi"
    Accessible.checked: NetworkManager.wifiEnabled
    onClicked: NetworkManager.enableWifi(!NetworkManager.wifiEnabled)
    contentItem: Item {
        Rectangle {
            anchors.centerIn: parent
            width: 40
            height: 22
            radius: 11
            border.width: control.visualFocus ? 2 : 0
            border.color: "white"
            color: NetworkManager.wifiEnabled ? "#1c7aff" : "#88888888"
            Behavior on color {
                ColorAnimation {
                    duration: 150
                }
            }
            Rectangle {
                x: NetworkManager.wifiEnabled ? 20 : 2
                y: 2
                width: 18
                height: 18
                radius: 9
                color: control.down ? "#eeeeee" : "white"
                Behavior on x {
                    NumberAnimation {
                        duration: 150
                        easing.type: Easing.OutCubic
                    }
                }
            }
        }
    }
}
