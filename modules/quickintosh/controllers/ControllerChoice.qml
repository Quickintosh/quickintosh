pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services

ComboBox {
    id: root
    required property string heading
    Layout.fillWidth:true
    Layout.minimumWidth:80
    Layout.preferredWidth:200
    implicitHeight:Math.max(50,description.implicitHeight+16)
    leftPadding:12
    rightPadding:28
    Accessible.name:heading+" · "+displayText
    font.family:"SF Pro Text"
    font.pixelSize:Math.round(14*SettingsPreferences.accessibility.textScale)
    palette.text: Theme.textPrimary
    palette.buttonText:Theme.textPrimary
    palette.windowText:Theme.textPrimary
    palette.base:Theme.isLight?"#ffffff":"#32333a"
    palette.window:Theme.isLight?"#ffffff":"#32333a"
    function cycle(delta) {
        if(count) activated((Math.max(0,currentIndex)+count+delta)%count)
    }
    topPadding:0
    bottomPadding:0
    contentItem:Item {
        Column {
            id:description
            width:parent.width
            anchors.verticalCenter:parent.verticalCenter
            spacing:2
            Text {
                width:parent.width
                text:root.heading
                textFormat:Text.PlainText
                font.family:"SF Pro Text"
                font.pixelSize:12*SettingsPreferences.accessibility.textScale
                elide:Text.ElideRight
                color:SettingsPreferences.accessibility.increaseContrast ? Theme.textPrimary:Theme.textSecondary
            }
            Text {
                width:parent.width
                text:root.displayText
                textFormat:Text.PlainText
                font.family:"SF Pro Text"
                font.pixelSize:14*SettingsPreferences.accessibility.textScale
                font.weight:Font.Medium
                elide:Text.ElideRight
                color:Theme.textPrimary
            }
        }
    }
    indicator:Text {
        x:root.width-width-12
        y:(root.height-height)/2
        color:SettingsPreferences.accessibility.increaseContrast ? Theme.textPrimary:Theme.textSecondary
        font.family:"SF Pro Text"
        font.pixelSize:14
        text:"⌄"
    }
    background:Rectangle {
        radius:10
        color:Qt.alpha(Theme.textPrimary,root.down ? .15 : .075)
        border.width:root.activeFocus?2:1
        border.color:root.activeFocus?Theme.accent:Qt.alpha(Theme.textPrimary,.11)
    }
}
