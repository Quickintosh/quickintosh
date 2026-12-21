 function testSearch(value:string):void{search.forceActiveFocus();search.text=value}
 function testPick(term:string):void{
  const match=sidebar.model.find(row=>row.term===term)
  if(match)window.choose(match)
 }
 function testHeader(scroll:bool):string{
  const nav=pointer.findChild(window.contentItem,'settings-history')
  const view=loader.item.contentItem
  if(scroll)view.contentY=Math.max(0,view.contentHeight-view.height)
  const fill=pointer.findChild(nav,'settings-history-fill')
  const lens=pointer.findChild(nav,'settings-history-glass')
  return JSON.stringify({glass:pageGlass.visible,scrolling:nav.scrolling,fill:fill.color.a,
   sampled:lens.source===pageGlass.texture && !!lens.source.sourceItem})
 }
 function testFrameSetup(light:bool,native:bool,tint:real):void{
  window.nativeGlassAvailable=native
  Theme.setMode(light?'light':'dark')
  Theme.setGlassParam('*','tintAlpha',tint)
 }
 function testFrame():string{
  const fill=pointer.findChild(window.contentItem,'settings-history-fill')
  const lens=pointer.findChild(window.contentItem,'settings-history-glass')
  // At full tint there must be no hole between the frame and any of the
  // four sidebar arcs. Stay inside the window's own rounded silhouette.
  const image=pointer.grabImage(window.contentItem)
  const density=image.width/window.contentItem.width
  let alpha=1
  for(let i=0;i<4;i++){
   for(let offset=1;offset<sidebarFrame.radius;offset++){
    const r=sidebarFrame.radius
    const y=r-Math.sqrt(r*r-(r-offset)*(r-offset))
    const point=sidebarFrame.mapToItem(window.contentItem,
     i%2 ? sidebarFrame.width-offset:offset,i>1 ? sidebarFrame.height-y:y)
    for(let dy=-1;dy<=1;dy++)
     alpha=Math.min(alpha,image.pixel(Math.floor(point.x*density),Math.floor(point.y*density)+dy).a)
   }
  }
  // Empty space to the right of the traffic lights, above the search field.
  const pos=sidebarFrame.mapToItem(window.contentItem,sidebarFrame.width-36,24)
  const glass=image.pixel(Math.floor(pos.x*density),Math.floor(pos.y*density))
  return JSON.stringify({native:frameShader.visible,alpha:alpha,glassAlpha:glass.a,fieldAlpha:search.background.color.a,
   border:fill.border.width,rim:lens.rimLight})
 }
 function testGradient(side:bool, sample:bool):string{
  const glass=side ? sidebarGlass:pageGlass
  const view=glass.view
  if(!sample){
   const original=view.contentY
   if(side){
    view.contentY=view.originY+64
    // Measure only the fading list, excluding the search field's own tint.
    search.opacity=0
   }
   const marker=Qt.createQmlObject('import QtQuick; Rectangle {objectName:"gradient-marker";property real original; color:"blue";z:1000}',view.contentItem)
   marker.x=glass.width-60
   marker.width=24
   marker.y=view.contentY-glass.height
   marker.height=glass.height+4
   marker.original=original
   return ''
  }
  const marker=pointer.findChild(view.contentItem,'gradient-marker')
  const img=pointer.grabImage(window.contentItem)
  const pos=glass.mapToItem(window.contentItem,glass.width-48,0)
  const dpr=img.width/window.contentItem.width
  const values=[]
  for(let y=0;y<=glass.height;y++){
   const c=img.pixel(Math.round(pos.x*dpr),Math.round((pos.y+y)*dpr))
   values.push(Math.round(255*(c.b-c.r)))
  }
  if(side)search.opacity=1
  view.contentY=marker.original
  marker.destroy()
  return JSON.stringify(values)
 }
 function testSearchGlass(position:bool):string{
  const index=sidebar.model.findIndex(row=>row.id==='battery')
  const row=sidebar.itemAtIndex(index)
  if(!row)return '{}'
  if(position){
   // The row centre is just below the field, with its icon behind the tint.
   sidebar.contentY=Math.round(row.y+(row.height+row.topPadding)/2)+5
   pointer.mouseMove(sidebar,65,4)
  }
  const icon=pointer.findChild(row,'settings-sidebar-icon-battery')
  const top=icon.mapToItem(search,0,0).y
  return JSON.stringify({field:search.visible && search.opacity===1,glass:sidebarGlass.visible,
   hover:row.hovered,overlap:icon.visible && top<search.height && top+icon.height>search.height})
 }
 function testSearchInput(clear:bool):string{
  if(clear)pointer.mouseClick(clearButton,clearButton.width/2,clearButton.height/2)
  else{
   pointer.mouseClick(search,search.width/2,search.height/2)
   pointer.keyClick(Qt.Key_H)
  }
  return JSON.stringify({focus:search.activeFocus,query:window.query})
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
