"""Verify real IslandWindow hidden-event choreography in a private compositor."""
from pathlib import Path
import os,json,subprocess,tempfile,time,signal
source=Path(os.environ['QUICKINTOSH_TEST_SOURCE']);out=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);out.mkdir(parents=True,exist_ok=True);qs=os.environ['QUICKINTOSH_TEST_QS']
assert not Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/run/user'), 'Private compositor required'
with tempfile.TemporaryDirectory(prefix='qi-hidden-event-') as folder:
 root=Path(folder)
 for p in source.iterdir():
  if p.name!='shell.qml':(root/p.name).symlink_to(p.resolve(),target_is_directory=p.is_dir())
 for rel in ['rosa','rosa/overlays']:
  p=root/rel;origin=p.resolve();p.unlink();p.mkdir()
  for child in origin.iterdir():(p/child.name).symlink_to(child.resolve(),target_is_directory=child.is_dir())
 p=root/'rosa/overlays/Island.qml';s=p.read_text();p.unlink();s=s.replace('    id: root','    id: root\n    property var qaWindow:null',1).replace('        IslandWindow {','        IslandWindow {\n            Component.onCompleted:root.qaWindow=this',1);p.write_text(s)
 p=root/'rosa/overlays/IslandWindow.qml';s=p.read_text();p.unlink();s=s.replace('    id: win','''    id: win
    property var qaFrames:[]
    property bool qaRecording:false
    FrameAnimation{running:win.qaRecording;onTriggered:{if(win.qaFrames.length<2000)win.qaFrames.push({at:Date.now(),phase:hiddenEventReveal.phase,progress:idleVisibility.progress,opened:win.opened,morph:morph.value,pillVisible:pill.visible,width:surface.width,height:surface.height})}}
    readonly property var qaState:({phase:hiddenEventReveal.phase,blank:hiddenEventReveal.blank,active:hiddenEventReveal.active,visible:win.visible,opened:win.opened,wide:win.wide,kind:hub.kind,progress:idleVisibility.progress,hidden:idleVisibility.fullyHidden,morph:morph.value,pillVisible:pill.visible,width:surface.width,height:surface.height})
    function qaSave(path){surface.grabToImage(image=>image.saveToFile(path))}
''',1);p.write_text(s)
 (root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import qs.rosa.overlays
import qs.rosa.services
import qs.services as Native
ShellRoot{
 Island{id:hub;demos.demoKind:'clock'}
 Component.onCompleted:{IslandConfig.setStyle('where','all');IslandConfig.setStyle('idleAutoHide',true);IslandConfig.setStyle('idleHideSeconds',0);IslandConfig.setStyle('autoWide',true);IslandConfig.setStyle('privacy',false)}
 IpcHandler{target:'revealQA'
  function init():void{IslandConfig.setStyle('where','all');IslandConfig.setStyle('idleAutoHide',true);IslandConfig.setStyle('idleHideSeconds',0);IslandConfig.setStyle('autoWide',true);IslandConfig.setStyle('privacy',false)}
  function state():string{return JSON.stringify(hub.qaWindow?.qaState || {})}
  function event(kind:string):void{hub.notices.notifSummary='Alex Morgan';hub.notices.notifApp='WhatsApp';hub.notices.notifBody='Message received';hub.notices.notifImage='';hub.demos.demoKind=kind;hub.demos.demoWide=true}
  function clear():void{hub.demos.demoWide=false;hub.demos.demoKind='clock';hub.qaWindow.forced=false;hub.qaWindow.hushed=false}
  function record(on:bool):void{hub.qaWindow.qaFrames=[];hub.qaWindow.qaRecording=on}
  function frames():string{return JSON.stringify(hub.qaWindow.qaFrames)}
  function save(path:string):void{hub.qaWindow.qaSave(path)}
  function reduced(on:bool):void{Native.SettingsPreferences.accessibility.reduceMotion=on}
 }
}
''')
 env=dict(os.environ);env.update(HOME=folder,XDG_CONFIG_HOME=folder+'/config',XDG_CACHE_HOME=folder+'/cache',XDG_STATE_HOME=folder+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None);env.pop('HYPRLAND_INSTANCE_SIGNATURE',None)
 # Headless compositor does not supply Hyprland IPC. Stub only monitor metadata.
 bin=root/'bin';bin.mkdir();ctl=bin/'hyprctl';ctl.write_text('#!/bin/sh\ncase "$*" in *monitors*) echo \'[{"name":"HEADLESS-1","width":1280,"height":900,"x":0,"y":0,"scale":1,"activeWorkspace":{"id":1},"specialWorkspace":{"id":0}}]\';; *) echo \'[]\';; esac\n');ctl.chmod(0o755);env['PATH']=str(bin)+':'+env['PATH']
 log=(out/'ui.log').open('w');app=subprocess.Popen([qs,'-p',folder],env=env,stdout=log,stderr=log,start_new_session=True)
 def call(method,*args):
  r=subprocess.run([qs,'-p',folder,'ipc','call','revealQA',method,*args],env=env,capture_output=True,text=True,timeout=8)
  if r.returncode:raise RuntimeError(r.stdout+r.stderr)
  return r.stdout
 def wait(predicate,seconds=8):
  end=time.monotonic()+seconds;last={}
  while time.monotonic()<end:
   if app.poll() is not None:raise RuntimeError((out/'ui.log').read_text()[-4000:])
   try:
    last=json.loads(call('state'))
    if predicate(last):return last
   except (ValueError,RuntimeError):pass
   time.sleep(.02)
  raise AssertionError(last)
 try:
  wait(lambda s:'hidden' in s);call('init');wait(lambda s:s['hidden']);call('record','true');call('event','notif')
  clean=wait(lambda s:s['blank'] and s['visible']);call('save',str(out/'clean.png'))
  opened=wait(lambda s:s['opened'] and s['morph']>.97);call('save',str(out/'expanded.png'));call('clear');wait(lambda s:s['hidden']);frames=json.loads(call('frames'))
  assert any(f['phase'] in ['revealing','primed'] and not f['opened'] and not f['pillVisible'] for f in frames),frames
  assert not any(f['opened'] and f['progress']<.985 for f in frames),frames
  results=dict(clean=clean,expanded=opened,frames=frames)
  for i in range(12):
   call('event','notif');time.sleep(.025 if i%2 else .08);call('clear')
  wait(lambda s:s['hidden']);call('reduced','true');call('event','notif');wait(lambda s:s['opened']);call('clear');wait(lambda s:s['hidden'])
  results['interruptions']=12;results['reducedMotion']=True;(out/'results.json').write_text(json.dumps(results,indent=2));print('PASS hidden → clean → expanded → close → hidden, interruptions and reduced motion',flush=True)
 finally:
  if app.poll() is None:os.killpg(app.pid,signal.SIGTERM);app.wait()
  log.close()
