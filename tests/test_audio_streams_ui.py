"""Control real private PipeWire streams through the compiled AudioShelf UI."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp');a.output.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='qi-review-audio-') as tmp:
  root=Path(tmp);audioRuntime=root/'audio-runtime';audioRuntime.mkdir(mode=0o700)
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',PIPEWIRE_RUNTIME_DIR=str(audioRuntime),PIPEWIRE_REMOTE='pipewire-0',GIO_USE_VFS='local')
  for key in ['DISPLAY','LD_PRELOAD','LD_LIBRARY_PATH','PIPEWIRE_CONFIG_DIR']:e.pop(key,None)
  audioEnv=dict(e,XDG_RUNTIME_DIR=str(audioRuntime));processes=[];logs=[]
  for entry in a.source.iterdir():
   if entry.name!='shell.qml':(root/entry.name).symlink_to(entry,target_is_directory=entry.is_dir())
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import 'island-shelf'
ShellRoot {
 TestCase{id:pointer;when:false;name:'AudioPointer'}
 FloatingMusic{id:window;content:'outputs'}
 readonly property var audio:find(window.contentItem,item=>item.streams!==undefined && item.inputs!==undefined)
 Component.onCompleted:{IslandConfig.setStyle('floatingPlayerSize','player');ShelfState.playerOpen=true}
 function find(item,predicate){if(!item)return null;if(predicate(item))return item;for(const child of item.children || []){const result=find(child,predicate);if(result)return result}return null}
 function slider(){return find(audio,item=>item.objectName==='audio-volume')}
 IpcHandler{target:'audioQA'
  function state():string{if(!audio)return '{}';return JSON.stringify({inputs:audio.inputs,streams:audio.streams.map(n=>({id:n.id,name:n.name,volume:n.audio.volume,muted:n.audio.muted})),slider:slider() ? ({value:slider().value,width:slider().width,maximum:slider().to}):null})}
  function boost():void{const button=find(audio,item=>item.objectName==='audio-boost');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function setVolume(fraction:real):void{const control=slider();pointer.mouseClick(control,control.width*fraction,control.height/2,Qt.LeftButton)}
  function mute():void{const control=slider();pointer.mouseClick(control,control.width/2,control.height/2,Qt.RightButton)}
  function reset():void{const button=find(audio,item=>item.accessibleLabel==='Reset application volumes');pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
  function inputs(on:bool):void{const button=find(audio,item=>item.objectName===(on ? 'audio-input-mode':'audio-output-mode'));pointer.mouseClick(button,button.width/2,button.height/2,Qt.LeftButton)}
 }
}''')
  def launch(name,cmd,env=e):
   log=(a.output/(name+'.log')).open('w');logs.append(log);proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=log);processes.append(proc);return proc
  try:
   bus=subprocess.Popen(['dbus-daemon','--session','--nofork','--print-address=1','--address=unix:path='+tmp+'/bus'],env=e,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);processes.append(bus);address=bus.stdout.readline().strip();e['DBUS_SESSION_BUS_ADDRESS']=address;audioEnv['DBUS_SESSION_BUS_ADDRESS']=address
   pipe=launch('pipewire',['pipewire','-c',str(Path(__file__).parent/'fixtures/private-pipewire.conf')],audioEnv)
   end=time.monotonic()+5
   while not (audioRuntime/'pipewire-0').exists():assert pipe.poll() is None;assert time.monotonic()<end;time.sleep(.05)
   launch('wireplumber',['wireplumber','-p','policy'],audioEnv);time.sleep(.8)
   def stream(name,record=False):
    return launch(name,['pw-cat','--record' if record else '--playback','--raw','--format','s16','--rate','48000','--channels','2','--target','qa-source' if record else 'qa-sink','--properties','{ application.name="Quickintosh QA '+name+'" application.id="quickintosh.qa.'+name+'" node.name="qa-'+name+'" }','/dev/null' if record else '/dev/zero'],audioEnv)
   output=stream('music');record=stream('microphone',True);app=launch('qml',[e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp])
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','audioQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+15;last={}
    while time.monotonic()<end:
     assert app.poll() is None,(a.output/'qml.log').read_text()[-3000:]
     try:
      last=json.loads(ipc('state'))
      if last and predicate(last):return last
     except (subprocess.SubprocessError,ValueError,KeyError,IndexError):pass
     time.sleep(.1)
    raise AssertionError(last)
   initial=wait(lambda s:len(s['streams'])==1 and s['slider']);assert initial['streams'][0]['name']=='qa-music',initial
   clients=json.loads(subprocess.check_output(['hyprctl','clients','-j'],env=e,text=True));window=next(c for c in clients if c.get('title')=='Quickintosh Floating Player');selector=json.dumps('address:'+window['address']);subprocess.run(['hyprctl','eval','hl.dispatch(hl.dsp.window.float({action="enable",window='+selector+'}));hl.dispatch(hl.dsp.window.resize({x=360,y=554,window='+selector+'}))'],env=e,check=True,stdout=subprocess.DEVNULL,timeout=5);initial=wait(lambda s:s['slider'] and s['slider']['width']<350)
   assert initial['slider']['maximum']==1,initial
   ipc('setVolume','0.5');wait(lambda s:abs(s['streams'][0]['volume']-.5)<.03)
   ipc('boost');wait(lambda s:s['slider']['maximum']==2)
   ipc('setVolume','0.25');changed=wait(lambda s:abs(s['streams'][0]['volume']-.5)<.03)
   node=changed['streams'][0]['id'];actual=subprocess.check_output(['wpctl','get-volume',str(node)],env=audioEnv,text=True);assert '0.50' in actual,actual
   ipc('mute');wait(lambda s:s['streams'][0]['muted']);ipc('reset');wait(lambda s:not s['streams'][0]['muted'] and abs(s['streams'][0]['volume']-1)<.01)
   subprocess.run(['grim',str(a.output/'output.png')],env=e,check=True,timeout=10)
   ipc('setVolume','0.3');wait(lambda s:abs(s['streams'][0]['volume']-.6)<.03);time.sleep(1.5);output.terminate();output.wait(timeout=5);wait(lambda s:not s['streams']);output=stream('music');restored=wait(lambda s:len(s['streams'])==1 and abs(s['streams'][0]['volume']-.6)<.03)
   ipc('inputs','true');wait(lambda s:s['inputs'] and len(s['streams'])==1 and s['streams'][0]['name']=='qa-microphone');ipc('setVolume','0.2');wait(lambda s:abs(s['streams'][0]['volume']-.4)<.03);subprocess.run(['grim',str(a.output/'input.png')],env=e,check=True,timeout=10)
   record.terminate();record.wait(timeout=5);wait(lambda s:not s['streams']);subprocess.run(['grim',str(a.output/'input-empty.png')],env=e,check=True,timeout=10)
   (a.output/'result.json').write_text(json.dumps({'initial':initial,'volume':changed,'nativeVolume':actual.strip(),'restored':restored},indent=2)+'\n')
   log=(a.output/'qml.log').read_text()
   for error in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert error not in log,log[-3000:]
   print('PASS actual UI volume/mute/reset, native volume, separate input/output, stream removal and WirePlumber persistence; no hardware endpoints')
  finally:
   for proc in reversed(processes):
    if proc.poll() is None:proc.terminate();proc.wait(timeout=5)
   for log in logs:log.close()
if __name__=='__main__':main()
