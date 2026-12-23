import QtQuick
import QtQuick.Window
import Quickshell
import "LogoCatalog.js" as Catalog

// One drawing of the chosen logo, without depending on any shell service: the
// startup screen shows it before the shell is running.
Item {
    id: root
    property var options: null
    // Empty keeps the picture's own colours.
    property string tint: ""
    property real size: 18
    property bool inBar: false
    readonly property bool compactLinux: options?.logoType === "linux" && (inBar || !!options.preview)
    property bool waitForPicture: false
    readonly property bool isText: false
    readonly property string wanted: Catalog.source(options, Quickshell.shellDir, inBar, picture.physicalSize, Quickshell.env("HOME"))
    property string broken: ""
    readonly property bool fallback: broken !== "" && broken === wanted
    implicitWidth: size
    implicitHeight: size
    Image {
        id: picture
        anchors.fill: parent
        visible: !root.isText
        source: root.fallback ? Catalog.source(null, Quickshell.shellDir) : root.wanted
        onStatusChanged: if (status === Image.Error && !root.fallback) Qt.callLater(() => root.broken = root.wanted)
        fillMode: Image.PreserveAspectFit
        readonly property int physicalSize: Math.round(root.size * Screen.devicePixelRatio)
        sourceSize: root.compactLinux ? Qt.size(-1, -1) : Qt.size(Catalog.SIZE, Catalog.SIZE)
        asynchronous: !root.waitForPicture
        cache: true
        smooth: true
        mipmap: true
        layer.enabled: root.tint !== "" || root.fallback
        layer.smooth: true
        layer.mipmap: false
        layer.textureSize: root.compactLinux ? Qt.size(physicalSize, physicalSize) : Qt.size(Math.max(64, Math.ceil(width * Screen.devicePixelRatio * 3)), Math.max(64, Math.ceil(height * Screen.devicePixelRatio * 3)))
        layer.effect: ShaderEffect {
            property var source
            property color tint: root.tint || "#ffffff"
            fragmentShader: Quickshell.shellDir + "/components/bar-tint.frag.qsb"
        }
    }
}
