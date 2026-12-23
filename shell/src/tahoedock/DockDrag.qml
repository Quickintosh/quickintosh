import qs.file_drag
pragma Singleton
import QtQuick
import Quickshell
Singleton {
 readonly property bool desktopDragging:FileDragState.busy && FileDragState.origin==="desktop"
 readonly property bool stackDragging:FileDragState.busy && FileDragState.origin==="stack"
}
