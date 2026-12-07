import QtQuick
import qs.services
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Dialogs
import Quickintosh.Render
Item{
 id:root;objectName:'shelf-vault'
 property string note:''
 property string modified:''
 property bool dirty:false
 property bool loading:false
 property bool held:false
 property bool sourceMode:false
 function needsSource(text){return /\[\[|<!--[\s\S]*|<\/?[A-Za-z][^>]*>|^>\s*\[!|\^[-\w]+\s*$|^---\s*$|\$[^\n]+\$|\[\^[^\]]+\]/m.test(text)}
 function loadText(text){sourceMode=needsSource(text);formatting.clearTypingStyle();editor.text=text}
 function switchMode(){const text=editor.text;if(sourceMode && needsSource(text))return;sourceMode=!sourceMode;editor.text=text}
 function saveNote(){
  if(!sourceMode && needsSource(editor.getText(0,editor.length))){
   const text=editor.text.replace(/\\(?=\[\[|!\[\[|<!--|<\/?[A-Za-z])/g,'')
   sourceMode=true;editor.text=text;return
  }
  ShelfState.send({action:'vaultSave',name:note,text:editor.text,modified:modified})
 }
 MarkdownEditor{id:formatting;editor:root.sourceMode ? null:editor;onEdited:if(root.note && !root.loading)root.dirty=true}
 onDirtyChanged:{if(held!==dirty){held=dirty;ShelfState.interaction(held)}}
 Component.onDestruction:if(held)ShelfState.interaction(false)
 function open(name){if(dirty)return;loading=true;ShelfState.send({action:'vaultRead',name:name})}
 Component.onCompleted:ShelfState.send({action:'vaultList'})
 Connections{target:ShelfState;function onVaultNote(name,text,modified){root.note=name;root.modified=modified;root.loadText(text);root.dirty=false;root.loading=false}
  function onVaultUpdate(name,text,modified){if(root.dirty || root.loading || root.note!==name)return;root.modified=modified;root.loadText(text);root.dirty=false}
 }
 Timer{interval:2000;repeat:true;running:root.visible && !!root.note && !root.dirty && !root.loading && ShelfState.ready;onTriggered:ShelfState.send({action:'vaultPoll',name:root.note,modified:root.modified})}
 FolderDialog{id:folder;title:qsTr('Choose your Obsidian vault');onAccepted:ShelfState.send({action:'vaultSelect',path:String(selectedFolder)})}
 ColumnLayout{anchors.fill:parent;spacing:8
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:root.note || qsTr('Obsidian · Markdown vault');elide:Text.ElideMiddle;color:'white';font.family:ShelfStyle.displayFamily;font.pixelSize:16;font.weight:Font.DemiBold}
   ShelfButton{flat:true;text:qsTr('Choose vault');enabled:!root.dirty;onClicked:folder.open()}
   ShelfButton{visible:root.note!=='';flat:true;text:root.sourceMode ? qsTr('Rich text'):qsTr('Source');enabled:!root.sourceMode || !root.needsSource(editor.text);onClicked:root.switchMode()}
   ShelfButton{visible:root.note!=='';text:qsTr('Save');selected:true;enabled:root.dirty;onClicked:root.saveNote()}
  }
  RowLayout{Layout.fillWidth:true;Layout.fillHeight:true;spacing:12
   ListView{id:notes;Layout.preferredWidth:170;
    ScrollBar.vertical:ShelfScrollBar{}Layout.fillHeight:true;clip:true;spacing:4;model:ShelfState.vaultInfo.notes || []
    delegate:ItemDelegate{required property var modelData;width:Math.max(0,notes.width-16);height:34;enabled:!root.dirty;onClicked:root.open(modelData.name)
     contentItem:Text{text:parent.modelData.name.replace(/\.md$/,'');elide:Text.ElideMiddle;color:'white';font.family:ShelfStyle.textFamily;font.pixelSize:12;verticalAlignment:Text.AlignVCenter}
     background:Rectangle{radius:9;color:root.note===parent.modelData.name ? '#307aff':'#15ffffff'}
    }
   }
   ColumnLayout{Layout.fillWidth:true;Layout.fillHeight:true;spacing:8
    ShelfMarkdownFormat{visible:root.note!=='' && !root.sourceMode;Layout.preferredWidth:170;formatter:formatting}
    ScrollView{clip:true;contentWidth:availableWidth;rightPadding:16;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff;ScrollBar.vertical:ShelfScrollBar{} Layout.fillWidth:true;Layout.fillHeight:true
     ShelfTextArea{id:editor;enabled:root.note!=='';textFormat:root.sourceMode ? TextEdit.PlainText:TextEdit.MarkdownText;wrapMode:TextEdit.Wrap;selectByMouse:true;placeholderText:ShelfState.vaultInfo.path ? qsTr('Choose a note'):qsTr('Choose a vault. Files remain in your existing Markdown folder.');color:'white';font.family:ShelfStyle.textFamily;font.pixelSize:14;onTextEdited:if(root.note && !root.loading)root.dirty=true}
    }
   }
  }
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:root.dirty ? qsTr('Unsaved changes'):ShelfState.vaultInfo.path || qsTr('No vault selected');elide:Text.ElideMiddle;color:'#aaaab3';font.family:ShelfStyle.textFamily;font.pixelSize:11}
   ShelfButton{visible:root.dirty;flat:true;text:qsTr('Discard');onClicked:{root.dirty=false;root.open(root.note)}}
   ShelfButton{visible:!root.dirty && !!ShelfState.vaultInfo.path;flat:true;text:qsTr('Refresh');onClicked:ShelfState.send({action:'vaultList'})}
  }
 }
}
