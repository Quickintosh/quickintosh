import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.services
Scope{
 id:root
 required property bool enabled
 property bool locked:false
 readonly property var focusController:FocusState
 property bool scheduleWasActive:false
 property bool savedFocus:false
 property bool clockStarted:false
 property double lastUsage:Date.now()
 signal lockRequested()
 function send(name,args){if(enabled)worker.ask({kind:'action',name:name,args:args || {}})}
 function applyInput(){if(SettingsPreferences.ready)send('runtime',{values:SettingsPreferences.inputOverrides})}
 function minutes(value){const parts=String(value).split(':');return Number(parts[0])*60+Number(parts[1])}
 Binding{target:NightShift;property:'runtimeOwner';value:root.enabled}
 property string appliedRule:''
 property string lastSchedule:''
 function updateEnergy(){
  if(!enabled || !ShellConfig.ready || ShellConfig.profileBusy || !ShellConfig.profileAvailable)return
  const rule=ShellConfig.options.battery.lowPowerRule
  if(!rule){appliedRule='';return}
  const key=rule+':'+BatteryHealthState.onBattery
  if(appliedRule===key)return
  appliedRule=key
  if(ShellConfig.powerProfile!==BatteryHealthState.profileFor(rule,BatteryHealthState.onBattery))
   BatteryHealthState.setLowPowerRule(rule)
 }
 function updateNight(time){
  if(!enabled || !ShellConfig.ready)return
  const session=ShellConfig.options.session
  if(!session.nightSchedule){lastSchedule='';return}
  const start=minutes(session.nightFrom),end=minutes(session.nightTo)
  const active=NightShift.scheduledAt(time,start,end)
  const key=[start,end,active].join(':')
  if(lastSchedule===key)return
  lastSchedule=key
  if(NightShift.available)NightShift.enabled=active
 }
 Connections{target:BatteryHealthState;function onOnBatteryChanged(){Qt.callLater(root.updateEnergy)}}
 Connections{target:ShellConfig.options.session
  function onNightScheduleChanged(){root.tick()}
  function onNightFromChanged(){root.tick()}
  function onNightToChanged(){root.tick()}
 }
 function tick(){
  if(!enabled || !SettingsPreferences.ready)return
  const now=new Date(),time=now.getHours()*60+now.getMinutes(),focus=SettingsPreferences.focus
  updateEnergy()
  updateNight(time)
  if(focus.endAt>0 && Date.now()>=focus.endAt){ShellConfig.options.session.focus=false;focus.endAt=0}
  if(SettingsPreferences.profile.autoAppearance){
   AppearanceState.followSun(time,false)
  }
  if(SettingsPreferences.accessibility.reduceTransparency){
   if(!SettingsPreferences.session.savedAppearance){SettingsPreferences.session.savedAppearance=ShellConfig.options.appearance.mode;Theme.setMode(Theme.isLight ? 'light':'dark')}
  }else if(SettingsPreferences.session.savedAppearance){const mode=SettingsPreferences.session.savedAppearance;SettingsPreferences.session.savedAppearance='';Theme.setMode(mode)}
 }
 onLockedChanged:SettingsPreferences.locked=locked
 Connections{
  target:SettingsPreferences
  function onInputOverridesChanged(){applyDelay.restart()}
  function onReadyChanged(){if(SettingsPreferences.ready){applyDelay.restart();root.tick()}}
 }
 Connections{target:SettingsPreferences.focus;function onScheduleChanged(){root.tick()}function onStartChanged(){root.tick()}function onEndChanged(){root.tick()}function onDaysChanged(){root.tick()}}
 Connections{target:SettingsPreferences.profile;function onAutoAppearanceChanged(){root.tick()}}
 Connections{target:SettingsPreferences.accessibility;function onReduceTransparencyChanged(){root.tick()}}
 Connections{target:Hyprland;function onRawEvent(event){if(event.name==='configreloaded')applyDelay.restart()}}
 Timer{id:applyDelay;interval:300;onTriggered:root.applyInput()}
 Timer{interval:1000;running:root.enabled;onTriggered:root.tick()}
 Timer{interval:15000;running:root.enabled;repeat:true;onTriggered:root.tick()}
 ActivityRuntime{
  enabled:root.enabled;locked:root.locked
  onSample:value=>root.send('activity-sample',value)
 }

 IdleMonitor{
  enabled:root.enabled && SettingsPreferences.ready && SettingsPreferences.session.autoLock && !root.locked && !KeepAwake.enabled
  timeout:Math.max(60,SettingsPreferences.session.lockAfter)
  respectInhibitors:true
  onIsIdleChanged:if(enabled && isIdle)root.lockRequested()
 }
 onEnabledChanged:if(enabled)applyDelay.restart();else worker.running=false
 Component.onCompleted:if(enabled)applyDelay.restart()
 // Settings change now and then. With activity records it stays, since those are written all the time.
 OnDemandWorker{
  id:worker;command:['@@quickLookPython@@/bin/python3',Quickshell.shellDir+'/settingsapp/backend.py','--worker']
  stdout:SplitParser{onRead:line=>{try{const event=JSON.parse(line);if(event.type==='ready')worker.greeted();else if(event.type==='error')console.warn('Settings runtime:',event.message)}catch(error){console.warn('Settings runtime response:',error)}}}
 }
}
