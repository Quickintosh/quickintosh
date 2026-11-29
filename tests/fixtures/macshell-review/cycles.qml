import QtQuick
import QtQuick.Window
import qs.services
Window{
 id:win;width:400;height:300;visible:true
 Text{anchors.bottom:parent.bottom;text:'cycles '+Math.floor(win.steps/2)+' · frames '+win.frames+' · elapsed '+(Date.now()-win.started);color:'white'}
 property int steps:0
 property int frames:0
 property double started:Date.now()
 TahoeCombo{id:control;x:70;y:100;width:250;model:['Automatically','Always','Never'];currentIndex:1}
 FrameAnimation{running:true;onTriggered:{win.frames++;if(!Number.isFinite(control.popup.opacity))throw new Error('Invalid opacity')}}
 Timer{interval:55;repeat:true;running:true;onTriggered:{win.steps++;if(win.steps%2)control.popup.open();else control.popup.close();if(win.steps===40){stop();control.popup.close();finish.start()}}}
 Timer{id:finish;interval:350;onTriggered:{if(control.popup.visible)throw new Error('Popup retained after exit');SettingsPreferences.accessibility=({reduceMotion:true});control.popup.open();control.popup.close();last.start()}}
 Timer{id:last;interval:80;onTriggered:{if(control.popup.visible)throw new Error('Reduced motion close failed');console.log('CYCLE_RESULT '+JSON.stringify({cycles:20,frames:win.frames,elapsedMs:Date.now()-win.started,visible:control.popup.visible,opacity:control.popup.opacity}));contentItem.grabToImage(r=>{r.saveToFile('@OUTPUT@/cycles.png');Qt.quit()})}}
}
