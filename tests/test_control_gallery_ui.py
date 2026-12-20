"""PNG gallery, palette and category-wheel behavior on private headless Sway."""
from pathlib import Path
import inspect,json,shlex,subprocess
import test_shell_locale_menus_ui as menus
import test_finder_focus_drop_ui as pointer_fixture
menus.__dict__['shlex']=shlex
menus.QML=menus.QML.replace('import QtQuick\n','import QtQuick\nimport QtQuick.Window\nimport qs.components.glass\nimport qs.ui.topbar.statusarea.controlcenter as CC\nimport qs.ui.topbar.statusarea.spotlight as Spotlight\nimport qs.ui.widgets as Widgets\n',1)
menus.QML=menus.QML.replace(' id:qa',''' id:qa
 CC.ControlGallery{id:gallery}
 Widgets.WidgetGallery{id:widgets}
 property bool dropTest:false
 FloatingWindow{id:dropHost;visible:qa.dropTest;title:'Control Drop QA';implicitWidth:200;implicitHeight:200;minimumSize:Qt.size(200,200);maximumSize:minimumSize;color:'#28282b'
  DropArea{id:controlDrop;anchors.fill:parent;keys:['text/plain']
   function controlId(drag){return drag.hasText && drag.text.indexOf('cc:')===0 ? drag.text.substring(3):''}
   function track(drag){const info=ControlCatalog.infoOf(controlId(drag));if(!info)return;ControlCatalog.setPreview('',info.id,(drag.x-info.w*ControlCatalog.box/2-ControlCatalog.boxMargin)/ControlCatalog.cell,(drag.y-info.h*ControlCatalog.box/2-ControlCatalog.boxMargin)/ControlCatalog.cell)}
   onEntered:drag=>{drag.accepted=ControlCatalog.galleryOpen && controlId(drag)!=='';if(drag.accepted)track(drag)}
   onPositionChanged:drag=>track(drag)
   onExited:ControlCatalog.clearPreview()
   onDropped:drop=>{drop.accept(Qt.CopyAction);ControlCatalog.commitPreview()}
  }
 }
 property int appActivations:0
 FloatingWindow{id:launchHost;visible:true;title:'Private Launchpad';implicitWidth:640;implicitHeight:480;color:'#28282b'
  Spotlight.SpotlightCategoryGrid{id:launch;anchors.fill:parent;anchors.margins:16;mode:'apps';sectioned:false;fontFamily:'SF Pro Text';fontFamilyMedium:'SF Pro Text'
   categoryOrder:['Réseaux sociaux','Internet','Bureautique','Finance','Développement','Graphisme','Audio','Vidéo','Jeux','Éducation','Science','Utilitaires','Autres']
   items:{let out=[];for(let i=0;i<categoryOrder.length;i++)for(let n=0;n<18;n++)out.push({name:'App '+i+' '+n,_category:categoryOrder[i],icon:Quickshell.shellDir+'/assets/icons/settings-png/launchpad.png',execute:function(){qa.appActivations++}});return out}
  }
 }
''',1)
menus.QML=menus.QML.replace('  function focusRetention()', '''  function controlDragOpen():void{qa.dropTest=true;ControlCatalog.galleryOpen=true}
  function controlDragState():string{const target=dropHost.visible ? controlDrop:null;const source=gallery.qaWindow ? qa.find(gallery.qaWindow.contentItem,'control-preview-extra_microphone'):null;const dst=target ? target.mapToItem(dropHost.contentItem,target.width/2,Math.min(45,target.height/2)):Qt.point(0,0),src=source ? source.mapToItem(gallery.qaWindow.contentItem,source.width/2,source.height/2):Qt.point(0,0);return JSON.stringify({ready:!!target && !!source,sourceTitle:gallery.qaWindow?.title || '',targetTitle:dropHost.title,source:{x:src.x,y:src.y},target:{x:dst.x,y:dst.y},items:ShellConfig.options.controlCenter.items})}
  function controlDragClose():void{qa.dropTest=false}
  function galleryOpen():void{ControlCatalog.galleryOpen=true}
  function galleryGeometry(x:int,y:int):string{
   const win=gallery.qaWindow;GlassTracker.clientsSnapshot=[{pid:Quickshell.processId,title:win.title,mapped:true,address:'0xqa',at:[x+(win.screen?.x || 0),y+(win.screen?.y || 0)]}]
   const backdrop=qa.find(win.contentItem,'control-gallery-backdrop');const p=backdrop.computePosition();return JSON.stringify({x:p.x,y:p.y,selfExcluded:backdrop.excludedPid===Quickshell.processId})
  }
  function galleryTheme(mode:string):void{Theme.setMode(mode)}
  function galleryMaterials(kind:string):void{ShellConfig.options.performance.glassEnabled=kind!=='off';SettingsPreferences.accessibility.reduceTransparency=kind==='reduced'}
  function widgetsOpen():void{WidgetState.openGallery('notification')}
  function widgetsClose():void{WidgetState.closeGallery()}
  function widgetSearchState():string{const field=widgets.qaWindow ? qa.find(widgets.qaWindow.contentItem,'gallery-search-field'):null;return JSON.stringify({ready:!!field,glass:field?.glassEnabled,fill:field ? String(field.background.color):'',placeholder:field?.placeholderText})}
  function galleryCategory(key:string):void{const item=qa.find(gallery.qaWindow.contentItem,'control-category-'+key);pointer.mouseClick(item,item.width/2,item.height/2)}
  function gallerySearch(text:string):void{qa.find(gallery.qaWindow.contentItem,'control-gallery-search').text=text}
  function galleryScrollReset():void{const view=qa.find(gallery.qaWindow.contentItem,'control-gallery-scroll');(view.contentY!==undefined ? view:view.contentItem).contentY=0}
  function galleryScrollInfo():string{const win=gallery.qaWindow,bar=qa.find(win.contentItem,'control-gallery-scrollbar'),thumb=qa.find(bar,'control-gallery-scroll-thumb'),view=qa.find(win.contentItem,'control-gallery-scroll');const p=thumb.mapToItem(win.contentItem,thumb.width/2,thumb.height/2);return JSON.stringify({barWidth:bar.width,barHeight:bar.height,orientation:bar.orientation,title:win.title,top:win.screen.height-win.height,x:p.x,y:p.y,width:thumb.width,opacity:thumb.opacity,hovered:bar.hovered,pressed:bar.pressed,position:bar.position,size:bar.size,contentY:view.contentY!==undefined ? view.contentY:view.contentItem.contentY})}
  function galleryMoveHandle(name:string):string{const win=gallery.qaWindow,item=qa.find(win.contentItem,'control-gallery-'+name+'-drag');if(!item)return '{}';const p=item.mapToItem(win.contentItem,item.width/2,item.height/2);return JSON.stringify({x:p.x,y:p.y,title:win.title})}
  function galleryDone():void{const item=qa.find(gallery.qaWindow.contentItem,'control-gallery-done');pointer.mouseClick(item,item.width/2,item.height/2)}
  function galleryHover(active:bool):void{const win=gallery.qaWindow,item=qa.find(win.contentItem,'control-gallery-done');if(active)pointer.mouseMove(item,item.width/2,item.height/2);else pointer.mouseMove(win.contentItem,win.width-2,2)}
  function galleryClick(id:string):void{const item=qa.find(gallery.qaWindow.contentItem,'control-preview-'+id);pointer.mouseClick(item,item.width/2,item.height/2)}
  function galleryState():string{
   const win=gallery.qaWindow;if(!win || !win.visible)return JSON.stringify({open:false})
   const panel=qa.find(win.contentItem,'control-gallery-panel'),done=qa.find(win.contentItem,'control-gallery-done');let pngs=[],previews=[],clipped=[]
   function collect(item){if(item.objectName==='gallery-png-icon')pngs.push({source:String(item.source),status:item.status});if(String(item.objectName).startsWith('control-preview-') && item.info)previews.push({id:item.info.id,glyph:item.glyph,width:item.width,height:item.height});for(const c of item.children || [])collect(c)}collect(win.contentItem);qa.inspectText(win.contentItem,clipped)
   return JSON.stringify({contentTop:qa.find(win.contentItem,'control-gallery-scroll').y,glass:panel.glassEnabled,searchFill:String(qa.find(win.contentItem,'control-gallery-search').background.color),open:true,background:String(panel.color),surface:String(panel.surface),category:panel.category,query:panel.query,sections:panel.sections.map(s=>s.cat.key),search:qa.find(win.contentItem,'control-gallery-search').placeholderText,done:done.text,expectedInk:String(done.settingsMaterial ? '#ffffff':done.accentInk),foreground:String(done.contentItem.children[1]?.color || ''),scale:done.confirmationScale,width:done.width,pngs:pngs,previews:previews,clipped:clipped,items:ShellConfig.options.controlCenter.items})
  }
  function launchState():string{const strip=qa.find(launch,'launchpad-category-strip');function vertical(item){if(item!==strip && item.contentY!==undefined)return item;for(const child of item.children || []){const found=vertical(child);if(found)return found}return null}function first(item){if(item.modelData==='Réseaux sociaux' && item.clicked)return item;for(const child of item.children || []){const found=first(child);if(found)return found}return null}const choice=first(strip),global=choice ? choice.mapToItem(launchHost.contentItem,choice.width/2,choice.height/2):Qt.point(0,0);const v=vertical(launch);const p=strip.mapToItem(launchHost.contentItem,0,0);return JSON.stringify({x:strip.contentX,width:strip.width,contentWidth:strip.contentWidth,contentHeight:strip.contentHeight,parentHeight:strip.contentItem.height,active:launch.activeCategory,verticalY:v?.contentY || 0,activations:qa.appActivations,position:{x:p.x,y:p.y},title:launchHost.title,choice:{x:global.x,y:global.y,label:choice?.label || ''}})}
  function launchReset():void{const strip=qa.find(launch,'launchpad-category-strip');strip.cancelFlick();strip.contentX=0}
  function focusRetention()''',1)
source=inspect.getsource(menus.main)
fixture='''  widget=app/'ui/widgets/WidgetGallery.qml'
  for parent in reversed(widget.parents):
   if parent.is_relative_to(app) and parent.is_symlink():
    original=parent.resolve();parent.unlink();parent.mkdir()
    for child in original.iterdir():(parent/child.name).symlink_to(child,target_is_directory=child.is_dir())
  content=widget.read_text();widget.unlink();widget.write_text(content.replace(' id:root',' id:root\\n property var qaWindow:null',1).replace("id:win;visible:","id:win;Component.onCompleted:root.qaWindow=win;visible:",1))
  gallery=app/'ui/topbar/statusarea/controlcenter/ControlGallery.qml'
  for parent in reversed(gallery.parents):
   if parent.is_relative_to(app) and parent.is_symlink():
    original=parent.resolve();parent.unlink();parent.mkdir()
    for child in original.iterdir():(parent/child.name).symlink_to(child,target_is_directory=child.is_dir())
  content=gallery.read_text();gallery.unlink();content=content.replace('    id: root','    id: root\\n    property var qaWindow:null',1).replace('                id: win','                id: win\\n                Component.onCompleted:root.qaWindow=win',1);gallery.write_text(content)
  (root/'.config/quickintosh/core').mkdir(parents=True,exist_ok=True)
  (root/'.config/quickintosh/shell-config.json').write_text('{}')
'''
source=source.replace("  (app/'ReviewSettings.qml').write_text",fixture+"  (app/'ReviewSettings.qml').write_text",1)
source=source.replace("  for key in ['DISPLAY'", "  e['GIO_USE_VFS']='local';e['GIO_USE_VOLUME_MONITOR']='unix';e['QT_NO_XDG_DESKTOP_PORTAL']='1'\n  for key in ['DISPLAY'",1)
source=source.replace('output * mode 1600x1000\\n','output * mode 2560x1600\\ndefault_border none\\ndefault_floating_border none\\nfor_window [title="Control Drop QA"] floating enable, move position 10 200\\nfor_window [title="Private Launchpad"] floating enable\\n')
build_source=inspect.getsource(pointer_fixture.main);a=build_source.index("    protocol = args.output/'virtual-pointer.xml'");b=build_source.index('    reports = []',a)
build='\n'.join(line[4:] for line in build_source[a:b].splitlines()).replace('args.output','a.output').replace('REPO',"Path(__file__).resolve().parents[1]")
# Both discrete wheel and high-resolution finger events use the real protocol.
build=build.replace("wlflags=",'''pointer_source=a.output/'private_pointer.c'
text=(Path(__file__).resolve().parents[1]/'tests/fixtures/private_pointer.c').read_text().replace('sscanf(line,"wheel %lf %lf",&x,&y)==2','(sscanf(line,"wheel %lf %lf",&x,&y)==2 || sscanf(line,"finger %lf %lf",&x,&y)==2)').replace('WL_POINTER_AXIS_SOURCE_WHEEL','(!strncmp(line,"finger",6) ? WL_POINTER_AXIS_SOURCE_FINGER:WL_POINTER_AXIS_SOURCE_WHEEL)')
# End native axis sequences when crossing windows, as a physical device does.
text=text.replace('  else if(!strncmp(line,"rightdown",9))', '  else if(!strncmp(line,"stop",4)){zwlr_virtual_pointer_v1_axis_stop(p,now(),WL_POINTER_AXIS_VERTICAL_SCROLL);zwlr_virtual_pointer_v1_axis_stop(p,now(),WL_POINTER_AXIS_HORIZONTAL_SCROLL);}  else if(!strncmp(line,"rightdown",9))')
pointer_source.write_text(text)
wlflags=''').replace("str(Path(__file__).resolve().parents[1]/'tests/fixtures/private_pointer.c')","str(pointer_source)")
source=source.replace(" qs='/nix/store/",' '+build.replace('\n','\n ')+'\n qs=\'/nix/store/',1)
a=source.index('    for lang,help,clear in ');b=source.index('    os.killpg(proc.pid',a)
checks='''    def galleryWait(predicate):
     until=time.monotonic()+10;last={}
     while time.monotonic()<until:
      last=json.loads(ipc('galleryState'))
      if predicate(last):return last
      time.sleep(.03)
     raise AssertionError(last)
    for lang in (['en'] if os.environ.get('QI_EDITOR_SCROLL_ONLY')=='1' else ['en','pt_BR','es']):
     ipc('language',lang);wait(lambda s:s['lang']==lang)
     for mode in ['dark','light']:
      ipc('galleryTheme',mode);ipc('galleryOpen')
      state=galleryWait(lambda s:s.get('open') and len(s.get('previews',[]))>=25 and all(p['status']==1 for p in s.get('pngs',[])))
      scrollGeometry=json.loads(ipc('galleryScrollInfo'));assert scrollGeometry['barWidth']==12 and scrollGeometry['barHeight']>300 and scrollGeometry['x']>700,scrollGeometry
      assert state['background']=='#00000000' and state['surface']=='#00000000' and state['searchFill']=='#00000000' and state['glass'],state
      materials=[]
      for kind in ['off','reduced','on']:
       ipc('galleryMaterials',kind);time.sleep(.12);material=json.loads(ipc('galleryState'));materials.append(material)
       assert material['glass']==(kind=='on'),material
       assert material['surface']==('#00000000' if kind=='on' else '#f3f3f6' if mode=='light' else '#28282b'),material
       if lang=='pt_BR':subprocess.run(['grim',str(a.output/f'{lang}-{mode}-{kind}-{scale}-material.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
       assert material['searchFill']==('#00000000' if kind=='on' else '#80ffffff' if mode=='light' else '#272729'),material
      ipc('widgetsOpen');time.sleep(.4)
      for kind in ['off','reduced','on']:
       ipc('galleryMaterials',kind);time.sleep(.12);field=json.loads(ipc('widgetSearchState'))
       assert field['ready'] and field['glass']==(kind=='on'),field
       assert field['fill']==('#00000000' if kind=='on' else '#80ffffff' if mode=='light' else '#272729'),field
      ipc('widgetsClose');time.sleep(.22)
      for x,y in [(35,70),(240,160)]:
       geometry=json.loads(ipc('galleryGeometry',str(x),str(y)));assert geometry==dict(x=0,y=0,selfExcluded=True),geometry
      assert state['contentTop']>=32,state
      assert state['foreground']==state['expectedInk'],state
      assert state['done']=={'en':'Done','pt_BR':'Concluído','es':'Listo'}[lang],state
      assert state['search']=={'en':'Search Controls','pt_BR':'Buscar controles','es':'Buscar controles'}[lang],state
      assert all(p['source'].endswith('.png') for p in state['pngs']),state
      assert all(p['glyph']!='settings' or p['id']=='extra_settings' for p in state['previews']),state
      assert not state['clipped'],state['clipped']
      ipc('galleryCategory','media');galleryWait(lambda s:s['sections']==['media'])
      ipc('galleryCategory','screen');galleryWait(lambda s:s['sections']==['screen'])
      ipc('gallerySearch','no-control-qa-xyz');galleryWait(lambda s:s['sections']==[])
      ipc('gallerySearch','');ipc('galleryCategory','all');galleryWait(lambda s:len(s['previews'])>=25)
      ipc('galleryHover','false');time.sleep(.22);width=json.loads(ipc('galleryState'))['width'];ipc('galleryHover','true');timeline=[];until=time.monotonic()+.24
      while time.monotonic()<until:timeline.append(json.loads(ipc('galleryState'))['scale']);time.sleep(.02)
      state=json.loads(ipc('galleryState'));assert abs(state['scale']-1.015)<.0001 and state['width']==width,(state,timeline)
      assert any(1<x<1.015 for x in timeline),timeline
      subprocess.run(['grim',str(a.output/f'{lang}-{mode}-{scale}-gallery.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
      if lang=='pt_BR' and mode=='dark':
       for category in ['gaming','utilities']:
        ipc('galleryCategory',category);galleryWait(lambda s:s['sections']==[category]);time.sleep(.1)
        subprocess.run(['grim',str(a.output/f'{category}-{scale}-icons.png')],env=e,check=True,stderr=subprocess.DEVNULL,timeout=8)
       ipc('galleryCategory','all');galleryWait(lambda s:len(s['previews'])>=25)
      previous=any(item['type']=='wifiWidget' for item in state['items'])
      ipc('galleryClick','wifiWidget')
      state=galleryWait(lambda s:any(item['type']=='wifiWidget' for item in s['items'])!=previous)
      ipc('galleryDone');galleryWait(lambda s:not s['open'])
      report.append(dict(lang=lang,mode=mode,scale=scale,clipped=state['clipped'],previews=state['previews'],pngs=state['pngs'],motion=timeline,materials=[dict(glass=m['glass'],surface=m['surface'],search=m['searchFill']) for m in materials]))
    socket=next(runtime.glob('sway-ipc.*.sock'));env=dict(e,SWAYSOCK=str(socket));swaymsg='/nix/store/25r5j8hwb9z9pp43zc9xqsgm21p30mv3-sway-unwrapped-1.12/bin/swaymsg'
    tree=json.loads(subprocess.check_output([swaymsg,'-t','get_tree','-r'],env=env,text=True))
    def find(node):
     if node.get('name')=='Private Launchpad':return node
     for c in node.get('nodes',[])+node.get('floating_nodes',[]):
      found=find(c)
      if found:return found
    native=find(tree);assert native
    vp=subprocess.Popen([str(pointer_binary)],env=e,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True);processes.append(vp)
    def send(command):vp.stdin.write(command+'\\n');vp.stdin.flush();assert vp.stdout.readline().strip()=='ok'
    def point(x,y):send(f'at {x*1920/2560} {y*1080/1600}')
    ipc('launchReset');start=json.loads(ipc('launchState'));p=start['position'];x=native['rect']['x']+(p['x']+start['width']/2)*scale;y=native['rect']['y']+(p['y']+14)*scale
    point(x,y);time.sleep(.12);send('wheel 0 15');time.sleep(.2);wheel=json.loads(ipc('launchState'));assert wheel['x']>start['x'],(start,wheel)
    send('finger 18 0');time.sleep(.15);finger=json.loads(ipc('launchState'));assert finger['x']>wheel['x'],(wheel,finger)
    ipc('launchReset');point(x+120,y);send('down');time.sleep(.05)
    for i in range(12):send('move -12 0');time.sleep(.015)
    send('up');time.sleep(.2);drag=json.loads(ipc('launchState'));assert drag['x']>0,drag
    send('wheel 0 20000');time.sleep(.2);end=json.loads(ipc('launchState'));assert abs(end['x']-(end['contentWidth']-end['width']))<2,end
    send('wheel 0 -20000');time.sleep(.2);home=json.loads(ipc('launchState'));assert home['x']<1,home
    assert drag['active']==start['active'],(drag,start)
    point(x,y+140*scale);send('wheel 0 15');time.sleep(.2);vertical=json.loads(ipc('launchState'));assert vertical['verticalY']>home['verticalY'] and abs(vertical['x']-home['x'])<1,(home,vertical)
    ipc('launchReset');time.sleep(.2);choice=json.loads(ipc('launchState'))['choice'];point(native['rect']['x']+choice['x']*scale,native['rect']['y']+choice['y']*scale);time.sleep(.08);send('down');time.sleep(.08);send('up');time.sleep(.15);selected=json.loads(ipc('launchState'));assert selected['active']=='Réseaux sociaux',selected
    assert all(s['activations']==0 for s in [start,wheel,finger,drag,end,home])
    (a.output/f'launchpad-wheel-{scale}.json').write_text(json.dumps(dict(start=start,wheel=wheel,finger=finger,drag=drag,end=end,home=home)))
    send('stop');time.sleep(.15)
    ipc('controlDragOpen');until=time.monotonic()+8;dragState={}
    while time.monotonic()<until:
     dragState=json.loads(ipc('controlDragState'))
     if dragState.get('ready'):break
     time.sleep(.05)
    assert dragState.get('ready'),dragState
    # Each scale shares the saved layout. Remove the previous drop before testing another addition.
    if any(item['type']=='extra_microphone' for item in dragState['items']):
     ipc('galleryClick','extra_microphone')
     galleryWait(lambda s:all(item['type']!='extra_microphone' for item in s['items']))
    time.sleep(.3);dragState=json.loads(ipc('controlDragState'));before=len(dragState['items']);src=dragState['source'];dst=dragState['target']
    def windowRect(title):
     data=json.loads(subprocess.check_output([swaymsg,'-t','get_tree','-r'],env=env,text=True))
     def lookup(node):
      if node.get('name')==title:return node['rect']
      for child in node.get('nodes',[])+node.get('floating_nodes',[]):
       result=lookup(child)
       if result:return result
     return lookup(data)
    ipc('galleryScrollReset');time.sleep(.15);scrollBefore=json.loads(ipc('galleryScrollInfo'));assert 0<scrollBefore['size']<1,scrollBefore
    rect=dict(x=0,y=scrollBefore['top']*scale);point(rect['x']+scrollBefore['x']*scale,rect['y']+scrollBefore['y']*scale);time.sleep(.22)
    hovered=json.loads(ipc('galleryScrollInfo'));assert hovered['hovered'] and abs(hovered['width']-8)<.1 and hovered['opacity']>.5,hovered
    subprocess.run(['grim',str(a.output/f'editor-scroll-hover-{scale}.png')],env=env,check=True,stderr=subprocess.DEVNULL,timeout=8)
    # Wheel the content viewport; the thumb is for pointer dragging, matching
    # the widget editor's existing ScrollBar behavior.
    point(rect['x']+(hovered['x']-40)*scale,rect['y']+(hovered['y']+150)*scale)
    time.sleep(.15)
    for step in range(4):send('wheel 0 20');time.sleep(.03)
    time.sleep(.22);wheelState=json.loads(ipc('galleryScrollInfo'));assert wheelState['contentY']>scrollBefore['contentY'],(scrollBefore,wheelState)
    point(rect['x']+wheelState['x']*scale,rect['y']+wheelState['y']*scale);send('down');time.sleep(.08)
    for step in range(8):send('move 0 8');time.sleep(.02)
    send('up');time.sleep(.22);dragScroll=json.loads(ipc('galleryScrollInfo'));assert dragScroll['contentY']>wheelState['contentY'],(wheelState,dragScroll)
    handle=json.loads(ipc('galleryMoveHandle','header'));point(rect['x']+handle['x']*scale,rect['y']+handle['y']*scale);time.sleep(.22)
    idle=json.loads(ipc('galleryScrollInfo'));assert not idle['hovered'] and abs(idle['width']-5)<.1,idle
    (a.output/f'editor-scroll-{scale}.json').write_text(json.dumps(dict(before=scrollBefore,hover=hovered,wheel=wheelState,drag=dragScroll,idle=idle)))
    ipc('galleryScrollReset');time.sleep(.15)
    sourceRect=rect;targetRect=windowRect(dragState['targetTitle']);assert sourceRect and targetRect,dragState
    src=dict(x=sourceRect['x']+src['x']*scale,y=sourceRect['y']+src['y']*scale);dst=dict(x=targetRect['x']+dst['x']*scale,y=targetRect['y']+dst['y']*scale)
    point(src['x'],src['y']);time.sleep(.12);send('down');time.sleep(.15)
    for step in range(1,17):point(src['x']+(dst['x']-src['x'])*step/16,src['y']+(dst['y']-src['y'])*step/16);time.sleep(.025)
    time.sleep(.15);send('up');until=time.monotonic()+8
    while time.monotonic()<until:
     dropped=json.loads(ipc('controlDragState'))
     if len(dropped['items'])==before+1:break
     time.sleep(.05)
    assert len(dropped['items'])==before+1,(dragState,dropped)
    assert dropped['items'][-1]['type']=='extra_microphone',dropped
    (a.output/f'control-native-drop-{scale}.json').write_text(json.dumps(dict(before=dragState,after=dropped)))
    # The gallery is a layer surface. Check each handle in screen coordinates
    # because it has no floating client rectangle in the compositor tree.
    point(1280,800);time.sleep(.4)
    moved=[]
    for handle in ['header','sidebar','footer']:
     position=json.loads(ipc('galleryMoveHandle',handle));assert 'x' in position,position
     initial=position;point(position['x']*scale,rect['y']+position['y']*scale)
     time.sleep(.2);send('down');time.sleep(.12)
     for step in range(10):send('move -6 -4' if handle=='sidebar' else 'move 6 4');time.sleep(.02)
     send('up');time.sleep(.2);final=json.loads(ipc('galleryMoveHandle',handle))
     assert abs(final['x']-initial['x'])>=12 and abs(final['y']-initial['y'])>=5,(handle,initial,final)
     moved.append(dict(handle=handle,before=initial,after=final))
    (a.output/f'control-window-move-{scale}.json').write_text(json.dumps(moved))
    ipc('controlDragClose')
    vp.terminate();vp.wait(timeout=5);processes.remove(vp)
'''
source=source[:a]+checks+source[b:];source=source.replace("print('PASS languages, all Finder/terminal menus, label fit, captured-window dispatch and localized Help URLs at scales',a.scales)","print('PASS PNG gallery, themes/locales, confirmation motion and real wheel/finger/drag at scales',a.scales)")
exec(source,menus.__dict__)
if __name__=='__main__':menus.main()
