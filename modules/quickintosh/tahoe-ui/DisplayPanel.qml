import QtQuick
import Quickshell
import qs.components
import qs.services

Item {
    id: panel
    signal closeRequested()
    readonly property int panelWidth: 300
    implicitHeight: 68
    Text {
        id: title
        x: 16; y: 10; width: parent.width - 32
        readonly property string modelName: QsWindow.window?.screen?.model || ""
        text: modelName && modelName.toLowerCase() !== "unknown" ? modelName : I18n.tr("Display")
        elide: Text.ElideRight
        font.pixelSize: 13
        font.weight: Font.DemiBold
        color: Theme.textPrimary
    }
    GalleryPngIcon {
        x: 14; y: 40; size: 12
        iconName: "sun"; foreground: Theme.textSecondary
    }
    TahoeSlider {
        objectName: "display-brightness-slider"
        x: 34; y: 30; width: parent.width - 74
        Accessible.name: title.text
        autoHideHandle: true
        value: BrightnessController.value
        enabled: BrightnessController.available
        onMoved: BrightnessController.set(value)
    }
    GalleryPngIcon {
        x: parent.width - 32; y: 37; size: 18
        iconName: "sun"; foreground: Theme.textSecondary
    }
}
