pragma Singleton
import QtQuick
import Quickshell
import qs.services as Native
Singleton {
 property bool watching: false
 readonly property bool audio: Native.MediaCaptureState.audioActive
 readonly property bool screen: Native.MediaCaptureState.screenActive
 readonly property color indicatorColor: Native.MediaCaptureState.indicatorColor
 readonly property bool active: Native.MediaCaptureState.islandActive
 readonly property bool mic: Native.MediaCaptureState.micActive
 readonly property bool camera: Native.MediaCaptureState.cameraActive
}
