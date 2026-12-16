import QtQuick
import QtQuick.Window
import Qt5Compat.GraphicalEffects

// Transparent PNG overscan keeps filtering away from the texture boundaries.
// Optical tile size remains the sidebar's configured 19/23/27 logical pixels.
Item {
    id: root
    property url source
    readonly property alias status: picture.status
    readonly property bool padded: String(source).includes('/settings-png/')
    readonly property string key: padded ? String(source).split('/').pop().slice(0, -4) : ''
    // Use the existing high-resolution artwork. Some tiles use the original 128 px atlas.
    readonly property string alternate: {
        switch (key) {
        case 'network': return 'language'
        case 'displays': return 'display'
        case 'desktop': return 'dock'
        default: return ''
        }
    }
    readonly property real overscan: {
        if (!padded) return 1
        if (alternate === 'dock' || alternate === 'display' || key === 'energy') return 128/112
        return 256/240
    }

    // Channel gamma preserves white symbols and the PNG's original alpha.
    readonly property vector3d tones: {
        switch (key) {
        case 'desktop': return Qt.vector3d(.85, .85, .85)
        case 'displays': return Qt.vector3d(.62, 1, 1.4)
        case 'language': return Qt.vector3d(2.5, .68, .8)
        case 'appearance': case 'lock': case 'auto-lock':
            return Qt.vector3d(.46, .44, .42)
        case 'users': case 'login':
            return Qt.vector3d(.44, 1.35, 6)
        case 'general': case 'menubar': case 'keyboard': case 'mouse':
        case 'trackpad': case 'printers': case 'controlcenter': case 'widgets':
        case 'defaults': case 'about': case 'updates': case 'storage':
        case 'datetime': case 'capture': case 'account':
            return Qt.vector3d(1.95, 1.83, 1.7)
        case 'energy': return Qt.vector3d(.31, 1.3, 2)
        case 'battery': case 'backups': case 'activity':
            return Qt.vector3d(1.65, 1.9, 1.65)
        case 'sound': case 'notifications':
            return Qt.vector3d(1.65, 1.05, 1.65)
        case 'wallpaper': return Qt.vector3d(1.55, 2.4, 1.5)
        case 'focus': case 'compositor': case 'shortcuts': case 'island':
            return Qt.vector3d(.92, 1.35, 1.9)
        case 'passwords': return Qt.vector3d(4.5, 1.22, 1.65)
        case 'ai': case 'privacy-indicators': case '':
            return Qt.vector3d(1, 1, 1)
        default: return Qt.vector3d(1.55, 1.5, 1.4)
        }
    }
    Image {
        source: root.alternate ? root.source.toString().replace(/[^/]+$/, root.alternate + '.png') : root.source
        layer.enabled: root.tones.x !== 1
        layer.effect: LevelAdjust { gamma: root.tones }
        id: picture
        objectName: 'settings-sidebar-icon-image'
        anchors.centerIn: parent
        width: root.width * root.overscan
        height: root.height * root.overscan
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
