import QtQuick
import qs.services
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
Item {
 id:root
 objectName:'shelf-developer-tools'
 property string result:''
 property string error:''
 readonly property var catalog:[
  ['json',qsTr('Format JSON')],
  ['minify',qsTr('Minify JSON')],
  ['base64',qsTr('Encode Base64')],
  ['unbase64',qsTr('Decode Base64')],
  ['url',qsTr('Encode URL')],
  ['unurl',qsTr('Decode URL')],
  ['jwt',qsTr('Inspect JWT')],
  ['uuid',qsTr('Generate UUID')],
  ['sha256',qsTr('SHA-256')],
  ['sha512',qsTr('SHA-512')],
  ['html',qsTr('Escape HTML')],
  ['unhtml',qsTr('Unescape HTML')],
  ['hex',qsTr('Encode hex')],
  ['unhex',qsTr('Decode hex')],
  ['lines',qsTr('Sort lines')],
  ['unique',qsTr('Unique lines')],
  ['count',qsTr('Count text')],
  ['timestamp',qsTr('Unix timestamp')],
  ['qr',qsTr('Generate QR code')],
  ['base32',qsTr('Encode Base32')],
  ['unbase32',qsTr('Decode Base32')],
  ['base64url',qsTr('Encode Base64URL')],
  ['unbase64url',qsTr('Decode Base64URL')],
  ['jsonstring',qsTr('Quote JSON string')],
  ['unjsonstring',qsTr('Unquote JSON string')],
  ['sortjson',qsTr('Sort JSON keys')],
  ['sha3_256',qsTr('SHA3-256')],
  ['sha3_512',qsTr('SHA3-512')],
  ['blake2b',qsTr('BLAKE2b')],
  ['blake2s',qsTr('BLAKE2s')],
  ['sha384',qsTr('SHA-384')],
  ['sha224',qsTr('SHA-224')],
  ['iso',qsTr('ISO to Unix time')],
  ['upper',qsTr('Uppercase')],
  ['lower',qsTr('Lowercase')],
  ['trim',qsTr('Trim lines')],
  ['reverse',qsTr('Reverse lines')]
 ]
 readonly property var tools:catalog.map(row=>row[1])
 readonly property string operation:catalog[choice.currentIndex]?.[0] || 'json'
 property bool showResult:false
 property bool pending:false
 function run(){
  if(pending)return
  pending=true;error='';result=''
  ShelfState.send({action:'developerTool',operation:operation,text:input.text})
 }
 Connections {
  target:ShelfState
  function onDeveloperResult(text,error){
   if(!root.pending)return
   root.pending=false;root.result=text;root.error=error;root.showResult=!error
  }
 }
 ColumnLayout {
  anchors.fill:parent;spacing:6
  RowLayout {
   Layout.fillWidth:true;spacing:5
   Repeater {
    model:[['Base64',2],['JSON',0],[qsTr('Hash'),8],['QR',18]]
    delegate:ShelfButton {
     required property var modelData
     visible:root.width>=475
     text:modelData[0];selected:choice.currentIndex===modelData[1];enabled:!root.pending
     onClicked:choice.currentIndex=modelData[1]
    }
   }
   ShelfChoice {
    id:choice;objectName:'developer-tools';Layout.fillWidth:true;Layout.minimumWidth:0
    model:root.tools;enabled:!root.pending
    onCurrentIndexChanged:{root.showResult=false;root.result='';root.error=''}
   }
   ShelfButton{text:qsTr('Run');selected:true;enabled:!root.pending;onClicked:root.run()}
  }
  RowLayout {
   Layout.fillWidth:true
   ShelfButton{text:qsTr('Input');selected:!root.showResult;onClicked:{root.showResult=false;input.forceActiveFocus()}}
   ShelfButton{text:qsTr('Result');selected:root.showResult;onClicked:root.showResult=true}
   Item{Layout.fillWidth:true}
   ShelfButton {
    flat:true;icon:'copy';enabled:root.result.length>0 && root.result.length<=1048576
    accessibleLabel:root.operation==='qr' ? qsTr('Copy PNG data URL'):qsTr('Copy result')
    onClicked:ShelfState.send({action:'copyText',text:root.result})
   }
  }
  ScrollView {
   visible:!root.showResult;clip:true;Layout.fillWidth:true;Layout.fillHeight:true;contentWidth:availableWidth
   ShelfTextArea {
    id:input;objectName:'developer-input';textFormat:TextEdit.PlainText
    placeholderText:qsTr('Paste text here. Processing stays on this computer.')
    wrapMode:TextEdit.Wrap;color:'white';font.family:'SF Mono';font.pixelSize:12;selectByMouse:true
    Keys.onPressed:event=>{if(event.key===Qt.Key_Return && event.modifiers&Qt.ControlModifier){root.run();event.accepted=true}}
   }
  }
  ScrollView {
   visible:root.showResult && root.operation!=='qr';clip:true;Layout.fillWidth:true;Layout.fillHeight:true;contentWidth:availableWidth
   ShelfTextArea {
    objectName:'developer-result';text:root.result;textFormat:TextEdit.PlainText
    readOnly:true;selectByMouse:true;wrapMode:TextEdit.Wrap;color:'#e5e5eb';font.family:'SF Mono';font.pixelSize:12
   }
  }
  Image {
   visible:root.showResult && root.operation==='qr';Layout.fillWidth:true;Layout.fillHeight:true
   Layout.minimumHeight:0;Layout.minimumWidth:0;fillMode:Image.PreserveAspectFit;smooth:false;cache:false
   source:visible && root.result.startsWith('data:image/png;base64,') ? root.result:''
   Accessible.name:qsTr('QR code')
  }
  Text {
   Layout.fillWidth:true;textFormat:Text.PlainText
   text:root.error || (root.operation==='jwt' ? qsTr('Decoded only. The signature is not verified.'):
    root.operation==='qr' ? qsTr('Up to 105 UTF-8 bytes · Copy as PNG data URL'):
    root.operation==='iso' ? qsTr('Missing time zone defaults to UTC'):qsTr('Local processing'))
   color:root.error ? '#ff827b':'#9999a3';font.family:ShelfStyle.textFamily;font.pixelSize:11;elide:Text.ElideRight
  }
 }
}
