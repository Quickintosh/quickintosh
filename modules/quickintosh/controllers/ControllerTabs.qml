pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.services

Rectangle {
    id: bar
    required property var labels
    required property int selected
    signal choose(int index)
    readonly property real factor:SettingsPreferences.accessibility.textScale
    readonly property bool consoleStyle:!!Controllers.consolePanel
    readonly property bool compact:width<540*factor
    Layout.fillWidth:true
    implicitHeight:Math.round(Math.max(38,38*factor))
    radius:height/2
    color:consoleStyle ? "#5803060d":Theme.fillSubtle
    border.color:consoleStyle ? "#26ffffff":Theme.separator
    Accessible.role:Accessible.PageTabList
    RowLayout {
        anchors.fill:parent
        anchors.margins:3
        spacing:3
        Repeater {
            model:bar.labels
            Button {
                id:tab
                required property int index
                required property string modelData
                readonly property bool current:bar.selected===index
                Layout.fillHeight:true
                Layout.fillWidth:true
                Layout.preferredWidth:180
                padding:0
                Accessible.role:Accessible.PageTab
                Accessible.selected:current
                Accessible.name:modelData
                text:modelData
                onClicked:bar.choose(index)
                ToolTip.visible:hovered && label.truncated
                ToolTip.text:text
                ToolTip.delay:450
                contentItem:Text {
                    id:label
                    text:tab.text
                    textFormat:Text.PlainText
                    font.family:"SF Pro Text"
                    font.pixelSize:Math.round((bar.compact?12:14)*bar.factor)
                    font.weight:tab.current?Font.DemiBold:Font.Medium
                    elide:Text.ElideRight
                    horizontalAlignment:Text.AlignHCenter
                    verticalAlignment:Text.AlignVCenter
                    color:bar.consoleStyle ? (tab.current ? "white":"#d0d4e2") : tab.current || SettingsPreferences.accessibility.increaseContrast ? Theme.textPrimary:Theme.textSecondary
                }
                background:Rectangle {
                    radius:height/2
                    color:bar.consoleStyle ? (tab.current ? "#39ffffff":tab.hovered ? "#14ffffff":"transparent") : tab.current ? (Theme.isLight?"white":Qt.alpha(Theme.textPrimary,.17)) : tab.hovered?Theme.fillHover:"transparent"
                    border.width:tab.visualFocus?2:1
                    border.color:bar.consoleStyle ? (tab.activeFocus?"white":"#24ffffff") : tab.visualFocus?Theme.accent:tab.current?Theme.controlRim:"transparent"
                    Behavior on color {ColorAnimation {duration:ShellMotion.duration(120)}}
                }
            }
        }
    }
}
