import qs.startup as Startup
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Window
import qs.services
import Quickshell

Dialog {
    id: task
    // Keep the dialog in the same native window throughout its lifetime.
    // Its layout still uses the original settings window's available size.
    parent: bounds
    x: (bounds.width - width) / 2
    y: (bounds.height - height) / 2
    dim: false
    required property Item owner
    property bool requested: false
    property FloatingWindow host: FloatingWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

        id: frame
        visible: false
        onParentWindowChanged: if (task.requested && parentWindow) Qt.callLater(task.present)
        parentWindow: task.owner?.QsWindow.window ?? null
        Binding { target:frame.contentItem.Window.window; property:"modality"; value:Qt.WindowModal; when:!!target }
        title: task.title || "Quickintosh"
        color: Theme.isLight ? "#ffffff" : "#2b2b2d"
        implicitWidth: Math.max(1,Math.ceil(task.width))
        implicitHeight: Math.max(1,Math.ceil(task.height))
        minimumSize: Qt.size(implicitWidth,implicitHeight)
        maximumSize: minimumSize
        onClosed: if (task.visible && task.closePolicy !== Popup.NoAutoClose) task.reject()
        Item {
            id: bounds
            anchors.centerIn: parent
            width: task.owner?.Window.window?.width || 760
            height: task.owner?.Window.window?.height || 680
        }
    }
    property Rectangle shade: Rectangle {
        parent: task.owner?.Window.window?.contentItem ?? null
        anchors.fill: parent
        visible: frame.visible
        z: 9999
        color: "#38000000"
        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons; onWheel: event => event.accepted = true }
    }
    property MouseArea dragArea: MouseArea {
        parent: task.contentItem?.parent ?? null
        anchors.top: parent?.top
        width: task.width
        height: Math.min(34,task.topPadding + 12)
        z: 100
        onPressed: frame.startSystemMove()
    }
    function present() {
        requested = !frame.parentWindow
        if (requested || frame.visible) return
        frame.visible = true
        Qt.callLater(function(){ if(frame.visible) task.open() })
    }
    Connections {
        target: task
        function onClosed() {
            Qt.callLater(function(){ if (!task.visible) frame.visible=false })
        }
    }
}
