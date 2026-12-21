pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import qs.services
import qs.components

Row {
    id:bar
    required property var hub
    required property real factor
    property bool hints:true
    readonly property var pages:["now","lyrics","queue"]
    readonly property var labels:[I18n.tr("Now"),I18n.tr("Lyrics"),I18n.tr("Queue")]
    spacing:Math.round(23*factor)
    component Shoulder:ControllerPrompt {
        anchors.verticalCenter:parent.verticalCenter
        visible:bar.hints
        foreground:"white"
        factor:bar.factor
        caption:""
        actionable:true
        onActivated:bar.hub.cycleTab(action===10)
    }
    Shoulder {action:9}
    Rectangle {
        color:SettingsPreferences.accessibility.reduceTransparency?"#161926":"#67060913"
        border.width:1
        border.color:"#1bffffff"
        radius:height/2
        width:tabs.width+12*bar.factor
        height:Math.round(56*bar.factor)
        Row {
            id:tabs
            anchors.centerIn:parent
            Repeater {
                model:bar.pages
                Button {
                    id:tab
                    required property int index
                    required property string modelData
                    readonly property bool marked:bar.hub.mode===modelData
                    text:bar.labels[index]
                    padding:0
                    height:Math.round(44*bar.factor)
                    width:Math.ceil(Math.max(83*bar.factor,implicitContentWidth+38*bar.factor))
                    hoverEnabled:true
                    onClicked:bar.hub.switchTab(modelData)
                    Accessible.role:Accessible.PageTab
                    Accessible.selected:marked
                    background:Rectangle {
                        radius:height/2
                        color:tab.marked?"#1dffffff":tab.hovered?"#1bffffff":"transparent"
                        GameGlass {
                            anchors.fill:parent
                            visible:tab.marked
                            scene:null;light:false
                            solid:SettingsPreferences.accessibility.reduceTransparency || SettingsPreferences.accessibility.increaseContrast
                        }
                        border.width:tab.marked?1:0
                        border.color:"#36ffffff"
                        Behavior on color {ColorAnimation {duration:GameMotion.duration(190)}}
                    }
                    contentItem:Text {
                        horizontalAlignment:Text.AlignHCenter
                        verticalAlignment:Text.AlignVCenter
                        text:tab.text
                        textFormat:Text.PlainText
                        font.weight:tab.marked?Font.DemiBold:Font.Medium
                        font.pixelSize:Math.round(19*bar.factor)
                        color:tab.marked?"white":"#dbffffff"
                    }
                }
            }
        }
    }
    Shoulder {action:10}
}
