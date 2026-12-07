"""Capture each rendered skip-glyph frame in an isolated compositor."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser()
 for name in ['environment','source','output']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-skip-motion-') as tmp:
  r=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(r/item.name).symlink_to(item,target_is_directory=item.is_dir())
  (r/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import "island-shelf"
ShellRoot{
 property var frames:[]
 property int saved:0
 property string folder:''
 property bool capturing:false
 TestCase{id:pointer;when:false;name:'SkipPointer'}
 PanelWindow{anchors{top:true;left:true}width:180;height:80;color:'#10131b'
  Item{id:surface;anchors.fill:parent
   SkipGlyph{id:previous;x:25;y:20;size:38;direction:-1}
   SkipGlyph{id:next;x:115;y:20;size:38;direction:1}
   MouseArea{anchors.fill:parent;onClicked:{previous.trigger();next.trigger()}}
  }
 }
 FrameAnimation{running:capturing;onTriggered:{const n=frames.length;frames=frames.concat([{p:next.progress,active:next.animating,time:Date.now()}]);surface.grabToImage(result=>{result.saveToFile(folder+'/'+String(n).padStart(3,'0')+'.png');saved++});if(n>2 && !next.animating)capturing=false}}
 IpcHandler{target:'skipQA'
  function state():string{return JSON.stringify({frames:frames,saved:saved,capturing:capturing,active:next.animating})}
  function start(path:string):void{folder=path;frames=[];saved=0;capturing=true;pointer.mouseClick(surface,surface.width/2,surface.height/2,Qt.LeftButton)}
  function reduced():void{SettingsPreferences.accessibility.reduceMotion=true;next.trigger()}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  with (a.output/'qml.log').open('w') as f:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f)
  try:
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','skipQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   end=time.monotonic()+15
   while True:
    assert app.poll() is None,(a.output/'qml.log').read_text()
    try:json.loads(ipc('state'));break
    except subprocess.SubprocessError:assert time.monotonic()<end;time.sleep(.1)
   ipc('start',str(a.output));end=time.monotonic()+10
   while True:
    s=json.loads(ipc('state'))
    if len(s['frames'])>3 and not s['capturing'] and s['saved']==len(s['frames']):break
    assert time.monotonic()<end,s;time.sleep(.05)
   active=[v for v in s['frames'] if v['active']];assert len(active)>=8,s;assert max(v['p'] for v in active)>.9,s
   duration=active[-1]['time']-active[0]['time'];assert 250<=duration<=600,duration
   ipc('reduced');assert not json.loads(ipc('state'))['active']
   log=(a.output/'qml.log').read_text()
   for token in ['ReferenceError','TypeError','Binding loop','Failed to load configuration','Cannot assign']:assert token not in log,log
   (a.output/'frames.json').write_text(json.dumps(s,indent=2)+'\n');print('PASS frame-by-frame rendered directional PNG skip motion, finite reset and reduced motion; duration',duration,'ms')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
