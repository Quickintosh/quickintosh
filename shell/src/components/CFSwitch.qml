import qs.services as RenderPolicy
import Quickshell
import QtQuick
import QtQuick.Controls
import qs.components.glass
import qs.services

Switch {
    id: control
    text: I18n.tr("")

    property int switchHeight: 22
    property int switchWidth: 54
    readonly property real knobInset: Math.max(2, control.switchHeight * 0.085)
    readonly property real knobH0: control.switchHeight - 2 * control.knobInset
    readonly property real knobW0: Math.round(control.knobH0 * 1.6)


    indicator: TahoeIndicator {
        owner: control
        width: control.switchWidth
        height: control.switchHeight
    }
}
