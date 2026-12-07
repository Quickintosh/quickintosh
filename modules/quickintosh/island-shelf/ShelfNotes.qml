import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
import Quickintosh.Render
Item{
 id:root
 objectName:'shelf-notes'
 property string selectedId:''
 property bool composing:false
 property string originalText:''
 readonly property var selected:NotesState.notes.find(n=>n.id===selectedId) || null
 readonly property bool editing:composing || selected!==null
 MarkdownEditor{id:formatting;editor:editor;onEdited:autoSave.restart()}
 property bool held:false
 function syncHold(){if(held!==editing){held=editing;ShelfState.interaction(held)}}
 onEditingChanged:syncHold()
 Component.onDestruction:{saveDraft();saveView();if(held)ShelfState.interaction(false)}
 function saveView(){if(selectedId && editing)NotesState.updateNoteView(selectedId,{cursor:editor.cursorPosition,scrollY:Math.max(0,editorScroll.contentItem.contentY)})}
 Timer{id:restoreView;interval:40;onTriggered:{if(!root.selected)return;const view=root.selected.view || {};editor.cursorPosition=Math.max(0,Math.min(editor.length,Number(view.cursor)||0));editorScroll.contentItem.contentY=Math.max(0,Math.min(Math.max(0,editorScroll.contentItem.contentHeight-editorScroll.contentItem.height),Number(view.scrollY)||0))}}
 function saveDraft(){if(!editing)return;if(!selectedId){if(!editor.text.trim())return;selectedId=NotesState.addNote(editor.text)}else if(selected && selected.text!==editor.text)NotesState.updateNote(selectedId,editor.text)}
 Timer{id:autoSave;interval:300;onTriggered:root.saveDraft()}
 onVisibleChanged:if(!visible){saveDraft();saveView()}
 function save(){saveDraft();saveView();autoSave.stop();composing=false;selectedId=''}
 function cancel(){saveView();autoSave.stop();if(composing && selectedId)NotesState.removeNote(selectedId);else if(selected)NotesState.updateNote(selectedId,originalText);composing=false;selectedId=''}

 ColumnLayout{anchors.fill:parent;spacing:9
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:qsTr('Notes');font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.title;font.weight:Font.DemiBold;color:ShelfStyle.primary}
   ShelfButton{flat:true;icon:root.editing ? 'notch/check.svg':'notch/edit-3.svg';accessibleLabel:root.editing ? qsTr('Save note'):qsTr('New note');onClicked:{if(root.editing)root.save();else{root.originalText='';root.composing=true;formatting.resetDocument();editor.forceActiveFocus()}}}
  }
  ListView{id:list;
   ScrollBar.vertical:ShelfScrollBar{}visible:!root.editing;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;model:NotesState.notes;spacing:6
   delegate:Rectangle{required property var modelData;width:Math.max(0,list.width-16);height:45;radius:16;color:area.containsMouse ? ShelfStyle.surfaceHover:ShelfStyle.surface
    ColumnLayout{anchors.fill:parent;anchors.leftMargin:12;anchors.rightMargin:12;anchors.topMargin:6;anchors.bottomMargin:6;spacing:2
     Text{Layout.fillWidth:true;text:modelData.text.split('\n')[0];textFormat:Text.PlainText;elide:Text.ElideRight;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold}
     Text{Layout.fillWidth:true;text:modelData.text.split('\n').slice(1).join(' ') || qsTr('Open note');textFormat:Text.PlainText;elide:Text.ElideRight;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:10}
    }
    MouseArea{id:area;anchors.fill:parent;hoverEnabled:true;onClicked:{root.originalText=modelData.text;root.selectedId=modelData.id;formatting.clearTypingStyle();editor.text=modelData.text;editor.forceActiveFocus();restoreView.restart()}}
   }
   Text{objectName:'notes-empty';visible:list.count===0;anchors.centerIn:parent;width:parent.width;horizontalAlignment:Text.AlignHCenter;wrapMode:Text.WordWrap;text:qsTr('Your quick notes appear here.');font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;color:ShelfStyle.secondary}
  }
  ShelfChoice{visible:root.editing;Layout.preferredWidth:170;model:[qsTr('Format'),qsTr('Text'),qsTr('Heading 1'),qsTr('Heading 2'),qsTr('Heading 3'),qsTr('Bold'),qsTr('Italic'),qsTr('Bulleted list'),qsTr('Numbered list'),qsTr('Checklist'),qsTr('Table')];onActivated:index=>{if(index)formatting.format(['','heading0','heading1','heading2','heading3','bold','italic','bullet','number','check','table'][index]);currentIndex=0;editor.forceActiveFocus()}}
  ScrollView{id:editorScroll;visible:root.editing;contentWidth:availableWidth;rightPadding:16;clip:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff;ScrollBar.vertical:ShelfScrollBar{}Layout.fillWidth:true;Layout.fillHeight:true
   TextArea{id:editor;textFormat:TextEdit.MarkdownText;onTextEdited:if(root.editing)autoSave.restart();wrapMode:TextEdit.Wrap;color:ShelfStyle.primary;selectionColor:'#66888888';font.family:ShelfStyle.textFamily;font.pixelSize:14;placeholderText:qsTr('Write a note…');background:Rectangle{radius:16;color:ShelfStyle.surface}}
  }
  RowLayout{visible:root.editing;Layout.fillWidth:true
   ShelfButton{flat:true;text:qsTr('Cancel');onClicked:root.cancel()}
   Item{Layout.fillWidth:true}
   ShelfButton{visible:!root.composing;flat:true;icon:'notch/trash-2.svg';accessibleLabel:qsTr('Delete note');onClicked:{autoSave.stop();if(root.selected)NotesState.removeNote(root.selected.id);root.composing=false;root.selectedId=''}}
  }
 }
}
