"""Exercise banner arrival, interrupted exits, batches and reduced motion privately."""
from pathlib import Path
import os,tempfile,subprocess,json,time,signal
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
assert os.environ.get('DBUS_SESSION_BUS_ADDRESS')=='unix:path=/nonexistent'
source=Path(os.environ['QI_NOTIFICATION_SOURCE']);out=Path(os.environ['QI_NOTIFICATION_OUTPUT']);out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix='qi-notif-motion-') as tmp:
 root=Path(tmp)
 for p in source.iterdir():
  if p.name not in ('shell.qml','ui','qmldir'):(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
 (root/'qmldir').write_text((source/'qmldir').read_text()+'\nBanner Banner.qml\n')
 # Clone only the edited component; imports continue to use the installed modules.
 (root/'Banner.qml').write_text((source/'ui/topbar/statusarea/notifcenter/NotifPopup.qml').read_text().replace(' id:root',' id:root\n property var samples:[]\n property var activeItems:[]',1).replace('   visible:root.hasPopups;', '   id:bannerWindow\n   visible:root.hasPopups;',1).replace('Component.onDestruction:root.inputRegions=root.inputRegions.filter(region=>region!==cardInput)','Component.onDestruction:{root.inputRegions=root.inputRegions.filter(region=>region!==cardInput);root.activeItems=root.activeItems.filter(i=>i!==wrap)}',1).replace('      id:wrap','      id:wrap\n      FrameAnimation{running:arrival.running || departure.running;onTriggered:root.samples.push({t:Date.now(),height:bannerWindow.height,progress:wrap.progress,leaving:wrap.leaving})}',1).replace('Component.onCompleted:{root.inputRegions=root.inputRegions.concat([cardInput]);arrival.start()}','Component.onCompleted:{root.inputRegions=root.inputRegions.concat([cardInput]);root.activeItems=root.activeItems.concat([wrap]);arrival.start()}',1))
 (root/'ui').symlink_to(source/'ui',target_is_directory=True)
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.components.glass
import qs.ui.topbar.statusarea.notifcenter
ShellRoot{
 id:app
 property int desktopClicks:0
 property var nextFields:({})
 PanelWindow{anchors{top:true;bottom:true;left:true;right:true}color:"#486c98";exclusiveZone:-1;WlrLayershell.layer:WlrLayer.Bottom;WlrLayershell.namespace:"qi-test-desktop";MouseArea{anchors.fill:parent;onClicked:app.desktopClicks++}}
 function controlGeometry(item){let result=[];if(['notification-banner-clear','notification-banner-time','notification-banner-icon','notification-banner-text'].includes(item.objectName)){const p=item.mapToItem(null,0,0);result.push({name:item.objectName,x:p.x,y:p.y,width:item.width,height:item.height,contentWidth:item.contentItem?.width,contentHeight:item.contentItem?.height})}for(const c of item.children || [])result=result.concat(controlGeometry(c));return result}
 Banner{id:banner}
 NotifCenter{id:notificationCenter;opened:false}
 Component{id:message;QtObject{signal closed();property string appName:'Motion Test';property string summary:'Notification animation';property string body:'Testing smooth entrance and exit with live glass.';property string appIcon:'';property int urgency:1;property var actions:[];property bool tracked:true;function dismiss(){}}}
 IpcHandler{target:'qa'
 function createBanner():void{NotifService.dndEnabled=false;SettingsPreferences.locked=false;ShellConfig.options.notifications.enable=true;SettingsPreferences.notifications.banners=true;SettingsPreferences.notifications.sounds=false;SettingsPreferences.notifications.placement='corner';SettingsPreferences.notifications.duration=60000;const n=message.createObject(banner,app.nextFields);NotifService.pushPopup(n)}
 function variant(kind:string):void{app.nextFields=kind==='short' ? {summary:'Short message',body:''}:kind==='long' ? {appName:'An application with a very long name',summary:'A much longer title that must adapt to the available space without touching the timestamp or close control',body:'Multiple lines of notification content to verify alignment, wrapping and adaptive height.'}:{}}
 function burst(count:int):void{for(let i=0;i<count;i++)createBanner()}
 function revealControls():void{for(const item of banner.activeItems){const scan=node=>{if(node.objectName==='notification-banner-clear'){node.opacity=1;node.enabled=true}for(const c of node.children || [])scan(c)};scan(item)}}
 function expireBanners():void{for(const item of banner.activeItems.slice()){const n=item.notifObj;n.closed();n.destroy()}}
 function dismissBanners():void{for(const item of banner.activeItems)item.hide(false)}
 function center(value:bool):void{notificationCenter.opened=value}
 function duration(value:int):void{SettingsPreferences.notifications.duration=value}
 function reduced(value:bool):void{SettingsPreferences.accessibility.reduceMotion=value}
 function reset():void{banner.samples=[]}

 function state():string{return JSON.stringify({desktopClicks:app.desktopClicks,cards:banner.activeItems.map(item=>({y:item.mapToItem(null,0,0).y,height:item.height})),geometry:banner.activeItems.map(item=>app.controlGeometry(item)),prewarmActive:GlassPrewarm.activePanels,count:NotifService.popupModel.count,samples:banner.samples})}
 }
}''')
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_STATE_HOME=tmp+'/.state',XDG_CACHE_HOME=tmp+'/.cache');qs=env['QI_TEST_QS']
 with (out/'shell.log').open('w') as log:
  p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log,start_new_session=True)
  def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','qa',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=10)
  try:
   time.sleep(8);results=[]
   for count,settle,reduced in ([] if os.environ.get('QI_NOTIFICATION_POINTER_ONLY') else [(1,.35,False),(1,.04,False),(3,.35,False),(2,.12,False),(1,.05,True)]):
    ipc('reset');ipc('reduced','true' if reduced else 'false')
    for _ in range(count):ipc('createBanner');time.sleep(settle)
    shown=json.loads(ipc('state'));assert shown['count']==count,shown
    for controls in shown['geometry']:
     button=next(c for c in controls if c['name']=='notification-banner-clear');label=next(c for c in controls if c['name']=='notification-banner-time')
     assert button['width']==button['height']==24 and button['contentWidth']==button['contentHeight']==24,controls
     assert label['x']+label['width']<=button['x'],controls
    if count==3:
     subprocess.run(['grim','-l','1',str(out/'notifications.png')],env=env,check=True)
     ipc('revealControls');time.sleep(.1);subprocess.run(['grim','-l','1',str(out/'controls.png')],env=env,check=True)
    ipc('dismissBanners');time.sleep(.8);state=json.loads(ipc('state'));assert state['count']==0,state
    if not reduced:assert len(state['samples'])>2,state
    if 'height:card.height*(leaving' not in (source/'ui/topbar/statusarea/notifcenter/NotifPopup.qml').read_text():
     leaving=[frame for frame in state['samples'] if frame['leaving']]
     assert len({frame['height'] for frame in leaving})<=1,state
    assert state['prewarmActive']==0,state
    results.append(state)
   ipc('reduced','false');ipc('createBanner');time.sleep(.3);ipc('expireBanners');time.sleep(.4);assert json.loads(ipc('state'))['count']==0,'Destroyed notification left a ghost banner'
   for kind in (() if os.environ.get('QI_NOTIFICATION_POINTER_ONLY') else ('short','long')):
    ipc('variant',kind);ipc('createBanner');time.sleep(.4);layout=json.loads(ipc('state'))
    controls=layout['geometry'][0];icon=next(c for c in controls if c['name']=='notification-banner-icon');text=next(c for c in controls if c['name']=='notification-banner-text');button=next(c for c in controls if c['name']=='notification-banner-clear');stamp=next(c for c in controls if c['name']=='notification-banner-time')
    assert abs(icon['y']+icon['height']/2-text['y']-text['height']/2)<1,controls
    assert stamp['x']+stamp['width']+7<=button['x'],controls
    ipc('revealControls');subprocess.run(['grim',str(out/('layout-'+kind+'.png'))],env=env,check=True)
    ipc('dismissBanners');time.sleep(.6);assert json.loads(ipc('state'))['count']==0
   ipc('variant','default')
   # Real Wayland input into the private compositor: gaps and expired banners
   # must pass clicks to the desktop receiver, not merely look transparent.
   executable=Path('/tmp/qi-private-pointer-path').read_text().strip()+'/bin/qi-private-pointer'
   native=subprocess.Popen([executable],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
   def pointer(command):
    native.stdin.write(command+'\n');native.stdin.flush();assert native.stdout.readline().strip()=='ok';time.sleep(.05)
   def click(x,y):
    for _ in range(6):
     current=json.loads(subprocess.check_output(['hyprctl','-j','cursorpos'],env=env,text=True))
     if abs(current['x']-x)<1 and abs(current['y']-y)<1:break
     pointer(f"move {x-current['x']} {y-current['y']}")
    pointer('down');pointer('up')
   try:
    click(1200,700);assert json.loads(ipc('state'))['desktopClicks']==1,'Private desktop input fixture did not receive click'
    ipc('duration','60000')
    ipc('burst','32')
    time.sleep(.6);batch=json.loads(ipc('state'));assert batch['count']==32,batch
    first=sorted(batch['cards'],key=lambda c:c['y'])[0];gap=first['y']+first['height']+5
    before=batch['desktopClicks'];click(1700,gap);after=json.loads(ipc('state'));(out/'input-debug.json').write_text(json.dumps({'before':batch,'after':after,'gap':gap,'cursor':json.loads(subprocess.check_output(['hyprctl','-j','cursorpos'],env=env,text=True))},indent=2));subprocess.run(['grim',str(out/'input-hit-test.png')],env=env,check=True);assert after['desktopClicks']==before+1,'Gap between banners swallowed desktop click'
    ipc('duration','250');time.sleep(1.5);expired=json.loads(ipc('state'));assert expired['count']==0,expired
    before=expired['desktopClicks'];click(1700,100);assert json.loads(ipc('state'))['desktopClicks']==before+1,'Expired banner swallowed desktop click'
    layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True))
    assert not [layer for monitor in layers.values() for group in monitor['levels'].values() for layer in group if layer['namespace']=='quickintosh:notification-banners'],'Banner layer still mapped after expiration'
    # Hover and press the actual clear button repeatedly, rather than calling
    # the delegate's hide() helper, to cover the user's close/move sequence.
    for cycle in range(6):
     # Quickshell drops the connection when a reply with every sample so far gets too long.
     ipc('reset');ipc('burst','3');time.sleep(.35)
     for remaining in (3,2,1):
      current=json.loads(ipc('state'));button=min((c for group in current['geometry'] for c in group if c['name']=='notification-banner-clear'),key=lambda c:c['y'])
      click(1920-418+button['x']+12,button['y']+12);time.sleep(.3)
      afterClick=json.loads(ipc('state'));(out/'clear-click-debug.json').write_text(json.dumps({'cycle':cycle,'remaining':remaining,'before':current,'after':afterClick,'button':button},indent=2));assert afterClick['count']==remaining-1,{'cycle':cycle,'remaining':remaining,'actual':afterClick['count'],'button':button}
    for _ in range(3):ipc('createBanner')
    ipc('center','true');time.sleep(.7);assert json.loads(ipc('state'))['count']==0,'Opening center did not drain banners'
    ipc('center','false');time.sleep(.6);before=json.loads(ipc('state'))['desktopClicks'];click(1700,100);assert json.loads(ipc('state'))['desktopClicks']==before+1,'Closed notification center swallowed desktop click'
    subprocess.run(['grim',str(out/'desktop-after-expiration.png')],env=env,check=True)
   finally:
    if native.poll() is None:native.stdin.write('quit\n');native.stdin.flush();native.wait(timeout=5)
   (out/'result.json').write_text(json.dumps(results,indent=2));print('NOTIFICATION_MOTION_CYCLES_OK',flush=True)
  finally:os.killpg(p.pid,signal.SIGTERM);p.wait(timeout=10)
 assert not any(x in (out/'shell.log').read_text() for x in ['ReferenceError','TypeError','Failed to load configuration','Binding loop'])
