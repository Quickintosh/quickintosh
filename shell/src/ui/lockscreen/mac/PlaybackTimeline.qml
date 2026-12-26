pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: timeline
    required property var player
    required property real unit
    required property string family
    required property bool tracking

    readonly property real duration: player?.lengthSupported ? player.length : 0
    readonly property bool seekable: duration > 0 && !!player?.canSeek
    readonly property real fraction: duration > 0 ? bounded(seconds / duration) : 0
    property real seconds: 0
    property double sampledAt: 0
    property double now: 0
    readonly property bool extrapolating: visible && tracking && !!player?.isPlaying && !!player?.positionSupported
    readonly property real estimate: seconds + (extrapolating ? Math.max(0, now - sampledAt) / 1000 : 0)

    function bounded(value) {
        return Math.min(1, Math.max(0, value))
    }

    function timestamp(value) {
        const whole = Math.floor(Math.max(0, value))
        return Math.floor(whole / 60) + ":" + String(whole % 60).padStart(2, "0")
    }

    function record(value) {
        sampledAt = Date.now()
        seconds = value
    }

    function seek(value) {
        if (!player?.canSeek) return
        player.position = value
        record(value)
    }

    // Cues are sorted on import. Select the last match when timestamps repeat.
    function cueIndex(cues) {
        const boundary = estimate + 0.25
        let first = 0
        let end = cues.length
        while (first < end) {
            const middle = Math.floor((first + end) / 2)
            if (cues[middle].t <= boundary) first = middle + 1
            else end = middle
        }
        return first - 1
    }

    function sample() {
        if (!player?.positionSupported) {
            record(0)
            return
        }
        player.positionChanged()
        record(player.position)
    }
    // A different player can replace the old one without hiding the panel.
    readonly property var observed: visible && player?.positionSupported ? player : null
    onObservedChanged: if (visible) sample()
    Timer {
        interval: 500
        repeat: true
        running: timeline.observed !== null
        onTriggered: timeline.sample()
    }
    Timer {
        interval: 50
        repeat: true
        running: timeline.extrapolating
        onTriggered: timeline.now = Date.now()
    }

    component Stamp: Text {
        anchors.verticalCenter: parent.verticalCenter
        color: "#99ffffff"
        font {
            family: timeline.family
            pixelSize: 11 * timeline.unit
            features: ({tnum: 1})
        }
    }
    Stamp {
        id: elapsed
        anchors.left: parent.left
        text: timeline.timestamp(timeline.seconds)
    }
    Stamp {
        id: remaining
        anchors.right: parent.right
        text: timeline.duration > 0 ? "-" + timeline.timestamp(timeline.duration - timeline.seconds) : "--:--"
    }

    Rectangle {
        id: track
        anchors {
            left: elapsed.right
            right: remaining.left
            margins: 10 * timeline.unit
            verticalCenter: parent.verticalCenter
        }
        height: timeline.unit * (pointer.pressed || pointer.containsMouse ? 8 : 5)
        radius: height * 0.5
        color: Qt.rgba(1, 1, 1, 0.22)
        Behavior on height {
            NumberAnimation { easing.type: Easing.OutQuint; duration: 220 }
        }
        Rectangle {
            height: track.height
            radius: track.radius
            width: Math.max(track.width * timeline.fraction, height)
            color: Qt.rgba(1, 1, 1, 0.88)
            Behavior on width { NumberAnimation { duration: 480 } }
        }
        MouseArea {
            id: pointer
            anchors.fill: track
            anchors.margins: -8
            enabled: timeline.seekable
            hoverEnabled: true
            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
            onClicked: event => {
                if (track.width <= 0) return
                const local = mapToItem(track, event.x, event.y)
                timeline.seek(timeline.duration * timeline.bounded(local.x / track.width))
            }
        }
    }
}
