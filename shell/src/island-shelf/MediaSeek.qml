import QtQuick
import QtQuick.Controls.Basic
import qs.services

Slider {
    id: seek
    property bool compact: false
    property bool holding: false
    implicitHeight: compact ? 16 : 20
    padding: 0
    from: 0
    to: Math.max(1, MprisState.length)
    value: MprisState.position
    enabled: MprisState.canSeek && MprisState.length > 0
    Accessible.name: I18n.tr('Playback position')
    onPressedChanged: {
        if (holding === pressed) return
        holding = pressed
        ShelfState.interaction(holding)
    }
    Component.onDestruction: if (holding) ShelfState.interaction(false)
    onMoved: MprisState.seek(value)
    background: Rectangle {
        y: (seek.height - height) / 2
        width: seek.width
        height: seek.compact && !seek.pressed ? 3 : 6
        radius: height / 2
        color: '#36ffffff'
        Rectangle {
            width: parent.width * seek.visualPosition
            height: parent.height
            radius: parent.radius
            color: '#e6ffffff'
        }
    }
    handle: Rectangle {
        visible: seek.pressed
        width: 10
        height: 10
        radius: 5
        color: 'white'
        x: seek.visualPosition * (seek.width - width)
        y: (seek.height - height) / 2
    }
}
