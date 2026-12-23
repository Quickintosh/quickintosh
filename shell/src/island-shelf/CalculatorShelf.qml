import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Io
import qs.services

FocusScope {
 id: root
 objectName: "calculator-shelf"
 property var state: ({mode:"basic",value:"0",history:[],degrees:true})
 property bool ready: false
 property bool failed: false
 property bool tape: false
 property bool pinned: false
 property bool second: false
 property string highlight: ""
 readonly property bool scientific: state.mode==="scientific"
 readonly property var pad: ["⌫","AC","%","÷","7","8","9","×","4","5","6","−","1","2","3","+","±","0",".","="]
 readonly property var bank: [
  "(",")","mc","m+","m−","mr",
  "2nd","square","cube","^",second?"pow2":"exp","pow10",
  "reciprocal","sqrt","cbrt","root","log",second?"log2":"log10",
  "factorial",second?"asin":"sin",second?"acos":"cos",second?"atan":"tan","e","EE",
  "angle",second?"asinh":"sinh",second?"acosh":"cosh",second?"atanh":"tanh","π","Rand"
 ]
 function label(key) {
  return ({square:"x²",cube:"x³","^":"xʸ",exp:"eˣ",pow2:"2ˣ",pow10:"10ˣ",reciprocal:"1/x",sqrt:"√x",cbrt:"∛x",root:"ʸ√x",log:"ln",log2:"log₂",log10:"log₁₀",factorial:"x!",angle:state.degrees?"Deg":"Rad"})[key] || key
 }
 function send(request) {
  if(ready) worker.write(JSON.stringify(request)+"\n")
 }
 function press(key) {
  forceActiveFocus()
  tape=false
  highlight=key
  flash.restart()
  if(key==="angle") send({action:"degrees"})
  else if(key==="2nd") second=!second
  else send({action:"key",key:key})
 }
 function copy(value) {
  Quickshell.execDetached(["wl-copy","--",String(value)])
 }
 onPinnedChanged: ShelfState.interaction(pinned)
 onVisibleChanged: {
  if(!visible) pinned=false
  else forceActiveFocus()
 }
 Component.onCompleted: if(visible) forceActiveFocus()
 Component.onDestruction: if(pinned) ShelfState.interaction(false)
 Keys.onPressed: event=>{
  if(event.matches(StandardKey.Copy)){copy(state.value);event.accepted=true;return}
  if(event.modifiers & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)) return
  const key=event.key===Qt.Key_Backspace ? "⌫" : event.key===Qt.Key_Delete ? "AC" :
   [Qt.Key_Return,Qt.Key_Enter].includes(event.key) ? "=" :
   ({"*":"×","/":"÷","-":"−",",":".",p:"π"})[event.text] || event.text
  if(pad.includes(key) || ["(",")","π","^","e"].includes(key)){press(key);event.accepted=true}
 }
 Timer { id:flash; interval:110; onTriggered:root.highlight="" }
 Process {
  id: worker
  running:true
  stdinEnabled:true
  command:[ShelfState.pythonExecutable,Quickshell.shellPath("calculator/engine.py"),"--shelf"]
  stdout: SplitParser {
   onRead: line=>{
    try {root.state=JSON.parse(line);root.ready=true;root.failed=false}
    catch(error){root.failed=true}
   }
  }
  onExited:{root.ready=false;root.failed=true}
 }
 ColumnLayout {
  anchors.fill:parent
  spacing:8
  RowLayout {
   Layout.fillWidth:true
   spacing:6
   Rectangle {
    implicitHeight:32;implicitWidth:126;radius:16;color:"#553f22"
    Row {
     anchors.centerIn:parent
     Repeater {
      model:[I18n.tr("Basic"),I18n.tr("Sci")]
      delegate:ShelfButton {
       required property int index
       required property string modelData
       width:60;height:28;text:modelData;flat:true
       selected:root.scientific===(index===1)
       selectedColor:"#a47430"
       onClicked:{root.tape=false;root.send({action:"mode",mode:index?"scientific":"basic"});root.forceActiveFocus()}
      }
     }
    }
   }
   Item { Layout.fillWidth:true }
   ShelfButton { icon:"clock";selected:root.tape;accessibleLabel:I18n.tr("History");onClicked:root.tape=!root.tape }
   ShelfButton { icon:"pin";selected:root.pinned;accessibleLabel:I18n.tr("Keep open");onClicked:root.pinned=!root.pinned }
   ShelfButton { icon:"copy";accessibleLabel:I18n.tr("Copy Result");onClicked:root.copy(root.state.value) }
  }
  ColumnLayout {
   Layout.fillWidth:true
   spacing:0
   Text {
    Layout.fillWidth:true;horizontalAlignment:Text.AlignRight;elide:Text.ElideLeft;textFormat:Text.PlainText
    font.family:ShelfStyle.textFamily;font.pixelSize:14;color:ShelfStyle.secondary
    text:(root.state.expression || " ").replace(/\*/g,"×").replace(/\//g,"÷").replace(/pi/g,"π")
   }
   Text {
    Layout.fillWidth:true;horizontalAlignment:Text.AlignRight;textFormat:Text.PlainText;elide:Text.ElideLeft
    font.family:ShelfStyle.displayFamily;font.pixelSize:34;fontSizeMode:Text.HorizontalFit;minimumPixelSize:15
    color:root.state.error || root.failed ? "#ff907d":"white"
    text:root.failed ? I18n.tr("Calculator unavailable") : root.state.error || root.state.value
    TapHandler { onTapped:root.copy(root.state.value) }
   }
  }
  ListView {
   id: history
   visible:root.tape;Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:4
   model:root.state.history
   ScrollBar.vertical:ShelfScrollBar{}
   Text { anchors.centerIn:parent;visible:!history.count;text:I18n.tr("No calculations yet");color:ShelfStyle.secondary }
   delegate:RowLayout {
    required property var modelData
    width:Math.max(0,history.width-16);height:38
    Button {
     Layout.fillWidth:true
     contentItem:Text { text:modelData.expression+" = "+modelData.result;elide:Text.ElideLeft;textFormat:Text.PlainText;color:"white";font.pixelSize:15 }
     background:Rectangle { radius:12;color:parent.hovered ? "#30ffffff":"#13ffffff" }
     onClicked:{root.send({action:"restore",expression:modelData.expression});root.tape=false;root.forceActiveFocus()}
    }
    ShelfButton { icon:"copy";accessibleLabel:I18n.tr("Copy Result");onClicked:root.copy(modelData.result) }
   }
  }
  Grid {
   id:grid
   visible:!root.tape;enabled:root.ready
   Layout.fillWidth:true;Layout.fillHeight:true
   columns:root.scientific ? 10:4
   spacing:6
   Repeater {
    model:grid.columns*5
    delegate:Button {
     id:button
     required property int index
     readonly property int col:index%grid.columns
     readonly property int row:Math.floor(index/grid.columns)
     readonly property bool extra:col<grid.columns-4
     readonly property string key:extra ? root.bank[row*6+col] : root.pad[row*4+col-grid.columns+4]
     objectName:"calculator-key-"+key
     Accessible.name:root.label(key)
     width:Math.max(1,(grid.width-grid.spacing*(grid.columns-1))/grid.columns)
     height:Math.max(1,(grid.height-grid.spacing*4)/5)
     padding:2
     onClicked:root.press(key)
     contentItem:Text {
      text:root.label(button.key);font.family:ShelfStyle.textFamily;font.pixelSize:button.extra ? 14:19
      fontSizeMode:Text.Fit;minimumPixelSize:9;color:"white";horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter
     }
     background:Rectangle {
      radius:height/2
      color:button.down || root.highlight===button.key ? "#aa8756" :
       button.col===grid.columns-1 ? "#f99c09" : button.extra ? (button.key==="2nd" && root.second ? "#805b24":"#363638") :
       button.row===0 ? "#555558":"#29292c"
      border.width:button.hovered || button.visualFocus ? 1:0;border.color:"#9affffff"
     }
    }
   }
  }
 }
}
