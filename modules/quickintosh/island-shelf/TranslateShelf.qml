import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
Item {
 id:root;objectName:'shelf-translate'
 property bool compact:false
 readonly property bool busy:job.running
 signal dismissed()
 property bool cancelled:false
 property string result:''
 property string error:''
 property string request:''
 property string initialText:ShelfState.translationText
 readonly property var codes:['pt','en','es','fr','de','it','ja','ko','zh','ru']
 readonly property var languages:['Português','English','Español','Français','Deutsch','Italiano','日本語','한국어','中文','Русский']
 function invalidate(){result='';error=''}
 function swap(){
  if(job.running || !source.currentIndex)return
  const from=source.currentIndex-1
  source.currentIndex=target.currentIndex+1
  target.currentIndex=from
  if(result)input.text=result
  invalidate()
 }
 function cancel(){cancelled=true;job.running=false;request=''}
 function run(){if(job.running || !input.text.trim())return;cancelled=false;invalidate();request=JSON.stringify({text:input.text,source:source.currentIndex===0 ? 'auto':codes[source.currentIndex-1],target:codes[target.currentIndex]});job.running=true}
 Process{id:job;command:[ShelfState.pythonExecutable,Quickshell.shellPath('island-shelf/translate_backend.py')];stdinEnabled:true
  onStarted:{write(root.request+'\n')}
  stdout:StdioCollector{onStreamFinished:{if(root.cancelled)return;root.request='';try{const response=JSON.parse(text);root.result=response.text || '';root.error=response.error || ''}catch(_){root.error=qsTr('Translation unavailable')}}}
 }
 onVisibleChanged:if(!visible)cancel()
 ColumnLayout{anchors.fill:parent;spacing:root.compact ? 6:12
  RowLayout{Layout.fillWidth:true
   Text{visible:!root.compact;Layout.fillWidth:true;text:qsTr('Quick Translate');font.family:ShelfStyle.displayFamily;font.pixelSize:20;font.weight:Font.DemiBold;color:ShelfStyle.primary}
   Text{Layout.fillWidth:root.compact;text:qsTr('Google Translate · Online');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12}
   ShelfButton{visible:root.compact;flat:true;implicitHeight:24;implicitWidth:24;icon:'notch/x.svg';accessibleLabel:qsTr('Close');onClicked:root.dismissed()}
  }
  RowLayout{Layout.fillWidth:true;spacing:6
   ShelfChoice{id:source;objectName:'translate-source';enabled:!job.running;Layout.fillWidth:true;Layout.preferredWidth:1;model:[qsTr('Automatic')].concat(root.languages);onActivated:root.invalidate()}
   ShelfButton{visible:!root.compact;text:'⇄';accessibleLabel:qsTr('Swap languages');enabled:!job.running && source.currentIndex>0;onClicked:root.swap()}
   Text{visible:root.compact;text:'→';color:ShelfStyle.secondary}
   ShelfChoice{id:target;objectName:'translate-target';enabled:!job.running;Layout.fillWidth:true;Layout.preferredWidth:1;model:root.languages;onActivated:root.invalidate()}
  }
  GridLayout{Layout.fillWidth:true;Layout.fillHeight:true;columns:root.width>=500 ? 2:1;columnSpacing:12;rowSpacing:12
   ScrollView{visible:!root.compact || (!root.result && !job.running);Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:1;Layout.preferredHeight:1;clip:true;rightPadding:16;contentWidth:availableWidth;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff;ScrollBar.vertical:ShelfScrollBar{}
    ShelfTextArea{id:input;objectName:'translate-input';readOnly:root.compact || job.running;text:root.initialText;textFormat:TextEdit.PlainText;Keys.onPressed:event=>{if(event.key===Qt.Key_Return && (event.modifiers & Qt.ControlModifier)){root.run();event.accepted=true}};onTextChanged:root.invalidate();placeholderText:qsTr('Enter text to translate…');font.pixelSize:16}
   }
   ScrollView{visible:!root.compact || !!root.result || job.running;Layout.fillWidth:true;Layout.fillHeight:true;Layout.preferredWidth:1;Layout.preferredHeight:1;clip:true;rightPadding:16;contentWidth:availableWidth;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff;ScrollBar.vertical:ShelfScrollBar{}
    ShelfTextArea{objectName:'translate-result';textFormat:TextEdit.PlainText;text:root.result;readOnly:true;placeholderText:job.running ? qsTr('Translating…'):qsTr('Translation');font.pixelSize:16}
   }
  }
  Text{visible:!!root.error;Layout.fillWidth:true;text:root.error;wrapMode:Text.Wrap;font.family:ShelfStyle.textFamily;font.pixelSize:12;color:'#ff827b'}
  RowLayout{Layout.fillWidth:true
   ShelfButton{objectName:'translate-clear';visible:!root.compact;text:qsTr('Clear');flat:true;enabled:!job.running;onClicked:{input.clear();root.invalidate()}}
   Item{Layout.fillWidth:true}
   ShelfButton{objectName:'translate-copy';text:qsTr('Copy');enabled:!!root.result;onClicked:ShelfState.send({action:'copyText',text:root.result})}
   ShelfButton{objectName:'translate-run';text:job.running ? qsTr('Cancel'):qsTr('Translate');selected:true;selectedColor:'#145ca0';enabled:job.running || !!input.text.trim();onClicked:job.running ? root.cancel():root.run()}
  }
 }
}
