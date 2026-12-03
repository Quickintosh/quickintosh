import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
RowLayout {
 id: root
 property string value: '08:00'
 signal edited(string time)
 spacing: 5
 implicitHeight: 30
 Repeater {
  model: 2
  SpinBox {
   id: control
   required property int index
   property bool hours: index===0
   Layout.preferredWidth: 76
   editable: true
   palette.text:Theme.textPrimary
   palette.buttonText:Theme.textPrimary
   palette.button:Theme.fillHover
   palette.highlight:Theme.accent
   from: 0
   to: hours ? 23 : 59
   value: Number(root.value.split(':')[index]) || 0
   textFromValue: value => String(value).padStart(2,'0')
   onValueModified: {
    const values=root.value.split(':');values[index]=String(value).padStart(2,'0');root.edited(values.join(':'))
   }
   background: Rectangle { radius: 7; color: Theme.fillHover; border.width: 1; border.color: control.activeFocus ? Theme.accent : Theme.panelRim }
   contentItem: TextInput {
    text: control.textFromValue(control.value,control.locale)
    font.family: 'SF Pro Text';font.pixelSize: 13
    color: Theme.textPrimary
    horizontalAlignment: Text.AlignHCenter;verticalAlignment: Text.AlignVCenter
    readOnly: !control.editable
    validator: IntValidator { bottom:control.from;top:control.to }
    inputMethodHints: Qt.ImhDigitsOnly
   }
  }
 }
}
