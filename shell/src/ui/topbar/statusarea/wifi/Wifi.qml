import qs.rosa.services as Rosa
import qs.components
import QtQuick.Window
import qs.services
import QtQuick
import QtQuick.VectorImage
import Quickshell
import Quickshell.Io

Item {
    id: root

    property int iconSize: 16
    property string color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")

    readonly property int networkStrength: {
        const network = NetworkManager.active
        if (!network) return 0
        return !NetworkManager.simulating && Rosa.Network.connected && Rosa.Network.ssid === network.ssid
            ? Rosa.Network.strength : network.strength
    }
    readonly property bool warning: NetworkManager.wifiEnabled && !NetworkManager.simulating && Wired.wifiError
    readonly property bool online: !!NetworkManager.active && (NetworkManager.simulating || !Wired.wifi || Wired.wifi.connected)
    opacity: online || warning ? 1 : 0.4
    readonly property string networkIcon: {
        if (!online && !warning) return "nm-signal-100-symbolic.png"
        if (networkStrength >= 85) return "nm-signal-100-symbolic.png"
        if (networkStrength >= 60) return "nm-signal-66-symbolic.png"
        if (networkStrength >= 30) return "nm-signal-33-symbolic.png"
        return "nm-signal-0-symbolic.png"
    }

    implicitWidth: iconSize
    implicitHeight: iconSize

    Image {
        // Keep icon textures above physical resolution without reducing the existing 64px budget.
        layer.smooth: true
        layer.mipmap: true
        layer.textureSize: Qt.size(Math.ceil(width*Screen.devicePixelRatio*4), Math.ceil(height*Screen.devicePixelRatio*4))

        source: "../../../../assets/icons/wifi/" + networkIcon
        width: root.iconSize
        height: root.iconSize
        anchors.centerIn: parent
        smooth: true
            layer.enabled:true
            layer.effect:ShaderEffect {property var source;property color tint:TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right");fragmentShader:Quickshell.shellDir+"/components/bar-tint.frag.qsb"}
    }

    ConnectionIcon {
        visible: root.warning
        anchors.centerIn: parent
        anchors.horizontalCenterOffset: 5
        anchors.verticalCenterOffset: 4
        icon: "link-error.png"
        size: 8
        color: root.color
    }
}
