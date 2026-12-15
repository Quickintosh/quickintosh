pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
Singleton{
 id:root
 property var rawPages:[]
 readonly property var pages:rawPages.map(page=>Object.assign({},page,{title:I18n.tr(page.title)}))
 readonly property var groups:[
  ['account'],['wifi','bluetooth','network','vpn','battery'],
  ['general','accessibility','appearance','menubar','ai','desktop','displays','spotlight','wallpaper'],
  ['notifications','sound','focus','activity'],['lock','privacy','passwords','users','accounts'],
  ['keyboard','trackpad','mouse','printers'],['controlcenter','widgets','island','capture','compositor','about']
 ]
 readonly property var sidebar:{
  const rows=[]
  groups.forEach((ids,index)=>ids.forEach(id=>{
   const entry=page(id)
   if(entry && !entry.parent)rows.push(Object.assign({},entry,{group:index}))
  }))
  return rows.concat(pages.filter(entry=>!entry.parent && !rows.some(row=>row.id===entry.id)))
 }
 FileView{path:Quickshell.shellDir+'/settingsapp/catalog.json';onLoaded:{try{root.rawPages=JSON.parse(text())}catch(error){console.warn('Settings catalog:',error)}}}
 function page(id){return pages.find(item=>item.id===id) || null}
 function resolve(id){if(id==='glass')id='appearance';const aliases={AccountPage:'account',GeneralPage:'general',AppearancePage:'appearance',SoundPage:'sound',NotificationsPage:'notifications'};return page(id)?.id || aliases[id] || pages.find(item=>item.legacy===id)?.id || 'general'}
 function childPages(id){return pages.filter(item=>item.parent===id)}
 function parentPage(id){const item=page(id);return item?.parent || id}
 function fold(value){const text=String(value || '').toLowerCase();return text.normalize ? text.normalize('NFD').replace(/[\u0300-\u036f]/g,''):text}
 function search(query){
  const needle=fold(query).trim(),words=needle.split(/\s+/)
  if(!needle)return []
  const results=[]
  for(const entry of pages){
   const title=fold(entry.title)
   const terms=(entry.terms || []).filter(term=>{
    const label=fold(I18n.tr(term))
    return words.every(word=>label.includes(word) || title.includes(word)) && words.some(word=>label.includes(word))
   })
   if(!terms.length && !words.every(word=>fold(entry.title+' '+entry.keywords).includes(word)))continue
   results.push(Object.assign({},entry,{term:'',group:entry.id}))
   for(const term of terms){
    if(fold(I18n.tr(term))!==title)results.push(Object.assign({},entry,{term:term,group:entry.id}))
   }
  }
  return results
 }
}
