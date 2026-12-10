/* Quickintosh native menu bridge. Main-process menu metadata/actions only. */
module.exports=function install(electron){
 const {app,Menu,BrowserWindow}=electron;if(!app || app.__quickintoshMenus)return;app.__quickintoshMenus=true;
 const net=require('node:net'),path=require('node:path');
 let fallback,socket,timer,items=new Map(),last='',lastWindow=null;
 const socketPath=path.join(process.env.XDG_RUNTIME_DIR || '/run/user/'+process.getuid(),'quickintosh-appmenu.sock');
 const roles=new Set(['undo','redo','cut','copy','paste','pasteandmatchstyle','delete','selectall','close','quit','minimize','zoom','togglefullscreen','reload','forcereload','resetzoom','zoomin','zoomout','toggledevtools','about']);
 function window(){const focused=BrowserWindow.getFocusedWindow();if(focused && !focused.isDestroyed?.())lastWindow=focused;return lastWindow && !lastWindow.isDestroyed?.() ? lastWindow:null}
 function current(){return window()?.__quickintoshMenu || Menu.getApplicationMenu() || (fallback ||= Menu.buildFromTemplate([{label:'File',submenu:[{role:'close'},{role:'quit'}]},{label:'Edit',submenu:[{role:'undo'},{role:'redo'},{type:'separator'},{role:'cut'},{role:'copy'},{role:'paste'},{role:'selectAll'}]},{label:'View',submenu:[{role:'reload'},{role:'forceReload'},{role:'resetZoom'},{role:'zoomIn'},{role:'zoomOut'},{role:'togglefullscreen'}]},{label:'Window',submenu:[{role:'minimize'}]}]))}
 function serialize(menu,owner,depth=0,target=window()){
  if(!menu || depth>8)return [];
  return menu.items.filter(item=>item.visible!==false).map(item=>{
   const id=String(item.commandId),role=String(item.role || '').toLowerCase();items.set(id,{item,window:target});
   const node={label:String(item.label || '').replace(/&&/g,'\0').replace(/&/g,'').replace(/\0/g,'&'),nativeAction:id,nativeOwner:owner,disabled:item.enabled===false || (!item.submenu && !!role && !roles.has(role)) || (!item.submenu && item.type!=='separator' && typeof item.click!=='function' && !roles.has(role))};
   if(item.type==='separator')node.separator=true;
   if(['checkbox','radio'].includes(item.type))node.nativeChecked=!!item.checked;
   if(item.accelerator)node.nativeShortcut=String(item.accelerator);
   if(item.submenu){node.nativeSubmenu=true;node.submenu=serialize(item.submenu,owner,depth+1,target);node.items=node.submenu}
   return node
  })
 }
 function publish(){if(!socket || socket.destroyed)return;items=new Map();const menus=serialize(current(),'electron:'+process.pid),data=JSON.stringify({version:2,menus});if(data.length>120000)return;if(data!==last){last=data;socket.write(data+'\n')}}
 function perform(record){
  const {item,window:target}=record;
  if(item.enabled===false || item.visible===false)throw new Error('The menu action is unavailable');
  const role=String(item.role || '').toLowerCase();
  if(typeof item.click==='function'){item.click({triggeredByAccelerator:false},target,target?.webContents);return}
  if(!roles.has(role))throw new Error('Unsupported menu action');
  if(role==='quit'){app.quit();return}if(role==='about'){app.showAboutPanel();return}
  if(!target || target.isDestroyed?.())throw new Error('The original window is no longer available');
  const wc=target.webContents;
  const editing={undo:'undo',redo:'redo',cut:'cut',copy:'copy',paste:'paste',pasteandmatchstyle:'pasteAndMatchStyle',delete:'delete',selectall:'selectAll',reload:'reload',forcereload:'reloadIgnoringCache',toggledevtools:'toggleDevTools'};
  if(editing[role]){if(typeof wc?.[editing[role]]!=='function')throw new Error('Unsupported menu action');wc[editing[role]]();return}
  if(role==='close')target.close();else if(role==='minimize')target.minimize();
  else if(role==='zoom'){if(target.isMaximized())target.unmaximize();else target.maximize()}
  else if(role==='togglefullscreen')target.setFullScreen(!target.isFullScreen());
  else if(role==='resetzoom')wc.setZoomLevel(0);
  else if(role==='zoomin' || role==='zoomout')wc.setZoomLevel(wc.getZoomLevel()+(role==='zoomin' ? .5:-.5));
 }
 const original=Menu.setApplicationMenu;Menu.setApplicationMenu=function(...args){const value=original.apply(this,args);publish();return value};
 const setMenu=BrowserWindow.prototype.setMenu;BrowserWindow.prototype.setMenu=function(menu){this.__quickintoshMenu=menu;const value=setMenu.call(this,menu);publish();return value};
 app.on('browser-window-focus',publish);app.on('browser-window-created',(_event,w)=>w.on('focus',publish));
 function connect(){
  socket=net.createConnection(socketPath);let buffer='';socket.on('connect',()=>{last='';publish()});
  socket.on('data',chunk=>{
   buffer+=chunk;if(buffer.length>4096){socket.destroy();return}
   let end;while((end=buffer.indexOf('\n'))>=0){
    const line=buffer.slice(0,end);buffer=buffer.slice(end+1);let request;
    try{
     request=JSON.parse(line);
     if(request.action==='open'){last='';publish()}
     else if(request.action==='invoke'){
      const record=items.get(String(request.id));if(!record)throw new Error('The menu action is no longer available');perform(record);
      if(request.token!==undefined && request.token!==null)socket.write(JSON.stringify({actionResult:request.token,ok:true})+'\n');last='';publish()
     }
    }catch(error){if(request?.token!==undefined && request?.token!==null)socket.write(JSON.stringify({actionResult:request.token,ok:false,error:error.message || 'Action failed'})+'\n')}
   }
  });
  socket.on('error',()=>{});socket.on('close',()=>{timer=setTimeout(connect,5000);timer.unref()})
 }
 app.whenReady().then(connect);app.once('will-quit',()=>{clearTimeout(timer);socket?.removeAllListeners('close');socket?.destroy()});
};
