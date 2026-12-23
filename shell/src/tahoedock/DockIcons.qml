pragma Singleton
import Quickshell
import Quickshell.Io
import qs.services
import "AppIdentity.js" as AppIdentity
Singleton {
 id:root
 readonly property var inkCache:new Map()
 property var icons:({})
 FileView {path:Quickshell.shellDir+'/tahoedock/icons.json';onLoaded:{try{root.icons=JSON.parse(text())}catch(e){console.warn('Dock icons:',e)}}}
 function hiddenApp(value){return /kde.?connect|org\.quickintosh\.Finder\.FileChooser|(?:quickintosh|quickintosh)[ ._-]*quick[ ._-]*look/i.test(String(value || ''))}
 function appArtwork(key,name,icon){
  return overrideFor(key) || (LayeredIcons.appearance==='tinted'
      ? LayeredIcons.resolve(icon || '',key || name,true) : icon || '')
 }
 function pinnedPng(app){
  const command=String(app.cmd || '').toLowerCase()
  const key=AppIdentity.discordKey(command) || AppIdentity.discordKey(app.name)
      || (command==='quickintosh-finder' ? 'org.gnome.nautilus'
          : command==='quickintosh-app-store' ? 'io.github.kolunmi.bazaar'
          : command==='__launchpad__' ? 'launchpad'
          : command==='__settings-app__' || (!command && app.name==='Settings') ? 'settings-app' : command)
  const icon=key==='launchpad' ? LayeredIcons.resolve('file://'+Quickshell.shellDir+'/assets/pngs/launchpad.png','launchpad')
      : key==='settings-app' ? LayeredIcons.resolve('', 'preferences-system', true)
      : byName(app.icon || '') || forAppId(key) || app.iconPath || ''
  const path=appArtwork(key,app.name,icon)
  if(/\.png$/i.test(path))return path.startsWith('/') ? 'file://'+path:path
  if(!path)return ''
  const tile=LayeredIcons.resolve(path,key,true)
  return /\.png$/i.test(tile) ? tile:''
 }
 function byName(name){
  if(name && (name.startsWith('/') || name.startsWith('file://')))return name.startsWith('/') ? 'file://'+name:name
  const theme=Theme.isLight ? 'MacTahoe-light':'MacTahoe-dark'
  let path=root.icons[theme+':'+name]
  if(!path && name && name.endsWith('.desktop'))path=root.icons[theme+':'+name.slice(0,-8)]
  return LayeredIcons.resolve(path ? 'file://'+Quickshell.shellDir+'/'+path : IconResolver.byName(name),name)
 }
 function overrideFor(id){
  if(!id || !Object.keys(LayeredIcons.validIcons).length)return ''
  const app=AppRegistry.lookup(id)
  return LayeredIcons.customIcon(app?.desktopId || app?.id || id) || LayeredIcons.customIcon(id)
 }
 function forApp(app){return LayeredIcons.customIcon(app?.desktopId || app?.id) || (app && app.icon ? byName(app.icon) : '')}
 function forAppId(id){return forApp(AppRegistry.lookup(id))}
 // Wine exposes the executable instead of Vinegar's desktop ID.
 function isStudio(id){
  return /^(robloxstudiobeta(\.exe)?|org\.vinegarhq\.vinegar\.studio)$/i.test(id || '')
 }
 function forWindow(id,entry){
  const studio=isStudio(id)
  const app=studio ? AppRegistry.lookup('org.vinegarhq.Vinegar') : entry || AppRegistry.lookup(id)
  const name=studio ? 'roblox' : app?.icon || id
  if(!name)return ''
  const theme=AppearanceState.iconDark ? 'MacTahoe-dark':'MacTahoe-light'
  const path=root.icons[theme+':'+name.replace(/\.desktop$/i,'')]
  const source=path ? 'file://'+Quickshell.shellDir+'/'+path
      : /^(file:|image:|\/)/.test(name) ? name
      : Quickshell.iconPath(name,true) || (studio && Quickshell.iconPath(app?.icon || 'org.vinegarhq.Vinegar',true)) || ''
  const url=source.startsWith('/') ? 'file://'+source : source
  return LayeredIcons.resolve(url,name,true) || IconResolver.byName(id)
 }
}
