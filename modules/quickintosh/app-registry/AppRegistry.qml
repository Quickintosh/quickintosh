pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
Singleton {
 id:root
 property var clients:({})
 property var entries:({})
 FileView {
  path:(Quickshell.env('XDG_STATE_HOME') || Quickshell.env('HOME')+'/.local/state')+'/quickintosh/app-identities.json'
  watchChanges:true
  onFileChanged:reload()
  onLoaded:{try{const next=JSON.parse(text());if(JSON.stringify(next)!==JSON.stringify(root.entries))root.entries=next}catch(error){console.warn('Application catalog:',error)}}
 }
 function lookup(id){const key=String(id || '').toLowerCase().replace(/\.desktop$/,'');return entries[key] || DesktopEntries.heuristicLookup(id)}
 function name(id){return lookup(id)?.name || id}
}
