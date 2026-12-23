pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
Item {
 id:root
 property bool canBack:false
 property bool canForward:false
 function refresh(){if(!stateQuery.running)stateQuery.running=true}
 Process{id:stateQuery;command:[Quickshell.env('QUICKINTOSH_QS') || 'qs','-p',Quickshell.shellPath('settings.qml'),'ipc','call','settingsWindow','state'];stdout:StdioCollector{onStreamFinished:{try{const state=JSON.parse(text);root.canBack=state.position>0;root.canForward=state.position<state.history.length-1}catch(_){root.canBack=false;root.canForward=false}}}}
 function item(label,action){return {label:I18n.tr(label),command:[Quickshell.env('QUICKINTOSH_QS') || 'qs','-p',Quickshell.shellPath('settings.qml'),'ipc','call','settingsWindow','menu',action]}}
 readonly property var menus:[
  {label:I18n.tr('File'),items:[item('Close Window','close')]},
  {label:I18n.tr('Edit'),items:[item('Search','search')]},
  {label:I18n.tr('View'),items:[Object.assign(item('Back','back'),{disabled:!root.canBack}),Object.assign(item('Forward','forward'),{disabled:!root.canForward})]},
  {label:I18n.tr('Window'),items:[item('Minimize','minimize'),{label:I18n.tr('Zoom'),windowAction:'maximize'}]}
 ]
}
