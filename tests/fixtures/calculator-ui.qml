import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
import qs.components
ShellRoot {
 PanelWindow{anchors{top:true;left:true;right:true}implicitHeight:32;exclusiveZone:32;color:'#303033';WlrLayershell.keyboardFocus:WlrKeyboardFocus.None}
 PanelWindow{anchors{bottom:true;left:true;right:true}implicitHeight:48;exclusiveZone:48;color:'#303033';WlrLayershell.keyboardFocus:WlrKeyboardFocus.None}
 CalculatorApp{id:calc}
 IpcHandler{target:'calculatorTest'
  function status():string{return JSON.stringify({ready:calc.ready,value:calc.state.rawValue,error:calc.state.error,visible:calc.testWindow.visible,width:calc.testWindow.width,height:calc.testWindow.height,history:calc.history.length})}
  function begin():void{calc.open()}
  function closeCalc():void{calc.opened=false}
  function keys(text:string):void{for(let c of text)calc.key(c)}
  function page(n:int):void{if(calc.state.rpn)calc.send({action:'rpn'});calc.historyShown=false;calc.converting=false;calc.key('AC');calc.changeMode(n===2 ? 'scientific':n===3 ? 'programmer':n===4 ? 'notes':'basic');if(n===1)calc.historyShown=true;if(n===5 || n===7)calc.converting=true;if(n===6 || n===7)calc.send({action:'rpn'})}
 }
}
