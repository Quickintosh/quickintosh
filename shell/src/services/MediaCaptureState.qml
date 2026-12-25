pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import "capture-classifier.js" as Capture
import "voice-streams.js" as VoiceStreams
Singleton {
 id:root
 readonly property bool locationInUse:NativeAppMenus.locationInUse
 readonly property bool locationShown:locationInUse && PrivacyPreferences.enabled && PrivacyPreferences.controlCenter
 property var cameraApps:[]
 property var micApps:[]
 property var screenApps:[]
 property var audioApps:[]
 property var detected:[]
 readonly property var visibleDetails:PrivacyPreferences.enabled ? detected.filter(entry=>PrivacyPreferences.allowed(entry)):[]
 readonly property bool cameraActive:visibleDetails.some(entry=>entry.kind==='camera')
 readonly property bool micActive:visibleDetails.some(entry=>entry.kind==='mic')
 readonly property bool screenActive:visibleDetails.some(entry=>entry.kind==='screen')
 readonly property bool audioActive:visibleDetails.some(entry=>entry.kind==='audio')
 readonly property string activeCallApp:{
  const cameras=new Set(visibleDetails.filter(entry=>entry.kind==='camera').map(entry=>String(entry.app).toLocaleLowerCase()))
  const match=visibleDetails.find(entry=>entry.kind==='mic' && cameras.has(String(entry.app).toLocaleLowerCase()))
  return match ? String(match.app):''
 }
 readonly property bool callActive:activeCallApp!==''
 readonly property var entries:PrivacyPreferences.kinds.map(kind=>({kind:kind,label:PrivacyPreferences.titles[kind],apps:Array.from(new Set(visibleDetails.filter(e=>e.kind===kind).map(e=>e.app))),color:PrivacyPreferences.category(kind).color,priority:PrivacyPreferences.category(kind).priority})).filter(entry=>entry.apps.length>0).sort((a,b)=>a.priority-b.priority)
 readonly property bool active:entries.length>0
 readonly property bool islandActive:active && PrivacyPreferences.island
 readonly property bool controlCenterActive:active && PrivacyPreferences.controlCenter
 readonly property color indicatorColor:entries.length ? entries[0].color:'#ff9f0a'
 readonly property string summary:entries.map(entry=>entry.label+' · '+entry.apps.join(', ')).join('   •   ')
 property string captureSignature:""
 // Calls that show in the streams: {external: by Discord client, generic: of other programs or null}.
 property var calls:({external:{},generic:null})
 function _parse(text){
  let data=[];try{data=Array.isArray(text) ? text:JSON.parse(text)}catch(error){}
  AudioActivity.observe(data)
  const found=VoiceStreams.detect(data)
  if(JSON.stringify(found)!==JSON.stringify(calls))calls=found
  const result=Capture.classify(data)
  const signature=JSON.stringify(result)
  if(signature===root.captureSignature)return
  root.captureSignature=signature
  detected=result.details;cameraApps=result.camera;micApps=result.mic;screenApps=result.screen;audioApps=result.audio
 }
 Process{
  id:monitor;running:true;command:['@@python@@/bin/python3',Quickshell.shellDir+'/tools/pipewire-watch.py']
  stdout:SplitParser{onRead:line=>{try{
   const event=JSON.parse(line)
   if(event.type==='state')root._parse(event.data)
   else if(event.type==='heartbeat')AudioActivity.fresh()
   else if(event.type==='unavailable'){root._parse('[]');AudioActivity.checked=false}
  }catch(error){console.warn('PipeWire metadata:',error)}}}
  onExited:{root._parse('[]');AudioActivity.checked=false;retry.ended()}
 }
 Retry{id:retry;onTriggered:monitor.running=true}
}
