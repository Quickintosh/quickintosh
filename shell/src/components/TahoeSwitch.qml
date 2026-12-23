import QtQuick
import QtQuick.Controls.Basic

Switch {
    id: toggle
    padding: 0
    implicitWidth: 46
    implicitHeight: 26
    indicator: TahoeIndicator {
        owner: toggle
        width: Math.min(46, toggle.width)
        height: Math.min(21, toggle.height)
    }
}
