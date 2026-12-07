"""Compiled translation language choices and real worker/stdin/error/cancel flow."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','source','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--live-translator',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-translate-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  bindir=root/'bin';bindir.mkdir();fixture=bindir/'trans';fixture.write_text('''#!/usr/bin/python3
import sys,json,time,os
from pathlib import Path
root=Path(os.environ['HOME']);data=sys.stdin.read();args=sys.argv[1:]
with (root/'calls.jsonl').open('a') as out:out.write(json.dumps(dict(args=args,text=data,pid=os.getpid()))+'\\n')
mode=(root/'mode').read_text() if (root/'mode').exists() else 'success'
if mode=='slow':time.sleep(60)
if mode=='failure':sys.exit(1)
time.sleep(.35)
print('Bom dia' if args[args.index('-target')+1]=='pt' else 'Good morning')
''');fixture.chmod(0o700)
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot {
 TestCase{id:pointer;when:false;name:'TranslatePointer'}
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 Component.onCompleted:{IslandConfig.setStyle('shelfLowBatteryBlack',false);panel.detailWidget='translate';panel.selectPage(13)}
 function named(item,name){if(!item || item.visible===false)return null;if(item.objectName===name)return item;for(const child of item.children || []){const hit=named(child,name);if(hit)return hit}return null}
 IpcHandler{target:'translateQA'
  function state():string{const widget=named(panel.contentItem,'shelf-translate');if(!widget)return '{}';const source=named(widget,'translate-source'),target=named(widget,'translate-target'),input=named(widget,'translate-input'),result=named(widget,'translate-result'),button=named(widget,'translate-run');return JSON.stringify({ready:ShelfState.ready,result:widget.result,error:widget.error,input:input.text,source:source.currentIndex,target:target.currentIndex,sourcePopup:source.popup.visible,targetPopup:target.popup.visible,sourceCount:source.count,targetCount:target.count,busy:!source.enabled,run:button.text,inputReadOnly:input.readOnly,copyEnabled:named(widget,'translate-copy').enabled,geometry:{width:widget.width,height:widget.height,inputWidth:input.width,inputHeight:input.height,resultWidth:result.width,resultHeight:result.height}})}
  function input(value:string):void{named(panel.contentItem,'translate-input').text=value}
  function click(name:string):void{const item=named(panel.contentItem,name);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
  function choose(control:string,index:int):void{const choice=named(panel.contentItem,control);const item=named(choice.popup.contentItem,'choice-'+index);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',PATH=str(bindir)+':'+e.get('PATH',os.environ['PATH']));e.pop('DISPLAY',None)
  logpath=a.output/'qml.log';records=[]
  with logpath.open('w') as log:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=log,stderr=log)
  try:
   def ipc(*values):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','translateQA',*values],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,logpath.read_text()[-4000:]
     try:
      last=json.loads(ipc('state'))
      if predicate(last):return last
     except (ValueError,KeyError,subprocess.SubprocessError):pass
     time.sleep(.08)
    raise AssertionError(last)
   def capture(name):
    state=json.loads(ipc('state'));records.append(dict(name=name,**state));subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=10)
   state=wait(lambda s:s.get('ready') and s.get('sourceCount')==11 and s.get('targetCount')==10);capture('empty')
   assert state['geometry']['inputWidth']>200 and state['geometry']['resultWidth']>200,state
   ipc('click','translate-source');wait(lambda s:s['sourcePopup']);time.sleep(.2);ipc('choose','translate-source','2');wait(lambda s:s['source']==2 and not s['sourcePopup']);time.sleep(.2)
   ipc('input','Good morning');ipc('click','translate-run');state=wait(lambda s:s['busy']);assert state['inputReadOnly'] and state['run']=='Cancel',state;capture('running');state=wait(lambda s:s['result']=='Bom dia' and not s['busy']);assert state['input']=='Good morning' and state['copyEnabled'];capture('translated')
   call=json.loads((root/'calls.jsonl').read_text().splitlines()[-1]);assert call['text']=='Good morning' and 'Good morning' not in call['args'];assert call['args'][call['args'].index('-source')+1]=='en' and call['args'][call['args'].index('-target')+1]=='pt',call
   ipc('click','translate-target');wait(lambda s:s['targetPopup']);time.sleep(.2);ipc('choose','translate-target','1');wait(lambda s:s['target']==1 and not s['targetPopup'] and not s['result']);time.sleep(.2)
   (root/'mode').write_text('failure');ipc('click','translate-run');state=wait(lambda s:bool(s['error']) and not s['busy']);assert state['input']=='Good morning' and not state['copyEnabled'];capture('provider-error')
   (root/'mode').write_text('success');ipc('click','translate-run');wait(lambda s:s['result']=='Good morning' and not s['error']);capture('recovered')
   (root/'mode').write_text('slow');ipc('input','Cancel this private request');ipc('click','translate-run');wait(lambda s:s['busy']);time.sleep(.3);calls=(root/'calls.jsonl').read_text().splitlines();pid=json.loads(calls[-1])['pid'];ipc('click','translate-run');wait(lambda s:not s['busy']);time.sleep(.3)
   try:os.kill(pid,0)
   except ProcessLookupError:pass
   else:
    # A reaped orphan may be briefly represented as a zombie; it must not run.
    assert Path('/proc/'+str(pid)+'/stat').read_text().split()[2]=='Z',pid
   ipc('click','translate-clear');wait(lambda s:not s['input'] and not s['result'] and not s['error']);capture('cleared')
   if a.live_translator:
    assert a.live_translator.is_file();fixture.unlink();fixture.symlink_to(a.live_translator);ipc('click','translate-target');wait(lambda s:s['targetPopup']);time.sleep(.2);ipc('choose','translate-target','0');wait(lambda s:s['target']==0 and not s['targetPopup']);time.sleep(.2);ipc('input','Good morning');ipc('click','translate-run');state=wait(lambda s:s['result']=='Bom dia' and not s['busy']);assert not state['error'];capture('live-provider-translation')
   (a.output/'states.json').write_text(json.dumps(records,indent=2)+'\n')
   for term in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert term not in logpath.read_text(),logpath.read_text()[-4000:]
   print('PASS compiled source/target popup clicks, real worker stdin/languages, result alongside input, error/recovery/cancel cleanup/clear')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
