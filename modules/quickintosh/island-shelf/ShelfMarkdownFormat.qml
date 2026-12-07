import QtQuick

ShelfChoice {
 property var formatter:null
 model:[qsTr('Format'),qsTr('Text'),qsTr('Heading 1'),qsTr('Heading 2'),qsTr('Heading 3'),qsTr('Bold'),qsTr('Italic'),qsTr('Bulleted list'),qsTr('Numbered list'),qsTr('Checklist'),qsTr('Table')]
 onActivated:index=>{
  if(index && formatter)formatter.format(['','heading0','heading1','heading2','heading3','bold','italic','bullet','number','check','table'][index])
  currentIndex=0
  if(formatter && formatter.editor)formatter.editor.forceActiveFocus()
 }
}
