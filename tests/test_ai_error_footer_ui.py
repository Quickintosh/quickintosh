"""Legacy AI errors hide optional actions without removing its usable input."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-review-ai-footer-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  directory=root/'legacy-ai';directory.mkdir()
  for item in (a.source/'ui/topbar/statusarea/ai').iterdir():(directory/item.name).symlink_to(item,target_is_directory=item.is_dir())
  item=directory/'AiWindow.qml';s=item.read_text();item.unlink();s=s.replace('    id: root','    id: root\n    property var qaWindow:null',1).replace('                id: win','                id: win\n                Component.onCompleted:root.qaWindow=this',1)
  # Existing onCompleted shares the native setup rather than defining a second handler.
  s=s.replace('                Component.onCompleted:root.qaWindow=this\n','').replace('                Component.onCompleted: {','                Component.onCompleted: {\n                    root.qaWindow=win',1)
  s=s.replace('id: inputArea','id: inputArea;objectName:"ai-input-review"',1);item.write_text(s)
  text=item.read_text();text=text.replace('                function dispatchCall(', '                function qaOriginalDispatchCall(',1);text=text.replace('                function maybeGenerateTitle() {','                function qaOriginalGenerateTitle() {',1);text=text.replace('                function sendMessage(txt) {','                function maybeGenerateTitle(){}\n                function dispatchCall(messages){win.loading=true}\n                function sendMessage(txt) {',1);item.write_text(text)
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import 'legacy-ai'
import qs.services
ShellRoot{
 TestCase{id:pointer;when:false;name:'AiFooterPointer'}
 AiWindow{id:ai;opened:true}
 function find(item,name){if(!item)return null;if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
 IpcHandler{target:'aiFooterQA'
  function state():string{const win=ai.qaWindow;if(!win)return '{}';const footer=find(win.contentItem,'ai-optional-footer'),input=find(win.contentItem,'ai-input-review');function actionState(name){const action=find(win.contentItem,name);return action ? {width:action.width,text:action.children.find(child=>child.text!==undefined)?.text,labelWidth:action.children.find(child=>child.text!==undefined)?.implicitWidth}:null}return JSON.stringify({lang:I18n.lang,translated:I18n.ready,clear:actionState('ai-clear-action'),recents:actionState('ai-recents-action'),recentsOpen:win.recentsOpen,count:ai.sessionModel.length,error:ai.errorState,footerVisible:footer.visible,footerHeight:footer.height,inputVisible:input.visible,inputEnabled:input.enabled,inputText:input.text,windowHeight:win.height})}
  function language():void{ShellConfig.options.general.language='pt_BR'}
  function action(name:string):void{const item=find(ai.qaWindow.contentItem,name);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
  function error(message:string):void{ai.qaWindow.appendError(message)}
  function message(text:string):void{ai.qaWindow.sendMessage(text)}
  function stream():void{ai.qaWindow.streamAborted=false;ai.qaWindow.appendStreamChunk('Normal streamed response');ai.qaWindow.finalizeStream()}
  function recover():void{ai.qaWindow.appendReply('Recovered private review response')}
  function type():void{const input=find(ai.qaWindow.contentItem,'ai-input-review');input.forceActiveFocus()}
 }
}''')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  keyboard=subprocess.Popen(['/nix/store/rdi94sb1nn0v2srbr7ixdh8i66mp2ri7-wtype-0.4/bin/wtype','-k','Shift_L','-s','60000'],env=e,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(.2)
  with (a.output/'qml.log').open('w') as f:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f)
  try:
   def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','aiFooterQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,(a.output/'qml.log').read_text()[-4000:]
     try:
      last=json.loads(ipc('state'))
      if last and predicate(last):return last
     except (ValueError,KeyError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(str(last)+'\n'+(a.output/'qml.log').read_text()[-4000:])
   wait(lambda s:s['inputVisible']);ipc('language');wait(lambda s:s['lang']=='pt_BR' and s['translated']);records={}
   ipc('message','Private normal message');state=wait(lambda s:not s['error'] and s['footerVisible'] and s['count']>0);records['normal-message']=state;time.sleep(.3);subprocess.run(['grim',str(a.output/'normal-message.png')],env=e,check=True,timeout=10)
   ipc('error','Temporary private stream error');wait(lambda s:s['error'] and not s['footerVisible']);ipc('stream');records['stream-recovery']=wait(lambda s:not s['error'] and s['footerVisible']);time.sleep(.3);subprocess.run(['grim',str(a.output/'stream-recovery.png')],env=e,check=True,timeout=10)
   for name,message in [('recording-error','pw-record failed (code 1) : /tmp/private-fixture.wav.'),('missing-key','API key anthropic manquante — /key set anthropic')]:
    ipc('error',message);state=wait(lambda s:s['error'] and not s['footerVisible'] and s['footerHeight']==0);assert state['inputVisible'] and state['inputEnabled'];ipc('type');subprocess.run(['/nix/store/rdi94sb1nn0v2srbr7ixdh8i66mp2ri7-wtype-0.4/bin/wtype','ab'],env=e,check=True,timeout=5);state=wait(lambda s:'ab' in s['inputText'].lower());records[name]=state;time.sleep(.4);subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=10)
    ipc('recover');records[name+'-recovered']=wait(lambda s:not s['error'] and s['footerVisible'] and s['footerHeight']>0);time.sleep(.4);subprocess.run(['grim',str(a.output/(name+'-recovered.png'))],env=e,check=True,timeout=10)
   state=json.loads(ipc('state'));assert state['clear']['text']=='Limpar' and state['recents']['text']=='Recentes',state
   for action in ['clear','recents']:assert state[action]['width']-state[action]['labelWidth']>=27,state
   ipc('action','ai-recents-action');wait(lambda s:s['recentsOpen']);subprocess.run(['grim',str(a.output/'recents-open.png')],env=e,check=True,timeout=10)
   ipc('action','ai-recents-action');wait(lambda s:not s['recentsOpen']);ipc('action','ai-clear-action');wait(lambda s:s['count']==0 and not s['footerVisible']);records['cleared']=json.loads(ipc('state'))
   text=(a.output/'qml.log').read_text()
   for error in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert error not in text,text[-4000:]
   (a.output/'states.json').write_text(json.dumps(records,indent=2)+'\n');print('PASS recording/key errors hide optional footer with zero height, usable typed input, normal footer restored after recovery; normal sent message and streamed recovery restore footer; Portuguese Limpar/Recentes padding and actual clear/history clicks')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
   if keyboard.poll() is None:keyboard.terminate();keyboard.wait(timeout=5)
if __name__=='__main__':main()
