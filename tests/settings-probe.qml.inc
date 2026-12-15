 function testSearch(value:string):void{search.forceActiveFocus();search.text=value}
 function testPick(term:string):void{
  const match=sidebar.model.find(row=>row.term===term)
  if(match)window.choose(match)
 }
 function testScroll():void{
  const view=loader.item.contentItem
  view.contentY=Math.max(0,view.contentHeight-view.height)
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
