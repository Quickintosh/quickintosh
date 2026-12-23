"""Measure real tool text-area backgrounds against their clipping ancestors."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','source','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--expect-clipped-before',action='store_true');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-tool-form-edges-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot {
 TestCase{id:pointer;when:false;name:'ToolFormPointer'}
 PanelWindow{anchors{left:true;right:true;top:true;bottom:true}WlrLayershell.layer:WlrLayer.Background;color:'#152837';mask:Region{};exclusionMode:ExclusionMode.Ignore}
 IslandDashboard{id:panel;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 Component.onCompleted:{IslandConfig.setStyle('shelfLowBatteryBlack',false);panel.detailWidget='terminal';panel.selectPage(13)}
 function named(item,name){if(!item)return null;if(item.objectName===name)return item;for(const child of item.children || []){const hit=named(child,name);if(hit)return hit}return null}
 function fields(){const result=[];function visit(item){if(!item || item.visible===false)return;if(item.background && item.selectByMouse!==undefined && item.objectName){const field=item,background=field.background,origin=background.mapToItem(panel.contentItem,0,0);let clips=[],ancestor=field.parent;while(ancestor){if(ancestor.clip){const p=background.mapToItem(ancestor,0,0);clips.push({name:ancestor.objectName,x:p.x,y:p.y,width:ancestor.width,height:ancestor.height,left:p.x,right:ancestor.width-p.x-background.width,top:p.y,bottom:ancestor.height-p.y-background.height})}ancestor=ancestor.parent}result.push({name:field.objectName,text:field.text,x:origin.x,y:origin.y,width:background.width,height:background.height,radius:background.radius,clips:clips})}for(const child of item.children || [])visit(child)}visit(panel.contentItem);return result}
 IpcHandler{target:'formEdgesQA'
  function state():string{return JSON.stringify({ready:ShelfState.ready,tool:panel.detailWidget,fields:fields()})}
  function tool(key:string,material:string):void{IslandConfig.setStyle('shelfMaterial',material);panel.detailWidget=key;panel.selectPage(13)}
  function focus(name:string):void{named(panel.contentItem,name).forceActiveFocus(Qt.TabFocusReason)}
  function run():void{named(panel.contentItem,'terminal-command').text="printf 'private terminal edge check\\n'";named(panel.contentItem,'shelf-terminal').run()}
 }
}'''.replace('mask:Region{};exclusionMode','mask:Region{}\n exclusionMode'))
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  logpath=a.output/'qml.log';records=[]
  with logpath.open('w') as log:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=log,stderr=log)
  try:
   def ipc(*values):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','formEdgesQA',*values],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,logpath.read_text()[-4000:]
     try:
      last=json.loads(ipc('state'))
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    raise AssertionError(last)
   wait(lambda s:s.get('ready') and len(s.get('fields',[]))==2)
   for key in ['terminal','developer','teleprompter','translate']:
    for material in ['black','dynamic','glass']:
     ipc('tool',key,material);state=wait(lambda s:s['tool']==key and bool(s['fields']));time.sleep(.6);state=json.loads(ipc('state'));records.append(dict(material=material,**state))
     ipc('focus',state['fields'][0]['name']);time.sleep(.15);subprocess.run(['grim',str(a.output/(key+'-'+material+'.png'))],env=e,check=True,timeout=10)
     bad=[(f['name'],c) for f in state['fields'] for c in f['clips'] if min(c['left'],c['right'],c['top'],c['bottom'])<-.1]
     if a.expect_clipped_before:assert bad,(key,state)
     else:assert not bad,(key,bad)
   ipc('tool','terminal','dynamic');wait(lambda s:s['tool']=='terminal' and len(s['fields'])==2);ipc('run');state=wait(lambda s:any(f['text'].startswith('$ printf') and f['text'].endswith("'\nprivate terminal edge check\n") for f in s['fields']));records.append(dict(material='dynamic',**state))
   (a.output/'geometry.json').write_text(json.dumps(records,indent=2)+'\n')
   for error in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert error not in logpath.read_text(),logpath.read_text()[-4000:]
   print('PASS '+('reproduced clipping' if a.expect_clipped_before else 'unclipped backgrounds')+' in four actual tool forms, three materials; real private printf output')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
