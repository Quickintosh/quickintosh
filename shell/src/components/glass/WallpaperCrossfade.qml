pragma ComponentBehavior: Bound
import QtQuick

Item {
    id: backdrop
    property string path: ""
    property size targetSize: Qt.size(0, 0)
    property int duration: 350

    // One layer owns the last completed image. The other can be discarded
    // at any time, including while its asynchronous load is still pending.
    property Item displayed: first
    readonly property Item pending: displayed === first ? second : first
    property real progress: 0
    property bool initialized: false

    component Layer: WallpaperSlot {
        anchors.fill: parent
        targetSize: backdrop.targetSize
        z: this === backdrop.pending ? 1 : 0
        opacity: this === backdrop.displayed || !path ? 1 : backdrop.progress
        onReady: backdrop.begin(this)
    }
    Layer { id: first }
    Layer { id: second }

    function select() {
        if (!initialized || !path) return
        dissolve.stop()
        progress = 0
        if (!displayed.path) {
            displayed.path = path
            return
        }
        pending.path = displayed.path === path ? "" : path
        // Cached images can already be ready when the assignment returns.
        begin(pending)
    }
    function begin(layer) {
        if (layer !== pending || !path || layer.path !== path || dissolve.running) return
        if (layer.imageStatus === Image.Ready) dissolve.start()
    }
    Component.onCompleted: {
        initialized = true
        select()
    }
    onPathChanged: select()

    NumberAnimation {
        id: dissolve
        target: backdrop
        property: "progress"
        from: 0
        to: 1
        easing.type: Easing.InOutQuad
        duration: backdrop.duration
        onFinished: {
            const retired = backdrop.displayed
            backdrop.displayed = backdrop.pending
            retired.path = ""
        }
    }
}
