import QtQuick
import QtQuick.Layouts
import qs.settingsapp
Item{
 id:root
 property alias routeIcon:control.routeIcon
 property alias text:control.label
 property alias description:control.description
 property alias checked:control.checked
 signal toggled(bool value)
 Layout.fillWidth:true;implicitHeight:control.implicitHeight
 SettingsRow{id:control;anchors.fill:parent;kind:'switch';separator:true;onToggled:value=>root.toggled(value)}
}
