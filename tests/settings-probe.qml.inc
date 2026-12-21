 function testSearch(value:string):void{search.forceActiveFocus();search.text=value}
 function testPick(term:string):void{
  const match=sidebar.model.find(row=>row.term===term)
  if(match)window.choose(match)
 }
 function testHeader(scroll:bool):string{
  const nav=pointer.findChild(window.contentItem,'settings-history')
  const view=loader.item.contentItem
  if(scroll)view.contentY=Math.max(0,view.contentHeight-view.height)
  return JSON.stringify({glass:pageGlass.visible,opacity:pageGlass.opacity,blur:pageGlass.blurAmount,scrolling:nav.scrolling})
 }
 function testProbe():string{
  return JSON.stringify({page:window.route,highlighted:highlight.visible,attempts:destination.attempts,term:destination.term,y:loader.item.contentItem?.contentY,
   results:sidebar.model.map(row=>[row.id,row.term]),position:window.historyIndex,
   history:window.history,failed:SettingsState.failedQuery,serial:SettingsState.serial})
 }
 function testJump(index:int):void{window.jump(index)}
 function testRetry():void{SettingsState.retry()}
 function testLayout(lang:string,size:real,light:bool):void{
  ShellConfig.options.general.language=lang
  SettingsPreferences.accessibility.textScale=size
  Theme.setMode(light?'light':'dark')
 }
 function testHistory(phase:string):void{
  function find(node,name){
   if(node.objectName===name)return node
   for(const child of node.children || []){
    const result=find(child,name)
    if(result)return result
   }
   return null
  }
  const button=find(window.contentItem,'settings-back')
  if(phase==='press')pointer.mousePress(button,16,16,Qt.LeftButton)
  if(phase==='release')pointer.mouseRelease(button,16,16,Qt.LeftButton)
  if(phase==='key'){button.forceActiveFocus();pointer.keyClick(Qt.Key_Down)}
  if(phase==='cancel')pointer.keyClick(Qt.Key_Escape)
  if(phase==='click')pointer.mouseClick(button,16,16,Qt.LeftButton)
 }
 function testFlags(reduced:bool):void{
  SettingsPreferences.accessibility.reduceMotion=reduced
  SettingsPreferences.accessibility.reduceTransparency=reduced
  SettingsPreferences.accessibility.increaseContrast=reduced
 }
 function testDimensions():string{
  return JSON.stringify({width:window.width,height:window.height,lang:I18n.lang,
   light:Theme.isLight,scale:SettingsPreferences.accessibility.textScale,
   reduced:SettingsPreferences.accessibility.reduceMotion,glass:window.nativeGlass})
 }
 function testMenuModes():string{
  const options=ShellConfig.options.menuBar
  options.hideMode=''
  options.autoHide=true
  const before=MenuBarMetrics.hideMode
  options.autoHide=false
  const after=MenuBarMetrics.hideMode
  return JSON.stringify([before,after,MenuBarMetrics.hideModes.map(mode=>[MenuBarMetrics.hides(mode,false),MenuBarMetrics.hides(mode,true)])])
 }
 function testDock(position:string,size:int,enabled:bool):void{
  const options=ShellConfig.options.dockAppearance
  options.enable=enabled
  options.position=position
  options.iconSize=size
  options.magnificationEnabled=true
  options.magnification=1.8
 }
 function testDockHover(hover:bool):real{
  function find(node){
   if(node.objectName==='dock-preview-icon-1')return node
   for(const child of node.children || []){
    const result=find(child)
    if(result)return result
   }
   return null
  }
  const icon=find(loader.item)
  if(!icon)return -1
  if(hover)pointer.mouseMove(icon,icon.width/2,icon.height/2)
  return icon.width
 }
 function testDisk(calculate:bool):string{
  if(calculate)loader.item.apply({action:'storage-details'},null)
  return JSON.stringify(SettingsState.data['storage-details']?.folders || [])
 }
 function testPower(rule:string):string{
  if(rule)BatteryHealthState.setLowPowerRule(rule)
  return JSON.stringify({profile:ShellConfig.powerProfile,rule:ShellConfig.options.battery.lowPowerRule,
    busy:ShellConfig.profileBusy,available:ShellConfig.profileAvailable,error:ShellConfig.profileError,
    watching:ShellConfig.energyVisible,owner:NightShift.runtimeOwner})
 }
 function testBattery(present:bool):string{
  SettingsCatalog.internalBattery=present
  return SettingsCatalog.page('battery').title
 }
 function testSchedule():string{
  return JSON.stringify([NightShift.scheduledAt(1260,1260,420),NightShift.scheduledAt(0,1260,420),
   NightShift.scheduledAt(420,1260,420),NightShift.scheduledAt(600,420,1000),
   NightShift.scheduledAt(1000,420,1000),NightShift.scheduledAt(400,0,0)])
 }
