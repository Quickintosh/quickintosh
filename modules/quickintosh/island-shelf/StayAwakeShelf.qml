import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.services
Item {
 id:root;objectName:'shelf-awake'
 property bool custom:false
 ColumnLayout {anchors.fill:parent;spacing:16
  RowLayout {Layout.fillWidth:true;spacing:10
   ShelfIcon {size:22;icon:'coffee';color:ShelfState.awakeActive ? '#ff9f0a':ShelfStyle.secondary}
   Text {Layout.fillWidth:true;text:qsTr('Stay Awake');color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:20;font.weight:Font.DemiBold}
   ShelfButton {objectName:'awake-custom';icon:'sliders';flat:true;accessibleLabel:qsTr('Custom duration');onClicked:root.custom=!root.custom}
   ShelfButton {objectName:'awake-stop';text:qsTr('Stop');enabled:ShelfState.awakeActive;onClicked:ShelfState.keepAwake(0)}
  }
  Text {Layout.fillWidth:true;text:!ShelfState.awakeActive ? qsTr('Keep automatic screen and system idle sleep paused.'):ShelfState.awakeUntil>0 ? qsTr('%1 minutes remaining').arg(KeepAwake.remainingMinutes):qsTr('Until you stop it');color:ShelfState.awakeActive ? ShelfStyle.primary:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:15;wrapMode:Text.Wrap}
  RowLayout {Layout.fillWidth:true;spacing:8;visible:!root.custom && root.width>=420
   Repeater {model:[15,30,60,120]
    delegate:ShelfButton {required property int modelData;objectName:'awake-'+modelData;Layout.fillWidth:true;text:modelData<60 ? qsTr('%1 min').arg(modelData):qsTr('%1 hr').arg(modelData/60);onClicked:ShelfState.keepAwake(modelData)}
   }
   ShelfButton {objectName:'awake-indefinite';Layout.fillWidth:true;text:qsTr('Indefinitely');selected:ShelfState.awakeActive && ShelfState.awakeUntil===0;onClicked:ShelfState.keepAwake(-1)}
  }
  RowLayout {Layout.fillWidth:true;spacing:8;visible:root.custom || root.width<420
   TextField {id:minutes;objectName:'awake-custom-minutes';Layout.preferredWidth:64;implicitHeight:32;text:'60';validator:IntValidator{bottom:1;top:480}
    inputMethodHints:Qt.ImhDigitsOnly;horizontalAlignment:TextInput.AlignHCenter;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:13;selectByMouse:true;Accessible.name:qsTr('Minutes from 1 to 480');background:Rectangle{radius:8;color:ShelfStyle.surface;border.width:1;border.color:'#28ffffff'}}
   Text {text:qsTr('min');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12}
   ShelfButton {objectName:'awake-custom-start';text:qsTr('Start');enabled:minutes.acceptableInput;onClicked:ShelfState.keepAwake(Number(minutes.text))}
   Item {Layout.fillWidth:true}
   ShelfButton {text:qsTr('Indefinitely');selected:ShelfState.awakeActive && ShelfState.awakeUntil===0;onClicked:ShelfState.keepAwake(-1)}
  }
  Text {Layout.fillWidth:true;text:ShelfState.awakeError || qsTr('Manual sleep and locking remain available. Timed sessions keep their original deadline after a shell restart.');wrapMode:Text.Wrap;color:ShelfState.awakeError ? '#ffb4aa':ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
  Item {Layout.fillHeight:true}
 }
}
