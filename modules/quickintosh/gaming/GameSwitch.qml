pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services

Switch {
    id: control
    padding:4
    spacing:10
    hoverEnabled:true
    implicitHeight:Math.max(36,caption.implicitHeight+10)
    implicitWidth:Math.max(85,caption.implicitWidth+10)
    Accessible.name:text
    indicator:Rectangle {
        width:38;height:23
        radius:height/2
        x:control.leftPadding
        anchors.verticalCenter:parent.verticalCenter
        border.width:control.activeFocus?2:control.hovered?1:0
        border.color:Theme.textPrimary
        opacity:control.down ? .78:1
        color:control.checked?Theme.accent:Theme.isLight?"#b9bbc2":"#62636a"
        Rectangle {
            x:control.checked?17:2;y:2;width:19;height:19;radius:10;color:"white"
            Behavior on x {NumberAnimation{duration:ShellMotion.fade(.35)}}
        }
    }
    contentItem:Text {
        id:caption
        leftPadding:48
        text:control.text
        textFormat:Text.PlainText
        font.family:"SF Pro Text"
        font.pixelSize: 14*SettingsPreferences.accessibility.textScale
        verticalAlignment:Text.AlignVCenter
        wrapMode:Text.WordWrap
        maximumLineCount:2
        elide:Text.ElideRight
        color:Theme.textPrimary
    }
}
