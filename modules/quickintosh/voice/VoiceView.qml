import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import qs.rosa.services
Item {
    id: view
    property bool expanded: false
    property bool bubble: false
    property var person: VoiceCalls.speaker
    readonly property int avatarSize:IslandConfig.s("voiceAvatarSize")
    implicitWidth: expanded ? 344 : bubble ? 24 : 106
    readonly property bool canAct: expanded && IslandConfig.s("voiceControls") && VoiceCalls.active
        && (VoiceCalls.incoming ? VoiceCalls.incomingControls : VoiceCalls.controlsAvailable)
    readonly property int portraitSize: Math.max(40, avatarSize+12)
    readonly property int controlSize: 48
    // IslandWindow adds 20 to wantH and IslandBody reserves 12 per side.
    implicitHeight: expanded ? portraitSize+20+(canAct ? controlSize+12 : 0) : 24
    property real wantH: implicitHeight
    VoiceAvatar {
        visible:!view.expanded
        width:view.bubble ? parent.width-4 : 20; height:width
        anchors.left:parent.left; anchors.leftMargin:view.bubble ? 2 : 0; anchors.verticalCenter:parent.verticalCenter
        name:view.person ? view.person.name : VoiceCalls.title
        image:view.person ? view.person.avatar : VoiceCalls.image
        speaking:!!view.person && view.person.speaking && !view.person.muted; indicator:false
    }
    Text {
        visible:!view.expanded && !view.bubble && IslandConfig.s("voiceClock")
        anchors.centerIn:parent; text:Qt.formatDateTime(clock.date,"HH:mm"); color:"white"; font.bold:true; font.pixelSize:12
    }
    Text { visible:!view.expanded && !view.bubble; anchors.right:parent.right; anchors.rightMargin:4; anchors.verticalCenter:parent.verticalCenter; text:VoiceCalls.selfDeaf ? "󰟎" : VoiceCalls.selfMuted ? "󰍭" : "󰏲"; color:VoiceCalls.selfDeaf || VoiceCalls.selfMuted ? "#ed4245" : "#23a55a"; font.pixelSize:16 }
    SystemClock { id:clock; precision:SystemClock.Minutes }
    ColumnLayout {
        visible:view.expanded
        anchors.fill:parent
        readonly property real curveInset:Math.max(0,Math.min(IslandConfig.s("radius"),height/2+12)-12)
        anchors.leftMargin:curveInset
        anchors.rightMargin:curveInset
        anchors.topMargin:4
        anchors.bottomMargin:4
        spacing:12

        RowLayout {
            objectName:"voice-identity"
            Layout.fillWidth:true
            Layout.preferredHeight:view.portraitSize
            spacing:11
            TapHandler { enabled:VoiceCalls.incoming; onTapped:VoiceCalls.dismissIncoming() }
            VoiceAvatar {
                Layout.preferredWidth:view.portraitSize
                Layout.preferredHeight:view.portraitSize
                cornerRadius:width*0.27
                ringInside:true
                image:VoiceCalls.image
                name:VoiceCalls.title
                speaking:VoiceCalls.speakingCount>0
                Rectangle {
                    anchors.fill:parent; radius:parent.cornerRadius
                    color:"transparent"; border.color:"#24ffffff"
                }
            }
            ColumnLayout {
                Layout.fillWidth:true
                spacing:1
                Text {
                    Layout.fillWidth:true; Layout.minimumWidth:0
                    text:VoiceCalls.title; textFormat:Text.PlainText
                    color:"#fafafa"; font.pixelSize:16; font.weight:Font.DemiBold
                    elide:Text.ElideRight
                }
                Text {
                    Layout.fillWidth:true; Layout.minimumWidth:0
                    text:VoiceCalls.incoming ? qsTr("Incoming call")
                        : IslandConfig.s("voiceGuild") && VoiceCalls.call?.guild ? VoiceCalls.call.guild : qsTr("Voice call")
                    textFormat:Text.PlainText; elide:Text.ElideRight
                    color:"#a1a1a6"; font.pixelSize:14
                }
            }
            Row {
                visible:!VoiceCalls.incoming && IslandConfig.s("voiceDuration")
                spacing:6
                Rectangle {
                    anchors.verticalCenter:parent.verticalCenter
                    width:6; height:6; radius:3; color:"#30d158"
                }
                Text {
                    text:VoiceCalls.duration
                    color:"#54e57b"; font.pixelSize:14; font.weight:Font.Medium
                    font.features:{"tnum":1}
                }
            }
        }
        Item {
            id:actions
            objectName:"voice-actions"
            visible:view.canAct
            Layout.fillWidth:true
            Layout.preferredHeight:view.controlSize
            Repeater {
                id:buttons
                model:!view.canAct ? [] : VoiceCalls.incoming ? ["reject","accept"] : ["mute","deaf","disconnect"]
                delegate:ToolButton {
                    id:callButton
                    required property int index
                    required property string modelData
                    readonly property bool answer:modelData==="accept"
                    readonly property bool end:modelData==="reject" || modelData==="disconnect"
                    readonly property bool selected:modelData==="mute" ? VoiceCalls.selfMuted
                        : modelData==="deaf" && VoiceCalls.selfDeaf
                    readonly property string label:answer ? qsTr("Answer call")
                        : end ? (modelData==="reject" ? qsTr("Decline call") : qsTr("Leave call"))
                        : modelData==="mute" ? (selected ? qsTr("Unmute") : qsTr("Mute"))
                        : selected ? qsTr("Undeafen") : qsTr("Deafen")
                    x:Math.round(index*Math.max(0,actions.width-width)/Math.max(1,buttons.count-1))
                    width:view.controlSize; height:width; padding:0
                    enabled:view.canAct
                    hoverEnabled:true
                    HoverHandler { cursorShape:Qt.PointingHandCursor }
                    Accessible.name:label
                    text:answer || end ? "󰏲" : modelData==="mute" ? (selected ? "󰍭" : "󰍬") : (selected ? "󰟎" : "󰋋")
                    font.pixelSize:24
                    contentItem:Item {
                        Text {
                            id:callGlyph
                            text:callButton.text; font:callButton.font
                            color:callButton.selected ? "#141416":"white"
                            rotation:callButton.end ? 135:0
                            readonly property rect ink:callGlyphMetrics.tightBoundingRect(text)
                            x:(parent.width-ink.width)/2-ink.x
                            y:(parent.height-ink.height)/2-baselineOffset-ink.y
                            FontMetrics{id:callGlyphMetrics;font:callGlyph.font}
                        }
                    }
                    background:Rectangle {
                        radius:width/2; antialiasing:true
                        color:callButton.answer ? "#30bd57" : callButton.end ? "#ee5148"
                            : callButton.selected ? "#fafafa" : "#39393d"
                        border.width:callButton.visualFocus ? 2:1
                        border.color:callButton.visualFocus ? "#85bdff":"#25ffffff"
                        Rectangle {
                            anchors.fill:parent; radius:parent.radius
                            gradient:Gradient {
                                GradientStop { position:0; color:"#1cffffff" }
                                GradientStop { position:1; color:"#0b000000" }
                            }
                        }
                        Rectangle {
                            anchors.fill:parent; radius:parent.radius
                            color:callButton.down ? "#40000000" : !callButton.hovered ? "transparent"
                                : callButton.selected ? "#21000000":"#28ffffff"
                            Behavior on color { ColorAnimation { duration:100 } }
                        }
                    }
                    scale:down ? 0.94 : hovered ? 1.045 : 1
                    Behavior on scale { NumberAnimation { duration:110; easing.type:Easing.OutCubic } }
                    onClicked:VoiceCalls.control(modelData)
                }
            }
        }
    }
}
