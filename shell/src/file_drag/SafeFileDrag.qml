import QtQuick

Item {
    id: root
    property bool active: false
    property var mimeData: ({})
    property int supportedActions: Qt.CopyAction
    property int proposedAction: Qt.CopyAction
    property url imageSource: ""
    property size imageSourceSize: Qt.size(80, 80)
    property point hotSpot: Qt.point(40, 40)
    property string origin: ""
    property int ticket: 0
    signal started()
    signal finished(int result)
    onActiveChanged: {
        if (active && !ticket)
            ticket = FileDragState.begin(mimeData, supportedActions, proposedAction,
                                        imageSource, imageSourceSize, hotSpot, origin)
    }
    // QObject-scoped connections disappear with the caller. The native owner
    // remains intact; no callback or raw pointer to a removed delegate survives.
    Connections {
        target: FileDragState
        function onStarted(ticket) { if (root.ticket === ticket) root.started() }
        function onFinished(ticket, result) {
            if (root.ticket !== ticket) return
            root.ticket = 0
            root.finished(result)
        }
    }
}
