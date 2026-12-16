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
    readonly property bool isText: !!options && options.logoType === "text"
    readonly property string wanted: Catalog.source(options, Quickshell.shellDir, inBar)
    property string broken: ""
    readonly property bool fallback: broken !== "" && broken === wanted
    readonly property bool apple: picture.source.toString().endsWith("/components/apple.png")
    implicitWidth: size
    implicitHeight: size
    Image {
        id: picture
        anchors.fill: parent
        visible: !root.isText
        source: root.fallback ? Catalog.source(null, Quickshell.shellDir) : root.wanted
        onStatusChanged: if (status === Image.Error && !root.fallback) Qt.callLater(() => root.broken = root.wanted)
        fillMode: Image.PreserveAspectFit
        // The Apple drawing is 200 pixels wide; the others have the full size.
        readonly property int physicalSize: Math.round(root.size * Screen.devicePixelRatio)
        sourceSize: root.compactLinux ? Qt.size(physicalSize, physicalSize) : root.apple ? Qt.size(200, 200) : Qt.size(Catalog.SIZE, Catalog.SIZE)
        asynchronous: !root.waitForPicture
        cache: true
        smooth: true
        mipmap: true
        layer.enabled: root.tint !== "" || root.fallback
        layer.smooth: true
        layer.mipmap: false
        layer.textureSize: root.compactLinux ? Qt.size(physicalSize, physicalSize) : Qt.size(Math.max(64, Math.ceil(width * Screen.devicePixelRatio * 3)), Math.max(64, Math.ceil(height * Screen.devicePixelRatio * 3)))
        // At 28 physical pixels the lower notch falls between sample rows.
        // Shift the texture within its transparent padding, keeping the slot centered.
        layer.sourceRect: root.apple && Math.round(height * Screen.devicePixelRatio) === 28
            ? Qt.rect(0, -0.45 / Screen.devicePixelRatio, width, height) : Qt.rect(0, 0, width, height)
        layer.effect: ShaderEffect {
            property var source
            property color tint: root.tint || "#ffffff"
            fragmentShader: Quickshell.shellDir + "/components/bar-tint.frag.qsb"
        }
    }
    Text {
        anchors.centerIn: parent
        visible: root.isText
        text: root.isText ? root.options.logoText || "" : ""
        textFormat: Text.PlainText
        color: root.tint || "#ffffff"
        font.family: "Symbols Nerd Font Mono"
        font.pixelSize: root.size
    }
}
