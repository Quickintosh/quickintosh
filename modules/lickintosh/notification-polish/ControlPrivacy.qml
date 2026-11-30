import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.components.glass
BoxGlass{
 id:root
 readonly property var entry:MediaCaptureState.entries[0] || null
 implicitWidth:contents.implicitWidth+20;implicitHeight:26;radius:13
 RowLayout{id:contents;anchors.fill:parent;anchors.leftMargin:10;anchors.rightMargin:10;spacing:6
  Rectangle{Layout.preferredWidth:5;Layout.preferredHeight:5;radius:2.5;color:MediaCaptureState.indicatorColor;Layout.alignment:Qt.AlignVCenter}
  Text{Layout.fillWidth:true;elide:Text.ElideRight;text:root.entry ? I18n.tr(root.entry.label):'';color:Theme.textPrimary;font.pixelSize:12;verticalAlignment:Text.AlignVCenter}
 }
 MouseArea{anchors.fill:parent;cursorShape:Qt.PointingHandCursor;onClicked:SettingsLauncher.open('privacy')}
}
