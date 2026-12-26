import qs.startup as Startup
import QtQuick
import QtQuick.Effects
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
Scope {
 id:app
 readonly property color accent:Theme.accent
 readonly property color accentInk:accent.r*.299+accent.g*.587+accent.b*.114>.59 ? '#16161a':'#ffffff'
 readonly property bool motion:!SettingsPreferences.accessibility.reduceMotion
 readonly property string symbols:Quickshell.shellDir+'/assets/organizer/'
 property bool opened:false
 property bool ready:false
 property var pending:[]
 property var state:({value:'0',rawValue:'0',expression:'',history:[],mode:'basic',degrees:true,base:10,bits:64,rpn:false,stack:[],memory:'0',bases:{},units:{},notes:''})
 property var selectedHistory:null
 property var history:[]
 property bool historyShown:false
 property bool converting:false
 property bool second:false
 property string conversion:''
 property string category:'Length'
 property string sourceUnit:'m'
 property string targetUnit:'km'
 property var noteResults:[]
 property var rates:({})
 property string rateDate:''
 property string currencyError:''
 property var currencies:['EUR','USD','BRL','GBP','JPY','CAD','AUD','CHF','CNY','INR','KRW','MXN']
 readonly property bool light:Theme.isLight
 readonly property color ink:light ? '#252525':'#ffffff'
 readonly property color secondaryInk:light ? '#80252525':'#a0ffffff'
 readonly property var categories:Object.keys(state.units || {}).concat(['Currency'])
 readonly property var units:category==='Currency' ? currencies:(state.units?.[category] || [])
 function tr(value){return I18n.tr(value)}
 function open(){const wasOpen=opened,restoring=windowControls.restore();opened=true;Qt.callLater(()=>keyboard.forceActiveFocus());if(wasOpen && !restoring)windowControls.focusWindow()}
 function send(data){if(!ready){pending=pending.concat([data]);return}worker.write(JSON.stringify(data)+'\n')}
 function key(value){send({action:'key',key:value})}
 function changeMode(mode){converting=false;send({action:'mode',mode:mode});modeMenu.close();Qt.callLater(()=>keyboard.forceActiveFocus())}
 function copy(value){copyProcess.command=['wl-copy','--',String(value)];copyProcess.running=true}
 function unitChanged(){conversionDelay.restart()}
 function refreshConversion(){
  if(!converting)return
  if(category==='Currency'){
   if(!rates[sourceUnit] || !rates[targetUnit]){conversion='—';return}
   conversion=String(Number(state.rawValue)*rates[targetUnit]/rates[sourceUnit]);return
  }
  send({action:'convert',category:category,source:sourceUnit,target:targetUnit})
 }
 function resetUnits(){sourceUnit=units[0] || '';targetUnit=units[Math.min(1,units.length-1)] || '';unitChanged();if(category==='Currency' && Object.keys(rates).length===0)ratesProcess.running=true}
 onCategoryChanged:resetUnits()
 onSourceUnitChanged:unitChanged()
 onTargetUnitChanged:unitChanged()
 onConvertingChanged:if(converting){resetUnits();unitChanged()}
 function formatted(value){
  if(state.mode==='programmer')return value
  const parts=String(value).split('.');if(parts[0].indexOf('e')>=0)return value
  const decimal=I18n.lang.startsWith('pt') ? ',':'.',group=decimal===',' ? '.':','
  return parts[0].replace(/\B(?=(\d{3})+(?!\d))/g,group)+(parts.length>1 ? decimal+parts[1]:'')
 }
  function execute(action:string):void{
   if(['basic','scientific','programmer','notes'].includes(action)){app.changeMode(action);app.open()}
   else if(action==='history')app.historyShown=!app.historyShown
   else if(action==='convert')app.converting=!app.converting
   else if(action==='rpn')app.send({action:'rpn'})
   else if(action==='copy')app.copy(app.state.rawValue)
   else if(action==='paste')pasteProcess.running=true
   else if(action==='clear')app.key('AC')
   else if(action==='minimize')windowControls.minimize()
   else if(action==='maximize')windowControls.toggleMaximize()
   else if(action==='close')app.opened=false
  }

 IpcHandler {target:'calculator'
  function open():void{app.open()}
  function command(action:string):void{app.execute(action)}

  function status():string{return JSON.stringify({opened:app.opened,ready:app.ready,mode:app.state.mode,value:app.state.rawValue,history:app.state.history.length})}
 }
 Process {id:worker;running:true;command:['@@quickLookPython@@/bin/python3',Quickshell.shellDir+'/calculator/engine.py']
  stdinEnabled:true
  stdout:SplitParser {onRead:line=>{try{
   const reply=JSON.parse(line)
   if(reply.conversion!==undefined){app.conversion=reply.conversion;return}
   if(reply.noteResults!==undefined){app.noteResults=reply.noteResults;return}
   if(JSON.stringify(reply.history)!==JSON.stringify(app.state.history)){const now=Date.now()/1000;app.history=(reply.history || []).map(item=>Object.assign({},item,{group:app.tr(now-item.time<86400 ? 'Today':now-item.time<7*86400 ? 'Previous 7 Days':'Previous 30 Days')}))}
   app.state=reply
   if(!app.ready){app.ready=true;const requests=app.pending;app.pending=[];for(const request of requests)app.send(request)}
   app.unitChanged()
  }catch(error){console.warn('Calculator response:',error)}}}
  onExited:{app.ready=false;app.state=Object.assign({},app.state,{error:app.tr('Calculator unavailable')});workerRetry.restart()}
 }
 Timer{id:windowSizeDelay;interval:16;onTriggered:{
  // A mode/history change must never resize a maximized or minimized window.
  if(!app.opened || !window.backingWindowVisible || windowControls.maximized || windowControls.minimized)return
  window.initialSizeApplied=true
  if(windowControls.hyprlandSession)windowControls.resize(window.preferredWidth,window.preferredHeight)
 }}
 Timer{id:workerRetry;interval:1000;onTriggered:worker.running=true}
 Process{id:copyProcess}
 Process{id:pasteProcess;command:['wl-paste','--no-newline'];stdout:StdioCollector{onStreamFinished:app.send({action:'paste',text:text})}}
 Process{id:ratesProcess;command:['@@quickLookPython@@/bin/python3',Quickshell.shellDir+'/calculator/rates.py'];stdout:StdioCollector{onStreamFinished:{try{const data=JSON.parse(text);app.rates=data.rates || {};if(Object.keys(app.rates).length)app.currencies=Object.keys(app.rates).sort();app.rateDate=data.date || '';app.currencyError=data.error || '';app.unitChanged()}catch(_){app.currencyError=app.tr('Rates unavailable')}}}}
 Timer{id:conversionDelay;interval:30;onTriggered:app.refreshConversion()}
 Timer{id:notesDelay;interval:350;onTriggered:app.send({action:'notes',text:notes.text})}
 component CalcButton:AbstractButton {
  id:button
  required property string label
  property string keyValue:label
  property bool orange:false
  property bool utility:false
  property real textSize:26
  implicitWidth:64;implicitHeight:64
  focusPolicy:Qt.NoFocus
  opacity:enabled ? 1:.35
  Accessible.name:label
  background:Rectangle {
   radius:Math.min(width,height)/2
   color:button.orange ? (button.down ? '#ffd28a':'#ff9f0a'):button.down ? (app.light ? '#b9b9bf':'#99999f'):button.utility ? (app.light ? '#b0bec5':'#707070'):(app.light ? '#c0c5cb':'#454545')
   border.width:1;border.color:app.light ? '#22000000':'#30ffffff'
   Behavior on color{ColorAnimation{duration:app.motion ? 100:0}}
  }
  contentItem:Item {
   Text {anchors.fill:parent;visible:button.keyValue!=='⌫' && !(button.keyValue==='=' && app.state.rpn);text:button.label;font.family:'SF Pro Display';font.pixelSize:Math.min(button.textSize,Math.max(12,button.width*.42));font.weight:Font.Normal;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter;color:button.orange ? 'white':app.ink}
   Image{anchors.centerIn:parent;visible:button.keyValue==='⌫' || (button.keyValue==='=' && app.state.rpn);width:25;height:25;source:app.symbols+(button.keyValue==='⌫' ? 'backspace.png':'keyboard_return.png');layer.enabled:(!app.light || button.orange) && GraphicsInfo.api!==GraphicsInfo.Software;layer.effect:MultiEffect{brightness:1}fillMode:Image.PreserveAspectFit}
  }
  onClicked:{if(keyValue==='mode')modeMenu.open();else if(keyValue==='2nd')app.second=!app.second;else if(keyValue==='angle')app.send({action:'degrees'});else app.key(keyValue);keyboard.forceActiveFocus()}
 }
 component SmallButton:AbstractButton {
  id:b
  required property string label
  property url iconSource:''
  property color labelColor:app.ink
  opacity:enabled ? 1:.4
  implicitHeight:34;implicitWidth:Math.max(34,label.length*7+18)
  focusPolicy:Qt.NoFocus
  background:Rectangle{radius:height/2;border.width:b.iconSource.toString().length>0 ? 1:0;border.color:app.light ? "#20000000":"#28ffffff";color:b.down ? '#30ffffff':b.hovered ? '#18ffffff':'transparent'}
  contentItem:Item{
   Text{anchors.fill:parent;visible:String(b.iconSource).length===0;text:b.label;font.family:'SF Pro Text';font.pixelSize:12;color:b.labelColor;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter}
   Image{anchors.centerIn:parent;visible:String(b.iconSource).length>0;source:b.iconSource;layer.enabled:!app.light && GraphicsInfo.api!==GraphicsInfo.Software;layer.effect:MultiEffect{brightness:1}width:20;height:20;fillMode:Image.PreserveAspectFit}
  }
 }
 component ToolbarButton:AbstractButton {
  id:control
  required property string artwork
  required property string fallback
  implicitWidth:40;implicitHeight:40
  anchors.verticalCenter:parent.verticalCenter
  focusPolicy:Qt.TabFocus
  background:Rectangle {
   radius:width/2;antialiasing:true
   border.width:control.visualFocus ? 2:1
   border.color:control.visualFocus ? app.accent:app.light ? '#36000000':'#38ffffff'
   color:control.down ? (app.light ? '#22000000':'#35ffffff')
       :control.hovered ? (app.light ? '#aaffffff':'#1effffff')
       :app.light ? '#55ffffff':'#26000000'
   Behavior on color {ColorAnimation{duration:app.motion ? 100:0}}
  }
  contentItem:Item {
   Image {
    readonly property bool useFallback:app.light && GraphicsInfo.api===GraphicsInfo.Software
    anchors.centerIn:parent;width:24;height:24
    source:useFallback ? app.symbols+control.fallback+'.png':Quickshell.shellDir+'/island-shelf/icons/review/'+control.artwork+'.png'
    mirror:useFallback && control.artwork==='layout'
    fillMode:Image.PreserveAspectFit;mipmap:true
    layer.enabled:app.light && !useFallback
    layer.effect:MultiEffect{brightness:-1}
   }
  }
 }
 component CalcMenu:Menu {
  padding:6;implicitWidth:236;modal:false
  font.family:'SF Pro Text';font.pixelSize:13
  background:Rectangle{radius:12;color:MenuBarMetrics.submenuFill;border.width:1;border.color:MenuBarMetrics.submenuBorder}
  enter:Transition{NumberAnimation{property:'opacity';from:0;to:1;duration:app.motion ? 140:0}}
  exit:Transition{NumberAnimation{property:'opacity';from:1;to:0;duration:app.motion ? 140:0}}
 }
 component CalcMenuItem:MenuItem {
  id:entry;implicitHeight:32;implicitWidth:224;padding:0
  property string hint:''
  font.family:'SF Pro Text';font.pixelSize:13
  background:Rectangle{radius:6;color:entry.highlighted ? app.accent:'transparent'}
  indicator:Image{x:8;anchors.verticalCenter:parent.verticalCenter;source:app.symbols+'check.png';layer.enabled:entry.highlighted ? app.accentInk.r>.5:!app.light;layer.effect:MultiEffect{brightness:1}visible:entry.checked;width:14;height:14;fillMode:Image.PreserveAspectFit}
  contentItem:Item{
   Text{anchors{left:parent.left;leftMargin:27;right:shortcutText.left;rightMargin:12;verticalCenter:parent.verticalCenter}text:entry.text;font:entry.font;color:!entry.enabled ? app.secondaryInk:entry.highlighted ? app.accentInk:app.ink;elide:Text.ElideRight}
   Text{id:shortcutText;anchors{right:parent.right;rightMargin:9;verticalCenter:parent.verticalCenter}text:entry.hint;font.family:'SF Pro Text';font.pixelSize:12;color:entry.highlighted ? app.accentInk:app.secondaryInk}
  }
 }
 component CalcSeparator:MenuSeparator{padding:5;contentItem:Rectangle{implicitHeight:1;color:app.light ? '#18000000':'#22ffffff'}}
 component UnitChoice:ComboBox {
  id:choice
  implicitWidth:130;implicitHeight:32;padding:0;leftPadding:0;rightPadding:0;spacing:0
  font.family:'SF Pro Text';font.pixelSize:13
  background:Rectangle{radius:8;color:app.light ? '#16000000':'#15ffffff'}
  contentItem:Text {leftPadding:10;rightPadding:20;text:choice.displayText;color:app.ink;font:choice.font;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight}
  indicator:Image{x:parent.width-20;y:8;width:16;height:16;source:app.symbols+'expand_more.png';layer.enabled:!app.light;layer.effect:MultiEffect{brightness:1}}
  delegate:ItemDelegate{id:option;required property var modelData;required property int index;width:ListView.view.width;implicitHeight:32;padding:0;highlighted:choice.highlightedIndex===index;contentItem:Text{leftPadding:10;rightPadding:10;text:option.modelData;font:choice.font;color:option.highlighted ? app.accentInk:app.ink;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight}background:Rectangle{radius:6;color:option.highlighted ? app.accent:'transparent'}}
  popup:Popup{y:choice.height+5;width:Math.max(150,choice.width);padding:5;background:Rectangle{radius:10;color:MenuBarMetrics.submenuFill;border.color:MenuBarMetrics.submenuBorder}contentItem:ListView{implicitHeight:Math.min(contentHeight,280);model:choice.delegateModel;clip:true;currentIndex:choice.highlightedIndex;ScrollIndicator.vertical:ScrollIndicator{}}}
 }
 FloatingWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

  id:window
  visible:app.opened
  title:'Quickintosh Calculator'
  color:'transparent'
  readonly property int sidebarWidth:app.historyShown ? Math.min(280,Math.max(0,width-330)):0
  readonly property int mainWidth:app.state.mode==='notes' ? 640:app.state.mode==='scientific' ? 770:app.state.mode==='programmer' ? 590:330
  readonly property int preferredWidth:mainWidth+(app.historyShown ? 280:0)
  readonly property int preferredHeight:app.state.mode==='notes' ? 570:app.state.mode==='programmer' ? 680:app.converting ? 720:app.state.rpn ? 650:570
  // Keep preferred layout size separate from the compositor-owned geometry.
  // Quickshell width/height setters alias implicit sizes and would break bindings.
  implicitWidth:windowControls.hyprlandSession ? 330 : preferredWidth
  implicitHeight:windowControls.hyprlandSession ? 570 : preferredHeight
  // Short workareas at large UI scales remain usable through vertical scrolling.
  minimumSize:windowControls.hyprlandSession ? Qt.size(330,360) : Qt.size(preferredWidth,preferredHeight)
  // Leave the compositor free to fill the entire monitor workarea.
  maximumSize:Qt.size(16777215,16777215)
  onVisibleChanged:if(!visible && !windowControls.minimized)app.opened=false
  onClosed:app.opened=false
  onPreferredWidthChanged:windowSizeDelay.restart()
  onPreferredHeightChanged:windowSizeDelay.restart()
  property bool initialSizeApplied:false
  onBackingWindowVisibleChanged:if(backingWindowVisible && !initialSizeApplied)windowSizeDelay.restart()
  Connections{target:windowControls;function onMaximizedChanged(){if(!windowControls.maximized && !window.initialSizeApplied && window.backingWindowVisible)windowSizeDelay.restart()}}
  Rectangle {
   anchors.fill:parent;radius:19
   Keys.onPressed:event=>{
    if(!(event.modifiers & Qt.ControlModifier))return
    if(event.key===Qt.Key_W){app.opened=false;event.accepted=true}
    else if([Qt.Key_1,Qt.Key_2,Qt.Key_3].includes(event.key)){app.changeMode(['basic','scientific','programmer'][event.key-Qt.Key_1]);event.accepted=true}
    else if(event.key===Qt.Key_H){app.historyShown=!app.historyShown;event.accepted=true}
   }

   color:Theme.plainSurfaces ? (app.light ? '#e8e8eb':'#292b31'):(app.light ? '#85e8e8ed':'#50232730')
   border.width:1;border.color:app.light ? '#50000000':'#55ffffff'
   Item {
    id:keyboard;anchors.fill:parent;focus:true
    Keys.onPressed:event=>{
     const ctrl=(event.modifiers & Qt.ControlModifier)!==0,alt=(event.modifiers & Qt.AltModifier)!==0
     if(ctrl && !alt && event.key===Qt.Key_C){app.copy(app.state.rawValue);event.accepted=true;return}
     if(ctrl && event.key===Qt.Key_Z){app.send({action:(event.modifiers & Qt.ShiftModifier) ? 'redo':'undo'});event.accepted=true;return}
     if(ctrl && event.key===Qt.Key_V){pasteProcess.running=true;event.accepted=true;return}
     if(ctrl && event.key===Qt.Key_H){app.historyShown=!app.historyShown;event.accepted=true;return}
     if(ctrl && event.key===Qt.Key_R){app.send({action:'rpn'});event.accepted=true;return}
     if(ctrl && event.key===Qt.Key_W){app.opened=false;event.accepted=true;return}
     if(ctrl && [Qt.Key_1,Qt.Key_2,Qt.Key_3].includes(event.key)){app.changeMode(['basic','scientific','programmer'][event.key-Qt.Key_1]);event.accepted=true;return}
     if(ctrl && alt && event.key===Qt.Key_C){app.converting=!app.converting;event.accepted=true;return}
     if(ctrl && alt && event.key===Qt.Key_M){app.changeMode('notes');event.accepted=true;return}
     if(event.key===Qt.Key_Escape){app.key('AC');event.accepted=true;return}
     if(event.key===Qt.Key_Backspace || event.key===Qt.Key_Delete){app.key('⌫');event.accepted=true;return}
     if(event.key===Qt.Key_Return || event.key===Qt.Key_Enter){app.key('=');event.accepted=true;return}
     const t=event.text
     if(!ctrl && app.state.mode==='scientific' && t==='p'){app.key('π');event.accepted=true;return}
     if(!ctrl && app.state.mode==='scientific' && t==='e'){app.key('log');event.accepted=true;return}
     if(/^[0-9A-Fa-f.()+*/%\-^&|~!<>=]$/.test(t)){app.key(t===',' ? '.':t==='*' ? '×':t==='/' ? '÷':t==='-' ? '−':t);event.accepted=true}
     else if(t===','){app.key('.');event.accepted=true}
    }
   }
   Item {
    id:titlebar;height:58;anchors{top:parent.top;left:parent.left;right:parent.right}
    Shortcut{sequence:"F11";autoRepeat:false;onActivated:windowControls.toggleMaximize()}
    Item {
     anchors.fill:parent

     DragHandler{target:null;onActiveChanged:if(active)window.startSystemMove()}
    }
    WindowControls {
     id:windowControls
     x:20;y:18;width:58;height:24
     window:window
     buttonSize:14
     showMaximize:true;allowZoom:false
     onCloseRequested:app.opened=false
    }
    ToolbarButton{anchors.left:parent.left;anchors.leftMargin:Math.max(94,window.sidebarWidth-52);artwork:'layout';fallback:'view_sidebar';Accessible.name:app.tr('Show History');onClicked:app.historyShown=!app.historyShown}
    ToolbarButton{anchors.right:parent.right;anchors.rightMargin:12;artwork:'calculator';fallback:'calculate';Accessible.name:app.tr('Calculator');onClicked:modeMenu.open()}
   }
   Item {
    id:sidebar;visible:width>0;width:window.sidebarWidth;Behavior on width{NumberAnimation{duration:app.motion ? 200:0;easing.type:Easing.OutCubic}}
    anchors{left:parent.left;top:titlebar.bottom;bottom:parent.bottom}
    Rectangle{anchors{right:parent.right;top:parent.top;bottom:parent.bottom}width:1;color:app.light ? '#22000000':'#40000000'}
    Text{visible:app.state.history.length===0;anchors.centerIn:parent;text:app.tr('No calculations yet');color:app.secondaryInk;font.family:'SF Pro Text';font.pixelSize:13}
    ListView{
     id:history;anchors{fill:parent;margins:16;topMargin:35;bottomMargin:15}clip:true;spacing:0
     model:app.history
     section.delegate:Text{required property string section;text:section;color:app.secondaryInk;font.family:'SF Pro Display';font.pixelSize:16;font.weight:Font.DemiBold;height:34;verticalAlignment:Text.AlignVCenter;leftPadding:12}
     section.property:'group';section.criteria:ViewSection.FullString
     delegate:Item {
      required property var modelData;required property int index
      width:history.width;height:88
      Rectangle{anchors.fill:parent;radius:8;color:historyMouse.containsMouse ? '#12ffffff':'transparent'}
      Column{x:14;y:18;width:parent.width-28;spacing:6
       Text{width:parent.width;text:modelData.expression.replace(/\*/g,'×').replace(/\//g,'÷');elide:Text.ElideLeft;color:app.secondaryInk;font.family:'SF Pro Display';font.pixelSize:17}
       Text{width:parent.width;text:app.formatted(modelData.result);elide:Text.ElideLeft;color:app.ink;font.family:'SF Pro Display';font.pixelSize:21}
      }
      Rectangle{anchors{left:parent.left;right:parent.right;bottom:parent.bottom}height:1;color:app.light ? '#15000000':'#18ffffff'}
      MouseArea{id:historyMouse;anchors.fill:parent;hoverEnabled:true;acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:event=>{if(event.button===Qt.RightButton){app.selectedHistory=modelData;historyContext.popup()}else{app.send({action:'restore',expression:modelData.expression});keyboard.forceActiveFocus()}}}
     }
     ScrollIndicator.vertical:ScrollIndicator{}
    }
    SmallButton{x:12;y:0;label:app.tr('History');enabled:false}
    SmallButton{anchors.right:parent.right;anchors.rightMargin:10;y:0;label:'';iconSource:Quickshell.shellDir+'/assets/organizer/delete_outline.png';enabled:app.state.history.length>0;Accessible.name:app.tr('Clear history');onClicked:clearHistoryDialog.open()}
   }
   Flickable {
    id:main;anchors{left:sidebar.right;right:parent.right;top:titlebar.bottom;bottom:parent.bottom}
    clip:true
    contentWidth:width
    contentHeight:Math.max(height,display.height+pad.height+pad.insets)
    boundsBehavior:Flickable.StopAtBounds
    ScrollIndicator.vertical:ScrollIndicator{}
    visible:app.state.mode!=='notes'
    Item {
     id:display;anchors{left:parent.left;right:parent.right;top:parent.top}height:app.state.mode==='programmer' ? 254:app.converting ? (app.state.rpn ? 330:280):app.state.rpn ? 210:124
     Text {
      anchors{left:parent.left;right:parent.right;rightMargin:22;leftMargin:20;top:parent.top;topMargin:20}
      horizontalAlignment:Text.AlignRight;text:app.state.expression.replace(/\*/g,'×').replace(/\//g,'÷');color:app.secondaryInk
      font.family:'SF Pro Display';font.pixelSize:26;elide:Text.ElideLeft
     }
     Text {
      id:result;anchors{left:parent.left;right:parent.right;rightMargin:20;leftMargin:20;top:parent.top;topMargin:62}
      text:app.state.error ? app.tr('Error'):app.formatted(app.state.value)
      horizontalAlignment:Text.AlignRight;color:app.ink;font.family:'SF Pro Display';font.pixelSize:52;fontSizeMode:Text.Fit;minimumPixelSize:18;height:64
      MouseArea{anchors.fill:parent;acceptedButtons:Qt.RightButton;onClicked:app.copy(app.state.rawValue)}
     }
     Text{x:18;y:111;visible:app.state.error!=='' && app.state.error!==undefined;width:parent.width-36;text:app.state.error || '';elide:Text.ElideRight;font.family:'SF Pro Text';font.pixelSize:11;color:'#ffc36b'}
     Row{visible:app.state.rpn;x:18;y:142;spacing:6
      Repeater{model:[['','swap'],['','up'],['','down'],['Drop','drop']];SmallButton{required property var modelData;label:modelData[1]==='drop' ? modelData[0]:'';iconSource:modelData[1]==='drop' ? '':app.symbols+({swap:'swap_horiz',up:'arrow_upward',down:'arrow_downward'})[modelData[1]]+'.png';Accessible.name:modelData[1];onClicked:app.send({action:'stack',key:modelData[1]})}}
      Text{text:app.state.stack.slice(-4).join('   ›   ');font.family:'SF Mono';font.pixelSize:12;color:app.secondaryInk;elide:Text.ElideLeft;width:Math.max(30,display.width-200);anchors.verticalCenter:parent.verticalCenter}
     }
     Column {visible:app.state.mode==='programmer';x:18;y:140;spacing:5
      Row{spacing:6;Repeater{model:[2,8,10,16];SmallButton{required property int modelData;label:({2:'BIN',8:'OCT',10:'DEC',16:'HEX'})[modelData];onClicked:app.send({action:'base',base:modelData});opacity:app.state.base===modelData ? 1:.45}}
       UnitChoice{width:90;model:['8 bit','16 bit','32 bit','64 bit'];currentIndex:[8,16,32,64].indexOf(app.state.bits);onActivated:app.send({action:'bits',bits:[8,16,32,64][currentIndex]})}
      }
      Text{text:'BIN '+(app.state.bases?.['2'] || '')+'   '+(app.state.character ? 'Unicode: '+app.state.character:'');font.family:'SF Mono';font.pixelSize:11;color:app.secondaryInk;elide:Text.ElideLeft;width:main.width-40}
     }
     Grid {visible:app.state.mode==='programmer';x:18;y:198;columns:16;spacing:2
      Repeater{model:app.state.bits || 64
       AbstractButton{required property int index;implicitWidth:(main.width-70)/16;implicitHeight:12;focusPolicy:Qt.NoFocus
        contentItem:Text{text:(app.state.binary || '').charAt(index);horizontalAlignment:Text.AlignHCenter;font.family:'SF Mono';font.pixelSize:10;color:text==='1' ? '#ffbb52':app.secondaryInk}
        onClicked:app.send({action:'toggleBit',bit:app.state.bits-index-1})
       }
      }
     }
     Column {visible:app.converting;x:16;y:app.state.rpn ? 185:137;width:main.width-32;spacing:8
      UnitChoice{width:parent.width;model:app.categories;currentIndex:app.categories.indexOf(app.category);onActivated:app.category=currentText}
      Row{width:parent.width;spacing:6
       UnitChoice{width:(parent.width-44)/2;model:app.units;currentIndex:app.units.indexOf(app.sourceUnit);onActivated:app.sourceUnit=currentText}
       SmallButton{implicitWidth:32;implicitHeight:32;label:'';iconSource:app.symbols+'swap_horiz.png';Accessible.name:app.tr('Swap units');onClicked:{const old=app.sourceUnit;app.sourceUnit=app.targetUnit;app.targetUnit=old}}
       UnitChoice{width:(parent.width-44)/2;model:app.units;currentIndex:app.units.indexOf(app.targetUnit);onActivated:app.targetUnit=currentText}
      }
      Text{width:parent.width;text:app.formatted(app.conversion)+' '+app.targetUnit;horizontalAlignment:Text.AlignRight;color:app.ink;font.family:'SF Pro Display';font.pixelSize:21;elide:Text.ElideLeft}
      Text{visible:app.category==='Currency';width:parent.width;text:app.currencyError || app.rateDate;color:app.secondaryInk;font.family:'SF Pro Text';font.pixelSize:10;elide:Text.ElideRight}
     }
    }
    Item {
     id:pad
     readonly property bool scientific:app.state.mode==='scientific'
     readonly property bool programmer:app.state.mode==='programmer'
     readonly property bool stacked:(scientific && main.width<650) || (programmer && main.width<550)
     readonly property real availableWidth:Math.max(0,main.width-36)
     readonly property real cell:Math.min(96,Math.max(32,(availableWidth-(stacked || (!scientific && !programmer) ? 24:scientific ? 74:50))/(stacked || (!scientific && !programmer) ? 4:scientific ? 10:7)))
     readonly property real extraCell:scientific ? (stacked ? Math.min(84,(availableWidth-40)/6):cell):cell
     readonly property int insets:programmer || app.converting || app.state.rpn ? 44:22
     readonly property real rowHeight:Math.min(90,Math.max(44,(main.height-display.height-insets-(stacked ? 82:32))/(stacked ? 10:5)))
     width:stacked ? Math.max(extraKeys.width,numberKeys.width):extraKeys.width+(extraKeys.visible ? 10:0)+numberKeys.width
     height:stacked ? extraKeys.height+18+numberKeys.height:Math.max(extraKeys.height,numberKeys.height)
     x:(main.width-width)/2
     y:Math.max(display.height+insets-14,main.height-height-14)
     Item {
      id:extraKeys
      x:pad.stacked ? (pad.width-width)/2:0
      visible:pad.scientific || pad.programmer
      width:pad.scientific ? scienceKeys.width:pad.programmer ? programmerKeys.width:0
      height:pad.scientific ? scienceKeys.height:pad.programmer ? programmerKeys.height:0
     Grid {id:scienceKeys;visible:pad.scientific;columns:6;spacing:8
      Repeater {model:app.second ? ['(',')','mc','m+','m−','mr','2nd','square','cube','^','pow2','pow10','reciprocal','sqrt','cbrt','root','log','log2','factorial','asin','acos','atan','e','EE','Rand','asinh','acosh','atanh','π','angle']:['(',')','mc','m+','m−','mr','2nd','square','cube','^','exp','pow10','reciprocal','sqrt','cbrt','root','log','log10','factorial','sin','cos','tan','e','EE','Rand','sinh','cosh','tanh','π','angle']
       CalcButton{required property string modelData;implicitWidth:pad.extraCell;implicitHeight:pad.rowHeight;keyValue:modelData;label:({'root':'ʸ√x','square':'x²','cube':'x³','^':'xʸ','sqrt':'√x','cbrt':'∛x','exp':'eˣ','pow10':'10ˣ','pow2':'2ˣ','reciprocal':'1/x','factorial':'x!','angle':app.state.degrees ? 'Rad':'Deg'})[modelData] || modelData;textSize:17}
      }
     }
     Grid {id:programmerKeys;visible:pad.programmer;columns:3;spacing:8
      Repeater {model:['A','B','C','D','E','F','&','|','NOT','<<','>>','(' ,')','⊕','mr']
       CalcButton{required property string modelData;implicitWidth:pad.extraCell;implicitHeight:pad.rowHeight;keyValue:modelData;label:({'&':'AND','|':'OR','⊕':'XOR'})[modelData] || modelData;textSize:17;enabled:!(/^[A-F]$/.test(modelData)) || app.state.base===16}
      }
     }
     }
     Grid {id:numberKeys;columns:4;spacing:8;x:pad.stacked ? (pad.width-width)/2:extraKeys.visible ? extraKeys.width+10:0;y:pad.stacked ? extraKeys.height+18:0
      Repeater {model:['⌫','AC','%','÷','7','8','9','×','4','5','6','−','1','2','3','+','±','0','.','=']
       CalcButton{required property string modelData;keyValue:modelData;label:modelData==='±' ? '+/−':modelData==='.' && I18n.lang.startsWith('pt') ? ',':modelData;implicitWidth:pad.cell;implicitHeight:pad.rowHeight;textSize:modelData==='±' ? 23:modelData==='mode' ? 25:modelData==='=' && app.state.rpn ? 26:29;orange:['÷','×','−','+','='].includes(modelData);utility:['⌫','AC','%'].includes(modelData);enabled:app.state.mode!=='programmer' || !/^[0-9]$/.test(modelData) || Number(modelData)<app.state.base}
      }
     }
    }
    Text{x:18;y:display.height+3;visible:app.state.memory!=='0' || (!app.state.degrees && app.state.mode==='scientific');text:(app.state.memory!=='0' ? 'M  ':'')+(!app.state.degrees ? 'Rad':'');color:app.secondaryInk;font.family:'SF Pro Text';font.pixelSize:11}
   }
   ColumnLayout {
    visible:app.state.mode==='notes';anchors{left:sidebar.right;right:parent.right;top:titlebar.bottom;bottom:parent.bottom;margins:20}spacing:12
    Text{text:app.tr('Math Notes');font.family:'SF Pro Display';font.pixelSize:25;font.weight:Font.DemiBold;color:app.ink}
    Text{Layout.fillWidth:true;wrapMode:Text.WordWrap;text:app.tr('Write expressions or define variables, one per line.');font.family:'SF Pro Text';font.pixelSize:12;color:app.secondaryInk}
    RowLayout{Layout.fillWidth:true;Layout.fillHeight:true;spacing:14
     ScrollView{Layout.fillWidth:true;Layout.fillHeight:true
      TextArea{id:notes;text:app.state.notes || '';font.family:'SF Mono';font.pixelSize:17;color:app.ink;selectByMouse:true;placeholderTextColor:app.secondaryInk;wrapMode:TextEdit.NoWrap;placeholderText:'coffee = 12\npeople = 4\ncoffee * people\n(2 + 3) * 4';background:Rectangle{radius:12;color:'#0cffffff'}onTextChanged:if(activeFocus)notesDelay.restart()}
     }
     ScrollView{Layout.preferredWidth:Math.min(170,Math.max(72,window.width-window.sidebarWidth-54)*.3);Layout.fillHeight:true
      Text{text:app.noteResults.join('\n');font.family:'SF Mono';font.pixelSize:17;color:'#ffbb52';lineHeight:1.2}
     }
    }
    SmallButton{label:app.tr('Basic');onClicked:app.changeMode('basic')}
   }
   CalcMenu {
    id:modeMenu;x:Math.max(10,window.width-width-15);y:50
    CalcMenuItem{text:app.tr('Basic');hint:'Ctrl+1';checkable:true;checked:app.state.mode==='basic';onTriggered:app.changeMode('basic')}
    CalcMenuItem{text:app.tr('Scientific');hint:'Ctrl+2';checkable:true;checked:app.state.mode==='scientific';onTriggered:app.changeMode('scientific')}
    CalcMenuItem{text:app.tr('Programmer');hint:'Ctrl+3';checkable:true;checked:app.state.mode==='programmer';onTriggered:app.changeMode('programmer')}
    CalcSeparator{}
    CalcMenuItem{text:app.tr('Convert');checkable:true;checked:app.converting;enabled:app.state.mode==='basic' || app.state.mode==='scientific';onTriggered:app.converting=!app.converting}
    CalcMenuItem{text:app.tr('RPN Mode');checkable:true;checked:app.state.rpn;enabled:app.state.mode==='basic' || app.state.mode==='scientific';onTriggered:app.send({action:'rpn'})}
    CalcMenuItem{text:app.tr('Show History');checkable:true;checked:app.historyShown;onTriggered:app.historyShown=!app.historyShown}
    CalcSeparator{}
    CalcMenuItem{text:app.tr('Math Notes');onTriggered:app.changeMode('notes')}
    CalcMenuItem{text:app.tr('Copy Result');onTriggered:app.copy(app.state.rawValue)}
   }
   CalcMenu{id:historyContext
    CalcMenuItem{text:app.tr('Copy Result');onTriggered:if(app.selectedHistory)app.copy(app.selectedHistory.result)}
    CalcMenuItem{text:app.tr('Copy Expression');onTriggered:if(app.selectedHistory)app.copy(app.selectedHistory.expression)}
    CalcSeparator{}
    CalcMenuItem{text:app.tr('Delete');onTriggered:if(app.selectedHistory)app.send({action:'deleteHistory',time:app.selectedHistory.time})}
   }
   Popup{
    id:clearHistoryDialog;anchors.centerIn:parent;width:292;padding:22;modal:true;focus:true
    closePolicy:Popup.CloseOnEscape
    background:Rectangle{radius:18;color:MenuBarMetrics.submenuFill;border.width:1;border.color:MenuBarMetrics.submenuBorder}
    Overlay.modal:Rectangle{color:'#28000000'}
    enter:Transition{NumberAnimation{property:'opacity';from:0;to:1;duration:app.motion ? 180:0}}
    exit:Transition{NumberAnimation{property:'opacity';from:1;to:0;duration:app.motion ? 140:0}}
    contentItem:Column{
     spacing:20
     Text{width:parent.width;text:app.tr('Clear history?');wrapMode:Text.WordWrap;font.family:'SF Pro Display';font.pixelSize:17;font.weight:Font.DemiBold;color:app.ink;horizontalAlignment:Text.AlignHCenter}
     Row{spacing:10
      SmallButton{implicitWidth:119;implicitHeight:32;label:app.tr('Cancel');background:Rectangle{radius:8;color:app.light ? '#ffffff':'#555558'}onClicked:clearHistoryDialog.close()}
      SmallButton{implicitWidth:119;implicitHeight:32;label:app.tr('Clear history');labelColor:app.accentInk;background:Rectangle{radius:8;color:app.accent}onClicked:{app.send({action:'clearHistory'});clearHistoryDialog.close()}}
     }
    }
   }
  }
 }
}
