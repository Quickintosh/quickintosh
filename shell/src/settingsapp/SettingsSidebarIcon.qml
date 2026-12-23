import QtQuick
import QtQuick.Window
import qs.services
import Qt5Compat.GraphicalEffects as Effects

// Both families have an 8px transparent sampling margin on a 256px canvas.
// The glyph and its tile are authored together, including their edge highlights.
Item {
    id: root
    property url source
    readonly property alias status: picture.status
    readonly property bool tile: String(source).includes("/settings-png/")
    readonly property bool clearStyle: AppearanceState.iconStyle === "clear"
    // The workspace dots follow the Settings background even with a custom icon style.
    readonly property bool workspaceManager: String(source).endsWith("/settings-png/workspace-manager.png")
    readonly property bool recolor: tile && !workspaceManager && (clearStyle || AppearanceState.tinted)
    readonly property bool darkArt: workspaceManager ? !Theme.isLight : tile && (AppearanceState.iconDark || recolor)

    Image {
        id: picture
        objectName: "settings-sidebar-icon-image"
        source: root.darkArt
            ? String(root.source).replace("/settings-png/", "/settings-png/dark/")
            : root.source
        anchors.centerIn: parent
        width: root.tile ? root.width * 256 / 240 : root.width
        height: root.tile ? root.height * 256 / 240 : root.height
        sourceSize: Qt.size(Math.round(width * Screen.devicePixelRatio),
                            Math.round(height * Screen.devicePixelRatio))
        fillMode: Image.PreserveAspectFit
        visible: !root.recolor
        asynchronous: true
        retainWhileLoading: true
        smooth: true
    }

    // Only the explicitly monochrome styles need a color transform. Start
    // with the dark artwork so glyphs always sit above the base luminance.
    Loader {
        anchors.fill: picture
        active: root.recolor
        sourceComponent: Component {
            Item {
                Effects.Desaturate {
                    id: grayscale
                    anchors.fill: parent
                    source: picture
                    desaturation: 1
                    visible: false
                }
                Effects.LevelAdjust {
                    anchors.fill: parent
                    source: grayscale
                    readonly property bool light: root.clearStyle && !AppearanceState.iconDark
                    readonly property color base: AppearanceState.tinted ? AppearanceState.iconHigh
                        : light ? "#eeeeef" : "#161619"
                    minimumOutput: Qt.rgba(base.r, base.g, base.b, 0)
                    maximumOutput: AppearanceState.tinted ? AppearanceState.iconLow
                        : light ? "#242428" : "#f4f4f6"
                    minimumInput: Qt.rgba(.18, .18, .18, 0)
                    maximumInput: Qt.rgba(.74, .74, .74, 1)
                    gamma: Qt.vector3d(1.35, 1.35, 1.35)
                    opacity: root.clearStyle ? .8 : 1
                }
            }
        }
    }
}
