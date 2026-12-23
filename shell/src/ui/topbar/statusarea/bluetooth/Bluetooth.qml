import QtQuick.Window
import qs.services
import QtQuick
import QtQuick.VectorImage
import Quickshell
import Quickshell.Bluetooth

Item {
    id: root

    property int iconSize: 14
    property string color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")
    property var adapter: Bluetooth.defaultAdapter
    property bool bluetoothOn: adapter ? adapter.enabled : false

    implicitWidth: iconSize
    implicitHeight: iconSize

    Image {
        // Keep icon textures above physical resolution without reducing the existing 64px budget.
        layer.smooth: true
        layer.mipmap: true
        layer.textureSize: Qt.size(Math.ceil(width*Screen.devicePixelRatio*4), Math.ceil(height*Screen.devicePixelRatio*4))

        source: Qt.resolvedUrl(Quickshell.shellDir + "/assets/icons/connections/bluetooth.png")
        width: root.iconSize
        height: root.iconSize
        anchors.centerIn: parent
        smooth: true; mipmap: true
            layer.enabled:true
            layer.effect:ShaderEffect {property var source;property color tint:TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right");fragmentShader:Quickshell.shellDir+"/components/bar-tint.frag.qsb"}
        opacity: bluetoothOn ? 1.0 : 0.4
    }
}
