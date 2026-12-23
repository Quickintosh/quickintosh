import QtQuick
import qs.services

ShelfChoice {
 property var formatter:null
 model:[I18n.tr('Format'),I18n.tr('Text'),I18n.tr('Heading 1'),I18n.tr('Heading 2'),I18n.tr('Heading 3'),I18n.tr('Bold'),I18n.tr('Italic'),I18n.tr('Bulleted list'),I18n.tr('Numbered list'),I18n.tr('Checklist'),I18n.tr('Table')]
 onActivated:index=>{
  if(index && formatter)formatter.format(['','heading0','heading1','heading2','heading3','bold','italic','bullet','number','check','table'][index])
  currentIndex=0
  if(formatter && formatter.editor)formatter.editor.forceActiveFocus()
 }
}
