pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import "../layered-icons/IconAliases.js" as IconAliases
Singleton {
 id:root
 // Validate a saved image before switching away from the bundled PNG.
 property Image appsImage: Image { source: root.importedIcon(ShellConfig.options.appearance.appsIconSource) }
 property Image storeImage: Image { source: root.importedIcon(ShellConfig.options.appearance.appStoreIconSource) }
 function importedIcon(path){
  const folder=Quickshell.env("HOME")+"/.config/quickintosh/logo/"
  return typeof path==='string' && path.startsWith(folder) && /^[a-f0-9]{16}\.png$/.test(path.slice(folder.length)) ? "file://"+path : ""
 }
 readonly property bool customApps:appsImage.status===Image.Ready
 readonly property string appsSymbol:customApps ? String(appsImage.source) : "file://"+Quickshell.shellDir+"/assets/icons/apps.png"
 readonly property string customStore:storeImage.status===Image.Ready ? ShellConfig.options.appearance.appStoreIconSource : ""
 // Validate each imported PNG before replacing the default, including after a restart.
 function applicationKey(id){return 'app:'+String(id || '').toLowerCase().replace(/\.desktop$/,'')}
 readonly property var overrides:ShellConfig.options.appearance.applicationIcons || ({})
 property Instantiator validation:Instantiator {
  model:Object.keys(root.overrides)
  delegate:Image {
   required property string modelData
   source:root.importedIcon(root.overrides[modelData])
   sourceSize:Qt.size(32,32)
   visible:false
  }
 }
 readonly property var validIcons:{
  const next={}
  for(let i=0;i<validation.count;i++){
   const image=validation.objectAt(i)
   if(image && image.status===Image.Ready)next[image.modelData]=String(image.source)
  }
  return next
 }
 function customIcon(id){
  const key=applicationKey(id)
  const path=overrides[key]
  return path && validIcons[key]===importedIcon(path) ? validIcons[key] : ''
 }
 function notificationIcon(notice){
  if(!notice)return ''
  const id=notice.desktopEntry || notice.hints?.['desktop-entry'] || notice.appName || ''
  const custom=customIcon(id)
  if(custom)return custom
  if(id && Object.keys(overrides).length){
   const app=AppRegistry.lookup(id)
   const resolved=customIcon(app?.desktopId || app?.id)
   if(resolved)return resolved
  }
  return organizerIcon(id) || notice.appIcon || ''
 }
 property var bank:({})
 property var files:({})
 property var origins:({})
 property var completed:[]
 function flushCompleted(){
  if(!completed.length)return
  const batch=completed;completed=[]
  const next=Object.assign({},files),reverse=Object.assign({},origins)
  for(const data of batch){reverse['file://'+data.path]=data.key.split('|')[0];next[data.key]=data.path}
  origins=reverse;files=next;pending=Math.max(0,pending-batch.length);lastRenderMs=batch[batch.length-1].ms
 }

 property var requested:({})
 property var waiting:[]
 property bool ready:false
 property bool retiring:false
 // Keep the rendered paths and reverse lookup alive across worker restarts.
 // A request arriving after quit remains queued until the next ready event.
 Timer {
  interval:30000
  running:root.ready && root.pending===0 && !root.waiting.length
  onTriggered:{
   if(!root.ready || root.pending || root.waiting.length)return
   root.retiring=true;root.ready=false
   worker.write('{"action":"quit"}\n')
  }
 }
 property bool selectionDirty:true
 property int pending:0
 property string lastError:''
 property int lastRenderMs:0
 readonly property string style:WidgetState.widgetStyle
 readonly property string appearance:style==='clear' ? 'clear':style==='tinted' ? 'tinted':AppearanceState.iconDark ? 'dark':'light'
 readonly property var colors:({container:String(AppearanceState.iconHigh),ink:String(AppearanceState.iconLow)})
 readonly property string signature:JSON.stringify({renderer:appearance==="tinted" ? 27 : 26,appearance:appearance,dark:AppearanceState.iconDark,colors:colors,strength:AppearanceState.strength})
 onSignatureChanged:{root.selectionDirty=true;pump.restart()}
 FileView{path:Quickshell.shellDir+'/layered-icons/bank.json';onLoaded:{try{root.bank=JSON.parse(text())}catch(e){root.lastError=String(e)}}}
 function normalize(name){return String(name || '').toLowerCase().replace(/\.(desktop|svg|png|ico|icns)$/,'').replace(/[ _]/g,'-')}
 function organizerIcon(id){
  const key=IconAliases.organizer(id)
  if(!key)return ''
  const canonical='org.quickintosh.'+key
  return customIcon(canonical) || customIcon('quickintosh-'+key) || resolve('',canonical,true)
 }
 function lookup(mode,source,name,style){
  const table=bank[mode] || ({})
  // qt6ct requests a theme alias that Qt may resolve to image-missing.
  if(mode!=='clear' && ['qt6ct','preferences-desktop-theme'].includes(IconAliases.normalize(name)))
   return Quickshell.shellDir+'/assets/icons/settings-png/appearance.png'
  const own=IconAliases.organizer(name) || IconAliases.organizer(source)
  // The design bank's illustrative Tuesday 1 is not a live calendar.
  if(own==='calendar')return Quickshell.shellDir+'/assets/organizer/quickintosh-calendar.png'
  if(own==='accounts')return table['online-account'] || ''
  if(own)return table[own] || ''
  const match=IconAliases.lookup(table,source,name)
  const finderNames=['finder','finder-dark','finder-material','finder-clear','finder-tinted','quickintosh-finder','system-file-manager','file-manager','org.gnome.nautilus','nautilus','nemo']
  if((match && match===table.finder) || finderNames.includes(IconAliases.normalize(name)) ||
     finderNames.includes(IconAliases.normalize(source))){
   // Glass needs a brighter relief map. Tinting needs a deeper crease at the tab.
   if(mode==='clear')return Quickshell.shellDir+'/assets/icons/'+
     (style==='tinted' ? 'finder-tinted.png' : 'finder-material.png')
   const file=mode==='dark' ? 'finder-dark.png' : 'finder.png'
   return Quickshell.shellDir+'/assets/icons/'+file
  }
  const storeNames=['app-store','app-store-classic','app-store-dark','app-store-clear','app-store-tinted',
                    'io.github.kolunmi.bazaar','bazaar','quickintosh-app-store']
  if(storeNames.includes(IconAliases.normalize(name)) || storeNames.includes(IconAliases.normalize(source))){
   if(customStore)return customStore
   // Supply the new glyph's relief to the shared glass and tint renderer.
   const variant=mode==='clear' && style==='tinted' ? 'tinted' : mode
   return Quickshell.shellDir+'/assets/icons/app-store'+(variant==='light' ? '' : '-'+variant)+'.png'
  }
  return match
 }
 function resolve(source,name,application){
  if(!source && !name)return ''
  if(application){
   const custom=root.customIcon(name)
   if(custom)return custom
   if(root.importedIcon(String(source || '').replace(/^file:\/\//,'')))return source
  }
  let path=String(source || '')
  if(path.indexOf('/icons/Quickintosh-Wallpaper-')>=0)return source
  const wallpaperFile=WallpaperFiles.forSource(source) || WallpaperFiles.resolve(String(name || ''))
  if(wallpaperFile)return wallpaperFile
  if(path.indexOf('/icon-materials-v2/')>=0)path=root.origins[path] || path
  // System symbols/media previews must never become application tiles.
  if(/(?:-symbolic(?:\.|$|[?#])|\/(?:status|actions|panel|mimetypes|devices)\/)/.test(path))return source
  const mode=AppearanceState.iconDark ? 'dark':'light'
  const native=lookup(mode,path,name)
  // Never cache the icon provider's checkerboard as application artwork.
  if(application && !native && (!path || /^image:\/\/icon\/image-missing(?:[?#]|$)/.test(path)))
   return 'file://'+Quickshell.shellDir+'/assets/icons/settings-png/launchpad.png'
  if(customStore && native===customStore)return 'file://'+native
  if((appearance==='light' || appearance==='dark') && (native || !application))return native ? 'file://'+native:source
  if(appearance==='tinted' && application && !native && path && !path.includes('/') && !path.includes(':'))
   path='image://icon/'+path
  const original=native ? 'file://'+native:path
  if(original.indexOf('image://icon/')!==0 && !/\.(svg|svgz|png|webp|ico|icns|xpm|jpg|jpeg|bmp|gif)$/i.test(original.split('?')[0].split('#')[0]))return source
  const matte=lookup('clear',native || path,native ? '' : name,appearance)
  const fallback=!!application && !native
  const key=original+'|'+matte+'|'+(fallback ? 'app-tile|':'')+signature
  if(files[key])return 'file://'+files[key]
  if(!root.requested[key]){
   const job={key:key,source:original,matte:matte,applicationFallback:fallback,geometry:(root.bank.vectors || ({}))[native] || '',appearance:appearance,dark:AppearanceState.iconDark,palette:colors,strength:AppearanceState.strength,signature:signature}
   // Distinct closures prevent Qt.callLater from coalescing different icons.
   Qt.callLater(function(){root.request(job)})
  }
  return original
 }
 function request(job){
  if(job.signature!==root.signature || requested[job.key] || files[job.key])return
  requested[job.key]=true;pending++
  if(!root.retiring && !worker.running)worker.running=true
  waiting=waiting.concat([job]);pump.restart()
 }
 Timer{id:pump;interval:70;onTriggered:{
  if(!root.ready)return
  if(root.selectionDirty){worker.write(JSON.stringify({action:'select',signature:root.signature})+'\n');root.selectionDirty=false}
  const jobs=root.waiting;root.waiting=[]
  for(const job of jobs){if(job.signature===root.signature)worker.write(JSON.stringify(job)+'\n');else {delete root.requested[job.key];root.pending=Math.max(0,root.pending-1)}}
 }}
 Process{id:worker;running:true;command:['@@iconMaterialPython@@/bin/python3',Quickshell.shellDir+'/layered-icons/fast-renderer.py','@@librsvg@@/bin/rsvg-convert'];stdinEnabled:true
  stdout:SplitParser{onRead:line=>{try{
   const data=JSON.parse(line)
   if(data.type==='ready'){const initial=data.index || ({});const reverse={};for(const key of Object.keys(initial))reverse['file://'+initial[key]]=key.split('|')[0];root.origins=reverse;root.ready=true;root.files=initial;root.selectionDirty=true;pump.restart()}
   else if(data.type==='rendered'){root.completed.push(data);Qt.callLater(root.flushCompleted)}
   else if(data.type==='cancelled'){root.pending=Math.max(0,root.pending-1);const next=Object.assign({},root.requested);delete next[data.key];root.requested=next}
   else if(data.type==='error'){delete root.requested[data.key];root.pending=Math.max(0,root.pending-1);root.lastError=data.message;console.warn('Icon material:',data.message)}
  }catch(error){console.warn('Icon material protocol',error)}}}
  onExited:{
   root.ready=false
   if(root.retiring){
    root.retiring=false
    if(root.waiting.length)Qt.callLater(function(){worker.running=true})
   }else{
    root.pending=0;root.waiting=[];root.requested=({})
   }
  }
 }
}
