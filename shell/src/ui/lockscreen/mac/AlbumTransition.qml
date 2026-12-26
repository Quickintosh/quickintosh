pragma ComponentBehavior: Bound
import QtQuick

// Keep the last decoded cover available to both the glass and the burn shader.
// A new request invalidates any unfinished swap, including a return to the
// current track before the next cover has finished loading.
Item {
    id: album
    required property string url
    required property bool primary
    signal rejected(string address)

    property Image front: first
    readonly property Image back: front === first ? second : first
    property real dissolve: 1
    property real backdrop: 1
    property real seed: 0
    property bool initialized: false

    component Surface: Image {
        visible: false
        width: 600
        height: width
        sourceSize: Qt.size(width, height)
        asynchronous: true
        mipmap: true
        fillMode: Image.PreserveAspectCrop
        onStatusChanged: {
            if (source.toString() !== album.url) return
            if (status === Image.Error) album.rejected(source.toString())
            if (status !== Image.Loading && deadline.running && this === album.back)
                album.swap()
        }
    }
    Surface { id: first }
    Surface { id: second }

    function request() {
        if (!initialized) return
        deadline.stop()
        if (!url) {
            transition.stop()
            dissolve = backdrop = 1
            first.source = second.source = ""
            return
        }
        if (!primary || front.source.toString() === url) return
        if (!front.source.toString()) {
            front.source = url
            return
        }
        const requested = url
        back.source = requested
        // A synchronous error can already have selected the fallback.
        if (requested !== url) return
        if (back.status === Image.Loading) deadline.start()
        else swap()
    }

    function swap() {
        deadline.stop()
        front = back
        seed = Math.random()
        transition.restart()
    }

    onUrlChanged: request()
    onPrimaryChanged: request()
    Component.onCompleted: {
        initialized = true
        request()
    }
    Timer {
        id: deadline
        interval: 1500
        onTriggered: album.swap()
    }
    ParallelAnimation {
        id: transition
        NumberAnimation {
            target: album
            property: "backdrop"
            from: 0
            to: 1
            duration: 650
            easing.type: Easing.OutCubic
        }
        NumberAnimation {
            target: album
            property: "dissolve"
            from: 0
            to: 1
            duration: 1100
            easing.type: Easing.InOutCubic
        }
    }
}
