"""Native island review in an explicitly private compositor; no host input."""
from pathlib import Path
import os,subprocess,tempfile,time,json,signal,shutil,re
import unittest,sys
REQUIRED=['QUICKINTOSH_TEST_SOURCE','QUICKINTOSH_TEST_QS','QUICKINTOSH_TEST_PRIVATE_RUNTIME','QUICKINTOSH_TEST_PRIVATE_WAYLAND','QUICKINTOSH_TEST_PRIVATE_HYPRLAND','QUICKINTOSH_TEST_CONFIG','QUICKINTOSH_TEST_GLASS_PLUGIN']
@unittest.skipUnless(all(os.environ.get(k) for k in REQUIRED),'Built shell and private compositor required')
class IslandSurfaceUI(unittest.TestCase):
 def test_native_surface_navigation_edit_hold_and_collapse(self):
  source=Path(os.environ['QUICKINTOSH_TEST_SOURCE']);qs=os.environ['QUICKINTOSH_TEST_QS']
  runtime=os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME'];assert not Path(runtime).resolve().is_relative_to('/run/user')
  out=Path(os.environ.get('QUICKINTOSH_REVIEW_DIR',tempfile.mkdtemp(prefix='qi-review-artifacts-')));out.mkdir(parents=True,exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='qi-review-a-') as tmp:
   root=Path(tmp)
   for entry in source.iterdir():
    if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
   def writable_dir(path):
    p=root/path;target=p.resolve();p.unlink();p.mkdir()
    for e in target.iterdir():(p/e.name).symlink_to(e,target_is_directory=e.is_dir())
   writable_dir('rosa');writable_dir('rosa/overlays')
   if os.environ.get('QUICKINTOSH_REVIEW_AUDIO')=='1':
    writable_dir('island-shelf')
    p=root/'island-shelf/AudioShelf.qml';audio=p.read_text();p.unlink();audio=re.sub(r'readonly property var streams:.*',"readonly property var streams:[{name:'spotify',description:'Spotify',properties:{'application.name':'Spotify','application.icon-name':'spotify'},audio:{volume:.68,muted:false}},{name:'quickshell',description:'Quickshell',properties:{'application.name':'Quickshell'},audio:{volume:1,muted:false}}]",audio);audio=audio.replace('objects:root.visible ? root.streams:[]','objects:[]');p.write_text(audio)
   p=root/'rosa/overlays/IslandDashboard.qml';s=p.read_text();p.unlink();s=s.replace('    readonly property var notices: {','    property var reviewNotices:[]\n    readonly property var notices: {\n        if(panel.reviewNotices.length)return panel.reviewNotices',1);s=s.replace('readonly property int audioBodyHeight:Math.min(340,78+Math.max(1,Pipewire.nodes.values.filter(n=>n.isStream && n.audio).length)*46)','readonly property int audioBodyHeight:170') if os.environ.get('QUICKINTOSH_REVIEW_AUDIO')=='1' else s;s=s.replace('    id: panel','    id: panel\n    readonly property var qaGeometry:({bodyWidth:body.width,bodyHeight:body.height,navY:navigation.y,navHeight:navigation.height,contentWidth:pageContent.width,contentHeight:pageContent.height,contentScale:pageContent.scale})',1);p.write_text(s)
   (root/'shell.qml').write_text('''import QtQuick
  import QtTest
  import Quickshell
  import Quickshell.Io
  import Quickshell.Wayland
  import qs.services
  import qs.rosa.services
  import qs.rosa.overlays
  import qs.ui.topbar.statusarea.notifcenter
  import "island-shelf"
  ShellRoot{
   ActionRing{id:ringReviewPanel}
   SelectionActions{id:selectionReviewPanel}
   TestCase{id:pointer;name:"PrivateMenuPointer";when:false}
   function named(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const found=named(child,name);if(found)return found}return null}
   function visualNames(item){if(!item)return [];let names=item.objectName ? [item.objectName]:[];for(const child of item.children || [])names=names.concat(visualNames(child));return names}
   property bool reviewInitialised:false
   function populateReview(){
    ShellConfig.options.wallpaper.path=Quickshell.env("QUICKINTOSH_REVIEW_BACKGROUND").replace("file://","");ShellConfig.options.wallpaper.pathLight="";ShellConfig.options.wallpaper.pathDark="";
    if(!reviewInitialised){reviewInitialised=true;ShelfState.add(JSON.parse(Quickshell.env('QA_TRAY_FILES')))}
    NotesState.notes=[{id:'review1',text:'Launch day\\nFinish the release notes.'},{id:'review2',text:'Podcast ideas\\nA conversation about creativity.'}];

    CalendarState.available=true;CalendarState.events=[{time:'10:00–10:45',title:'Design sync'},{time:'13:30–14:30',title:'Lunch with Sam'},{time:'15:00–16:00',title:'Launch review'}];
    WeatherState.available=true;WeatherState.city='Cupertino';WeatherState.tempC=21;WeatherState.description='Mostly sunny';WeatherState.weatherCode=0;WeatherState.forecast=[0,1,2,3,4,5,6].map(i=>({date:new Date(Date.UTC(2026,10,27+i)).toISOString().slice(0,10),code:[0,1,2,61,63,95,0][i],tempMax:25-i,tempMin:14-i}));WeatherState.hourly=[{time:'2026-11-27T10:00',temp:21,code:0},{time:'2026-11-27T11:00',temp:22,code:0},{time:'2026-11-27T12:00',temp:24,code:2},{time:'2026-11-27T13:00',temp:25,code:0}];IslandConfig.setStyle('dashboardWeatherLocation',true);
   }
   PanelWindow{anchors{left:true;right:true;top:true;bottom:true}exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Background;color:'#292b36';Image{anchors.fill:parent;fillMode:Image.PreserveAspectCrop;source:Quickshell.env('QUICKINTOSH_REVIEW_BACKGROUND') || Quickshell.shellPath('assets/wallpapers/daniel-leone.jpg')}}
   QtObject{id:replyNotice;property string appName:'Messages';property string summary:'Alex Morgan';property string body:'Look at this sunset! Dinner at seven?';property string appIcon:'mail-message';property string image:Quickshell.env('QA_MEDIA_ART');property bool hasInlineReply:true;property string inlineReplyPlaceholder:'Reply';property var actions:[];property string received:'';function sendInlineReply(text){received=text}}
   QtObject{id:bannerNotice;property string appName:'Quickintosh';property string summary:'Notification material';property string body:'A translucent banner over the desktop, using the same glass material as the shell.';property string appIcon:'preferences-system';property var actions:[];function dismiss(){}}
   NotifPopup{}
   DragBasket{id:basketPanel}
   FloatingTray{}
   TransformWindow{}
   FloatingMusic{id:floatingReview}
   PanelWindow{id:playerReview;visible:false;implicitWidth:760;implicitHeight:540;anchors{top:true;left:true}exclusionMode:ExclusionMode.Ignore;color:'#171719';WlrLayershell.namespace:'qi-player-review'
    property bool portrait:false
    ShelfMedia{id:reviewPlayer;anchors.fill:parent;anchors.margins:22;portrait:playerReview.portrait;showPopout:false}
   }
   IslandDashboard{id:island;reviewNotices:[replyNotice];output:Quickshell.screens[0];expanded:false;onDismissed:expanded=false}
   IpcHandler{target:'reviewA';function navigationPreference(key:string,value:bool):void{ShelfNavigation.set(key,value)}function navigationPin(index:int,key:string):void{ShelfNavigation.pin(index,key)}function navigationActivate(key:string):void{ShelfNavigation.activate(key)}function navigationEmpty():void{ShelfState.send({action:'clear'})}function navigationSwipe(delta:int):void{island.navigationSwipeAt=0;island.navigationSwipe(delta)}function navigationState():string{return JSON.stringify({shown:ShelfNavigation.shown,widgets:ShelfNavigation.widgetsShown,trayOnly:ShelfNavigation.trayOnlyWithFiles,favorites:ShelfNavigation.favorites,trayVisible:named(island.contentItem,'navigation-tray')?.visible,widgetsVisible:named(island.contentItem,'navigation-widgets')?.visible,page:island.page})}function batteryReview():void{named(island.contentItem,'shelf-batteries').reviewDevices=[{id:'fixture-pc',name:'Laptop',percent:81,charging:true,kind:'laptop'},{id:'fixture-headset',name:'Headphones',percent:57,charging:false,kind:'headphones'},{id:'fixture-phone',name:'Phone',percent:64,charging:false,kind:'phone'}]}function batteryEdgeReview():void{named(island.contentItem,'shelf-batteries').reviewDevices=[{id:'low',name:'Low · Charging',percent:12,charging:true,kind:'headphones'},{id:'orange',name:'Charging',percent:28,charging:true,kind:'phone'},{id:'full',name:'Charged',percent:100,charging:true,kind:'laptop'},{id:'offline',name:'Disconnected',percent:64,charging:false,kind:'phone',connected:false}]}function translateReview():void{named(island.contentItem,'translate-input').text='Good morning';named(island.contentItem,'shelf-translate').run()}function translateState():string{const widget=named(island.contentItem,'shelf-translate');return JSON.stringify({result:widget?.result,error:widget?.error})}function nearbyReview():void{const tray=named(island.contentItem,'shelf-file-tray');tray.nearbyPanel.paths=['/tmp/review-photo.png'];tray.nearbyPanel.devices=[{id:'fixture-phone',name:'Android phone'},{id:'fixture-tablet',name:'Tablet'}];tray.nearbyPopup.open()}function banner(on:bool):void{ShellConfig.options.wallpaper.path=Quickshell.env('QUICKINTOSH_REVIEW_BACKGROUND').replace('file://','');ShellConfig.options.wallpaper.pathDark='';ShellConfig.options.wallpaper.pathLight='';SettingsPreferences.notifications.duration=60000;if(on)NotifService.popupModel.insert(0,{notifObj:bannerNotice});else NotifService.removePopup(bannerNotice,true)}function tabBench():string{const samples=[];for(let pass=0;pass<4;pass++)for(let n=0;n<14;n++){const start=Date.now();island.selectPage(n);samples.push({page:n,ms:Date.now()-start,immediate:island.page===n})}return JSON.stringify(samples)}function expandIsland():string{island.expanded=true;return 'expanded='+island.expanded}function replyReview():string{function find(item){if(item.objectName==='notification-reply')return item;for(const child of item.children || []){const match=find(child);if(match)return match}return null}const field=find(island.contentItem);if(!field)return 'missing';field.text='Count me in! See you at 7.';field.accepted();return replyNotice.received}function basketDragState():string{const target=named(basketPanel.contentItem,'basket-target-transform');return JSON.stringify({contains:target?.containsDrag,x:target?.x,y:target?.y,hasUrls:target?.drag?.hasUrls,keys:target?.drag?.keys})}function nativeDragState():string{const item=named(island.contentItem,'tray-item-0');return JSON.stringify({pressed:item?.pressed,dragging:item?.drag.active,enabled:item?.enabled,visible:item?.visible})}function nativeTrayPoint():string{const item=named(island.contentItem,'tray-item-0');if(!item)return '[]';const p=item.mapToItem(island.contentItem,item.width/2,item.height/2);return JSON.stringify([Math.round((island.output.width-island.width)/2+p.x),Math.round(island.margins.top+p.y)])}function menuOpen():void{const button=named(island.contentItem,'home-options');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}function slotOrder():string{return JSON.stringify([1,2,3,4].map(i=>IslandConfig.s('shelfSlot'+i)))}function reorderReview():string{const before=[1,2,3,4].map(i=>IslandConfig.s('shelfSlot'+i));const from=named(island.contentItem,'reorder-0');const to=named(island.contentItem,'home-slot-1');const point=to.mapToItem(from,to.width/2,20);pointer.mousePress(from,from.width/2,from.height/2,Qt.LeftButton);pointer.mouseMove(from,from.width/2+20,from.height/2,60);pointer.mouseMove(from,point.x,point.y,100);pointer.mouseRelease(from,point.x,point.y,Qt.LeftButton);return JSON.stringify({before:before,after:[1,2,3,4].map(i=>IslandConfig.s('shelfSlot'+i))})}function menuHover():void{const menu=named(island.contentItem,'shelf-home-editor').contextMenu;const item=menu.itemAt(0);pointer.mouseMove(item,item.width/2,item.height/2)}function menuSelect():void{const menu=named(island.contentItem,'shelf-home-editor').contextMenu;const item=menu.itemAt(0);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}function menuState():string{const menu=named(island.contentItem,'shelf-home-editor')?.contextMenu;const button=named(island.contentItem,'home-options');return JSON.stringify({visible:menu?.visible,width:menu?.width,height:menu?.height,glassReady:menu?.glassReady,material:menu?.materialState,x:menu?.x,y:menu?.y,parentName:menu?.parent?.objectName,editing:ShelfState.editing,right:menu?.contentItem.mapToGlobal(menu.contentItem.width,0).x,buttonRight:button?.mapToGlobal(button.width,0).x})}function close():void{island.expanded=false}function holdReview(on:bool):void{ShelfState.interaction(on)}function editHome(on:bool):void{ShelfState.editing=on}function page(n:int):void{playerReview.visible=false;island.selectPage(n)}function playerMode(name:string):void{playerReview.portrait=name==='player';playerReview.implicitWidth=name==='activity' ? 440:name==='mini' ? 340:360;playerReview.implicitHeight=name==='activity' ? 178:name==='mini' ? 254:540;playerReview.visible=true}function floatingMode(name:string):void{playerReview.visible=false;IslandConfig.setStyle("floatingPlayerSize",name);ShelfState.playerOpen=true}function basketReview(on:bool):void{ShelfState.basketPosition=Qt.point(960,540);ShelfState.basketOpen=on}function notchReview(on:bool):void{IslandConfig.setStyle('surfaceMode',on ? 'notch':'island')}function transformReview(on:bool):void{island.expanded=!on;ShelfState.transformPaths=ShelfState.items.filter(i=>i.name.endsWith('.png')).map(i=>i.path);ShelfState.transformOpen=on}function closePlayer():void{ShelfState.playerOpen=false}function volume(value:real):void{MprisState.activePlayer.volume=value}function populate():void{populateReview()}function queueReview():void{ShelfState.send({action:'queueAction',player:MprisState.activePlayer.dbusName,operation:'jump',id:ShelfState.queueData.items[1].id})}function queueAdd():void{ShelfState.send({action:'queueAction',player:MprisState.activePlayer.dbusName,operation:'add',path:Quickshell.env('QA_TRANSCRIBE_FILE')})}function queueRemove():void{ShelfState.send({action:'queueAction',player:MprisState.activePlayer.dbusName,operation:'remove',id:ShelfState.queueData.items[2].id})}function queueState():string{return JSON.stringify(ShelfState.queueData)}function editorReview(on:bool):void{ShelfState.editing=on;if(on)island.selectPage(0)}function orderReview():string{ShelfState.useWidget('notes');return JSON.stringify(ShelfState.orderWidgets([{key:'media'},{key:'weather'},{key:'notes'}]).map(x=>x.key))}function cleanerReview(on:bool):void{const storage=named(island.contentItem,'shelf-storage');if(!storage)return;storage.selectedApp={id:'org.example.Test',name:'Example App',kind:'flatpak',removable:true};storage.removeData=false;ShelfState.appDataReview={id:'org.example.Test',items:[{path:'/home/example/.var/app/org.example.Test',size:1024,bounded:false}]};if(on)storage.reviewPopup.open();else storage.reviewPopup.close()}function cleanerDataSelected():bool{return named(island.contentItem,'shelf-storage')?.removeData || false}function selectionEnable(on:bool):void{ShelfState.utilityPreferences=Object.assign({},ShelfState.utilityPreferences,{selectionActionsEnabled:on})}function selectionCopy():void{ShelfState.send({action:'copyText',text:ShelfState.selectionText});ShelfState.clearSelection()}function ringReview(count:int):void{ShelfState.utilityPreferences=Object.assign({},ShelfState.utilityPreferences,{ringCount:count});ShelfState.showRing()}function ringActivate(index:int):void{ShelfState.utilityPreferences=Object.assign({},ShelfState.utilityPreferences,{ringActions:['shotArea','shotWindow','clipboard']});ShelfState.activateRing(index)}function ringFastRelease():void{ShelfState.showRing();ShelfState.activateRing(-1)}function transcribeReview():void{named(island.contentItem,'shelf-transcribe').begin({action:'file',path:Quickshell.env('QA_TRANSCRIBE_FILE')})}function transcribeState():string{const widget=named(island.contentItem,'shelf-transcribe');return JSON.stringify({phase:widget?.phase,transcript:widget?.transcript,error:widget?.error})}function terminalReview():void{const widget=named(island.contentItem,'shelf-terminal');const field=named(island.contentItem,'terminal-command');field.text='printf QUICK_TERMINAL_OK';widget.run()}function terminalState():string{return named(island.contentItem,'shelf-terminal')?.output || ''}function developerReview():void{const widget=named(island.contentItem,'shelf-developer-tools');const field=named(island.contentItem,'developer-input');field.text='{\"hello\":true}';widget.run()}function developerState():string{const widget=named(island.contentItem,'shelf-developer-tools');return JSON.stringify({result:widget?.result,error:widget?.error})}function detail(key:string):void{island.detailWidget=key;island.selectPage(13)}function playback():void{MprisState.togglePlaying()}function state():string{return JSON.stringify({transformOpen:ShelfState.transformOpen,transformPaths:ShelfState.transformPaths,selectionVisible:selectionReviewPanel.visible,selectionText:ShelfState.selectionText,ringVisible:ringReviewPanel.visible,ringWidth:ringReviewPanel.width,ringHeight:ringReviewPanel.height,basketVisible:basketPanel.visible,basketWidth:basketPanel.width,basketHeight:basketPanel.height,basketX:basketPanel.margins.left,basketY:basketPanel.margins.top,basketScreen:basketPanel.screen?.name,banners:NotifService.popupModel.count,reserveClockSpace:IslandConfig.s("reserveClockSpace"),playerVolume:MprisState.activePlayer ? MprisState.activePlayer.volume:0,playerLayout:reviewPlayer.qaLayout,playing:MprisState.isPlaying,hasPlayer:MprisState.hasPlayer,expanded:island.expanded,page:island.page,hold:ShelfState.holdOpen,clipCount:ShelfState.clips.length,fileIcon:IconResolver.forFile('thought.txt'),names:visualNames(island.contentItem),geometry:island.qaGeometry})}}
  }''')
   env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_CACHE_HOME=tmp+'/.cache',XDG_STATE_HOME=tmp+'/.state',XDG_RUNTIME_DIR=runtime,WAYLAND_DISPLAY=os.environ['QUICKINTOSH_TEST_PRIVATE_WAYLAND'],HYPRLAND_INSTANCE_SIGNATURE=os.environ['QUICKINTOSH_TEST_PRIVATE_HYPRLAND'],DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
   env.setdefault('QUICKINTOSH_REVIEW_BACKGROUND',(source/'assets/weather-backgrounds/rain.webp').as_uri())
   env.pop('DISPLAY',None);env['QT_NO_XDG_DESKTOP_PORTAL']='1'
   icons=root/'.local/share/icons';icons.parent.mkdir(parents=True);icons.symlink_to(source/'assets/icons_desktop',target_is_directory=True)
   env['XDG_DATA_HOME']=str(root/'.local/share')
   qt6ct=root/'.config/qt6ct';qt6ct.mkdir(parents=True)
   (qt6ct/'qt6ct.conf').write_text('[Appearance]\nicon_theme=MacTahoe-dark\n')
   clips=root/'.cache/quickshell/spotlight_clip';clips.mkdir(parents=True)
   (clips/'thought.txt').write_text('A quick thought to keep nearby.')
   (clips/'color.txt').write_text('#6F7BF2')
   cover=Path(os.environ['QA_MEDIA_ART'].removeprefix('file://'));shutil.copyfile(cover,clips/'cover.png')
   env['QA_TRAY_FILES']=json.dumps([str(clips/'thought.txt'),str(clips/'cover.png')])
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   address=bus.stdout.readline().strip();assert address.startswith('unix:path='+tmp+'/bus'),address
   env['DBUS_SESSION_BUS_ADDRESS']=address
   mediaLog=(out/'mpris.log').open('w')
   media=subprocess.Popen([os.environ.get('QUICKINTOSH_TEST_PYTHON',sys.executable),str(Path(__file__).parent/'fixtures/mpris_player.py'),str(out/'mpris-actions.jsonl')],env=env,stdout=mediaLog,stderr=mediaLog)

   def ctl(*args):return subprocess.check_output(['hyprctl',*args],env=env,text=True,timeout=30)
   ctl('dismissnotify','-1')
   ctl('plugin','load',os.environ['QUICKINTOSH_TEST_GLASS_PLUGIN'])
   config=Path(os.environ['QUICKINTOSH_TEST_CONFIG']);config.write_text(config.read_text()+"\nif hl.plugin.hyprglass then hl.plugin.hyprglass.config({enabled=true,layers={enabled=true,force_live_resample=false}});hl.plugin.hyprglass.preset('quickintosh-island',{inherits='pomme',blur_strength=0.65,bevel_strength=0.18,specular_strength=0.22,dark={brightness=1,contrast=1,tint_color=0},light={brightness=1,contrast=1,tint_color=0}});hl.plugin.hyprglass.layer('quickintosh-island-dashboard',{preset='quickintosh-island',mask_mode='contour',mask_threshold=0.004,live_resample=true}) end\n")
   ctl('reload');ctl('dismissnotify','-1')
   def ipc(*args):
    r=subprocess.run([qs,'-p',tmp,'ipc','call','reviewA',*args],env=env,capture_output=True,text=True,timeout=30)
    if r.returncode:raise RuntimeError(r.stdout+r.stderr+(root/'log').read_text()[-4000:])
    return r.stdout
   def wait_state(predicate):
    deadline=time.monotonic()+30;last={}
    while time.monotonic()<deadline:
     last=json.loads(ipc('state'))
     if predicate(last):return last
     time.sleep(.04)
    raise AssertionError('UI did not settle: '+str(last))
   with (root/'log').open('w') as log:p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
   try:
    deadline=time.monotonic()+90;startup_error=None
    while time.monotonic()<deadline:
     assert p.poll() is None,(root/'log').read_text()
     try:state=json.loads(ipc('state'));break
     except (RuntimeError,ValueError,subprocess.TimeoutExpired) as error:startup_error=error;time.sleep(.1)
    else:raise RuntimeError('No UI IPC: '+str(startup_error))
    wait_state(lambda s:s.get('hasPlayer') and s.get('playing') and s.get('fileIcon'));assert json.loads(ipc('state'))['reserveClockSpace'] is True;ipc('playback');wait_state(lambda s:not s['playing']);ipc('playback');wait_state(lambda s:s['playing'])
    ctl('eval','hl.dispatch(hl.dsp.cursor.move({x=640,y=65}))')
    ipc('holdReview','true');ipc('expandIsland')
    state=wait_state(lambda s:s['expanded'] and abs(s['geometry']['bodyHeight']-244)<.01)
    assert state['geometry']['contentScale']==1,state
    assert abs(state['geometry']['bodyHeight']-244)<.01,state
    ipc('populate');ipc('expandIsland')
    if os.environ.get('QUICKINTOSH_REVIEW_NATIVE_DRAG')=='1':
     plugin=Path('/tmp/qi-geometry-shelf-path').read_text().strip()+'/lib/quickintosh-geometry.so';ctl('plugin','load',plugin)
     ipc('page','6');wait_state(lambda s:s['page']==6 and 'tray-item-0' in s['names'] and abs(s['geometry']['bodyWidth']-720)<.01)
     time.sleep(.5);point=json.loads(ipc('nativeTrayPoint'));assert len(point)==2,point
     executable=Path('/tmp/qi-private-pointer-path').read_text().strip()+'/bin/qi-private-pointer'
     native=subprocess.Popen([executable],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
     def pointer_command(command):native.stdin.write(command+'\n');native.stdin.flush();assert native.stdout.readline().strip()=='ok';time.sleep(.07)
     def pointer_to(x,y):
      for _ in range(6):
       current=json.loads(ctl('-j','cursorpos'))
       if abs(current['x']-x)<3 and abs(current['y']-y)<3:return
       pointer_command('move '+str(x-current['x'])+' '+str(y-current['y']))
      current=json.loads(ctl('-j','cursorpos'));assert abs(current['x']-x)<5 and abs(current['y']-y)<5,current
     try:
      pointer_to(*point);pointer_command('down');time.sleep(.2);before={'source':point,'cursor':json.loads(ctl('-j','cursorpos')),'mouse':json.loads(ipc('nativeDragState'))};pointer_command('move 35 0');time.sleep(.2);before['afterMove']=json.loads(ipc('nativeDragState'));(out/'native-mouse-state.json').write_text(json.dumps(before,indent=2))
      for direction in [1,-1,1,-1,1,-1,1,-1,1,-1]:pointer_command('move '+str(direction*90)+' 0')
      state=wait_state(lambda s:s['basketVisible']);(out/'native-drag-before-drop.json').write_text(json.dumps({'state':state,'cursor':json.loads(ctl('-j','cursorpos')),'sourcePoint':point},indent=2))
      subprocess.run(['grim','-l','1',str(out/'native-drag-shake.png')],env=env,check=True,timeout=30)
      pointer_to(state['basketX']+195,state['basketY']+60);time.sleep(.2);(out/'native-target-state.json').write_text(ipc('basketDragState'));pointer_command('up')
      state=wait_state(lambda s:s['transformOpen'] and not s['basketVisible']);assert state['transformPaths'],state
      (out/'native-drag-state.json').write_text(json.dumps(state,indent=2))
      print('NATIVE_URI_DRAG_GLOBAL_SHAKE_AND_BASKET_TRANSFORM_DROP_OK');return
     finally:
      if native.poll() is None:
       pointer_command('up');native.stdin.write('quit\n');native.stdin.flush();native.wait(timeout=5)
      native.stdin.close();native.stdout.close()
    if os.environ.get('QUICKINTOSH_REVIEW_NEARBY')=='1':
     ipc('page','6');wait_state(lambda s:s['page']==6 and 'shelf-file-tray' in s['names']);ipc('nearbyReview');time.sleep(.7)
     subprocess.run(['grim','-l','1',str(out/'nearby-share.png')],env=env,check=True,timeout=30)
     diagnostics=(root/'log').read_text()
     for issue in ['ReferenceError:','TypeError:','Cannot assign','Failed to load configuration']:assert issue not in diagnostics,diagnostics[-8000:]
     print('NEARBY_RECIPIENT_PICKER_RENDER_OK_NO_FILES_SENT');return
    if os.environ.get('QUICKINTOSH_REVIEW_NAVIGATION')=='1':
     def nav_wait(predicate):
      for attempt in range(100):
       value=json.loads(ipc('navigationState'))
       if predicate(value):return value
       time.sleep(.1)
      raise AssertionError(value)
     ipc('page','0');time.sleep(.5)
     initial=nav_wait(lambda n:n['shown'] and n['widgets']);assert not initial['favorites'],initial
     assert 'navigation-favorite-storage' not in json.loads(ipc('state'))['names']
     subprocess.run(['grim','-l','1',str(out/'navigation-default.png')],env=env,check=True,timeout=30)
     ipc('navigationPreference','navigationWidgets','false');nav_wait(lambda n:not n['widgetsVisible'])
     ipc('navigationPreference','navigationTrayOnlyWithFiles','true');ipc('navigationEmpty');nav_wait(lambda n:n['trayOnly'] and not n['trayVisible'])
     ipc('navigationPreference','navigationShown','false');nav_wait(lambda n:not n['shown'])
     ipc('navigationPreference','navigationWidgets','true');nav_wait(lambda n:n['widgets'])
     ipc('navigationSwipe','-120');nav_wait(lambda n:n['page']==8)
     ipc('navigationPreference','navigationShown','true');nav_wait(lambda n:n['shown'])
     for index,key in enumerate(['media','clipboard','batteries','storage']):
      ipc('navigationPin',str(index),key);nav_wait(lambda n:len(n['favorites'])==index+1)
     ipc('navigationActivate','batteries');wait_state(lambda s:s['page']==13 and 'shelf-batteries' in s['names'])
     ipc('navigationActivate','storage');wait_state(lambda s:s['page']==14)
     ipc('page','0');time.sleep(.5)
     subprocess.run(['grim','-l','1',str(out/'navigation-favorites.png')],env=env,check=True,timeout=30)
     ipc('detail','navigation');wait_state(lambda s:'shelf-navigation-settings' in s['names']);time.sleep(.5)
     subprocess.run(['grim','-l','1',str(out/'navigation-settings.png')],env=env,check=True,timeout=30)
     ipc('navigationPin','0','storage');nav_wait(lambda n:n['favorites'].count('storage')==1 and len(n['favorites'])==3)
     diagnostics=(root/'log').read_text()
     for issue in ['ReferenceError:','TypeError:','Cannot assign','Failed to load configuration']:assert issue not in diagnostics,diagnostics[-8000:]
     print('NAVIGATION_DEFAULTS_FOUR_FAVORITES_SETTINGS_AND_HIDDEN_SWIPE_OK');return
    if os.environ.get('QUICKINTOSH_REVIEW_BATTERIES')=='1':
     ipc('detail','batteries');wait_state(lambda s:s['page']==13 and 'shelf-batteries' in s['names']);ipc('batteryReview');time.sleep(.7)
     subprocess.run(['grim','-l','1',str(out/'widget-batteries.png')],env=env,check=True,timeout=30)
     diagnostics=(root/'log').read_text()
     for issue in ['ReferenceError:','TypeError:','Cannot assign','Failed to load configuration']:assert issue not in diagnostics,diagnostics[-8000:]
     ipc('batteryEdgeReview');time.sleep(.4)
     subprocess.run(['grim','-l','1',str(out/'battery-low-offline.png')],env=env,check=True,timeout=30)
     print('BATTERY_RING_DEVICE_FIXTURE_RENDER_OK');return
    if os.environ.get('QUICKINTOSH_REVIEW_TEXTBOXES')=='1':
     for key in ['teleprompter','terminal','transcribe','vault','developer','translate']:
      ipc('detail',key);wait_state(lambda s:s['page']==13 and ('shelf-developer-tools' if key=='developer' else 'shelf-'+key) in s['names']);time.sleep(.5)
      if key=='translate':
       ipc('translateReview')
       for attempt in range(300):
        translated=json.loads(ipc('translateState'))
        if translated.get('result') or translated.get('error'):break
        time.sleep(.1)
       assert not translated.get('error') and translated.get('result'),translated
      if key=='terminal':
       ipc('terminalReview')
       for attempt in range(100):
        if 'QUICK_TERMINAL_OK' in ipc('terminalState'):break
        time.sleep(.1)
       assert 'QUICK_TERMINAL_OK' in ipc('terminalState')
      subprocess.run(['grim','-l','1',str(out/('widget-'+key+'.png'))],env=env,check=True,timeout=30)
     diagnostics=(root/'log').read_text()
     for issue in ['ReferenceError:','TypeError:','Cannot assign','Failed to load configuration']:assert issue not in diagnostics,diagnostics[-8000:]
     print('FOUR_TEXTBOX_SURFACES_AND_TERMINAL_INPUT_OUTPUT_OK');return
    if os.environ.get('QUICKINTOSH_REVIEW_MENU_TOGGLE')=='1':
     ipc('page','0');time.sleep(.5);ipc('menuOpen');time.sleep(.4)
     assert json.loads(ipc('menuState'))['visible']
     ipc('menuOpen');time.sleep(.3)
     assert not json.loads(ipc('menuState'))['visible'],'Second trigger reopened the menu'
     ipc('menuOpen');time.sleep(.4)
     assert json.loads(ipc('menuState'))['visible'],'Menu did not reopen on a new click'
     ipc('menuHover');time.sleep(.2)
     subprocess.run(['grim','-l','1',str(out/'menu-toggle-final.png')],env=env,check=True,timeout=30)
     ipc('menuOpen');time.sleep(.25)
     print('REAL_MENU_TRIGGER_OPEN_CLOSE_OPEN_OK')
    if os.environ.get('QUICKINTOSH_REVIEW_PLAYER_REFINEMENT')=='1':
     ipc('notchReview','true');ipc('page','3')
     state=wait_state(lambda s:s['page']==3 and abs(s['geometry']['navHeight']-36)<.01)
     time.sleep(.8)
     subprocess.run(['grim','-l','1',str(out/'notch-media.png')],env=env,check=True,timeout=30)
     diagnostics=(root/'log').read_text()
     for issue in ['ReferenceError:','TypeError:','Cannot assign','Failed to load configuration']:assert issue not in diagnostics,diagnostics[-8000:]
     print('PLAYER_INLINE_TIMES_LYRICS_AND_COMPACT_NAVIGATION_OK');return
    if os.environ.get('QUICKINTOSH_REVIEW_AUDIO')=='1':
     ipc('page','10');wait_state(lambda s:s['page']==10 and abs(s['geometry']['bodyWidth']-440)<.01);time.sleep(.6)
     subprocess.run(['grim','-l','1',str(out/'audio-rounded-fill.png')],env=env,check=True,timeout=30)
     diagnostics=(root/'log').read_text()
     for issue in ['ReferenceError:','TypeError:','Cannot assign','Cannot open file','Failed to load configuration']:assert issue not in diagnostics,diagnostics[-8000:]
     print('AUDIO_CAPSULE_CLIPPING_REFERENCE_RENDER_OK');return
    if os.environ.get('QUICKINTOSH_REVIEW_UTILITIES')=='1':
     subprocess.run([sys.executable,str(root/'island-shelf/ensure_ring_shortcut.py')],env=env,check=True,timeout=15)
     ring_binds=[b for b in json.loads(ctl('-j','binds')) if b.get('description','').startswith('Action Ring')]
     assert len(ring_binds)==2 and any(b.get('release') for b in ring_binds),ring_binds
     (out/'action-ring-shortcuts.json').write_text(json.dumps(ring_binds,indent=2))
     ipc('page','8');wait_state(lambda s:s['page']==8 and abs(s['geometry']['bodyHeight']-310)<.01);time.sleep(.6)
     subprocess.run(['grim','-l','1',str(out/'command-center.png')],env=env,check=True,timeout=30)
     for key in ['developer','teleprompter','vault','breather','terminal','transcribe','ring','selection','queue','jobs']:
      ipc('detail',key);wait_state(lambda s:abs(s['geometry']['bodyWidth']-620)<.01);time.sleep(.5)
      subprocess.run(['grim','-l','1',str(out/('widget-'+key+'.png'))],env=env,check=True,timeout=30)
      if key=='queue':
       for attempt in range(100):
        queue=json.loads(ipc('queueState'))
        if len(queue.get('items',[]))==2:break
        time.sleep(.1)
       assert queue.get('supported') and len(queue['items'])==2,queue
       ipc('queueReview')
       for attempt in range(100):
        queue=json.loads(ipc('queueState'))
        if queue.get('current')==queue['items'][1]['id']:break
        time.sleep(.1)
       assert queue['current']==queue['items'][1]['id'],queue
       ipc('queueAdd')
       for attempt in range(100):
        queue=json.loads(ipc('queueState'))
        if len(queue.get('items',[]))==3:break
        time.sleep(.1)
       assert len(queue['items'])==3,queue
       ipc('queueRemove')
       for attempt in range(100):
        queue=json.loads(ipc('queueState'))
        if len(queue.get('items',[]))==2:break
        time.sleep(.1)
       assert len(queue['items'])==2,queue
       subprocess.run(['grim','-l','1',str(out/'playing-next.png')],env=env,check=True,timeout=30)
      if key=='transcribe' and os.environ.get('QA_TRANSCRIBE_FILE'):
       ipc('transcribeReview')
       for attempt in range(300):
        transcript=json.loads(ipc('transcribeState'))
        if transcript.get('phase') in ('done','error'):break
        time.sleep(.1)
       assert not transcript.get('error') and 'country' in transcript.get('transcript','').lower(),transcript
      if key=='terminal':
       ipc('terminalReview')
       for attempt in range(100):
        if 'QUICK_TERMINAL_OK' in ipc('terminalState'):break
        time.sleep(.1)
       assert 'QUICK_TERMINAL_OK' in ipc('terminalState')
      if key=='developer':
       ipc('developerReview')
       for attempt in range(100):
        tool=json.loads(ipc('developerState'))
        if tool.get('result'):break
        time.sleep(.1)
       assert not tool.get('error') and json.loads(tool['result'])=={'hello':True},tool
     for count,width in [(1,328),(2,500),(3,672)]:
      ipc('ringReview',str(count));wait_state(lambda s:s['ringVisible'] and s['ringWidth']==width and s['ringHeight']==width);time.sleep(.5)
      subprocess.run(['grim','-l','1',str(out/('action-ring-'+str(count)+'.png'))],env=env,check=True,timeout=30)
      ipc('ringActivate','2');wait_state(lambda s:not s['ringVisible'] and s['page']==7)
     ipc('ringFastRelease');time.sleep(.5);assert not json.loads(ipc('state'))['ringVisible'],'Released ring reopened after cursor lookup'
     ipc('selectionEnable','true');time.sleep(.4)
     selection_owner=subprocess.Popen(['wl-copy','--primary','--foreground'],env=env,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
     try:
      selection_owner.stdin.write(b'Hello selection fixture');selection_owner.stdin.close()
      wait_state(lambda s:s['selectionVisible'] and s['selectionText']=='Hello selection fixture')
      time.sleep(.4);subprocess.run(['grim','-l','1',str(out/'selection-actions.png')],env=env,check=True,timeout=30)
      ipc('selectionCopy');wait_state(lambda s:not s['selectionVisible'] and s['selectionText']=='')
      for attempt in range(50):
       copied=subprocess.run(['wl-paste','--no-newline'],env=env,capture_output=True,text=True,timeout=5)
       if copied.stdout=='Hello selection fixture':break
       time.sleep(.1)
      assert copied.stdout=='Hello selection fixture',copied.stderr
     finally:
      ipc('selectionEnable','false')
      selection_owner.terminate();selection_owner.wait(timeout=5)

     ipc('page','14');wait_state(lambda s:s['page']==14 and 'shelf-storage' in s['names']);ipc('cleanerReview','true');time.sleep(.4)
     assert ipc('cleanerDataSelected').strip()=='false','Personal-data removal must be opt-in'
     subprocess.run(['grim','-l','1',str(out/'app-cleaner-review.png')],env=env,check=True,timeout=30)
     ipc('cleanerReview','false')
     assert json.loads(ipc('orderReview'))==['notes','media','weather']
     ipc('editorReview','true');wait_state(lambda s:s['page']==0 and abs(s['geometry']['bodyHeight']-334)<.01);time.sleep(.4)
     subprocess.run(['grim','-l','1',str(out/'personalization-refined.png')],env=env,check=True,timeout=30)
     swapped=json.loads(ipc('reorderReview'));swapped['after']=json.loads(ipc('slotOrder'));assert swapped['after'][0]==swapped['before'][1] and swapped['after'][1]==swapped['before'][0],swapped
     ipc('editorReview','false')
     ipc('notchReview','true');ipc('page','3');time.sleep(.8)
     subprocess.run(['grim','-l','1',str(out/'notch-media.png')],env=env,check=True,timeout=30)
     diagnostics=(root/'log').read_text()
     for issue in ['ReferenceError:','TypeError:','Cannot assign','Cannot open file','Failed to load configuration']:
      assert issue not in diagnostics,diagnostics[-8000:]
     print('NATIVE_UTILITIES_TOOLKIT_VAULT_TELEPROMPTER_BREATHER_AND_NOTCH_OK');return
    ipc('menuOpen');time.sleep(1.5);menu=json.loads(ipc('menuState'));assert menu['visible'] and menu['width']>=220 and menu['height']>=100,menu
    (out/'context-material.json').write_text(json.dumps(menu,indent=2))
    subprocess.run(['grim','-l','1',str(out/'home-context-menu.png')],env=env,check=True,timeout=30)
    ipc('menuHover');time.sleep(.1)
    subprocess.run(['grim','-l','1',str(out/'home-context-menu-highlight.png')],env=env,check=True,timeout=30)
    ipc('menuSelect')
    for attempt in range(40):
     if json.loads(ipc('menuState'))['editing']:break
     time.sleep(.05)
    assert json.loads(ipc('menuState'))['editing'],'Menu click did not activate customization'
    wait_state(lambda s:abs(s['geometry']['bodyHeight']-334)<.01)
    if os.environ.get('QUICKINTOSH_REVIEW_AUDIO')!='1':
     swapped=json.loads(ipc('reorderReview'));swapped['after']=json.loads(ipc('slotOrder'));(out/'widget-reorder.json').write_text(json.dumps(swapped));assert swapped['after'][0]==swapped['before'][1] and swapped['after'][1]==swapped['before'][0],swapped
    ipc('editHome','false')
    if os.environ.get('QUICKINTOSH_REVIEW_MENU_ONLY')=='1':
     print('NATIVE_CONTEXT_MENU_WIDTH_ANCHOR_AND_CLICK_OK',menu);return
    recordingLog=(out/'recording.log').open('w')
    recorder=subprocess.Popen(['wf-recorder','-D','--no-dmabuf','-r','60','-c','libx264','-p','preset=ultrafast','-p','threads=2','-g','350,0 1220x650','-f',str(out/'transitions.mp4')],env=env,stdout=recordingLog,stderr=recordingLog)
    for page,name in [(0,'home'),(6,'tray'),(8,'widgets')]:
     ipc('populate');ctl('eval','hl.dispatch(hl.dsp.cursor.move({x=640,y=65}))');ipc('page',str(page));wait_state(lambda s:s['page']==page and abs(s['geometry']['bodyHeight']-(310 if page==8 else 260 if page==6 else 244))<.01);assert json.loads(ipc('state'))['expanded'],'Page change collapsed the island'
     subprocess.run(['grim','-l','1',str(out/(name+'.png'))],env=env,check=True,timeout=30)
     (out/(name+'.json')).write_text(ipc('state'))
    if os.environ.get('QUICKINTOSH_REVIEW_ALL_PAGES')=='1':
     page_names={1:'weather',2:'system',3:'media',4:'notifications',5:'camera',6:'tray',7:'clipboard',8:'widgets',9:'lyrics',10:'audio',11:'activities',12:'awake',13:'calendar',14:'storage'}
     if os.environ.get('QUICKINTOSH_REVIEW_FOCUSED')=='1':page_names={key:value for key,value in page_names.items() if key in (4,6,7,14)}
     (out/'pages.json').write_text(json.dumps(page_names,indent=2))
     for page,name in page_names.items():
      ipc('page',str(page));expected_width={1:560,2:540,3:460,4:480,5:480,6:720,7:1000,8:1000,9:620,10:440,11:580,12:500,13:620,14:540}[page];wait_state(lambda s:s['page']==page and abs(s['geometry']['bodyWidth']-expected_width)<.01);time.sleep(.3);ipc('populate');time.sleep(.2)
      if page==7:wait_state(lambda s:s['clipCount']==3)
      subprocess.run(['grim','-l','1',str(out/('page-'+name+'.png'))],env=env,check=True,timeout=30)
      (out/('page-'+name+'.json')).write_text(ipc('state'))
     ipc('page','4');assert ipc('replyReview').strip()=='Count me in! See you at 7.';time.sleep(.1)
     subprocess.run(['grim','-l','1',str(out/'notification-sent.png')],env=env,check=True,timeout=30)
     ipc('page','0');ipc('editHome','true');time.sleep(.4)
     subprocess.run(['grim','-l','1',str(out/'inline-editor.png')],env=env,check=True,timeout=30)
     ipc('editHome','false');ipc('transformReview','true');time.sleep(2.5)
     window=None;deadline=time.monotonic()+30
     while time.monotonic()<deadline:
      window=next((w for w in json.loads(ctl('-j','clients')) if w.get('title')=='Quickintosh Transform'),None)
      if window and window['floating'] and all(abs(a-b)<3 for a,b in zip(window['size'],[414,680])):break
      time.sleep(.1)
     assert window and window['floating'] and all(abs(a-b)<3 for a,b in zip(window['size'],[414,680])),window
     subprocess.run(['grim','-l','1',str(out/'transform.png')],env=env,check=True,timeout=30)
     ipc('transformReview','false');ipc('basketReview','true');wait_state(lambda s:s['basketVisible'] and s['basketWidth']==260);time.sleep(1.0)
     (out/'basket-state.json').write_text(ipc('state'));(out/'basket-layers.json').write_text(ctl('-j','layers'))
     subprocess.run(['grim','-l','1',str(out/'drag-basket.png')],env=env,check=True,timeout=30)
     ipc('basketReview','false');ipc('notchReview','true');ipc('page','3');time.sleep(.4)
     subprocess.run(['grim','-l','1',str(out/'notch-media.png')],env=env,check=True,timeout=30)
     ipc('notchReview','false')
     for key in ([] if os.environ.get('QUICKINTOSH_REVIEW_FOCUSED')=='1' else ['focus','notes','performance','files','clipboard','audio','awake','storage','camera','notifications','developer','teleprompter','vault','breather']):
      ipc('detail',key);wait_state(lambda s:(key not in ['focus','notes','performance'] or 'shelf-'+('stats' if key=='performance' else key) in s['names']) and abs(s['geometry']['bodyWidth']-(620 if key in ('developer','teleprompter','vault','breather','jobs') else 380))<.01);ipc('populate');time.sleep(.3)
      if key=='queue':
       for attempt in range(100):
        queue=json.loads(ipc('queueState'))
        if len(queue.get('items',[]))==2:break
        time.sleep(.1)
       assert queue.get('supported') and len(queue['items'])==2,queue
       ipc('queueReview')
       for attempt in range(100):
        queue=json.loads(ipc('queueState'))
        if queue.get('current')==queue['items'][1]['id']:break
        time.sleep(.1)
       assert queue['current']==queue['items'][1]['id'],queue
       ipc('queueAdd')
       for attempt in range(100):
        queue=json.loads(ipc('queueState'))
        if len(queue.get('items',[]))==3:break
        time.sleep(.1)
       assert len(queue['items'])==3,queue
       ipc('queueRemove')
       for attempt in range(100):
        queue=json.loads(ipc('queueState'))
        if len(queue.get('items',[]))==2:break
        time.sleep(.1)
       assert len(queue['items'])==2,queue
       subprocess.run(['grim','-l','1',str(out/'playing-next.png')],env=env,check=True,timeout=30)
      if key=='transcribe' and os.environ.get('QA_TRANSCRIBE_FILE'):
       ipc('transcribeReview')
       for attempt in range(300):
        transcript=json.loads(ipc('transcribeState'))
        if transcript.get('phase') in ('done','error'):break
        time.sleep(.1)
       assert not transcript.get('error') and 'country' in transcript.get('transcript','').lower(),transcript
      if key=='terminal':
       ipc('terminalReview')
       for attempt in range(100):
        if 'QUICK_TERMINAL_OK' in ipc('terminalState'):break
        time.sleep(.1)
       assert 'QUICK_TERMINAL_OK' in ipc('terminalState')
      if key=='developer':
       ipc('developerReview')
       for attempt in range(100):
        tool=json.loads(ipc('developerState'))
        if tool.get('result'):break
        time.sleep(.1)
       assert not tool.get('error') and json.loads(tool['result'])=={'hello':True},tool
      subprocess.run(['grim','-l','1',str(out/('widget-'+key+'.png'))],env=env,check=True,timeout=30)
     ipc('page','8');wait_state(lambda s:s['page']==8)
    if os.environ.get('QUICKINTOSH_REVIEW_EXPANDED')=='1':
     for mode in ['activity','mini','player']:
      ipc('playerMode',mode);time.sleep(.6)
      state=wait_state(lambda s:s['playerLayout']['portrait']==(mode=='player') and s['playerLayout']['seekWidth']>100)
      assert state['playerLayout']['titleWidth']>100,state
      subprocess.run(['grim','-l','1',str(out/('expanded-'+mode+'.png'))],env=env,check=True,timeout=30)
      (out/('expanded-'+mode+'.json')).write_text(json.dumps(state))
     ipc('close');time.sleep(.5)
     for mode in ['mini','player','expanded']:
      ipc('floatingMode',mode)
      deadline=time.monotonic()+10
      while time.monotonic()<deadline:
       clients=json.loads(ctl('-j','clients'));window=next((w for w in clients if w.get('title')=='Quickintosh Floating Player'),None)
       expected=[340,254] if mode=='mini' else [360,540] if mode=='player' else [760,540]
       if window and window['floating'] and all(abs(a-b)<3 for a,b in zip(window['size'],expected)):break
       time.sleep(.1)
      else:raise AssertionError('Floating player geometry: '+str(window))
      (out/('floating-'+mode+'.json')).write_text(json.dumps(window))
      time.sleep(.3)
      subprocess.run(['grim','-l','1',str(out/('floating-'+mode+'.png'))],env=env,check=True,timeout=30)
     ipc('closePlayer')
     ipc('volume','0.35');wait_state(lambda s:abs(s['playerVolume']-.35)<.01)
     ipc('page','8');ipc('expandIsland')
    if os.environ.get('QUICKINTOSH_REVIEW_BANNERS')=='1':
     ipc('close');ipc('banner','true');wait_state(lambda s:s['banners']==1);time.sleep(.6)
     subprocess.run(['grim','-l','1',str(out/'notification-banner.png')],env=env,check=True,timeout=30)
     ipc('banner','false');wait_state(lambda s:s['banners']==0);ipc('expandIsland')
    if os.environ.get('QUICKINTOSH_REVIEW_TAB_LAYOUT')=='1':
     for page in [8,3,8,1,8,7,8,0,8]:
      ipc('page',str(page));time.sleep(.035)
      state=json.loads(ipc('state'));assert state['page']==page,state
     time.sleep(.3)
     subprocess.run(['grim','-l','1',str(out/'widgets-after-rapid-switch.png')],env=env,check=True,timeout=30)
    if os.environ.get('QUICKINTOSH_REVIEW_TAB_RESPONSE')=='1':
     samples=json.loads(ipc('tabBench'));assert all(s['immediate'] for s in samples),samples
     (out/'tab-response.json').write_text(json.dumps(samples,indent=2));ipc('page','8')
    ipc('editHome','true');wait_state(lambda s:s['hold'] and abs(s['geometry']['bodyHeight']-440)<.01)
    subprocess.run(['grim','-l','1',str(out/'editor.png')],env=env,check=True,timeout=30)
    (out/'editor.json').write_text(ipc('state'))
    ipc('holdReview','false')
    ctl('eval','hl.dispatch(hl.dsp.cursor.move({x=960,y=850}))');time.sleep(.7)
    assert json.loads(ipc('state'))['expanded'],'Editor collapsed while being configured'
    ipc('editHome','false');ipc('page','0');time.sleep(.4);ctl('eval','hl.dispatch(hl.dsp.cursor.move({x=960,y=850}))');time.sleep(.7);assert json.loads(ipc('state'))['expanded'],'Right-click shelf must remain open after pointer exit';ipc('close');wait_state(lambda s:not s['expanded'])
    ipc('expandIsland');time.sleep(.2);ipc('close')
    state=wait_state(lambda s:abs(s['geometry']['bodyWidth']-92)<.01 and abs(s['geometry']['bodyHeight']-26)<.01);assert abs(state['geometry']['bodyWidth']-92)<1 and abs(state['geometry']['bodyHeight']-26)<1,state
    recorder.send_signal(signal.SIGINT);recorder.wait(timeout=45);recordingLog.close()
    assert recorder.returncode==0,(out/'recording.log').read_text()
    stats=json.loads(ctl('-j','hyprglass','stats'))['monitors']
    draws=sum(m['layerGlassDraws'] for m in stats);misses=sum(m['layerCacheMisses'] for m in stats);deferred=sum(m['layerDeferredResamples'] for m in stats)
    hits=sum(m['layerCacheHits'] for m in stats)
    assert draws>0 and misses+deferred+hits>=draws,stats
    if os.environ.get('QUICKINTOSH_REVIEW_BANNERS')!='1':assert hits==0,stats
    qml_log=(root/'log').read_text()
    for issue in ['ReferenceError:','TypeError:','Cannot assign','Cannot open file','Failed to load configuration']:
     assert issue not in qml_log,issue+'\n'+qml_log[-6000:]
    print('ISLAND_HOME_TRAY_WIDGETS_AND_EDITOR_HOLD_OK',state,'nativeDraws',draws,'cacheMisses',misses,'deferred',deferred)
   finally:
    if 'recorder' in locals() and recorder.poll() is None:
     recorder.send_signal(signal.SIGINT)
     try:recorder.wait(timeout=5)
     except subprocess.TimeoutExpired:
      recorder.terminate()
      try:recorder.wait(timeout=3)
      except subprocess.TimeoutExpired:recorder.kill();recorder.wait()
     recordingLog.close()
    # Stop the UI before its providers so teardown cannot mask a test failure.
    if p.poll() is None:
     os.killpg(p.pid,signal.SIGTERM)
     try:p.wait(timeout=4)
     except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
    for provider in (media,bus):
     if provider.poll() is None:
      provider.terminate()
      try:provider.wait(timeout=4)
      except subprocess.TimeoutExpired:provider.kill();provider.wait()
    mediaLog.close();bus.stdout.close();bus.stderr.close()
    shutil.copyfile(root/'log',out/'qml.log')

if __name__=='__main__':unittest.main()
