"""Measure and exercise the compact Settings history control."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True)
 env=dict(os.environ,**json.loads(a.environment.read_text()));assert env['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-')
 with tempfile.TemporaryDirectory(prefix='qi-settings-navigation-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import "settingsapp" as Settings
ShellRoot{
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:280;implicitHeight:120;color:Theme.isLight ? '#fafafa':'#1c1c1e'
  Settings.SettingsNavigation{id:nav;history:['general','about','sound'];position:1;anchors.centerIn:parent;canBack:true;canForward:true;property int backs:0;property int forwards:0;onBack:backs++;onForward:forwards++}
  TestCase{id:input;name:'HistoryControl';when:false}
 }
 function button(forward){for(const row of nav.children)for(const item of row.children)if(item.objectName===(forward?'settings-forward':'settings-back'))return item}
 IpcHandler{target:'navigationQA'
  function state():string{const b=button(false),f=button(true);return JSON.stringify({w:nav.width,h:nav.height,back:[b.x,b.y,b.width,b.height],forward:[f.x,f.y,f.width,f.height],row:[b.parent.x,b.parent.y],backs:nav.backs,forwards:nav.forwards,focus:[b.visualFocus,f.visualFocus],enabled:[b.enabled,f.enabled],light:Theme.isLight})}
  function enabled(back:bool,forward:bool):void{nav.canBack=back;nav.canForward=forward}
  function click(forward:bool):void{const b=button(forward);input.mouseClick(b,b.width/2,b.height/2,Qt.LeftButton)}
  function hover(forward:bool):void{const b=button(forward);input.mouseMove(b,b.width/2,b.height/2)}
  function keyboard():void{button(false).forceActiveFocus(Qt.TabFocusReason);input.keyClick(Qt.Key_Tab);input.keyClick(Qt.Key_Space)}
  function theme(light:bool):void{ShellConfig.options.appearance.mode=light ? 'light':'dark'}
  function capture(path:string):void{nav.grabToImage(image=>image.saveToFile(path))}
 }}''')
  env.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent');env.pop('DISPLAY',None)
  qs=env['QUICKINTOSH_TEST_QS'];app=None
  try:
   with (out/'qml.log').open('w') as log:app=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','navigationQA',*args],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def state():return json.loads(ipc('state'))
   s={}
   for _ in range(150):
    assert app.poll() is None,(out/'qml.log').read_text()
    try:
     s=state()
     if s['w']==74:break
    except (ValueError,subprocess.SubprocessError):pass
    time.sleep(.1)
   assert s.get('w')==74 and s['h']==36,s
   assert s['row']==[0,0] and s['back']==[0,0,37,36] and s['forward']==[37,0,37,36],s
   def capture(name):
    target=out/(name+'.png');target.unlink(missing_ok=True);ipc('capture',str(target));deadline=time.monotonic()+5
    while not target.exists() and time.monotonic()<deadline:time.sleep(.05)
    assert target.exists()
   for light in [False,True]:
    ipc('theme',str(light).lower());time.sleep(.3);capture('light' if light else 'dark')
   ipc('click','false');assert state()['backs']==1 and not any(state()['focus']),state()
   time.sleep(.45);ipc('click','true');assert state()['forwards']==1,state()
   ipc('enabled','false','false');time.sleep(.45);ipc('click','false');assert state()['backs']==1,state();capture('disabled')
   ipc('enabled','true','true');ipc('keyboard');s=state();assert s['forwards']==2 and s['focus']==[False,True],s;capture('keyboard-focus')
   ipc('hover','false');capture('hover')
   (out/'result.json').write_text(json.dumps(s,indent=2));log=(out/'qml.log').read_text()
   assert not any(error in log for error in ['TypeError','ReferenceError','Binding loop','Cannot assign']),log
   print('PASS compiled 74x36 history with two equal 37px buttons, click/disabled/Tab-Space and light/dark captures')
  finally:
   if app and app.poll() is None:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()
