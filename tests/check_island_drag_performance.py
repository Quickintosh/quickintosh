"""Exercise real Island/drag surfaces only in an explicitly private compositor."""
from pathlib import Path
import json,os,signal,socket,subprocess,tempfile,time
assert os.environ.get('QI_PRIVATE_MEMORY_TEST')=='1'
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
assert os.environ.get('DBUS_SESSION_BUS_ADDRESS')=='unix:path=/nonexistent'
source=Path(os.environ['QI_MEMORY_CANDIDATE']);out=Path(os.environ['QI_MEMORY_OUTPUT']);out.mkdir(parents=True,exist_ok=True);qs=os.environ['QI_TEST_QS']
with tempfile.TemporaryDirectory(prefix='qi-island-drag-') as tmp:
 root=Path(tmp)
 for p in source.iterdir():
  if p.name not in ('shell.qml','island-shelf'):(root/p.name).symlink_to(p,target_is_directory=p.is_dir())
 folder=root/'island-shelf';folder.mkdir()
 for p in (source/'island-shelf').iterdir():
  if p.name not in ('DragBasket.qml','ShelfPanelMaterial.qml'):(folder/p.name).symlink_to(p,target_is_directory=p.is_dir())
 text=(source/'island-shelf/DragBasket.qml').read_text()
 materialId='basketMaterial' if 'id:basketMaterial' in text else 'reviewMaterialItem'
 if materialId=='reviewMaterialItem':text=text.replace('ShelfPanelMaterial{','ShelfPanelMaterial{id:reviewMaterialItem;',1)
 text=text.replace(' id:root',' id:root\n property var reviewMaterial:'+materialId+'.materialState\n property bool reviewInputEmpty:'+('root.mask===noInput' if materialId=='basketMaterial' else '!root.visible'),1)
 (folder/'DragBasket.qml').write_text(text)
 text=(source/'island-shelf/ShelfPanelMaterial.qml').read_text().replace('wallpaper:backdrop.wallpaperPath,','itemVisible:material.visible,hostVisible:!!host?.visible,wallpaper:backdrop.wallpaperPath,',1)
 (folder/'ShelfPanelMaterial.qml').write_text(text)
 text="import qs.components.glass\n"+(source/'shell.qml').read_text();assert text.count('DragBasket {}')==1;text=text.replace('DragBasket {}','DragBasket {id:basket;Component.onCompleted:appRoot.qaBasket=basket}',1)
 end=text.rfind('}')
 text=text[:end]+'''property var qaBasket:null
 property double reviewTick:Date.now()
 property real reviewMaxGap:0
 property int reviewStalls:0
 property int reviewTicks:0
 Timer{interval:16;running:true;repeat:true;onTriggered:{const now=Date.now(),gap=now-appRoot.reviewTick;appRoot.reviewTick=now;appRoot.reviewTicks++;appRoot.reviewMaxGap=Math.max(appRoot.reviewMaxGap,gap);if(gap>100)appRoot.reviewStalls++}}
 IpcHandler{target:'dragPerf'
  function reset():void{appRoot.reviewTick=Date.now();appRoot.reviewMaxGap=0;appRoot.reviewStalls=0;appRoot.reviewTicks=0}
  function basket(open:bool,x:int,y:int):void{ShelfState.basketPosition=Qt.point(x,y);ShelfState.basketOpen=open}
  function state():string{return JSON.stringify({inputEmpty:qaBasket.reviewInputEmpty,visible:qaBasket.visible,presented:qaBasket.reveal>0.001,prewarmActive:GlassPrewarm.activePanels,prewarmBusy:GlassPrewarm.current!==null,reveal:qaBasket.reveal,material:qaBasket.reviewMaterial,maxGuiGapMs:appRoot.reviewMaxGap,stallsOver100ms:appRoot.reviewStalls,ticks:appRoot.reviewTicks,frames:RenderingState.statistics()})}
  function drop(action:string,path:string):void{qaBasket.finishDrop(action,[path])}
  function tray():string{return JSON.stringify({paths:ShelfState.items.map(i=>i.path),transform:ShelfState.transformOpen})}
  function capture(path:string):void{qaBasket.contentItem.grabToImage(image=>image.saveToFile(path))}
 }
 '''+text[end:];(root/'shell.qml').write_text(text)
 env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_CACHE_HOME=tmp+'/.cache',XDG_STATE_HOME=tmp+'/.state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QS_NO_RELOAD_POPUP='1');env.pop('DISPLAY',None)
 cfg=root/'.config/quickintosh';cfg.mkdir(parents=True)
 from PIL import Image
 wall=root/'wall.png';Image.new('RGB',(1920,1080),(74,95,135)).save(wall)
 (cfg/'shell-config.json').write_text(json.dumps({'wallpaper':{'path':str(wall),'videoPath':'','videoEnabled':False},'performance':{'measureFrames':True}}))
 profile=None;profilerLog=None
 cmd=[qs,'-p',tmp]
 if os.environ.get('QI_DRAG_PROFILE'):
  sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1];sock.close();cmd+=['--debug',str(port)]
 with (out/'shell.log').open('w') as log:
  app=subprocess.Popen(cmd,env=env,stdout=log,stderr=log,start_new_session=True)
  def call(target,method,*args):
   assert app.poll() is None,'Shell exited'
   r=subprocess.run([qs,'-p',tmp,'ipc','call',target,method,*map(str,args)],env=env,capture_output=True,text=True,timeout=30)
   if r.returncode:raise RuntimeError(r.stdout+r.stderr)
   return r.stdout
  try:
   if os.environ.get('QI_DRAG_PROFILE'):
    profilerLog=(out/'profiler.log').open('w')
    profile=subprocess.Popen(['qmlprofiler','--attach','127.0.0.1','--port',str(port),'--include','javascript,binding,handlingsignal,creating,scenegraph','--record','off','--interactive','--output',str(out/'drag.qtd')],env=env,stdin=subprocess.PIPE,stdout=profilerLog,stderr=subprocess.STDOUT,start_new_session=True)
   time.sleep(20)
   initial=json.loads(call('dragPerf','state'));trials=[]
   subprocess.run(['grim','-l','1',str(out/'hidden-before.png')],env=env,check=True,timeout=15)
   if profile:profile.stdin.write(b'r\n');profile.stdin.flush()
   for i in range(4):
    call('dragPerf','reset');start=time.monotonic();call('dragPerf','basket','true',600,400);time.sleep(1.2)
    opened=json.loads(call('dragPerf','state'));assert opened['visible'] and opened['reveal']>.99,opened
    assert not opened['inputEmpty'],opened
    if materialId=='basketMaterial':assert opened['prewarmActive']>0 and not opened['prewarmBusy'],opened
    if i in (0,3):
     capture=out/('basket-'+str(i)+'.png')
     subprocess.run(['grim','-l','1',str(capture)],env=env,check=True,timeout=15)
     Image.open(capture).verify()
    call('dragPerf','basket','false',600,400);time.sleep(.4);closed=json.loads(call('dragPerf','state'));assert not closed['presented'];assert closed['inputEmpty'];assert not closed['material']['ready']
    trials.append({'cycle':i,'open':opened,'close':closed,'cycleWallMs':(time.monotonic()-start)*1000})
   subprocess.run(['grim','-l','1',str(out/'hidden-after.png')],env=env,check=True,timeout=15)
   afterDrop=None;tray=None
   if materialId=='basketMaterial':
    item=root/'drop-test.txt';item.write_text('Isolated drop test')
    call('dragPerf','basket','true',600,400);time.sleep(.3)
    call('dragPerf','reset');call('dragPerf','drop','drop',item.as_uri());time.sleep(.7)
    afterDrop=json.loads(call('dragPerf','state'));tray=json.loads(call('dragPerf','tray'))
    assert not afterDrop['presented'] and afterDrop['inputEmpty'],afterDrop
    assert str(item) in tray['paths'],tray
   pages=[]
   for page in [0,6,7,8,2]:
    call('dragPerf','reset');call('shelf','open',page);time.sleep(.8);pages.append({'page':page,'sample':json.loads(call('dragPerf','state'))});call('shelf','close');time.sleep(.4)
   (out/'result.json').write_text(json.dumps({'initial':initial,'trials':trials,'islandPages':pages,'drop':afterDrop,'tray':tray},indent=2))
   if profile:profile.stdin.write(b'f\n');profile.stdin.flush();time.sleep(2)
  finally:
   if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait(timeout=15)
   if profile and profile.poll() is None:
    profile.stdin.write(b'q\n');profile.stdin.flush();profile.wait(timeout=20)
   if profilerLog:profilerLog.close()
