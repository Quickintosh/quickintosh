"""Real Quick Look + capture worker: success, cancellation and error recovery."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time,shutil
from PIL import Image


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True);env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-capture-viewer-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name not in ['shell.qml','capture']:(root/item.name).symlink_to(item)
  (root/'capture').mkdir()
  for item in (a.source/'capture').iterdir():(root/'capture'/item.name).symlink_to(item)
  path=root/'capture/CaptureIntegration.qml';s=path.read_text();path.unlink();path.write_text(s.replace(' id:root',' id:root\n property alias qaEditor:editor',1))
  picture=root/'owned.png';Image.new('RGB',(640,420),'#245e91').save(picture)
  bad=root/'not-a-directory';bad.write_text('keep this original')
  realgrim=shutil.which('grim',path=env['PATH']);assert realgrim
  shim=root/'bin';shim.mkdir();fault=root/'fault'
  (shim/'grim').write_text('#!'+os.sys.executable+'\nimport os,sys,time\nfrom pathlib import Path\nf=Path('+repr(str(fault))+')\nmode=f.read_text() if f.exists() else ""\nif mode=="error":sys.exit(2)\nif mode=="hang":time.sleep(30)\nos.execv('+repr(realgrim)+',['+repr(realgrim)+',*sys.argv[1:]])\n');(shim/'grim').chmod(0o755)
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.quicklook
import qs.capture
ShellRoot{
 QuickLookIntegration{id:viewer;enabled:true}
 CaptureIntegration{id:capture;enabled:true}
 TestCase{id:pointer;when:false;name:'CaptureViewer'}
 property string lastError:''
 Connections{target:CaptureState;function onError(message){lastError=message}}
 IpcHandler{target:'captureViewerQA'
  function openViewer():void{QuickLookState.show(['@PICTURE@'],0,'external')}
  function state():string{return JSON.stringify({viewer:QuickLookState.opened,viewerReady:QuickLookState.windowPresented,ready:CaptureState.workerReady,busy:CaptureState.busy,opened:CaptureState.opened,session:CaptureState.frame.session || '',editor:capture.qaEditor.visible,chosen:capture.qaEditor.chosen,exporting:capture.qaEditor.exporting,error:lastError})}
  function start(mode:string):void{lastError='';CaptureState.open(mode)}
  function select():void{const c=capture.qaEditor.contentItem;pointer.mousePress(c,100,100,Qt.LeftButton);pointer.mouseMove(c,380,300,100);pointer.mouseRelease(c,380,300,Qt.LeftButton)}
  function annotation(missing:bool):void{capture.qaEditor.items=missing ? [{id:1,tool:'mosaic',path:'file:///tmp/qi-missing-capture-resource.png',x:120,y:120,x2:200,y2:180}]:[{id:1,tool:'rect',x:120,y:120,x2:200,y2:180,size:3,color:'#ff3b30'}]}
  function finish(fail:bool):void{CaptureState.options.autoSave=fail;CaptureState.options.directory=fail ? '@BAD@':'@SAVED@';capture.qaEditor.finish('copy','')}
  function cancel():void{CaptureState.cancel()}
  function cancelKey():void{capture.qaEditor.qaPointer.keyClick(Qt.Key_Escape)}
 }}'''.replace('@PICTURE@',str(picture)).replace('@BAD@',str(bad)).replace('@SAVED@',str(root/'saved')))
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',PATH=str(shim)+':'+env['PATH']);env.pop('DISPLAY',None)
  qs=env['QUICKINTOSH_TEST_QS'];app=None;records=[]
  try:
   with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','captureViewerQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate,seconds=20):
    state={};end=time.monotonic()+seconds
    while time.monotonic()<end:
     try:
      state=json.loads(ipc('state'))
      if predicate(state):return state
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(state)
   def choose():
    # The editor takes the pointer once it was drawn.
    def chosen(state):
     if not state['chosen']:ipc('select')
     return state['chosen']
    wait(chosen)
   def record(label,state):
    layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=env,text=True));names=[entry.get('namespace','') for monitor in layers.values() for rows in monitor.get('levels',{}).values() for entry in rows]
    assert not any(name in ['quickintosh:capture','quickintosh-quickshot-controls'] for name in names),(label,names)
    records.append(dict(label=label,layers=names,**state));(out/'result.json').write_text(json.dumps(records,indent=2))
   wait(lambda s:s['ready']);ipc('openViewer');wait(lambda s:s['viewerReady']);ipc('start','fullscreen');record('fullscreen',wait(lambda s:not s['busy'] and not s['opened']))
   ipc('start','region');wait(lambda s:s['editor']);choose();subprocess.run([realgrim,str(out/'viewer-capture-selection.png')],env=env,check=True);ipc('finish','false');record('copy',wait(lambda s:not s['busy'] and not s['opened'] and not s['editor']))
   ipc('start','region');wait(lambda s:s['editor']);ipc('cancel');record('cancel',wait(lambda s:not s['opened'] and not s['editor']))
   ipc('start','region');wait(lambda s:s['editor']);choose();ipc('finish','true');record('save-error',wait(lambda s:bool(s['error']) and not s['busy']))
   state=json.loads(ipc('state'));assert not state['opened'] and not state['editor'],('error retained an exclusive frozen overlay',state)
   wait(lambda s:s['ready']);ipc('start','region');wait(lambda s:s['editor']);choose();ipc('annotation','false');ipc('finish','false');record('annotated-copy',wait(lambda s:not s['opened'] and not s['busy'] and not s['editor']))
   png=subprocess.check_output(['wl-paste','--type','image/png'],env=env,timeout=5);(out/'annotated-copy.png').write_bytes(png)
   with Image.open(out/'annotated-copy.png') as annotated:
    assert annotated.size==(280,200),annotated.size
    assert annotated.convert('RGB').getpixel((20,30))==(255,59,48),annotated.convert('RGB').getpixel((20,30))
   ipc('start','region');wait(lambda s:s['editor']);choose();ipc('annotation','true');ipc('finish','false');record('render-timeout',wait(lambda s:bool(s['error']) and not s['opened'] and not s['editor'],12))
   wait(lambda s:s['ready']);fault.write_text('hang');ipc('start','region');time.sleep(.2);ipc('cancel');time.sleep(1.8);record('cancel-pending',wait(lambda s:s['ready'] and not s['busy'] and not s['opened'] and not s['editor']))
   fault.write_text('error');ipc('start','region');record('prepare-error',wait(lambda s:bool(s['error']) and not s['busy'] and not s['opened'] and not s['editor']))
   wait(lambda s:s['ready']);fault.write_text('hang');ipc('start','region');record('prepare-timeout',wait(lambda s:bool(s['error']) and not s['busy'] and not s['opened'] and not s['editor'],22))
   fault.unlink();wait(lambda s:s['ready']);ipc('start','fullscreen');record('recovered',wait(lambda s:not s['busy'] and not s['opened'] and not s['editor']))
   fault.write_text('hang');ipc('start','region');time.sleep(.15);ipc('cancel');fault.unlink();ipc('start','fullscreen');record('rapid-reopen',wait(lambda s:s['ready'] and not s['busy'] and not s['opened'] and not s['editor']))
   assert all(row['viewer'] and row['viewerReady'] for row in records),records
   assert bad.read_text()=='keep this original'
   log=(out/'qml.log').read_text()
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign']:assert term not in log,log[-5000:]
   print('PASS actual associated Quick Look viewer remains open across fullscreen/copy/cancel/error, with capture overlay released')
  finally:
   if app and app.poll() is None:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()
