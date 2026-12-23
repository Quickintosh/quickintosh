import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.components
import qs.services
ColumnLayout {
 id:root
 objectName:'cloud-field-'+field.name
 required property var field
 property string value:''
 property bool showLabel:true
 signal edited(string value)
 signal accepted()
 property bool custom:false
 onFieldChanged:custom=false
 readonly property var examples:field.examples || []
 readonly property bool choice:examples.length>0
 readonly property int index:examples.findIndex(v=>v.value===value)
 Layout.fillWidth:true;spacing:6
 Text {visible:root.showLabel;Layout.fillWidth:true;text:I18n.tr(root.field.label)+(root.field.required ? ' *':'');textFormat:Text.PlainText;color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:13;wrapMode:Text.WordWrap}
 Loader {
  Layout.fillWidth:true
  Layout.preferredHeight:item ? item.implicitHeight:32
  sourceComponent:root.choice ? choiceControl:root.field.type==='bool' ? booleanControl:textControl
 }
 Component {id:choiceControl;ColumnLayout {
  spacing:6
  TahoeCombo {Layout.fillWidth:true;model:root.examples.map(v=>I18n.tr(v.label)).concat(root.field.exclusive ? []:[I18n.tr('Other…')]);currentIndex:root.index>=0 ? root.index:root.custom ? root.examples.length:-1;displayText:currentIndex<0 ? I18n.tr('Choose…'):currentText;onActivated:index=>{root.custom=index>=root.examples.length;root.edited(root.examples[index]?.value || '')}}
  TahoeField {Layout.fillWidth:true;visible:!root.field.exclusive && (root.custom || root.index<0 && root.value!=='');text:root.value;placeholderText:I18n.tr('Enter a value');Accessible.name:I18n.tr(root.field.label);selectByMouse:true;echoMode:root.field.secret ? TextInput.Password:TextInput.Normal;onTextEdited:root.edited(text);onAccepted:root.accepted()}
 }}
 Component {id:booleanControl;TahoeCombo {model:[I18n.tr('No'),I18n.tr('Yes')];currentIndex:root.value==='true' ? 1:0;onActivated:index=>root.edited(index===1 ? 'true':'false')}}
 Component {id:textControl;TahoeField {
  text:root.value;selectByMouse:true
  echoMode:root.field.secret ? TextInput.Password:TextInput.Normal
  inputMethodHints:root.field.secret ? Qt.ImhHiddenText | Qt.ImhNoPredictiveText:Qt.ImhNone
  Accessible.name:I18n.tr(root.field.label)
  placeholderText:root.field.hasSavedCredentials ? I18n.tr('Leave blank to keep saved credentials.'):root.field.name==='url' ? 'https://…':root.field.name==='host' ? 'server.example.com':''
  maximumLength:root.field.name==='name' ? 100:32768
  onTextEdited:root.edited(text)
  onAccepted:root.accepted()
 }}
}
