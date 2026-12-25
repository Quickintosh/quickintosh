"""Native About window QA on a private headless Sway compositor."""
from pathlib import Path
import os,subprocess,tempfile,json,time,signal
source=Path(os.environ['QUICKINTOSH_TEST_SOURCE']);out=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);out.mkdir(parents=True,exist_ok=True)
assert not Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user'), 'Private compositor required'
qs=os.environ['QUICKINTOSH_TEST_QS'];sway=os.environ['QUICKINTOSH_TEST_SWAYMSG']
with tempfile.TemporaryDirectory(prefix='qi-real-about-') as folder:
 root=Path(folder)
 for item in source.iterdir():
  if item.name!='shell.qml':(root/item.name).symlink_to(item.resolve(),target_is_directory=item.is_dir())
 for rel in ['ui','ui/topbar','ui/topbar/menubar','ui/topbar/menubar/applemenu']:
  p=root/rel;orig=p.resolve();p.unlink();p.mkdir()
  for item in orig.iterdir():(p/item.name).symlink_to(item.resolve(),target_is_directory=item.is_dir())
 p=root/'ui/topbar/menubar/applemenu/AboutWindow.qml';s=p.read_text();p.unlink()
 s=s.replace('id: window','''id: window
            property int moveCount:0
            property int moreCount:0
            TestCase{id:pointer;when:false}
            IpcHandler{target:'aboutQA'
             function state():string{let labels=[],values=[];function visit(item){if(item.objectName==='about-fact-label')labels.push({y:item.mapToItem(card,0,0).y,height:item.height});if(item.objectName==='about-fact-value')values.push({y:item.mapToItem(card,0,0).y,height:item.height,text:item.text});for(let child of item.children || [])visit(child)}visit(card);return JSON.stringify({width:window.width,height:window.height,minWidth:window.minimumSize.width,maxWidth:window.maximumSize.width,labels:labels,values:values,moveCount:window.moveCount,moreCount:window.moreCount})}
             function save(path:string):void{card.grabToImage(image=>image.saveToFile(path))}
             function moveGesture():void{pointer.mousePress(card,200,20,Qt.LeftButton);pointer.mouseRelease(card,200,20,Qt.LeftButton)}
             function more():void{pointer.mouseClick(card,card.width/2,420,Qt.LeftButton)}
             function close():void{pointer.mouseClick(card,20,20,Qt.LeftButton)}
            }
''',1).replace('import QtQuick\n','import QtQuick\nimport QtTest\n',1).replace('AboutCard {','AboutCard {\n                id:card',1).replace('onMoveRequested: window.startSystemMove()','onMoveRequested:{window.moveCount++;window.startSystemMove()}').replace("onMoreRequested: {SettingsLauncher.open('about');root.closeRequested()}","onMoreRequested: window.moreCount++")
 p.write_text(s)
 (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.ui.topbar.menubar.applemenu
ShellRoot{
 AboutWindow{id:about;opened:true;onCloseRequested:opened=false}
 FloatingWindow{id:other;title:'About QA background';visible:true;implicitWidth:200;implicitHeight:100
  property int clicks:0
  Rectangle{anchors.fill:parent;color:'#507ab4';MouseArea{anchors.fill:parent;onClicked:other.clicks++}}
  TestCase{id:pointer;when:false}
  IpcHandler{target:'outsideQA';function click():int{pointer.mouseClick(other.contentItem,50,50,Qt.LeftButton);return other.clicks}function reopen():void{about.opened=true}}
 }
}''')
 env=dict(os.environ);env.update(HOME=folder,XDG_CONFIG_HOME=folder+'/config',XDG_STATE_HOME=folder+'/state',XDG_CACHE_HOME=folder+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
 for k in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(k,None)
 sock=next(Path(env['XDG_RUNTIME_DIR']).glob('sway-ipc.*.sock'));env['SWAYSOCK']=str(sock)
 log=(out/'ui.log').open('w');app=subprocess.Popen([qs,'-p',folder],env=env,stdout=log,stderr=log,start_new_session=True)
 def call(method,*args,target='aboutQA'):
  r=subprocess.run([qs,'-p',folder,'ipc','call',target,method,*args],env=env,capture_output=True,text=True,timeout=10)
  if r.returncode:raise RuntimeError(r.stdout+r.stderr)
  return r.stdout
 def native():
  tree=json.loads(subprocess.check_output([sway,'-t','get_tree'],env=env))
  def visit(node):
   if node.get('name')=='About Quickintosh':return node
   for child in node.get('nodes',[])+node.get('floating_nodes',[]):
    found=visit(child)
    if found:return found
  return visit(tree)
 try:
  for _ in range(70):
   if app.poll() is not None:raise RuntimeError((out/'ui.log').read_text())
   try:state=json.loads(call('state'));break
   except RuntimeError:time.sleep(.1)
  time.sleep(.4);state=json.loads(call('state'));assert state['width']==315 and state['height']==523 and state['minWidth']==state['maxWidth']==315,state
  assert len(state['labels'])==4 and len(state['values'])==4,state
  assert all(a['y']==b['y'] for a,b in zip(state['labels'],state['values'])),state
  n=native();assert n and n['shell']=='xdg_shell',n
  original=n['rect'];subprocess.check_call([sway,f'[con_id={n["id"]}] move position 70 100'],env=env,stdout=subprocess.DEVNULL);time.sleep(.15);moved=native()['rect'];assert moved['x']!=original['x'] or moved['y']!=original['y']
  call('moveGesture');assert json.loads(call('state'))['moveCount']==1
  call('more');assert json.loads(call('state'))['moreCount']==1
  assert int(call('click',target='outsideQA'))==1
  state=json.loads(call('state'))
  call('save',str(out/'about.png'));time.sleep(.25)
  call('close');end=time.monotonic()+3
  while native() is not None and time.monotonic()<end:time.sleep(.05)
  assert native() is None
  call('reopen',target='outsideQA');time.sleep(.25);assert native() is not None
  (out/'result.json').write_text(json.dumps(dict(state=state,nativeShell=n['shell'],original=original,moved=moved,fixedSizeHints=True,moveGestureSignal=True,moreClicked=True,outsideClickable=True,closeReopen=True),indent=2));print('PASS native xdg window, movement, fixed size hints, aligned rows, drag signal, controls, outside clicks, close/reopen')
 finally:
  if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait()
  log.close()
