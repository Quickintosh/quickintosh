"""Real native drags with delegate destruction, on a private compositor only.

Requires QUICKINTOSH_TEST_QS, QUICKINTOSH_TEST_PRIVATE_RUNTIME,
QUICKINTOSH_TEST_PRIVATE_WAYLAND and QUICKINTOSH_TEST_PRIVATE_POINTER.
No user compositor, profile, Discord account or desktop files are touched.
"""
from pathlib import Path
import json, os, shutil, subprocess, tempfile, time, unittest
REQUIRED=['QUICKINTOSH_TEST_QS','QUICKINTOSH_TEST_PRIVATE_RUNTIME','QUICKINTOSH_TEST_PRIVATE_WAYLAND','QUICKINTOSH_TEST_PRIVATE_POINTER']
HERE=Path(__file__).resolve().parents[1]

@unittest.skipUnless(all(os.getenv(k) for k in REQUIRED),'Private Wayland compositor required')
class NativeDragLifetime(unittest.TestCase):
 def test_destroyed_origin_and_cancelled_external_drags(self):
  runtime=Path(os.environ[REQUIRED[1]]).resolve()
  self.assertTrue(str(runtime).startswith('/tmp/'))
  with tempfile.TemporaryDirectory(prefix='qi-native-drag-') as tmp:
   root=Path(tmp);(root/'source').mkdir();(root/'target').mkdir()
   shutil.copytree(HERE/'modules/quickintosh/file-drag',root/'source/drag')
   (root/'source/drag/qmldir').write_text('singleton FileDragState 1.0 FileDragState.qml\nSafeFileDrag 1.0 SafeFileDrag.qml\n')
   (root/'source/shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
import "drag"
ShellRoot {
 id:qa;property int starts:0;property int finishes:0;property int destroyed:0;property bool removeOrigin:true;property bool competingRejected:false
 Connections{target:FileDragState
  function onStarted(ticket){qa.starts++;qa.competingRejected=FileDragState.begin({},Qt.CopyAction,Qt.CopyAction,"",Qt.size(1,1),Qt.point(0,0),"test")===0;if(qa.removeOrigin)removeTimer.start()}
  function onFinished(ticket,result){qa.finishes++}
 }
 Timer{id:removeTimer;interval:25;onTriggered:{origin.active=false;qa.destroyed++}}
 PanelWindow{anchors{top:true;bottom:true;left:true} implicitWidth:600;color:'#204060'
  Loader{id:origin;sourceComponent:Component{Rectangle{x:100;y:100;width:300;height:300;color:'#508090'
   SafeFileDrag{id:proxy;width:1;height:1;active:mouse.drag.active;origin:'desktop';mimeData:({'text/uri-list':'file:///tmp/one.png\\r\\nfile:///tmp/two.txt\\r\\n'});supportedActions:Qt.CopyAction|Qt.MoveAction;proposedAction:Qt.CopyAction;onFinished:{x=0;y=0}}
   MouseArea{id:mouse;anchors.fill:parent;drag.target:proxy;drag.threshold:6}
  }}}
 }
 IpcHandler{target:'dragQA'
  function reset(remove:bool):void{qa.removeOrigin=remove;origin.active=false;origin.active=true}
  function state():string{return JSON.stringify({starts:qa.starts,finishes:qa.finishes,destroyed:qa.destroyed,busy:FileDragState.busy,rejected:qa.competingRejected,origin:FileDragState.origin})}
 }
}''')
   (root/'target/shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Io
ShellRoot{id:qa;property int drops:0;property var urls:[]
 PanelWindow{anchors{top:true;bottom:true;right:true} implicitWidth:1000;color:'#407050'
  DropArea{anchors.fill:parent;onEntered:d=>d.accepted=d.hasUrls;onDropped:d=>{qa.urls=d.urls.map(String);qa.drops++;d.accept(Qt.CopyAction)}}
 }
 IpcHandler{target:'dropQA';function state():string{return JSON.stringify({drops:qa.drops,urls:qa.urls})}}
}''')
   env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_RUNTIME_DIR=str(runtime),WAYLAND_DISPLAY=os.environ[REQUIRED[2]],DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='wayland',QT_QPA_PLATFORMTHEME='')
   for key in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
   qs=os.environ[REQUIRED[0]];processes=[]
   def state(which):
    for process in processes:self.assertIsNone(process.poll(),(root/'source.log').read_text())
    return json.loads(subprocess.check_output([qs,'-p',str(root/which),'ipc','call','dragQA' if which=='source' else 'dropQA','state'],env=env,text=True,stderr=subprocess.DEVNULL,timeout=3))
   def wait(predicate):
    end=time.monotonic()+5
    while time.monotonic()<end:
     try:
      value=predicate()
      if value:return value
     except (subprocess.CalledProcessError,ValueError):pass
     time.sleep(.025)
    self.fail('Last state: '+str(state('source'))+'\n'+(root/'source.log').read_text()+'\n'+(root/'target.log').read_text())
   try:
    for which in ['target','source']:
     with (root/(which+'.log')).open('w') as log:processes.append(subprocess.Popen([qs,'--no-duplicate','-p',str(root/which)],env=env,stdout=log,stderr=log))
    wait(lambda:state('source'));wait(lambda:state('target'))
    pointer=subprocess.Popen([os.environ[REQUIRED[3]]],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    def send(command):
     pointer.stdin.write(command+'\n');pointer.stdin.flush();self.assertEqual(pointer.stdout.readline().strip(),'ok')
    expected=0
    for i in range(24):
     remove=i%3!=0;accept=i%4!=0
     subprocess.run([qs,'-p',str(root/'source'),'ipc','call','dragQA','reset',str(remove).lower()],env=env,check=True,capture_output=True,timeout=3)
     send('at 200 200');send('down');time.sleep(.02)
     send('at 250 200');time.sleep(.02);send('at 280 200');wait(lambda:state('source')['starts']==i+1)
     time.sleep(.06)
     send('at %d 200'%(1000 if accept else 650));time.sleep(.12);send('up')
     wait(lambda:state('source')['finishes']==i+1 and not state('source')['busy'])
     if accept:expected+=1;wait(lambda:state('target')['drops']==expected)
     self.assertEqual(state('target')['drops'],expected)
     self.assertTrue(state('source')['rejected'])
    self.assertGreater(state('source')['destroyed'],0)
    self.assertEqual(state('target')['urls'],['file:///tmp/one.png','file:///tmp/two.txt'])
    print(f'PASS: 24 native drags, {expected} external drops, cancellation, destroyed origins, immutable multi-file payload and competing request guard')
    pointer.stdin.write('quit\n');pointer.stdin.flush();pointer.wait(timeout=3)
   finally:
    if 'pointer' in locals():
     if pointer.poll() is None:pointer.terminate();pointer.wait(timeout=3)
     pointer.stdin.close();pointer.stdout.close()
    for process in processes:
     if process.poll() is None:process.terminate()
    for process in processes:process.wait(timeout=5)
   for which in ['source','target']:
    log=(root/(which+'.log')).read_text()
    for error in ['FATAL','TypeError','ReferenceError','Failed to load configuration','Binding loop']:self.assertNotIn(error,log)
if __name__=='__main__':unittest.main()
