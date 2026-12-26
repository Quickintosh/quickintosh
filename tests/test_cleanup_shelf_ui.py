"""Compiled cleanup UI, real isolated backend worker and real GIO Trash."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['source','environment','output']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True)
 env=dict(os.environ,**json.loads(a.environment.read_text()))
 assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-review-cleanup-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name not in ['shell.qml','island-shelf']:(root/item.name).symlink_to(item)
  (root/'island-shelf').mkdir()
  for item in (a.source/'island-shelf').iterdir():(root/'island-shelf'/item.name).symlink_to(item)
  # Observability-only alias for the popup, whose visual parent is Qt's overlay.
  shelf=root/'island-shelf/StorageShelf.qml';text=shelf.read_text();shelf.unlink();shelf.write_text(text.replace('property alias reviewPopup:confirm','property alias reviewPopup:confirm;property alias qaCleanup:cleanup;property alias qaProjectFolder:projectFolder'))
  # Keep one real review worker alive long enough to accept a folder while
  # busy. Only its duration changes; inventory/approval/Trash remain real.
  operations=root/'island-shelf/cleanup_ops.py';text=operations.read_text();operations.unlink();operations.write_text(text.replace('def cleanup_review(self, event):','def cleanup_review(self, event):\n        time.sleep(0.5)'))
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import "island-shelf" as Shelf
ShellRoot{
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:540;implicitHeight:560;color:'#17252e'
  Shelf.StorageShelf{id:storage;anchors.fill:parent;anchors.margins:20}
  TestCase{id:pointer;when:false;name:'CleanupPointer'}
 }
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const found=find(child,name);if(found)return found}return null}
 // Chosen the moment the review starts, so that a slow computer does not miss it.
 Connections{id:during;property string path;property var result:null;target:ShelfState
  function onCleanupBusyChanged(){
   if(!path || !ShelfState.cleanupBusy)return
   storage.addCleanupProject(path);path='';result={queued:storage.pendingProjectReview,busy:ShelfState.cleanupBusy}
  }
 }
 IpcHandler{target:'cleanupQA'
  function open():void{const button=find(storage,'cleanup-open');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function state():string{return JSON.stringify({busy:ShelfState.cleanupBusy,review:ShelfState.cleanupReview,error:ShelfState.cleanupError,schedule:ShelfState.cleanupSchedule,message:storage.cleanupMessage,selection:storage.cleanupSelection,projectSelected:storage.projectSelected,scheduleEnabled:find(storage.qaCleanup.contentItem,'cleanup-schedule').enabled,addProjectEnabled:find(storage.qaCleanup.contentItem,'cleanup-add-project').enabled,pickerVisible:storage.qaProjectFolder.visible})}
  function project(path:string):void{storage.addCleanupProject(path)}
  function projectDuringReview(path:string):void{during.path=path;ShelfState.reviewCleanup()}
  function projectQueued():string{return JSON.stringify(during.result)}
  function openPicker():void{const button=find(storage.qaCleanup.contentItem,'cleanup-add-project');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function closePicker():void{storage.qaProjectFolder.close()}
  function choose(path:string):void{storage.cleanupSelection=[path];const view=find(storage.qaCleanup.contentItem,'cleanup-items');view.positionViewAtIndex((ShelfState.cleanupReview.items || []).findIndex(row=>row.path===path),ListView.Contain)}
  function reviewApp(path:string):void{storage.review({id:path,name:'Owned Editor',kind:'shortcut',removable:true})}
  function appState():string{return JSON.stringify({review:ShelfState.appDataReview,busy:ShelfState.appBusy,error:ShelfState.noticeError,notice:ShelfState.notice})}
  function toggleData():void{const button=find(storage.reviewPopup.contentItem,'application-remove-data');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function uninstall():void{const button=find(storage.reviewPopup.contentItem,'application-confirm-uninstall');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function closeCleanup():void{storage.qaCleanup.close()}
  function schedule():void{const button=find(storage.qaCleanup.contentItem,'cleanup-schedule');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function apply():void{const button=find(storage.qaCleanup.contentItem,'cleanup-apply');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
 }}''')
  cache=root/'cache';owned=cache/'owned-build';owned.mkdir(parents=True);(owned/'output').write_text('temporary build output')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=str(cache),GIO_USE_VFS='local',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None)
  qs=env['QUICKINTOSH_TEST_QS'];app=None
  try:
   with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','cleanupQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    state={}
    for _ in range(100):
     try:
      state=json.loads(ipc('state'))
      if predicate(state):return state
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(state)
   wait(lambda s:not s['busy']);ipc('open')
   before=wait(lambda s:not s['busy'] and any(row['path']==str(owned) for row in s['review']['items']))
   assert owned.exists();assert not before['error'],before
   ipc('choose',str(owned));time.sleep(.3)
   assert not before['schedule']['enabled'],before
   ipc('schedule');scheduled=wait(lambda s:not s['busy'] and s['schedule']['enabled']);assert scheduled['schedule']['paths'][0]['path']==str(owned),scheduled
   assert json.loads((root/'.local/state/quickintosh/island-shelf/cleanup-schedule.json').read_text())['enabled']
   subprocess.run(['grim',str(out/'cleanup-scheduled.png')],env=env,check=True)
   # Separate distinct activations by the platform double-click interval.
   time.sleep(.45);ipc('schedule');wait(lambda s:not s['busy'] and not s['schedule']['enabled'])
   subprocess.run(['grim',str(out/'cleanup-review.png')],env=env,check=True)
   ipc('apply');after=wait(lambda s:not s['busy'] and s['message'])
   assert not owned.exists(),after
   assert (root/'data/Trash/files/owned-build/output').read_text()=='temporary build output'
   assert after['selection']==[] and not after['error'],after
   subprocess.run(['grim',str(out/'cleanup-done.png')],env=env,check=True)
   project=root/'Project';generated=project/'target';generated.mkdir(parents=True);(project/'Cargo.toml').write_text('fixture');(project/'main.rs').write_text('keep original source');(generated/'compiled').write_text('generated artifact')
   ipc('openPicker');wait(lambda s:s['pickerVisible']);time.sleep(.3)
   subprocess.run(['grim',str(out/'project-folder-picker.png')],env=env,check=True)
   ipc('closePicker');wait(lambda s:not s['pickerVisible'])
   ipc('projectDuringReview',project.as_uri());end=time.monotonic()+5
   while not (queued:=json.loads(ipc('projectQueued'))) and time.monotonic()<end:time.sleep(.05)
   assert queued==dict(queued=True,busy=True),queued
   projectReview=wait(lambda s:not s['busy'] and any(row['path']==str(generated) for row in s['review']['items']))
   ipc('choose',str(generated));projectChosen=wait(lambda s:s['selection']==[str(generated)] and s['projectSelected'])
   assert not projectChosen['scheduleEnabled'] and projectChosen['addProjectEnabled'],projectChosen
   time.sleep(.35)
   subprocess.run(['grim',str(out/'project-build-review.png')],env=env,check=True)
   previousMessage=projectChosen['message'];ipc('apply');projectAfter=wait(lambda s:not s['busy'] and not generated.exists())
   assert (project/'main.rs').read_text()=='keep original source'
   assert (root/'data/Trash/files/target/compiled').read_text()=='generated artifact'
   assert not projectAfter['error'],projectAfter
   subprocess.run(['grim',str(out/'project-build-done.png')],env=env,check=True)
   ipc('closeCleanup')
   launcher=root/'.local/share/applications/org.example.Editor.desktop';launcher.parent.mkdir(parents=True,exist_ok=True);launcher.write_text('[Desktop Entry]\nName=Owned Editor\nExec=/bin/true\nType=Application\n')
   personal=root/'config/org.example.Editor';personal.mkdir(parents=True);(personal/'settings').write_text('recoverable settings')
   ipc('reviewApp',str(launcher))
   for _ in range(100):
    appstate=json.loads(ipc('appState'))
    if appstate['review'].get('id')==str(launcher):break
    time.sleep(.1)
   assert appstate['review']['items'][0]['path']==str(personal),appstate
   subprocess.run(['grim',str(out/'application-data-review.png')],env=env,check=True)
   ipc('toggleData');ipc('uninstall')
   for _ in range(100):
    appstate=json.loads(ipc('appState'))
    if not appstate['busy'] and appstate['notice']:break
    time.sleep(.1)
   assert not launcher.exists() and not personal.exists(),appstate
   assert (root/'data/Trash/files/org.example.Editor/settings').read_text()=='recoverable settings'
   assert not appstate['error'],appstate
   text=(out/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign']:assert term not in text,text[-6000:]
   (out/'result.json').write_text(json.dumps(dict(before=before,after=after,projectReview=projectReview,projectAfter=projectAfter),indent=2))
   print('PASS compiled cache/project cleanup: real folder-picker opening, pointer confirmation, manual-only project builds, preserved sources and recoverable GIO Trash')
  finally:
   if app and app.poll() is None:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()
