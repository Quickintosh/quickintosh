import QtQuick
import QtQuick.Window
import qs.services
import Qt5Compat.GraphicalEffects as Effects

// Transparent PNG overscan keeps filtering away from the texture boundaries.
// Optical tile size remains the sidebar's configured 19/23/27 logical pixels.
Item {
    id: root
    property alias source: picture.source
    readonly property string key: String(source).split("/").pop().replace(".png","")
    readonly property bool treated: padded && key !== "ai" && (!Theme.isLight || AppearanceState.iconDark || AppearanceState.iconStyle === "clear" || AppearanceState.tinted)
    readonly property color ink: {
        if (AppearanceState.tinted) return AppearanceState.iconLow
        if (AppearanceState.iconStyle === "clear") return Theme.textPrimary
        if (["battery","energy","privacy"].includes(key)) return "#54d868"
        if (["sound","notifications","volume"].includes(key)) return "#ff5866"
        if (["focus","activity"].includes(key)) return "#ae91ff"
        if (["wifi","bluetooth","network","vpn","displays","spotlight","wallpaper","accessibility","display","accounts"].includes(key)) return "#57acff"
        return "#f1f1f6"
    }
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
        visible: !root.treated
        asynchronous: true
        smooth: true
        mipmap: true
    }
    // Adjust the PNG's existing colour channels, keeping its edges and alpha.
    Loader {
        anchors.fill: picture
        active: root.treated
        sourceComponent: Component {
            Item {
                Effects.Desaturate { id: luminance; anchors.fill: parent; source: picture; desaturation: 1; visible: false }
                Effects.LevelAdjust {
                    anchors.fill: parent
                    source: luminance
                    readonly property color base: AppearanceState.tinted ? AppearanceState.iconHigh :
                        AppearanceState.iconStyle === "clear" && Theme.isLight ? "#e1e2e6" : "#16171b"
                    minimumOutput: Qt.rgba(base.r,base.g,base.b,0)
                    maximumOutput: root.ink
                    gamma: Qt.vector3d(0.26,0.26,0.26)
                    opacity: AppearanceState.iconStyle === "clear" ? 0.8 : 1
                }
            }
        }
    }
}
