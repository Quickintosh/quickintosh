pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services
import qs.components

Button {
    id: play
    required property Item scene
    property real factor: 1
    property bool detailsOnly: false
    property string symbol: "play"
    property bool marked: false
    property bool solid: SettingsPreferences.accessibility.increaseContrast || SettingsPreferences.accessibility.reduceTransparency
    implicitWidth: Math.max(height * 2.38, contents.implicitWidth + 60 * factor)
    implicitHeight: Math.round(57 * factor)
    padding: 0
    hoverEnabled: true
    Accessible.name: text
    scale: down ? .965 : hovered && !SettingsPreferences.accessibility.reduceMotion ? 1.025 : 1
    Behavior on scale {NumberAnimation {duration: GameMotion.duration(120); easing.type: Easing.OutCubic}}
    background: GameGlass {
        scene: play.scene
        action: true
        light: true
        solid: play.solid
        primary: true
        focused: play.visualFocus || play.marked
        hovered: play.hovered
        down: play.down
    }
    contentItem: Item {
        Row {
            id: contents
            anchors.centerIn: parent
            spacing: Math.round(12 * play.factor)
            GameSymbol {
                anchors.verticalCenter: parent.verticalCenter
                iconName: play.symbol
                visible: !play.detailsOnly
                size: Math.round(Math.min(play.height * .44, 25 * play.factor))
                foreground: "#15171a"
            }
            Text {
                text: play.text
                color: "#15171a"
                font.family: "SF Pro Text"
                font.pixelSize: Math.round(Math.min(play.height * .43, 22 * play.factor))
                font.weight: Font.DemiBold
            }
        }
    }
}
