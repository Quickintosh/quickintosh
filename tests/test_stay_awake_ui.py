"""Shared native Stay Awake controls, deadline restore and actual Wayland idle."""
from pathlib import Path
import argparse,json,os,re,signal,subprocess,tempfile,time
from test_awake_dbus import read_line

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--environment',type=Path,required=True);parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 env=json.loads(args.environment.read_text());assert Path(env['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');qs=env['QUICKINTOSH_TEST_QS'];args.output.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='qi-stay-awake-') as tmp:
  root=Path(tmp)
  for entry in args.source.iterdir():
   if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  for name in ['ui','ui/desktop']:
   directory=root/name;original=directory.resolve();directory.unlink();directory.mkdir()
   for entry in original.iterdir():(directory/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  desktop=root/'ui/desktop/DesktopLayer.qml';text=desktop.read_text();desktop.unlink();desktop.write_text(text.replace('    id: root','    id: root\n    property alias qaInhibited:keepAwakeInhibitor.enabled',1).replace('        IdleInhibitor {','        IdleInhibitor {\n            id:keepAwakeInhibitor',1))
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.ui.desktop
import "island-shelf"
ShellRoot {
 id:root
 property bool covering:false
 TestCase{id:pointer;when:false;name:'PrivateAwakePointer'}
 DesktopLayer{id:desktop}
 PanelWindow{anchors{left:true;right:true;top:true;bottom:true}visible:root.covering;exclusionMode:ExclusionMode.Ignore;WlrLayershell.layer:WlrLayer.Top;color:'#152535'}
 PanelWindow{implicitWidth:500;implicitHeight:216;WlrLayershell.layer:WlrLayer.Overlay;color:'#18202024';StayAwakeShelf{id:tool;anchors.fill:parent;anchors.margins:22}}
 IdleMonitor{id:probe;timeout:2;respectInhibitors:true}
 function named(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const value=named(child,name);if(value)return value}return null}
 IpcHandler{target:'awakeQA'
  function state():string{return JSON.stringify({ready:ShellConfig.ready,owner:KeepAwake.ownsInhibition,enabled:KeepAwake.enabled,until:KeepAwake.until,minutes:KeepAwake.remainingMinutes,system:KeepAwake.systemInhibited,error:KeepAwake.error,idle:probe.isIdle,desktop:desktop.qaInhibited,covering:root.covering,customReady:named(tool,'awake-custom-start').enabled})}
  function click(name:string):void{const button=named(tool,name);if(!button.visible)throw new Error('Hidden: '+name);pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function minutes(value:string):void{named(tool,'awake-custom-minutes').text=value}
  function extraOwner(on:bool):void{if(on)KeepAwake.claimOwner(root);else KeepAwake.releaseOwner(root)}
  function gaming(on:bool):void{if(on)GameMode.enable();else GameMode.disable()}
  function toggle():void{KeepAwake.toggle()}
  function expire():void{KeepAwake.until=Date.now()+200}
  function cover(on:bool):void{root.covering=on}
 }
}''')
  (root/'view.qml').write_text("""import Quickshell
import Quickshell.Io
import qs.services
ShellRoot {
 PanelWindow{implicitWidth:1;implicitHeight:1;color:'transparent'}
 IpcHandler{target:'awakeView'
  function state():string{return JSON.stringify({ready:ShellConfig.ready,enabled:KeepAwake.enabled,until:KeepAwake.until,system:KeepAwake.systemInhibited,owner:KeepAwake.ownsInhibition})}
  function start():void{KeepAwake.start(15)}
  function stop():void{KeepAwake.stop()}
 }
}""")
  loader=re.search(r'LazyLoader \{ id: bootDesktop; activeAsync: ([^;]+); DesktopLayer \{\}',(args.source/'shell.qml').read_text())[1].replace('appRoot.desktopVisible','true')
  template=(root/'shell.qml').read_text().replace('DesktopLayer{id:desktop}','LazyLoader{id:desktop;active:'+loader+';DesktopLayer{}}').replace('desktop:desktop.qaInhibited','desktop:desktop.item?.qaInhibited || false')
  (root/'shell.qml').write_text(template)
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_CACHE_HOME=tmp+'/.cache',XDG_DATA_HOME=tmp+'/.local/share',XDG_STATE_HOME=tmp+'/.state');env.pop('DISPLAY',None);env.pop('LD_PRELOAD',None)
  python=re.search(r"command:\['([^']+)'",(args.source/'services/KeepAwake.qml').read_text())[1]
  bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1'],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
  process=service=view=None;stream=None
  try:
   address=read_line(bus);env.update(DBUS_SYSTEM_BUS_ADDRESS=address,DBUS_SESSION_BUS_ADDRESS=address)
   service=subprocess.Popen([python,str(Path(__file__).parent/'fixtures/logind_mock.py'),address,str(root/'calls.jsonl')],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);assert read_line(service)=='ready'
   logfile=args.output/'render.log'
   def launch():
    nonlocal stream,process
    stream=logfile.open('a');process=subprocess.Popen([qs,'--no-duplicate','-p',tmp],env=env,stdout=stream,stderr=stream,start_new_session=True)
   def stop():
    if process and process.poll() is None:os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=5)
    if stream:stream.close()
   def ipc(*values):return subprocess.check_output([qs,'-p',tmp,'ipc','call','awakeQA',*values],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate,timeout=20):
    deadline=time.monotonic()+timeout;last={}
    while time.monotonic()<deadline:
     if process.poll() is not None:raise AssertionError(logfile.read_text()[-5000:])
     try:
      last=json.loads(ipc('state'))
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(str(last)+'\n'+logfile.read_text()[-5000:])
   launch();wait(lambda s:s.get('ready') and not s['enabled'] and s['idle'])
   ipc('click','awake-indefinite');state=wait(lambda s:s['enabled'] and s['until']==0 and s['system'] and s['desktop'] and not s['idle']);assert not state['error'],state
   time.sleep(2.5);assert not json.loads(ipc('state'))['idle']
   ipc('cover','true');time.sleep(2.5);assert not json.loads(ipc('state'))['idle'],'Display inhibitor failed behind a full-screen surface'
   subprocess.run(['grim',str(args.output/'awake-indefinite.png')],env=env,check=True,timeout=15)
   ipc('gaming','true');time.sleep(2.5);state=json.loads(ipc('state'));assert state['owner'] and state['system'] and not state['idle'],state
   ipc('extraOwner','true');ipc('extraOwner','false');wait(lambda s:s['owner'] and s['system'] and not s['idle'])
   ipc('click','awake-stop');wait(lambda s:not s['enabled'] and not s['system'] and not s['desktop'] and not s['owner'] and s['idle'])
   ipc('click','awake-indefinite');wait(lambda s:s['enabled'] and s['owner'] and s['system'] and not s['idle'])
   ipc('gaming','false');ipc('click','awake-stop');wait(lambda s:not s['enabled'] and not s['system'])
   ipc('click','awake-custom');ipc('minutes','0');wait(lambda s:not s['customReady']);ipc('click','awake-custom-start');assert not json.loads(ipc('state'))['enabled']
   ipc('minutes','17');wait(lambda s:s['customReady']);ipc('click','awake-custom-start');wait(lambda s:s['enabled'] and s['minutes']==17 and s['system'])
   subprocess.run(['grim',str(args.output/'awake-custom.png')],env=env,check=True,timeout=15)
   ipc('click','awake-stop');wait(lambda s:not s['enabled'])
   ipc('click','awake-15');state=wait(lambda s:s['enabled'] and s['until']>0 and s['system']);deadline=state['until'];assert state['minutes']==15,state
   config=root/'.config/quickintosh/shell-config.json';end=time.monotonic()+8
   while True:
    try:
     if json.loads(config.read_text()).get('session',{}).get('keepAwakeUntil')==deadline:break
    except (OSError,ValueError):pass
    assert time.monotonic()<end,config.read_text() if config.exists() else 'No persisted configuration';time.sleep(.1)
   subprocess.run(['grim',str(args.output/'awake-timed.png')],env=env,check=True,timeout=15)
   stop();launch();state=wait(lambda s:s['ready'] and s['enabled'] and s['system']);assert state['until']==deadline,(state,deadline)
   ipc('expire');wait(lambda s:not s['enabled'] and not s['system'] and s['until']==0)
   ipc('toggle');wait(lambda s:s['enabled'] and s['until']==0 and s['system']);ipc('toggle');wait(lambda s:not s['enabled'] and not s['system'])
   with (args.output/'view.log').open('w') as viewlog:view=subprocess.Popen([qs,'--no-duplicate','-p',str(root/'view.qml')],env=env,stdout=viewlog,stderr=viewlog,start_new_session=True)
   def viewipc(*values):return subprocess.check_output([qs,'-p',str(root/'view.qml'),'ipc','call','awakeView',*values],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def viewwait(predicate):
    end=time.monotonic()+15;last={}
    while time.monotonic()<end:
     try:
      last=json.loads(viewipc('state'))
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   viewwait(lambda s:s['ready'] and not s['enabled']);calls=len((root/'calls.jsonl').read_text().splitlines())
   viewipc('start');wait(lambda s:s['owner'] and s['enabled'] and s['system'] and s['until']>0)
   state=viewwait(lambda s:s['enabled']);assert not state['owner'] and not state['system'],state
   assert len((root/'calls.jsonl').read_text().splitlines())==calls+1,'A view acquired an extra inhibitor'
   viewipc('stop');wait(lambda s:not s['enabled'] and not s['system'])
   ipc('click','awake-indefinite');wait(lambda s:s['enabled'] and s['system'] and s['until']==0);viewwait(lambda s:s['enabled'] and s['until']==0)
   viewipc('stop');wait(lambda s:not s['enabled'] and not s['system']);os.killpg(view.pid,signal.SIGTERM);view.wait(timeout=5)
   stop();data=json.loads(config.read_text());data['session'].update(keepAwake=True,keepAwakeUntil=1000);config.write_text(json.dumps(data));launch();wait(lambda s:s['ready'] and not s['enabled'] and s['until']==0 and not s['system'])
   combined=logfile.read_text()+(args.output/'view.log').read_text()
   assert not any(term in combined for term in ['ReferenceError:','TypeError:','Binding loop detected','Failed to load configuration','Unable to assign [undefined]']),combined[-5000:]
   print('PASS compiled shared Stay Awake: real timed/custom/indefinite/Stop clicks, invalid input, control toggle, persisted deadline/restart/expiry, one FD owner with bidirectional view sync, actual private logind FD, Wayland idle suppression including full-screen occlusion and release')
  finally:
   if view and view.poll() is None:os.killpg(view.pid,signal.SIGTERM);view.wait(timeout=5)
   if process and process.poll() is None:
    try:ipc('gaming','false')
    except (UnboundLocalError,subprocess.SubprocessError):pass
    os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=5)
   if stream:stream.close()
   for item in (service,bus):
    if item:
     if item.poll() is None:item.terminate();item.wait(timeout=5)
     for channel in (item.stdout,item.stderr):
      if channel:channel.close()
if __name__=='__main__':main()
