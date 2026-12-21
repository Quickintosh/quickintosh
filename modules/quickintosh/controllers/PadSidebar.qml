pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Effects
import Quickshell
import qs.components
import qs.services
import qs.settingsapp

Item {
    id: rail
    required property var panel
    readonly property var symbols:({general:"settings",test:"crosshair",feedback:"radio",lighting:"sun",
        motion:"globe",profiles:"layers",navigation:"navigation",access:"user",advanced:"info"})
    readonly property bool contrast:SettingsPreferences.accessibility.increaseContrast
    readonly property bool solid:contrast || SettingsPreferences.accessibility.reduceTransparency
    readonly property real factor:panel.factor
    Rectangle {
        anchors.fill:parent
        topLeftRadius:26
        bottomLeftRadius:26
        color:solid ? Theme.fillSubtle : Theme.isLight ? "#17333e52" : "#30070a12"
        antialiasing:true
    }
    Rectangle {
        anchors.right:parent.right
        height:parent.height
        width:1
        color:rail.contrast ? Theme.textSecondary : Theme.isLight ? "#0a102335":"#10ffffff"
    }
    Row {
        x:16;y:10
        spacing:1
        Repeater {
            model:[["#ff5f57","Close","×"],["#febc2e","All controllers","−"],["#28c840","Resize","↗"]]
            Button {
                id:windowControl
                required property int index
                required property var modelData
                width:22;height:26;padding:0
                hoverEnabled:true
                Accessible.name:I18n.tr(modelData[1])
                ToolTip.text:Accessible.name
                ToolTip.visible:hovered
                ToolTip.delay:480
                onClicked:{
                    if(index===0)rail.panel.closeRequested()
                    else if(index===1){rail.panel.trail=[];rail.panel.section="overview"}
                    else rail.panel.zoomed=!rail.panel.zoomed
                }
                background:Item {
                    Rectangle {
                        anchors.centerIn:parent;width:14;height:14;radius:7
                        border.color:windowControl.visualFocus ? Theme.accent:"#18000000"
                        color:windowControl.modelData[0]
                        opacity:windowControl.down?.62:1
                        Text {
                            visible:windowControl.hovered || windowControl.visualFocus || rail.contrast
                            anchors.centerIn:parent
                            text:windowControl.modelData[2];color:"#6c000000"
                            font.pixelSize:12;font.weight:Font.Bold
                        }
                    }
                }
            }
        }
    }
    Flickable {
        id:scroller
        anchors.fill:parent
        anchors.topMargin:Math.min(78,rail.height*.1)
        anchors.bottomMargin:16
        contentHeight:routes.implicitHeight+18
        contentWidth:width
        clip:true
        boundsBehavior:Flickable.StopAtBounds
        ScrollBar.vertical:SettingsScrollBar{}
        Column {
            id:routes
            x:14;y:8
            width:Math.max(0,scroller.width-28)
            spacing:4
            Repeater {
                model:rail.panel.capabilities.length
                Button {
                    id:route
                    required property int index
                    readonly property var entry:rail.panel.capabilities[index] || ({key:"general",name:""})
                    readonly property bool current:rail.panel.section===entry.key
                    readonly property string symbol:rail.symbols[entry.key] || "settings"
                    width:routes.width
                    height:Math.max(48,Math.ceil(44*rail.factor),caption.implicitHeight+15)
                    padding:0;horizontalPadding:0
                    hoverEnabled:true
                    enabled:!rail.panel.typing && !rail.panel.capture && !rail.panel.editor.listening && !Controllers.preview
                    Accessible.role:Accessible.PageTab
                    Accessible.name:caption.text
                    Accessible.selected:current
                    onClicked:rail.panel.section=entry.key
                    onCurrentChanged: if(current)Qt.callLater(reveal)
                    Component.onCompleted: if(current)Qt.callLater(reveal)
                    function reveal() {
                        if(!current || !visible)return
                        const top=routes.y+y
                        if(top<scroller.contentY)scroller.contentY=Math.max(0,top-4)
                        else if(top+height>scroller.contentY+scroller.height)
                            scroller.contentY=Math.max(0,top+height-scroller.height+4)
                    }
                    background:Item {
                        RectangularShadow {
                            visible:route.current && !rail.solid
                            anchors.fill:parent
                            radius:14;blur:13;offset.y:3
                            color:Theme.isLight ? "#20333e52":"#39000000"
                        }
                        Rectangle {
                            anchors.fill:parent;radius:14
                            color:route.current ? Theme.isLight ? "#c7ffffff":"#38ffffff" :
                                Qt.alpha(Theme.textPrimary,route.down?.14:route.hovered?.08:0)
                            border.color:route.visualFocus ? Theme.accent : route.current ? rail.contrast ? Theme.textSecondary : Theme.panelRim : "transparent"
                            border.width:route.visualFocus || rail.contrast ? 2:1
                            Behavior on color {ColorAnimation {duration:ShellMotion.duration(125)}}
                        }
                    }
                    contentItem:RowLayout {
                        spacing:10
                        Item {
                            Layout.leftMargin:12
                            Layout.preferredWidth:23
                            Layout.preferredHeight:23
                            GalleryPngIcon {
                                anchors.centerIn:parent
                                visible:route.entry.key==="buttons"
                                size:25;iconName:"game"
                                foreground:route.current ? Theme.accent:Theme.textPrimary
                            }
                            Image {
                                anchors.centerIn:parent
                                visible:route.entry.key!=="buttons"
                                width:21;height:21
                                sourceSize:Qt.size(60,60)
                                fillMode:Image.PreserveAspectFit
                                source:Quickshell.shellDir+"/assets/icons/notch/"+route.symbol+".svg"
                                layer.enabled:true
                                layer.effect:MultiEffect {colorization:1;colorizationColor:route.current ? Theme.accent:Theme.textPrimary}
                            }
                        }
                        Text {
                            id:caption
                            Layout.fillWidth:true
                            Layout.rightMargin:8
                            text:I18n.tr(({feedback:"Vibration",motion:"Motion",advanced:"Information"})[route.entry.key] || route.entry.name)
                            color:Theme.textPrimary
                            font.family:"SF Pro Text"
                            font.weight:route.current ? Font.DemiBold:Font.Medium
                            font.pixelSize:Math.round(13*rail.factor)
                            wrapMode:Text.Wrap
                        }
                    }
                }
            }
        }
    }
}
