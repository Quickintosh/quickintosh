pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services

ColumnLayout {
    id: transport
    required property var session
    property bool wide:false
    readonly property alias primary:playPause
    readonly property alias slider:seeker
    visible: transport.session.playerAvailable
    spacing: wide ? 8*transport.session.unit : 5
    GridLayout {
        columns:transport.wide?2:3
        rowSpacing:-2
        visible: !transport.session.compact && MprisState.length>0
        Layout.fillWidth: true
        columnSpacing: 10
        Slider {
            id: seeker
            objectName: "quickgaming-position"
            Layout.fillWidth: true
            Layout.columnSpan:transport.wide?2:1
            Layout.row:0
            Layout.column:transport.wide?0:1
            implicitHeight: 28*transport.session.unit
            from: 0
            to: Math.max(1,MprisState.length)
            enabled: MprisState.canSeek
            value: Math.max(0,MprisState.position)
            stepSize: 1
            live: false
            leftPadding: 0
            rightPadding: 0
            Accessible.name: I18n.tr("Playback position")
            function padStep(amount) {transport.session.seek(MprisState.position + amount*10)}
            onMoved: if (!pressed)transport.session.seek(value)
            onPressedChanged: if (!pressed)transport.session.seek(value)
            background: Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width
                height: 5*transport.session.unit
                radius: height/2
                color: Qt.alpha(transport.session.panel.ink,.18)
                Rectangle {
                    height: parent.height
                    width: parent.width*seeker.visualPosition
                    radius: height/2
                    color: transport.session.panel.ink
                }
            }
            handle: Rectangle {
                visible: seeker.enabled
                x: seeker.visualPosition*(seeker.width-width)
                y: (seeker.height-height)/2
                width: height
                height: (seeker.pressed || seeker.hovered || seeker.activeFocus ? 14 : 9)*transport.session.unit
                radius: width/2
                color: transport.session.panel.ink
            }
        }
        GamePanelText {
            panel: transport.session.panel
            Layout.column:0
            Layout.row:transport.wide?1:0
            Layout.fillWidth:transport.wide
            quiet: true
            text: transport.session.timestamp(seeker.pressed ? seeker.value : MprisState.position)
        }
        GamePanelText {
            panel: transport.session.panel
            Layout.column:transport.wide?1:2
            Layout.row:transport.wide?1:0
            Layout.alignment:Qt.AlignRight
            Layout.fillWidth: false
            quiet: true
            text: transport.session.timestamp(MprisState.length)
        }
    }
    RowLayout {
        Layout.alignment: Qt.AlignHCenter
        spacing: (transport.session.compact ? 4 : transport.wide ? 13 : transport.session.small ? 7 : 21)*transport.session.unit
        GamePanelButton {
            panel: transport.session.panel
            visible: !transport.session.compact && MprisState.shuffleSupported
            text: I18n.tr("Shuffle")
            glyph: "notch/shuffle"
            marked: MprisState.shuffle
            flatStyle: true
            onClicked: MprisState.toggleShuffle()
        }
        GamePanelButton {
            objectName: "quickgaming-previous"
            panel: transport.session.panel
            text: I18n.tr("Previous track")
            glyph: transport.wide ? "notch/skip-back" : "music/backward"
            iconSize: 23
            enabled: MprisState.canGoPrevious
            flatStyle: true
            onClicked: MprisState.previous()
        }
        GamePanelButton {
            id: playPause
            objectName: "quickgaming-play"
            readonly property bool customFocus: transport.wide && !transport.session.panel.contrast
            panel: transport.session.panel
            text: MprisState.isPlaying ? I18n.tr("Pause") : I18n.tr("Play music")
            glyph: MprisState.isPlaying ? "notch/pause" : "music/play"
            prominent: !transport.wide || activeFocus || hovered || transport.session.panel.navigator.current===playPause
            extent: transport.session.compact ? 40 : transport.wide ? 47 : 50
            enabled: MprisState.canTogglePlaying
            onClicked: MprisState.togglePlaying()
        }
        GamePanelButton {
            objectName: "quickgaming-next"
            panel: transport.session.panel
            text: I18n.tr("Next track")
            glyph: transport.wide ? "notch/skip-forward" : "music/forward"
            iconSize: 23
            enabled: MprisState.canGoNext
            flatStyle: true
            onClicked: MprisState.next()
        }
        GamePanelButton {
            panel: transport.session.panel
            visible: !transport.session.compact && MprisState.loopSupported
            text: MprisState.loopTrack ? I18n.tr("Repeat track") : I18n.tr("Repeat")
            glyph: "notch/repeat"
            marked: MprisState.loopActive
            flatStyle: true
            onClicked: MprisState.cycleLoop()
            GamePanelText {
                panel: transport.session.panel
                visible: MprisState.loopTrack
                anchors.right: parent.right
                text: "1"
                points: 11
            }
        }
    }
}
