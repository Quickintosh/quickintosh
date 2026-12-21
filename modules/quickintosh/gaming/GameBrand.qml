pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import qs.services
import "components/logo"

// The system menu and QuickGaming share the same mask and tint shader. Keep
// the product mark independent of the user's custom menu picture.
Item {
    id: brand
    property color ink: Theme.textPrimary
    property real size: 28
    property bool wordmark: true
    implicitHeight: Math.ceil(size * 1.25)
    implicitWidth: Math.ceil(size * 0.91 + (wordmark ? size * 0.34 + title.implicitWidth : 0))
    Accessible.role: Accessible.Graphic
    Accessible.name: "QuickGaming"
    LogoMark {
        anchors.verticalCenter: parent.verticalCenter
        x: Math.round((brand.size * .91 - width) / 2)
        size: Math.round(brand.size * 512 / 308)
        width: size
        height: size
        waitForPicture: true
        options: ({logoType: "image", logoSource: Quickshell.shellDir + "/components/logo/quickintosh.png"})
        tint: String(brand.ink)
    }
    Text {
        id: title
        visible: brand.wordmark
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right
        text: "QuickGaming"
        font.family: "SF Pro Display"
        font.pixelSize: Math.round(brand.size * .84)
        font.weight: Font.DemiBold
        font.letterSpacing: -brand.size * .022
        color: brand.ink
        Accessible.ignored: true
    }
}
