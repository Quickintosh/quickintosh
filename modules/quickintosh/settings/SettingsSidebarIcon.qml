import QtQuick
import QtQuick.Window
import Quickshell
import qs.services
import Qt5Compat.GraphicalEffects as Effects

// Transparent PNG overscan keeps filtering away from the texture boundaries.
// Masking is shared between the sidebar and page headers.
Item {
    id: root
    property alias source: picture.source
    readonly property string key: String(source).split("/").pop().replace(".png","")
    // Luminance conversion loses the thin Desktop & Dock outline,
    // dark symbols and status colours such as the green privacy indicator.
    readonly property bool preserveColor: ["ai","desktop","island","passwords","privacy-indicators"].includes(key)
    readonly property bool treated: padded && !preserveColor &&
        (!Theme.isLight || AppearanceState.iconDark || AppearanceState.iconStyle === "clear" || AppearanceState.tinted)
    readonly property color ink: {
        if (AppearanceState.tinted) return AppearanceState.iconLow
        if (AppearanceState.iconStyle === "clear") return AppearanceState.iconDark ? "#f4f4f6" : "#242428"
        if (["battery","energy","privacy"].includes(key)) return "#54d868"
        if (["sound","notifications","volume"].includes(key)) return "#ff5866"
        if (["focus","activity"].includes(key)) return "#ae91ff"
        if (["wifi","bluetooth","network","vpn","displays","spotlight","wallpaper","accessibility","display","accounts"].includes(key)) return "#57acff"
        return "#f1f1f6"
    }
    readonly property alias status: picture.status
    readonly property bool padded: String(source).includes('/settings-png/')
    // Use the alpha of an existing, clean PNG tile. Overscan removes
    // capture fringes before the final downsample, including in light mode.
    Image {
        id: picture
        objectName: "settings-sidebar-icon-image"
        anchors.centerIn: parent
        width: root.width * (root.padded ? 1.055 : 1)
        height: root.height * (root.padded ? 1.055 : 1)
        sourceSize: Qt.size(128,128)
        fillMode: Image.PreserveAspectFit
        visible: !root.padded
        asynchronous: true
        smooth: true
        mipmap: true
    }
    Loader {
        anchors.fill: parent
        active: root.padded
        sourceComponent: Component {
            Item {
                Image {
                    id: mask
                    anchors.fill: parent
                    source: Quickshell.shellDir + "/assets/icons/sidebar-mask.png"
                    visible: false
                    smooth: true
                    mipmap: true
                }
                Effects.Desaturate {
                    id: luminance
                    anchors.fill: parent
                    source: picture
                    desaturation: 1
                    visible: false
                }
                Effects.LevelAdjust {
                    id: toned
                    anchors.fill: parent
                    source: luminance
                    visible: false
                    readonly property bool clear: AppearanceState.iconStyle === "clear"
                    readonly property color base: AppearanceState.tinted ? AppearanceState.iconHigh :
                        clear && !AppearanceState.iconDark ? "#eeeeef" : "#161619"
                    minimumOutput: Qt.rgba(base.r,base.g,base.b,0)
                    maximumOutput: root.ink
                    minimumInput: Qt.rgba(.32,.32,.32,0)
                    maximumInput: Qt.rgba(.92,.92,.92,1)
                    gamma: Qt.vector3d(.45,.45,.45)
                }
                Effects.OpacityMask {
                    anchors.fill: parent
                    source: root.treated ? toned : picture
                    maskSource: mask
                    opacity: toned.clear && root.treated ? .8 : 1
                }
            }
        }
    }
}
