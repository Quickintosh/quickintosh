import QtQuick
import qs.components as Tahoe
import "../design"
import qs.rosa.services
Item {
    id: wrapper
    property bool checked: false
    property color tint: Colors.accent
    signal toggled(bool value)
    implicitWidth: 46
    implicitHeight: 26
    Tahoe.TahoeSwitch {
        anchors.fill: parent
        checked: wrapper.checked
        indicator: Tahoe.TahoeIndicator { owner: parent; accent: wrapper.tint; width: wrapper.width }
        onToggled: { wrapper.checked = checked; Sfx.flip(checked); wrapper.toggled(checked) }
    }
}
