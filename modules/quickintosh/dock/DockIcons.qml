pragma Singleton
import Quickshell
import Quickshell.Io
import qs.services
Singleton {
 id:root
 property var icons:({})
 FileView {path:Quickshell.shellDir+'/tahoedock/icons.json';onLoaded:{try{root.icons=JSON.parse(text())}catch(e){console.warn('Dock icons:',e)}}}
 function byName(name){
  const theme=Theme.isLight ? 'MacTahoe-light':'MacTahoe-dark'
  let path=root.icons[theme+':'+name]
  if(!path && name && name.endsWith('.desktop'))path=root.icons[theme+':'+name.slice(0,-8)]
  return path ? 'file://'+Quickshell.shellDir+'/'+path : IconResolver.byName(name)
 }
 function overrideFor(id){
  if(!id || !Object.keys(LayeredIcons.validIcons).length)return ''
  const app=AppRegistry.lookup(id)
  return LayeredIcons.customIcon(app?.desktopId || app?.id || id) || LayeredIcons.customIcon(id)
 }
 function forApp(app){return LayeredIcons.customIcon(app?.desktopId || app?.id) || (app && app.icon ? byName(app.icon) : '')}
 function forAppId(id){return forApp(DesktopEntries.heuristicLookup(id))}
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
