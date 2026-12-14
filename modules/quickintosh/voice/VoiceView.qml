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
    implicitWidth: expanded ? 500 : bubble ? 24 : 106
    implicitHeight: expanded ? 68 : 24
    property real wantH: implicitHeight
    Rectangle {
        visible:!view.expanded
        anchors.centerIn:compactAvatar
        width:Math.min(view.height,view.width,compactAvatar.width+6); height:width
        radius:width/2; color:"black"; antialiasing:true
    }
    VoiceAvatar {
        id:compactAvatar
        visible:!view.expanded
        // Keep the speaking ring inside the portrait and a black rim outside it.
        width:Math.max(0,Math.min(18, parent.height-6, parent.width-6)); height:width
        ringInside:true
        anchors.left:parent.left; anchors.leftMargin:view.bubble ? (parent.width-width)/2 : 3; anchors.verticalCenter:parent.verticalCenter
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
        visible:view.expanded; anchors.fill:parent; spacing:10
        // IslandBody already insets the card by 12 on each edge.
        readonly property real curveInset: Math.max(0, Math.min(IslandConfig.s("radius"), height/2+12)-12)
        anchors.leftMargin:curveInset
        anchors.rightMargin:curveInset
        RowLayout {
            Layout.fillWidth:true; Layout.fillHeight:true; spacing:12
            VoiceAvatar {
                Layout.preferredWidth:view.avatarSize+8; Layout.preferredHeight:view.avatarSize+8
                ringInside:true; image:VoiceCalls.image; name:VoiceCalls.title; indicator:false; speaking:VoiceCalls.speakingCount>0
                TapHandler { enabled:VoiceCalls.incoming; onTapped:VoiceCalls.dismissIncoming() }
            }
            ColumnLayout {
                Layout.fillWidth:true; Layout.minimumWidth:0; spacing:3
                TapHandler { enabled:VoiceCalls.incoming; onTapped:VoiceCalls.dismissIncoming() }
                Text { Layout.fillWidth:true; text:VoiceCalls.title; textFormat:Text.PlainText; elide:Text.ElideRight; color:"white"; font.pixelSize:16; font.weight:Font.DemiBold }
                Text { Layout.fillWidth:true; text:(IslandConfig.s("voiceGuild") && VoiceCalls.call && VoiceCalls.call.guild ? VoiceCalls.call.guild+" · " : "")+(VoiceCalls.incoming ? "Incoming call":"In call")+(!VoiceCalls.incoming && IslandConfig.s("voiceDuration") ? " · "+VoiceCalls.duration : ""); textFormat:Text.PlainText; elide:Text.ElideRight; color:"#b6b6bc"; font.pixelSize:12 }
            }
            Repeater {
                model:IslandConfig.s("voiceControls") && VoiceCalls.active && (VoiceCalls.incoming ? VoiceCalls.incomingControls:VoiceCalls.controlsAvailable) ? (VoiceCalls.incoming ? ["reject","accept"]:["mute","deaf","disconnect"]) : []
                delegate:ToolButton {
                    id:callButton
                    required property string modelData
                    readonly property bool answer:modelData==="accept"
                    readonly property bool end:modelData==="reject" || modelData==="disconnect"
                    readonly property bool selected:modelData==="mute" ? VoiceCalls.selfMuted
                        : modelData==="deaf" && VoiceCalls.selfDeaf
                    readonly property string label:answer ? qsTr("Answer call")
                        : end ? (modelData==="reject" ? qsTr("Decline call") : qsTr("Leave call"))
                        : modelData==="mute" ? (selected ? qsTr("Unmute") : qsTr("Mute"))
                        : selected ? qsTr("Undeafen") : qsTr("Deafen")
                    Layout.preferredWidth:40; Layout.preferredHeight:40
                    Layout.minimumWidth:40; Layout.minimumHeight:40
                    padding:0
                    enabled:VoiceCalls.incoming ? VoiceCalls.incomingControls:VoiceCalls.controlsAvailable
                    hoverEnabled:true
                    HoverHandler { cursorShape:Qt.PointingHandCursor }
                    Accessible.name:label
                    text:answer || end ? "󰏲" : modelData==="mute" ? (selected ? "󰍭" : "󰍬") : (selected ? "󰟎" : "󰋋")
                    font.pixelSize:21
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
                        color:callButton.answer ? "#30bd57" : callButton.end ? "#ff453a"
                            : callButton.selected ? "#fafafa" : "#343438"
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
                    scale:down ? 0.95 : 1
                    Behavior on scale { NumberAnimation { duration:110; easing.type:Easing.OutCubic } }
                    onClicked:VoiceCalls.control(modelData)
                }
            }
        }
    }
}
