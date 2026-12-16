import QtQuick
import QtQuick.Window

// Transparent PNG overscan keeps filtering away from the texture boundaries.
// Optical tile size remains the sidebar's configured 19/23/27 logical pixels.
Item {
    id: root
    property alias source: picture.source
    readonly property alias status: picture.status
    readonly property bool padded: String(source).includes('/settings-png/')
    Image {
        id: picture
        objectName: 'settings-sidebar-icon-image'
        anchors.centerIn: parent
        width: root.width * (root.padded ? 256/240 : 1)
        height: root.height * (root.padded ? 256/240 : 1)
        // Decode close to physical display size. Loading the full atlas tile
        // then blending widely separated mip levels softens tiny white symbols.
        sourceSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio),
                            Math.ceil(height * Screen.devicePixelRatio))
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        smooth: true
        mipmap: true
    }
}
