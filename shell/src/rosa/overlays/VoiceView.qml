import qs.services as RenderPolicy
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
    property bool keepWave: false
    readonly property bool classic: IslandConfig.s("voiceClassic")
    readonly property bool classicClock: classic && IslandConfig.s("voiceClock") && IslandConfig.on("clock")
    readonly property bool compact: !expanded && !bubble
    readonly property int avatarSize:classic ? 40 : Math.max(48, Math.min(80, IslandConfig.s("voiceAvatarSize")))
    readonly property string guild: IslandConfig.s("voiceGuild") ? VoiceCalls.call?.guild || "" : ""
    readonly property bool hasGuild: guild.length > 0
    property real slide: !classic && expanded && photoHover.hovered && !VoiceCalls.incoming && IslandConfig.s("voiceDuration") ? 1 : 0
    Behavior on slide { NumberAnimation { duration:RenderPolicy.ShellMotion.duration(190); easing.type:Easing.OutCubic } }

    component DurationLabel: Text {
        text: VoiceCalls.duration
        verticalAlignment: Text.AlignVCenter
        font.family:"SF Pro Text"; font.pixelSize:16; font.weight:Font.DemiBold
        font.features:{"tnum":1}
        fontSizeMode:Text.HorizontalFit; minimumPixelSize:10
        color:"#54e57b"
    }
    readonly property int meterGap: 15
    implicitWidth: expanded ? 500 : bubble ? 24
        : classic ? (classicClock || IslandConfig.s("reserveClockSpace") ? 106 : 72)
        : 25 + meterGap + (VoiceCalls.incoming ? 0 : waveform.implicitWidth + meterGap) + Math.ceil(elapsed.implicitWidth)
    implicitHeight: expanded ? 68 : 24
    property real wantH: implicitHeight
    Rectangle {
        visible:!view.expanded
        anchors.centerIn:compactAvatar
        width:Math.min(view.height,view.width,compactAvatar.width+4); height:width
        radius:width/2; color:"black"; antialiasing:true
    }
    VoiceAvatar {
        id:compactAvatar
        visible:!view.expanded
        // Keep the speaking ring inside the portrait and a black rim outside it.
        width:Math.max(0,Math.min(20, parent.height-4, parent.width-4)); height:width
        ringInside:true
        anchors.left:parent.left; anchors.leftMargin:view.bubble ? (parent.width-width)/2 : 2; anchors.verticalCenter:parent.verticalCenter
        name:view.person ? view.person.name : VoiceCalls.title
        image:view.person ? view.person.avatar : VoiceCalls.image
        speaking:!!view.person && view.person.speaking && !view.person.muted; indicator:false
    }
    SystemClock { id:clock; precision:SystemClock.Minutes; enabled:view.visible && view.compact && view.classicClock }
    Text {
        visible:view.compact && view.classicClock
        anchors.centerIn:parent
        text:visible ? I18n.date(clock.date,"HH:mm") : ""
        font.family:"SF Pro Text"; font.pixelSize:12; font.bold:true
        font.features:{"tnum":1}
        color:"white"
    }
    Text {
        objectName:"classic-call-status"
        visible:view.compact && view.classic
        anchors.right:parent.right; anchors.rightMargin:4
        anchors.verticalCenter:parent.verticalCenter
        text:VoiceCalls.selfDeaf ? "󰟎" : VoiceCalls.selfMuted ? "󰍭" : "󰏲"
        color:VoiceCalls.selfDeaf || VoiceCalls.selfMuted ? "#ed4245" : "#23a55a"
        font.pixelSize:16
    }
    VoiceWave {
        id:waveform
        keepAlive:!view.classic && view.keepWave
        visible:view.compact && !view.classic && !VoiceCalls.incoming
        anchors.left:compactAvatar.right; anchors.leftMargin:view.meterGap
        anchors.verticalCenter:parent.verticalCenter
        height:Math.min(16,view.height)
    }
    Text {
        id:elapsed
        visible:view.compact && !view.classic
        anchors.right:parent.right; anchors.rightMargin:9
        anchors.verticalCenter:parent.verticalCenter
        text:VoiceCalls.incoming ? I18n.tr("Incoming") : IslandConfig.s("voiceDuration") ? VoiceCalls.duration : I18n.tr("In call")
        color:"#54e57b"; font.family:"SF Pro Text"; font.pixelSize:12; font.weight:Font.DemiBold
        font.features:{"tnum":1}
    }
    RowLayout {
        id: row
        visible:view.expanded
        anchors.fill:parent
        // The shell already supplies 12 px. Center the portrait and final
        // button on the two semicircle centers of the 88 px capsule.
        anchors.topMargin:-12; anchors.bottomMargin:-12
        anchors.leftMargin:view.classic ? 22 : 32 - view.avatarSize / 2
        anchors.rightMargin:view.classic ? 22 : 12
        spacing:view.width < 390 ? 8 : 12
        VoiceAvatar {
            id: portrait
            objectName:"call-portrait"
            Layout.preferredWidth:view.avatarSize; Layout.preferredHeight:view.avatarSize
            Layout.minimumWidth:view.avatarSize; Layout.minimumHeight:view.avatarSize
            Layout.alignment:Qt.AlignVCenter
            ringInside:true; image:VoiceCalls.image; name:VoiceCalls.title
            indicator:false; speaking:VoiceCalls.speakingCount>0
            HoverHandler { id:photoHover }
            TapHandler { enabled:VoiceCalls.incoming; onTapped:VoiceCalls.dismissIncoming() }
        }
        Item {
            id: labels
            Layout.fillWidth:true; Layout.minimumWidth:0
            Layout.preferredHeight:view.classic ? 38 : 45
            Layout.alignment:Qt.AlignVCenter
            readonly property bool twoLines: view.classic || view.hasGuild || VoiceCalls.incoming
            TapHandler { enabled:VoiceCalls.incoming; onTapped:VoiceCalls.dismissIncoming() }
            Text {
                id: nameLabel
                objectName:"call-name"
                anchors.left:parent.left
                anchors.right:parent.right
                anchors.rightMargin:dmTime.visible ? (dmTime.width+6)*view.slide : 0
                y:labels.twoLines ? 0 : (parent.height-height)/2
                height:view.classic ? 20 : labels.twoLines ? 24 : 30; verticalAlignment:Text.AlignVCenter
                text:VoiceCalls.title; textFormat:Text.PlainText; elide:Text.ElideRight
                color:"#fafafa"
                font.family:"SF Pro Display"; font.weight:Font.DemiBold
                font.pixelSize:view.classic ? 16 : labels.twoLines ? 22 : view.width < 390 ? 21 : 25
            }
            Item {
                id: subtitle
                visible:labels.twoLines
                anchors.left:parent.left; anchors.right:parent.right
                anchors.bottom:parent.bottom; height:view.classic ? 16 : 22
                clip:true
                Text {
                    objectName:"call-server"
                    width:parent.width; height:parent.height
                    y:-height*view.slide
                    verticalAlignment:Text.AlignVCenter
                    text:view.classic
                        ? (view.hasGuild ? view.guild + " · " : "") + (VoiceCalls.incoming ? I18n.tr("Incoming call") : I18n.tr("In call"))
                          + (!VoiceCalls.incoming && IslandConfig.s("voiceDuration") ? " · " + VoiceCalls.duration : "")
                        : VoiceCalls.incoming ? I18n.tr("Incoming call") : view.guild
                    textFormat:Text.PlainText; elide:Text.ElideRight
                    font.family:"SF Pro Text"; font.pixelSize:view.classic ? 12 : 16
                    color:"#aeaeb2"
                }
                DurationLabel {
                    objectName:"call-server-duration"
                    width:parent.width; height:parent.height
                    y:height*(1-view.slide)
                }
            }
            Item {
                id: dmTime
                visible:!labels.twoLines
                anchors.right:parent.right; anchors.verticalCenter:parent.verticalCenter
                height:26; clip:true
                width:visible ? Math.min(Math.ceil(dmClock.implicitWidth), Math.max(0, parent.width-42)) : 0
                DurationLabel {
                    id:dmClock
                    objectName:"call-dm-duration"
                    height:parent.height; anchors.right:parent.right
                    width:Math.min(implicitWidth, Math.max(0, labels.width-42))
                    y:height*(1-view.slide)
                }
            }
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
                readonly property string label:answer ? I18n.tr("Answer call")
                    : end ? (modelData==="reject" ? I18n.tr("Decline call") : I18n.tr("Leave call"))
                    : modelData==="mute" ? (selected ? I18n.tr("Unmute") : I18n.tr("Mute"))
                    : selected ? I18n.tr("Undeafen") : I18n.tr("Deafen")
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
                        Behavior on color { ColorAnimation { duration:RenderPolicy.ShellMotion.duration(100) } }
                    }
                }
                scale:down ? 0.95 : 1
                Behavior on scale { NumberAnimation { duration:RenderPolicy.ShellMotion.duration(110); easing.type:Easing.OutCubic } }
                onClicked:VoiceCalls.control(modelData)
            }
        }
    }
}
