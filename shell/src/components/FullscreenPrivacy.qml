import qs.startup as Startup
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.rosa.services
Scope {
    Variants {
        model: Quickshell.screens
        delegate: PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

            required property var modelData
            screen: modelData
            visible: !IslandBus.locked && MediaCaptureState.islandActive && PrivacyPresentation.fullscreen(modelData.name)
            anchors { top: true; right: true }
            implicitWidth: 18; implicitHeight: 18; color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.namespace: "quickintosh-fullscreen-privacy"
            mask: Region {}
            Rectangle {
                anchors.centerIn: parent
                width: 5; height: 5; radius: 2.5
                color: MediaCaptureState.indicatorColor
            }
        }
    }
}
