"""Actual appearance panel and versioned workspace queries on private Sway."""
from pathlib import Path
import inspect
import test_shell_locale_menus_ui as menus

menus.SHIM = menus.SHIM.replace('import json,os,sys', 'import json,os,sys,time').replace(
    '''if 'clients' in args:print('[{"address":"0xabc","pid":4242,"class":"kitty"}]')''',
    '''if 'clients' in args:
  data=(root/'workspace-clients.json').read_text() if (root/'workspace-clients.json').exists() else '[]'
  delay=float((root/'query-delay').read_text()) if (root/'query-delay').exists() else 0
  if delay:time.sleep(delay)
  print(data)''')
menus.QML = menus.QML.replace('import qs.services', '''import qs.components
import qs.ui.widgets as Widgets
import qs.components.glass
import qs.ui.topbar.statusarea.controlcenter.panels as ControlPanels
import qs.ui.topbar.statusarea.controlcenter as CC
import "island-shelf" as Shelf
import qs.services''', 1)
menus.QML = menus.QML.replace(' id:qa', ''' id:qa
 property bool appearanceOpen:true
 Widgets.WidgetView { id:desktopTest; visible:false; widgetData:({id:"sync", type:"clock", size:"s", theme:"auto"}) }
 Widgets.WidgetSnapshot { id:galleryTest; visible:false; widgetData:({id:"preview", type:"clock", size:"s", theme:"auto"}) }
 Widgets.WidgetSnapshot { id:customTest; visible:false; widgetData:({id:"custom", type:"clock", size:"s", theme:"light"}) }
 property bool recording:false
 property var frames:[]
 CC.ControlCenter{id:actualCenter}
 property var returnTiles:[]
 property var returnFrames:[]
 FrameAnimation {
  running:qa.returnTiles.length>0
  onTriggered:{
   const values=qa.returnTiles.map(tile=>tile.opacity)
   qa.returnFrames.push([Math.min(...values),Math.max(...values)])
  }
 }
 FloatingWindow {
  id:appearanceHost;visible:true;title:'Appearance QA';implicitWidth:320;implicitHeight:fan.implicitHeight
  color:Theme.isLight ? '#f5f5f7':'#1d1d1f'
  ControlPanels.ThemeFan{id:fan;anchors.fill:parent;open:qa.appearanceOpen;onBackRequested:qa.appearanceOpen=false}
 }
 FloatingWindow {
  id:workspaceHost;visible:true;title:'Workspace QA';implicitWidth:320;implicitHeight:100;color:'#33485a'
  Shelf.WorkspaceIndicators{id:selector;anchors.centerIn:parent;output:Quickshell.screens[0]}
 }
 FrameAnimation {running:qa.recording;onTriggered:qa.frames=qa.frames.concat([({width:selector.width,opacity:selector.opacity,entries:selector.entries})])}
 MenuBarBackground{id:barBackground;width:100;height:32}
''', 1)
menus.QML = menus.QML.replace('  function focusRetention()', '''  function appearanceShow():void{qa.appearanceOpen=true}
  function actualOpen():void{actualCenter.opened=true;actualCenter.themeOpened=true}
  function actualClose():void{actualCenter.opened=false}
  function openDetail(key:string):void{
   ControlCatalog.add('alarmWidget')
   ControlCatalog.add('stopwatchWidget')
   actualCenter[key]=true
  }
  function watchReturn(owner:string):int{
   const tiles=[]
   function visit(item){
    if(item.objectName.startsWith('control-item-')){
     if(ControlCatalog.typeOfUid(item.widgetId)!==owner)tiles.push(item)
     return
    }
    for(const c of item.children || [])visit(c)
   }
   visit(actualCenter.qaWindow.contentItem)
   qa.returnFrames=[]
   qa.returnTiles=tiles
   return tiles.some(item=>ControlCatalog.typeOfUid(item.widgetId)==='mirrorWidget') ? tiles.length : 0
  }
  function finishReturn():string{
   qa.returnTiles=[]
   return JSON.stringify(qa.returnFrames)
  }
  function actualBack():void{const button=qa.find(actualCenter.qaWindow.contentItem,'appearance-back');pointer.mouseClick(button,button.width/2,button.height/2)}
  function actualState():string{const surface=actualCenter.qaWindow ? qa.find(actualCenter.qaWindow.contentItem,'appearance-surface'):null;const p=surface ? surface.mapToItem(actualCenter.qaWindow.contentItem,0,0):Qt.point(0,0);return JSON.stringify({ready:!!actualCenter.qaWindow,open:actualCenter.opened,theme:actualCenter.themeOpened,height:actualCenter._visibleGridHeight,expected:actualCenter.themePanelHeight,glass:surface?.glassEnabled,tint:surface?.tintAlpha,top:p.y,barHeight:MenuBarMetrics.barHeight,gap:MenuBarMetrics.panelGap})}
  function appearanceSelect(mode:string):void{const button=qa.find(fan,'appearance-option-'+mode);pointer.mouseClick(button,button.width/2,button.height/2)}
  function schedule(time:int,force:bool):void{AppearanceState.updateSchedule(time,360,1200,force)}
  function customStyle(style:string):void{WidgetState.widgetStyle=style}
  function appearanceAutomatic(value:bool):void{SettingsPreferences.profile.autoAppearance=value}
  function appearanceCustomBar():void{ShellConfig.options.topbar.backgroundEnabled=false;ShellConfig.options.topbar.backgroundColor='#ff00ff';ShellConfig.options.topbar.foregroundMode='auto'}
  function material(kind:string):void{ShellConfig.options.performance.glassEnabled=kind!=='off';SettingsPreferences.accessibility.reduceTransparency=kind==='reduced'}
  function captureState(active:bool):void{MediaCaptureState.detected=active ? [{kind:'screen',app:'QA Screen'}]:[]}
  function appearanceBack():void{const button=qa.find(fan,'appearance-back');pointer.mouseClick(button,button.width/2,button.height/2)}
  function appearanceFocus():void{fan.forceActiveFocus(Qt.OtherFocusReason)}
  function appearanceState():string{
   let clipped=[],pngs=[],labels=[];qa.inspectText(fan,clipped)
   function collect(item){if(item.objectName==='gallery-png-icon')pngs.push({status:item.status,source:String(item.source)});if(typeof item.text==='string' && item.text)labels.push(item.text);for(const c of item.children || [])collect(c)}collect(fan)
   return JSON.stringify({open:qa.appearanceOpen,mode:Theme.mode,style:WidgetState.widgetStyle,iconsDark:AppearanceState.iconDark,desktop:desktopTest.appearance.style,gallery:galleryTest.appearance.style,custom:customTest.appearance.style,auto:SettingsPreferences.profile.autoAppearance,height:fan.implicitHeight,width:fan.width,clipped:clipped,pngs:pngs,labels:labels,text:String(Theme.textPrimary),bar:String(barBackground.paint),barAlpha:barBackground.paintOpacity,barEnabled:ShellConfig.options.topbar.backgroundEnabled,ink:String(TopBarStyle.colorFor(null,'right')),picked:['light','dark'].map(mode=>qa.find(fan,'appearance-option-'+mode).picked),rows:['light','dark'].map(mode=>{const row=qa.find(fan,'appearance-option-'+mode);return {x:row.x,y:row.y,width:row.width,height:row.height}}),blur:Theme.blurPreset})
  }
  function workspaceEvent(id:int):void{GlassTracker.workspaceEpoch++;selector.consumeWorkspaceEvent('workspacev2',id+','+id,selector.output.name)}
  function workspaceRequest():void{GlassTracker.clientsUpdated=0;GlassTracker.captureSnapshot()}
  function workspaceRecord(value:bool):void{if(value)qa.frames=[];qa.recording=value}
  function workspaceState():string{return JSON.stringify({entries:selector.entries,width:selector.width,opacity:selector.opacity,epoch:GlassTracker.workspaceEpoch,accepted:GlassTracker.workspaceInventory.epoch,clients:GlassTracker.workspaceInventory.clients,queries:GlassTracker.clientQueries,frames:qa.frames})}
  function focusRetention()''', 1)

source = inspect.getsource(menus.main)
fixture = '''  control=app/'ui/topbar/statusarea/controlcenter/ControlCenter.qml'
  for parent in reversed(control.parents):
   if parent.is_relative_to(app) and parent.is_symlink():
    original=parent.resolve();parent.unlink();parent.mkdir()
    for child in original.iterdir():(parent/child.name).symlink_to(child,target_is_directory=child.is_dir())
  content=control.read_text();control.unlink();control.write_text(content.replace('    id: root','    id: root\\n    property var qaWindow:null',1).replace('                id: ccWindow','                id: ccWindow\\n                Component.onCompleted:root.qaWindow=ccWindow',1))
'''
source = source.replace("  (app/'ReviewSettings.qml').write_text", fixture+"  (app/'ReviewSettings.qml').write_text", 1)
source = source.replace("e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip()", "e['DBUS_SESSION_BUS_ADDRESS']=bus.stdout.readline().strip();e['DBUS_SYSTEM_BUS_ADDRESS']=e['DBUS_SESSION_BUS_ADDRESS']", 1)
source = source.replace("  for key in ['DISPLAY'", "  e['GIO_USE_VFS']='local';e['GIO_USE_VOLUME_MONITOR']='unix';e['QT_NO_XDG_DESKTOP_PORTAL']='1'\n  for key in ['DISPLAY'", 1)
source = source.replace('output * mode 1600x1000\\n', 'output * mode 2560x1600\\ndefault_border none\\ndefault_floating_border none\\nfor_window [title="Appearance QA"] floating enable, move position 900 300\\nfor_window [title="Workspace QA"] floating enable, move position 200 300\\n', 1)
a = source.index('    for lang,help,clear in '); b = source.index('    os.killpg(proc.pid', a)
checks = '''    def panel():return json.loads(ipc('appearanceState'))
    def synced(mode):
     s=panel()
     assert s['mode']==s['desktop']==s['gallery']==mode and s['custom']=='light',s
     assert s['iconsDark']==(mode=='dark') and s['style']==('dark' if mode=='dark' else 'auto'),s
    ipc('schedule',359,'true');synced('dark')
    ipc('schedule',360,'false');synced('light')
    for style in ('tinted','clear','transparent'):
     ipc('customStyle',style);ipc('schedule',1199,'false')
     assert panel()['style']==style
    ipc('schedule',1200,'false');synced('dark')
    ipc('customStyle','clear');ipc('schedule',1201,'true');synced('dark')
    def workspace():return json.loads(ipc('workspaceState'))
    def awaitWorkspace(predicate):
     until=time.monotonic()+8
     while time.monotonic()<until:
      last=workspace()
      if predicate(last):return last
      time.sleep(.02)
     raise AssertionError(last)
    # Test the actual process collector: delayed queries capture old data at
    # start, then finish after a newer workspace event has invalidated them.
    def clients(id):return [{'address':'0xabc','mapped':True,'workspace':{'id':id,'name':str(id)}}]
    (root/'workspace-clients.json').write_text(json.dumps(clients(1)))
    ipc('workspaceEvent','1');ipc('workspaceRequest')
    awaitWorkspace(lambda s:s['accepted']==s['epoch'] and [r['target'] for r in s['entries']]==[1])
    transitions=[]
    for target in [2,9,1,2]:
     before=workspace();old=before['entries'][0]['target']
     (root/'query-delay').write_text('.18');ipc('workspaceRequest');time.sleep(.05)
     ipc('workspaceRecord','true');ipc('workspaceEvent',str(target))
     (root/'workspace-clients.json').write_text(json.dumps(clients(target)))
     time.sleep(.06);pending=workspace()
     assert [r['target'] for r in pending['entries']]==[old],pending
     settled=awaitWorkspace(lambda s:s['accepted']==s['epoch'] and [r['target'] for r in s['entries']]==[target])
     time.sleep(.12);ipc('workspaceRecord','false');state=workspace()
     assert len(state['frames'])>=4,state
     assert all(len(f['entries'])==1 and f['width']==18 and f['opacity']>.99 for f in state['frames']),state
     assert all(f['entries'][0]['target'] in [old,target] for f in state['frames']),state
     transitions.append(state)
    (root/'query-delay').write_text('0')
    # A burst may invalidate several requests; only the final event/list pair
    # can settle, and the last published dot remains until that pair exists.
    old=workspace()['entries'][0]['target'];ipc('workspaceRecord','true')
    (root/'query-delay').write_text('.12');ipc('workspaceRequest');time.sleep(.04)
    for target in [9,3,7,2]:
     ipc('workspaceEvent',str(target));(root/'workspace-clients.json').write_text(json.dumps(clients(target)));time.sleep(.008)
    ipc('workspaceRequest');awaitWorkspace(lambda s:s['accepted']==s['epoch'] and [r['target'] for r in s['entries']]==[2])
    ipc('workspaceRecord','false');burst=workspace()
    assert all(len(f['entries'])==1 and f['entries'][0]['target'] in [old,2] and f['width']==18 and f['opacity']>.99 for f in burst['frames']),burst
    transitions.append(burst);(root/'query-delay').write_text('0')
    # A silent move should retain the empty current workspace and add only
    # the occupied destination, without fabricating intervening IDs.
    (root/'workspace-clients.json').write_text(json.dumps(clients(9)))
    ipc('workspaceEvent','2');ipc('workspaceRequest')
    awaitWorkspace(lambda s:s['accepted']==s['epoch'] and [r['target'] for r in s['entries']]==[2,9])
    (a.output/f'workspace-transitions-{scale}.json').write_text(json.dumps(transitions))
    for lang in ['en','pt_BR','es']:
     ipc('language',lang);wait(lambda s:s['lang']==lang)
     for mode in ['light','dark']:
      ipc('appearanceCustomBar');ipc('appearanceShow');time.sleep(.2);ipc('appearanceAutomatic','true');ipc('appearanceSelect',mode);time.sleep(.25)
      synced(mode)
      state=panel();assert state['open'] and state['mode']==mode and not state['auto'],state
      assert state['picked']==([True,False] if mode=='light' else [False,True]),state
      top,bottom=state['rows'];assert top['height']>=46 and bottom['height']>=46 and abs(bottom['y']-top['y']-top['height']-10)<1 and top['width']==bottom['width'],state
      assert not state['clipped'] and 170<=state['height']<=240,state
      assert len(state['pngs'])==5 and all(p['status']==1 and p['source'].endswith('.png') for p in state['pngs']),state
      assert state['barAlpha']==0 and not state['barEnabled'],state
      ipc('appearanceCustomBar');ipc('appearanceSelect',mode);time.sleep(.12);reselected=panel()
      assert reselected['bar']==state['bar'] and reselected['ink']==state['ink'] and reselected['mode']==mode,reselected
      assert not any('Hyprland' in x or 'Liquid Glass' in x for x in state['labels']),state
      ipc('actualOpen');time.sleep(.45);actual=json.loads(ipc('actualState'))
      assert actual['theme'] and actual['height']==actual['expected'] and actual['height']<240,actual
      assert abs(actual['top']-actual['barHeight']-actual['gap'])<1,actual
      for kind in ['off','reduced','on']:
       ipc('material',kind);until=time.monotonic()+1
       while (actual:=json.loads(ipc('actualState')))['glass']!=(kind=='on'):
        assert time.monotonic()<until,actual;time.sleep(.02)
      for captureActive in ['true','false']:
       ipc('captureState',captureActive);time.sleep(.22);actual=json.loads(ipc('actualState'))
       assert abs(actual['top']-actual['barHeight']-actual['gap'])<1,actual
      subprocess.run(['grim',str(a.output/f'{lang}-{mode}-{scale}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
      ipc('actualClose');time.sleep(.25)
      ipc('appearanceBack');time.sleep(.18);assert not panel()['open']
      ipc('appearanceShow');time.sleep(.18);assert panel()['mode']==mode
      report.append(dict(scale=scale,lang=lang,**state))
    ipc('appearanceShow');time.sleep(.18)
    focusenv=dict(e,SWAYSOCK=str(next(runtime.glob('sway-ipc.*.sock'))))
    subprocess.run(['swaymsg','[title="Appearance QA"]','focus'],env=focusenv,check=True,stdout=subprocess.DEVNULL)
    ipc('appearanceFocus');time.sleep(.1)
    subprocess.run([a.wtype,'-k','Escape'],env=e,check=True);time.sleep(.18);assert not panel()['open'],panel()
    ipc('actualOpen');time.sleep(.7);actual=json.loads(ipc('actualState'))
    assert actual['ready'] and actual['open'] and actual['theme'] and actual['height']==actual['expected'] and actual['height']<240,actual
    subprocess.run(['grim',str(a.output/f'actual-control-center-{scale}.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
    # A panel that grows out of a tile keeps its own surface as it shrinks.
    # Every sibling, including Screen Mirroring, should fade back in together.
    details=[('themeOpened','')]
    if scale==1:
     details.extend([('wifiOpened','wifiWidget'),('btOpened','btWidget'),('playerExpanded','musicWidget'),
                     ('timerOpened','timerWidget'),('alarmOpened','alarmWidget'),('stopwatchOpened','stopwatchWidget')])
    returns={}
    for key,owner in details:
     if owner:ipc('openDetail',key);time.sleep(.7)
     assert int(ipc('watchReturn',owner or 'none'))>=10,key
     time.sleep(.08)
     if owner:subprocess.run([a.wtype,'-k','Escape'],env=e,check=True)
     else:ipc('actualBack')
     time.sleep(1)
     frames=json.loads(ipc('finishReturn'));returns[key]=frames
     assert frames and frames[0][1]<.01 and frames[-1][0]>.99,(key,frames)
     assert all(high-low<.01 for low,high in frames),(key,frames)
    (a.output/f'control-returns-{scale}.json').write_text(json.dumps(returns))
    actual=json.loads(ipc('actualState'));assert actual['open'] and not actual['theme'],actual
    ipc('actualClose');time.sleep(.8)
    saved=json.loads((root/'.config/quickintosh/shell-config.json').read_text());assert saved['appearance']['mode']=='dark',saved
'''
source = source[:a] + checks + source[b:]
source = source.replace("print('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales',a.scales)", "print('PASS actual appearance choices/back/keyboard/palette/locales and versioned-query workspace frames at scales',a.scales)")
exec(source, menus.__dict__)
if __name__ == '__main__': menus.main()
