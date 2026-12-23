import QtQuick
import QtQuick.Layouts
import qs.services

RowLayout {
    id: transport
    property bool compact: false
    property bool preview: false
    property bool portrait: false
    property bool playing: MprisState.isPlaying
    property int buttonWidth: compact ? 38 : 48
    spacing: compact ? 3 : 18

    // Keep the delegates alive while the player changes state, including during a skip.
    Repeater {
        model: 3
        delegate: Item {
            id: control
            required property int index
            readonly property bool toggle: index === 1
            objectName: transport.compact
                ? ['command-previous', 'command-play', 'command-next'][index]
                : ['player-previous-track', 'player-toggle-playing', 'player-next-track'][index]
            Layout.preferredWidth: transport.buttonWidth
            Layout.fillHeight: true
            enabled: !transport.preview && (toggle ? MprisState.canTogglePlaying
                    : index === 0 ? MprisState.canGoPrevious : MprisState.canGoNext)
            opacity: enabled ? 1 : .35
            activeFocusOnTab: enabled
            Accessible.role: Accessible.Button
            Accessible.name: toggle ? (transport.playing ? I18n.tr('Pause') : I18n.tr('Play'))
                                    : index === 0 ? I18n.tr('Previous track') : I18n.tr('Next track')
            Accessible.onPressAction: activate()
            Keys.onReturnPressed: activate()
            Keys.onSpacePressed: activate()
            function activate() {
                if (!enabled) return
                if (toggle) {
                    MprisState.togglePlaying()
                    return
                }
                skip.trigger()
                if (index === 0) MprisState.previous()
                else MprisState.next()
            }
            ShelfIcon {
                visible: control.toggle
                anchors.centerIn: parent
                size: transport.compact ? 26 : transport.portrait ? 40 : 30
                icon: transport.playing ? 'pause.png' : 'play.png'
                scale: mouse.pressed ? .86 : 1
                Behavior on scale { NumberAnimation { duration: ShellMotion.duration(120); easing.type: Easing.OutCubic } }
            }
            SkipGlyph {
                id: skip
                visible: !control.toggle
                anchors.centerIn: parent
                size: transport.compact ? 26 : transport.portrait ? 36 : 30
                direction: control.index === 0 ? -1 : 1
            }
            Rectangle {
                anchors.fill: parent
                radius: 12
                color: mouse.pressed ? '#18ffffff' : 'transparent'
                border.width: control.activeFocus && control.enabled ? 1 : 0
                border.color: '#70ffffff'
            }
            MouseArea {
                id: mouse
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: control.activate()
            }
        }
    }
}
