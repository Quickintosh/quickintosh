pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import qs.components.glass
import qs.services
Singleton {
 id:root
 property bool active:false
 property bool enabled:false
 property int ownerPid:0
 property bool focusPending:false
 property bool focusSent:false
 property double focusDeadline:0
 property var thumbnailMap:({})
 property var thumbnailRequests:({})
 signal activated()
 property bool opened:false
 property real presentationProgress:0
 property bool windowPresented:false
 readonly property bool presenting:opened || windowPresented
 onWindowPresentedChanged:if(!windowPresented)root.finishDesktopReturn()
 property bool desktopReturnPending:false
 function finishDesktopReturn(){if(!windowPresented && desktopReturnPending){desktopReturnPending=false;returnToDesktop=true;desktopReturn.restart()}}
 property bool restartReady:true
 property bool returnToDesktop:false
 property bool mediaPlaying:false
 property bool ready:false
 property bool bridgeReady:false
 property var pending:[]
 property bool saving:false
 property string notice:''
 property bool loading:false
 property var paths:[]
 property int index:0
 property int requestId:0
 property string context:''
 readonly property bool finderPreview:context==='finder'
 property var data:({})
 property string error:''
 property int openedSnapshot:0
 function addressOf(value){return String(value || '').replace(/^0x/i,'').toLowerCase()}
 readonly property var previewClient:presenting && GlassTracker.snapshotSerial>=openedSnapshot ? GlassTracker.clientsSnapshot.find(c=>c.pid===root.ownerPid && c.mapped!==false && !c.hidden && /^(?:Quickintosh|Quickintosh) Quick Look/.test(String(c.title || ''))) || null:null
 // Closed Quickshell toplevels can retain their last IPC object. Match the
 // current compositor client first, so reopening never selects the old surface.
 readonly property var previewToplevel:previewClient ? Hyprland.toplevels.values.find(t=>root.addressOf(t.address)===root.addressOf(previewClient.address)) || null:null
 readonly property var previewIpc:previewToplevel && previewToplevel.lastIpcObject ? previewToplevel.lastIpcObject:previewClient
 readonly property var geometry:{
  const w=previewIpc;if(!presenting || !w || !w.at)return ({})
  const m=GlassTracker.monitorSnapshots.find(m=>m.id===w.monitor);if(!m)return ({})
  const factor=1/Number(Quickshell.env("QT_SCALE_FACTOR") || 1)
  return {address:w.address,x:(w.at[0]-m.x)*factor,y:(w.at[1]-m.y)*factor,width:w.size ? w.size[0]*factor:0,height:w.size ? w.size[1]*factor:0,monitor:m.name}
 }
 property int transferSerial:0
 signal transferred(var paths,int token)
 signal transferFailed(int token)
 signal filesChanged(var paths,var changes,string operation)
 function urlFor(path){return String(path).startsWith('file:') ? String(path):'file://'+String(path).split('/').map(encodeURIComponent).join('/')}
 function send(value){if(ready)worker.write(JSON.stringify(value)+'\n');else if(enabled)pending=pending.concat([value])}
 function requestFocus(){if(!opened || !focusPending || focusSent || CaptureState.busy || CaptureState.opened)return;if(Date.now()>focusDeadline){focusPending=false;return}if(geometry.address){focusSent=true;send({action:'focus',address:geometry.address})}}
 onGeometryChanged: requestFocus()
 function thumbnail(path,version){
  if(enabled)Qt.callLater(()=>root.requestThumbnail(path,version))
  return thumbnailMap[path] || ''
 }
 function requestThumbnail(path,version){
  if(!enabled)return
  const token=version===undefined ? '':String(version)
  if(thumbnailRequests[path]===undefined || (token!=='' && thumbnailRequests[path]!==token)){
   const next=Object.assign({},thumbnailRequests);next[path]=token;thumbnailRequests=next;send({action:'thumbnail',path:path,version:token})
  }
 }
 // The pixels the window can show, set by it; pictures and pages are prepared for these.
 property int viewWidth:1000
 property int viewHeight:700
 // Shown at once, before anything has read the file. What it is and how large it is follow within milliseconds.
 function skeleton(value){
  let path=String(value)
  if(path.startsWith('file://'))try{path=decodeURIComponent(path.slice(7))}catch(_){}
  data={path:path,name:path.slice(path.lastIndexOf('/')+1),url:urlFor(value),kind:'',preview:''}
 }
 function show(files,position,source){if(!enabled || !files.length)return;desktopReturnPending=false;returnToDesktop=false;desktopReturn.stop();paths=files.slice();index=Math.max(0,Math.min(paths.length-1,position));context=source;if(!opened){openedSnapshot=GlassTracker.snapshotSerial+1;backgroundRefresh.restart();focusPending=true;focusSent=false;focusDeadline=Date.now()+1800}if(data.path!==paths[index] && data.url!==paths[index])skeleton(paths[index]);opened=true;backgroundRefresh.restart();send({action:'visible',value:finderPreview});inspect(1);requestFocus()}
 function ask(action,values){send(Object.assign({action:action,path:paths[index],id:requestId,width:viewWidth,height:viewHeight,limits:HardwareTier.preview},values))}
 // Every request replaces the one before it. The worker stops what that one was still doing.
 function inspect(page){loading=true;fetching=false;error='';notice='';++requestId;ask('inspect',{page:page || 1})}
 // The same picture for a larger window or zoom. What is shown stays until it is there.
 function sharpen(){if(opened && data.complete && data.reduced && !loading){loading=!!data.pages && data.kind==='pdf';ask('inspect',{page:data.page || 1})}}
 // The rest of a text, a piece at a time, when its end comes near.
 property bool fetching:false
 signal textArrived(string text)
 function more(){if(!opened || fetching || loading || !(data.next>0))return;fetching=true;ask('more',{offset:data.next,left:data.left})}
 function received(value){
  if(!value.complete){data=Object.assign({},data,value);return}
  data=value;loading=!!value.provisional
 }
 function continued(value){
  fetching=false
  // Only the place to go on from changes: the text on screen is kept and added to.
  data.next=value.next;data.left=value.left
  textArrived(value.text)
 }
 function close(){++requestId;if(opened && enabled && context==='desktop'){desktopReturnPending=true}opened=false;root.finishDesktopReturn();focusPending=false;focusSent=false;data=({});loading=false;fetching=false;send({action:'visible',value:false});send({action:'rest'})}
 function navigate(direction){if(context==='finder'){send({action:'navigate',direction:direction});return}const step=direction===2 || direction===4 ? -1:1;const next=Math.max(0,Math.min(paths.length-1,index+step));if(next===index)return;select(next)}
 function select(position){index=position;skeleton(paths[index]);inspect(1)}
 function fileAction(operation,paths,name,destination){send({action:'fileOperation',operation:operation,paths:paths || [],name:name || '',destination:destination || ''})}
 function transfer(urls,destination,operation){const token=++transferSerial;send({action:'transfer',id:token,paths:urls.map(String),destination:destination,operation:operation});return token}
 function openDefault(choose=false){
  if(!data.path || error || loading || opening)return
  notice=''
  opening=true
  send({action:!choose && data.application ? 'openExternal':'chooseApp',path:data.path,id:requestId})
 }
 property bool opening:false
 onRequestIdChanged:opening=false
 Process {
  id:worker;running:root.active && root.restartReady;stdinEnabled:true
  command:['@@quickLookPython@@/bin/python3',Quickshell.shellDir+'/quicklook/backend.py']
  stdout:SplitParser{onRead:line=>{try{
   const e=JSON.parse(line)
   if(e.type==='ready'){root.ownerPid=e.ownerPid || 0;root.ready=true;const queued=root.pending;root.pending=[];for(const value of queued)root.send(value)}
   else if(e.type==='focused'){root.focusPending=false;root.focusSent=false;if(!CaptureState.busy && !CaptureState.opened)root.activated()}
   else if(e.type==='thumbnail'){if(root.thumbnailRequests[e.path]===String(e.version || '')){const next=Object.assign({},root.thumbnailMap);next[e.path]=e.url;root.thumbnailMap=next}}
   else if(e.type==='bridge')root.bridgeReady=e.ready
   else if(e.type==='request'){
    const current=root.data.url || root.paths[root.index]
    if(root.finderPreview && e.toggle && root.opened && current===e.uri)root.close();else root.show([e.uri],0,'finder')
   }else if(e.type==='close' && root.finderPreview)root.close()
   else if(e.type==='preview' && e.id===root.requestId)root.received(e.data)
   else if(e.type==='more' && e.id===root.requestId)root.continued(e.data)
   else if(e.type==='launched' && e.id===root.requestId && root.opened && root.data.path===e.path)root.close()
   else if(e.type==='chooser' && e.id===root.requestId)root.opening=false
   else if(e.type==='error' && ['chooseApp','openExternal'].includes(e.operation)){
    if(e.id===root.requestId){root.opening=false;root.notice=e.message}
   }
   else if(e.type==='fileOperation')root.filesChanged(e.paths,e.changes,e.operation)
   else if(e.type==='transferred')root.transferred(e.paths,e.id)
   else if(e.type==='saved'){root.saving=false;root.notice='Saved '+e.path.split('/').pop();Quickshell.execDetached(['notify-send','-a','Quick Look','Saved copy',e.path])}
   else if(e.type==='error'){if(e.operation==='focus'){root.focusSent=false}else if(e.operation==='thumbnail'){}else if(e.operation==='transfer'){root.transferFailed(e.id);Quickshell.execDetached(['notify-send','-a','Quick Look','File transfer failed',e.message])}if(e.operation==='fileOperation')Quickshell.execDetached(['notify-send','-a','Files','Unable to complete file operation',e.message]);if(['trim','rotate'].includes(e.operation)){root.saving=false;root.notice=e.message}else if(['inspect','more'].includes(e.operation)){if(e.id===root.requestId){if(e.operation==='inspect')root.error=e.message;else console.warn('Quick Look:',e.message);root.loading=false;root.fetching=false}}else if(!['focus','thumbnail'].includes(e.operation))console.warn('Quick Look:',e.message)}
  }catch(e){console.warn('Quick Look protocol:',e)}}}
  onExited:{
   root.ready=false;root.bridgeReady=false;root.opened=false
   // Nothing the worker was asked for will be answered.
   root.loading=false;root.opening=false;root.saving=false
   root.thumbnailRequests=Object.fromEntries(Object.entries(root.thumbnailRequests).filter(([path])=>root.thumbnailMap[path]))
   if(root.active){root.restartReady=false;retry.restart()}}
 }
 Timer{id:backgroundRefresh;interval:120;onTriggered:if(root.opened){GlassTracker.refreshInventory()}}
 Timer{id:retry;interval:1000;onTriggered:root.restartReady=true}
 Timer{id:desktopReturn;interval:180;onTriggered:root.returnToDesktop=false}
 Timer{interval:120;running:root.opened && (!root.geometry.address || root.focusPending);repeat:true;triggeredOnStart:true;onTriggered:{GlassTracker.refreshInventory();root.requestFocus()}}
 onEnabledChanged:if(!enabled){pending=[];returnToDesktop=false;close()}
}
