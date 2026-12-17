import QtQuick
import QtTest
import qs.services
Item {
 width:500;height:500
 TahoeCombo{id:c;x:150;y:100;width:180;model:['75%','90%','100%','110%','125%','150%','175%','200%'];currentIndex:2}
 property int preference:2
 TahoeCombo{id:bound;x:150;y:220;width:180;model:[1,2,3,4];currentIndex:parent.preference;onActivated:i=>parent.preference=i}
 SignalSpy{id:activated;target:c;signalName:'activated'}
 TestCase{name:'NumericCombo';when:windowShown
 function init(){c.popup.close();c.model=['75%','90%','100%','110%','125%','150%','175%','200%'];c.currentIndex=2;activated.clear()}
 function test_external_selection_stays_bound(){preference=2;compare(bound.currentIndex,2);bound.choosePosition(0);compare(preference,3);preference=1;compare(bound.currentIndex,1)}
 function test_icons_and_palette(){
  c.iconSources=["../assets/control-gallery/check.png","","../assets/control-gallery/expand_more.png"]
  const icon=findChild(c,"choice-current-icon")
  tryCompare(icon,"status",Image.Ready)
  c.popup.open();wait(30)
  const row=findChild(c.popup.contentItem,"choice-2")
  const listed=findChild(row,"choice-icon-2")
  tryCompare(listed,"status",Image.Ready);compare(listed.source,icon.source)
  compare(row.background.color,Qt.color("#201061"));compare(c.highlightText,Qt.color("white"))
  AppearanceState.wallpaperAccent="#f8e070"
  tryCompare(row.background,"color",Qt.color("#f8e070"));compare(c.highlightText,Qt.color("black"))
  c.popup.close();c.iconSources=[]
  tryCompare(icon,"visible",false)
 }
 function test_empty_and_long_names(){
  c.model=[];c.currentIndex=-1;compare(c.count,0)
  c.model=['A very long browser name that needs eliding','Browser B'];c.currentIndex=0
  c.popup.open();wait(30)
  const row=findChild(c.popup.contentItem,"choice-0");verify(row.width<=c.popup.width)
  c.choosePosition(1);compare(c.currentText,'Browser B')
 }
 function test_order(){compare(JSON.stringify(c.popupOrder),'[7,6,5,4,3,2,1,0]')}
 function test_click_keeps_original_index(){
  c.popup.open();wait(25)
  const row=findChild(c.popup.contentItem,'choice-0');verify(row!==null)
  mouseClick(row,row.width/2,row.height/2)
  tryCompare(c,'currentIndex',0);compare(c.currentText,'75%');compare(activated.signalArguments[0][0],0)
 }
 function test_keyboard_descends_from_top(){c.forceActiveFocus();keyClick(Qt.Key_Down);compare(c.currentText,'90%');keyClick(Qt.Key_Up);compare(c.currentText,'100%')}
 function test_popup_keyboard_keeps_value(){c.forceActiveFocus();c.popup.open();wait(20);keyClick(Qt.Key_Down);keyClick(Qt.Key_Return);tryCompare(c,'currentText','90%')}
 function test_value_roles(){c.textRole='label';c.valueRole='value';c.model=[{label:'75%',value:.75},{label:'100%',value:1}];compare(JSON.stringify(c.popupOrder),'[1,0]');c.choosePosition(1);compare(c.currentValue,.75);c.textRole='';c.valueRole=''}
 function test_mixed_and_resolution(){
  c.model=['Auto','60 Hz','144 Hz','200 Hz'];compare(JSON.stringify(c.popupOrder),'[0,3,2,1]')
  c.model=['1280x720','1920x1080','3840x2160'];compare(JSON.stringify(c.popupOrder),'[2,1,0]')
  c.model=['Bottom','Top','Left','Right'];compare(JSON.stringify(c.popupOrder),'[0,1,2,3]')
 }
 }
}