"""Real Home catalog/drag/resize/cancel/persistence and compact break controls."""
from pathlib import Path
import argparse,json,os,re,signal,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--pointer',type=Path);args=p.parse_args()
 env=json.loads(args.environment.read_text());assert Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');qs=env['QUICKINTOSH_TEST_QS'];args.output.mkdir(parents=True,exist_ok=True)
 labels=json.loads((args.source/'rosa/lang/en.json').read_text());assert labels['isle.v.breather']=='Break Reminders' and labels['isle.v.sales']=='Sales'
 with tempfile.TemporaryDirectory(prefix='qi-home-break-') as tmp:
  root=Path(tmp)
  for entry in args.source.iterdir():
   if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  for relative in ['rosa','rosa/overlays','island-shelf']:
   folder=root/relative;original=folder.resolve();folder.unlink();folder.mkdir()
   for entry in original.iterdir():(folder/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  backend=root/'island-shelf/backend.py';text=backend.read_text();backend.unlink();backend.write_text(text)
  clock=root/'island-shelf/breather.py';text=clock.read_text();clock.unlink();clock.write_text(text+'''\n_original_handle=Breather.handle
from datetime import datetime as _fixture_date
_clock=_fixture_date.now().timestamp()
def _review_handle(self,event,preferences,now=None):
 global _clock
 _clock+=event.get('qaAdvance',0)
 return _original_handle(self,event,preferences,_clock)
Breather.handle=_review_handle
''')
  dashboard=root/'rosa/overlays/IslandDashboard.qml';text=dashboard.read_text();dashboard.unlink();dashboard.write_text(text.replace('    id: panel','    id: panel\n    readonly property var qaGeometry:({x:(output.width-width)/2+body.x,y:margins.top+body.y,w:body.width,h:body.height,navBottom:navigation.y+navigation.height,windowHeight:height})',1))
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot {
 TestCase{id:pointer;when:false;name:'HomeBreakPointer'}
 PanelWindow{anchors{left:true;right:true;top:true;bottom:true}WlrLayershell.layer:WlrLayer.Background;color:'#102030';mask:Region{}
  exclusionMode:ExclusionMode.Ignore
  Rectangle{anchors.fill:parent;gradient:Gradient{orientation:Gradient.Horizontal;GradientStop{position:0;color:'#dfedf0'}GradientStop{position:.49;color:'#b9dce2'}GradientStop{position:.5;color:'#11202e'}GradientStop{position:1;color:'#05111b'}}}
 }
 Component.onCompleted:ShelfState.desktop=true
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 function named(item,name){if(!item)return null;if(item.visible===false)return null;if(item.objectName===name)return item;for(const child of item.children || []){const value=named(child,name);if(value)return value}return null}
 function findResize(item){if(item.cursorShape===Qt.SizeHorCursor && item.pressed!==undefined)return item;for(const child of item.children || []){const value=findResize(child);if(value)return value}return null}
 function clickItem(item){pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
 function point(item){if(!item)return null;const p=item.mapToItem(panel.contentItem,item.width/2,item.height/2);return {x:p.x,y:p.y}}
 function editorGeometry(editor){if(!editor || !ShelfState.editing)return null;const viewport=named(editor,'home-catalog-scroll'),first=named(editor,'home-choice-'+editor.catalog[0].key),cancel=named(editor,'home-cancel'),done=named(editor,'home-done');return {icon:point(first),cancel:point(cancel),done:point(done),viewport:point(viewport),scroll:{x:viewport.contentX,width:viewport.width,contentWidth:viewport.contentWidth},handles:[0,1,2,3].map(i=>{const h=named(editor,'reorder-'+i);return h ? point(h):null}),targets:[0,1,2,3].map(i=>{const h=named(editor,'home-slot-'+i);return h ? point(h):null})}}
 function bounds(item){const bad=[];function visit(child){if(child.visible===false)return;const p=child.mapToItem(item,0,0);if(child.text!==undefined && String(child.text) && (p.x<-.5 || p.y<-.5 || p.x+child.width>item.width+.5 || p.y+child.height>item.height+.5))bad.push({text:child.text,x:p.x,y:p.y,w:child.width,h:child.height});for(const next of child.children || [])visit(next)}visit(item);return bad}
 IpcHandler{target:'homeBreakQA'
  function state():string{const b=named(panel.contentItem,'shelf-breather'),editor=named(panel.contentItem,'shelf-home-editor'),home=named(panel.contentItem,'shelf-home'),empty=named(home,'notes-empty');return JSON.stringify({home:home ? {x:home.contentX,width:home.width,contentWidth:home.contentWidth,slotRight:Math.max(...[0,1,2,3].map(i=>named(home,'home-slot-'+i)).filter(item=>item).map(item=>item.mapToItem(home,item.width,0).x)),notes:empty ? {width:empty.width,height:empty.height,textWidth:empty.paintedWidth}:null}:null,ready:ShelfState.ready,page:panel.page,editing:ShelfState.editing,slots:[1,2,3,4].map(i=>IslandConfig.s('shelfSlot'+i)),weights:[1,2,3,4].map(i=>IslandConfig.s('shelfWeight'+i)),enums:[1,2,3,4].map(i=>IslandConfig.spec['shelfSlot'+i].values),catalog:editor ? editor.catalog:[],editor:editorGeometry(editor),break:b ? {compact:b.compact,configuring:b.configuring,width:b.width,height:b.height,bad:bounds(b),action:named(b,'break-compact-action')?.text || '',actionEnabled:named(b,'break-compact-action')?.enabled}:null,prefs:ShelfState.utilityPreferences,report:ShelfState.breakState,geometry:panel.qaGeometry})}
  function prepare():void{IslandConfig.setStyle('shelfWidth',1140);IslandConfig.setStyle('shelfHeight',216);IslandConfig.setStyle('shelfAdaptiveWidth',true);IslandConfig.setStyle('shelfWidgetCards',false);['notes','calendar','focus','none'].forEach((key,i)=>{IslandConfig.setStyle('shelfSlot'+(i+1),key);IslandConfig.setStyle('shelfWeight'+(i+1),1)});panel.selectPage(0)}
  function edit():void{ShelfState.beginEditing()}
  function click(name:string):void{clickItem(named(panel.contentItem,name))}
  function choose():void{const viewport=named(panel.contentItem,'home-catalog-scroll'),button=named(panel.contentItem,'home-choice-breather'),p=button.mapToItem(viewport.contentItem,0,0);viewport.contentX=Math.max(0,Math.min(viewport.contentWidth-viewport.width,p.x-(viewport.width-button.width)/2));Qt.callLater(()=>clickItem(button))}
  function scrollStart():void{named(panel.contentItem,'home-catalog-scroll').contentX=0}
  function wheel(delta:int,horizontal:bool):void{const v=named(panel.contentItem,'home-catalog-scroll');pointer.mouseMove(v,v.width/2,v.height/2);pointer.mouseWheel(v,v.width/2,v.height/2,horizontal ? delta:0,horizontal ? 0:delta,Qt.NoButton,Qt.NoModifier)}
  function reorder(from:int,to:int):void{const handle=named(panel.contentItem,'reorder-'+from),target=named(panel.contentItem,'home-slot-'+to),p=target.mapToItem(handle,target.width/2,20);pointer.mousePress(handle,handle.width/2,handle.height/2,Qt.LeftButton);pointer.mouseMove(handle,handle.width/2+20,handle.height/2,60);pointer.mouseMove(handle,p.x,p.y,100);pointer.mouseRelease(handle,p.x,p.y,Qt.LeftButton)}
  function resize(index:int):void{const handle=findResize(named(panel.contentItem,'home-slot-'+index)),p=handle.mapToItem(panel.contentItem,handle.width/2,handle.height/2);pointer.mousePress(handle,handle.width/2,handle.height/2,Qt.LeftButton);pointer.mouseMove(panel.contentItem,p.x+115,p.y,100);pointer.mouseRelease(panel.contentItem,p.x+115,p.y,Qt.LeftButton)}
  function layoutCase(narrow:bool):void{IslandConfig.setStyle('shelfWidth',narrow ? 850:1140);IslandConfig.setStyle('shelfHeight',narrow ? 200:216);IslandConfig.setStyle('shelfWidgetCards',narrow);[1,2,3,4].forEach(i=>IslandConfig.setStyle('shelfWeight'+i,narrow && IslandConfig.s('shelfSlot'+i)!=='breather' ? 3:1))}
  function home():void{panel.selectPage(0)}
  function advance(seconds:int):void{ShelfState.send({action:'breather',qaAdvance:seconds})}
 }
}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_CACHE_HOME=tmp+'/.cache',XDG_STATE_HOME=tmp+'/.state',XDG_DATA_HOME=tmp+'/.local/share',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);env.pop('LD_PRELOAD',None)
  logfile=args.output/'render.log';process=None;stream=None;records=[];native=None;logfile.unlink(missing_ok=True)
  if args.pointer:native=subprocess.Popen([str(args.pointer)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
  def point(command):
   native.stdin.write(command+'\n');native.stdin.flush();assert native.stdout.readline().strip()=='ok'
  def wheel(delta,horizontal=False):
   if not native:return ipc('wheel',str(delta),str(horizontal).lower())
   geometry=json.loads(ipc('state'))['editor'];a=geometry['viewport'];layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True));layer=next(item for monitor in layers.values() for entries in monitor['levels'].values() for item in entries if item.get('namespace')=='quickintosh-island-dashboard')
   point('at '+str(a['x']+layer['x'])+' '+str(a['y']+layer['y']));time.sleep(.1);point('wheel '+str(-delta/8 if horizontal else 0)+' '+str(0 if horizontal else -delta/8))
  def reorder(start,end):
   if not native:return ipc('reorder',str(start),str(end))
   time.sleep(.5);geometry=json.loads(ipc('state'))['editor'];a=geometry['handles'][start];b=geometry['targets'][end]
   layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True));layer=next(item for monitor in layers.values() for entries in monitor['levels'].values() for item in entries if item.get('namespace')=='quickintosh-island-dashboard')
   a={key:a[key]+layer[key] for key in ['x','y']};b={key:b[key]+layer[key] for key in ['x','y']}
   point('at '+str(a['x'])+' '+str(a['y']));time.sleep(.15);point('down');time.sleep(.1)
   for i in range(1,13):
    point('at '+str(a['x']+(b['x']-a['x'])*i/12)+' '+str(a['y']+(b['y']-a['y'])*i/12));time.sleep(.025)
   point('up')
  def launch():
   nonlocal process,stream
   stream=logfile.open('a');process=subprocess.Popen([qs,'--no-duplicate','-p',tmp],env=env,stdout=stream,stderr=stream,start_new_session=True)
  def stop():
   if process and process.poll() is None:os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=5)
   if stream:stream.close()
  def ipc(*values):return subprocess.check_output([qs,'-p',tmp,'ipc','call','homeBreakQA',*values],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
  def wait(predicate,timeout=20):
   end=time.monotonic()+timeout;last={}
   while time.monotonic()<end:
    if process.poll() is not None:raise AssertionError(logfile.read_text()[-5000:])
    try:
     last=json.loads(ipc('state'))
     if predicate(last):return last
    except (ValueError,subprocess.SubprocessError):pass
    time.sleep(.1)
   raise AssertionError(str(last)+'\n'+logfile.read_text()[-5000:])
  def capture(name,state=None):
   time.sleep(.8)  # Let native panel and slot geometry animations finish before pixel evidence.
   state=json.loads(ipc('state'));assert state['break'] and not state['break']['bad'],state
   assert state['geometry']['navBottom']<=state['geometry']['windowHeight']+.5,state
   subprocess.run(['grim',str(args.output/(name+'.png'))],env=env,check=True,timeout=15);records.append(dict(name=name,state=state))
  def settled():
   # A click while the panel still travels between two page sizes is lost.
   before=None
   while True:
    now=wait(lambda s:s['geometry'])['geometry']
    if now==before:return
    before=now;time.sleep(.3)
  try:
   launch();state=wait(lambda s:s.get('ready') and s.get('catalog'))
   for values in state['enums']:assert len(values)==len(set(values)) and 'breather' in values,values
   assert next(x for x in state['catalog'] if x['key']=='sales')['label']=='Sales';assert any(x['key']=='breather' for x in state['catalog'])
   time.sleep(.5);ipc('prepare');wait(lambda s:s['slots']==['notes','calendar','focus','none'])
   ipc('edit');wait(lambda s:s['editing']);settled();ipc('choose');state=wait(lambda s:s['slots'][3]=='breather' and s['break'] is not None)
   assert state['break']['compact'],state;capture('home-added',state)
   before=state['slots'];reorder(3,0);state=wait(lambda s:s['slots'][0]=='breather' and s['slots'][3]==before[0]);capture('home-reordered',state)
   reorder(0,3);wait(lambda s:s['slots'][3]=='breather');reorder(3,0);state=wait(lambda s:s['slots'][0]=='breather')
   geometry=state['editor'];(args.output/'editor-geometry.json').write_text(json.dumps(geometry,indent=2));assert abs(geometry['icon']['y']-geometry['cancel']['y'])<=.5 and abs(geometry['icon']['y']-geometry['done']['y'])<=.5,geometry
   ipc('scrollStart');state=wait(lambda s:s['editor']['scroll']['x']==0);geometry=state['editor']
   wheel(-120);state=wait(lambda s:s['editor']['scroll']['x']>geometry['scroll']['x']);scroll=state['editor']['scroll']['x']
   wheel(120);wait(lambda s:s['editor']['scroll']['x']<scroll)
   wheel(-120,True);state=wait(lambda s:s['editor']['scroll']['x']>0);capture('home-wheel-options',state)
   ipc('resize','0');state=wait(lambda s:s['weights'][0]>1);assert state['weights'][0]<=3;capture('home-resized',state)
   ipc('click','home-done');state=wait(lambda s:not s['editing'] and s['break'] is not None);capture('home-pinned',state)
   saved_slots=state['slots'];saved_weights=state['weights']
   ipc('edit');wait(lambda s:s['editing']);settled();ipc('choose');wait(lambda s:'breather' not in s['slots']);ipc('click','home-cancel');state=wait(lambda s:not s['editing'] and s['slots']==saved_slots);assert state['weights']==saved_weights,state
   ipc('layoutCase','true');state=wait(lambda s:s['break'] and s['break']['width']<220);capture('home-narrow-cards',state)
   state=json.loads(ipc('state'));assert state['home']['contentWidth']==state['home']['width'] and state['home']['slotRight']<=state['home']['width']+.5,state
   assert state['home']['notes']['textWidth']<=state['home']['notes']['width']+.5,state
   ipc('layoutCase','false');state=wait(lambda s:s['break'] and s['break']['width']>=220);capture('home-normal',state)
   ipc('click','break-compact-action');wait(lambda s:s['prefs'].get('breaksEnabled') is True)
   ipc('click','break-compact-action');state=wait(lambda s:s['report'].get('pending')=='eyes');assert state['break']['actionEnabled'] is False,state
   ipc('click','break-compact-details');state=wait(lambda s:s['page']==13 and s['break'] and not s['break']['compact']);capture('detail-monday-countdown',state)
   ipc('click','break-settings');state=wait(lambda s:s['break']['configuring']);capture('detail-settings',state)
   ipc('advance','20');wait(lambda s:s['report'].get('eyeSeconds')==0);ipc('home');wait(lambda s:s['page']==0 and s['break'] and s['break']['compact'] and s['break']['actionEnabled']);settled()
   ipc('click','break-compact-action');wait(lambda s:s['report'].get('counts',{}).get('eyes')==1)
   ipc('click','break-compact-pause');wait(lambda s:s['report'].get('pausedUntil',0)>0);time.sleep(.4);ipc('click','break-compact-pause');wait(lambda s:s['report'].get('pausedUntil')==0)
   ipc('edit');wait(lambda s:s['editing']);ipc('resize','0');wait(lambda s:s['weights'][0]>1);ipc('click','home-done');state=wait(lambda s:not s['editing']);slots=state['slots'];weights=state['weights'];time.sleep(.7)
   stored=json.loads((root/'.config/quickintosh/rosa/island.json').read_text())['style'];assert [stored['shelfSlot'+str(i)] for i in range(1,5)]==slots
   stop();launch();state=wait(lambda s:s['ready'] and s['slots']==slots and s['break'] is not None and s['report'].get('counts',{}).get('eyes')==1)
   assert state['weights']==weights and state['break']['compact'],state;capture('home-restored',state)
   (args.output/'geometry.json').write_text(json.dumps(records,indent=2)+'\n')
   assert not any(term in logfile.read_text() for term in ['TypeError:','ReferenceError:','Binding loop detected','Failed to load configuration','Unable to assign [undefined]','Failed to link shader','Failed to build graphics pipeline']),logfile.read_text()[-5000:]
   print('PASS compiled Home Breather: unique four slot enums, real catalog/bidirectional drag/resize/cancel, circle center alignment and vertical/horizontal wheel, narrow/card text bounds, shared Monday detail/countdown/settings, compact Done/pause, saved layout/weights/count across restart')
  finally:
   stop()
   if native and native.poll() is None:
    point('up');native.stdin.write('quit\n');native.stdin.flush();native.wait(timeout=5)
   if native:native.stdin.close();native.stdout.close()
if __name__=='__main__':main()
