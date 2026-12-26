#!/usr/bin/env python3
"""The small symbols of Spotlight show where they belong, and those that do not show cost nothing.

Qt's IconImage without a source searches every folder of the icon theme for an icon without a name. One in
each tile held up the whole shell whenever the list of applications changed.
"""
import argparse,json,os,re,signal,subprocess,tempfile,time
from pathlib import Path

QML='''import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.services
import "ui/topbar/statusarea/spotlight"
ShellRoot { id:shell
 property bool shown:false
 readonly property var apps:Array.from({length:12},(_,i)=>({id:"app"+i,name:"App "+i,icon:i<9?"/nowhere/a.png":"known",isApp:true,execute:()=>{}}))
 readonly property var actions:[{title:"Lock",icon:"x"},{title:"Settings",icon:"x"},{title:"Sum",isCalc:true},{title:"Web",isWeb:true}]
 QtObject { id:browser
  property var favorites:["app10","app11"]; property bool explicitSelection:false; property var current:null
  property var filters:[{key:"",label:"All"},{key:"a",label:"Star",icon:"star"},{key:"b",label:"Folder",icon:"folder"}]; property string filter:""
  function activate(d){} function context(a,b,c,d){} }
 PanelWindow { id:panel
  anchors{left:true;right:true;top:true;bottom:true} exclusionMode:ExclusionMode.Ignore; color:"#204060"
  WlrLayershell.namespace:"symbols-test"
  Item { anchors.fill:parent; visible:shell.shown
   SpotlightCategoryGrid { id:grid; x:20;y:60;width:560;height:320;items:shell.apps;categoryOrder:[];fontFamily:"sans";fontFamilyMedium:"sans";mode:"apps";browser:browser }
   SpotlightCategoryGrid { id:deeds; x:20;y:420;width:560;height:200;items:shell.actions;categoryOrder:[];fontFamily:"sans";fontFamilyMedium:"sans";mode:"actions";browser:browser }
   SpotlightResults { id:results; x:640;y:60;width:560;height:500;searchText:"a";answers:shell.actions.concat(shell.apps.slice(7,11));fontFamily:"sans";fontFamilyMedium:"sans";currentIdx:0 }
   SpotlightFilters { id:tags; x:20;y:10;width:560;height:30;nav:browser }
  }
 }
 // Every symbol that is drawn, as "file name" counts.
 function symbols(root){const seen={},todo=[root]
  while(todo.length){const item=todo.pop();if(!item || !item.visible)continue
   const name=String(item.source || "").match(/(?:^|\\/)icons\\/(\\w+)\\.png$/)
   if(name && item.status===Image.Ready)seen[name[1]]=(seen[name[1]] || 0)+1
   for(const child of item.children || [])todo.push(child)}
  return seen}
 IpcHandler { target:"test"
  function reveal():string{shell.shown=true;return String(shell.shown)}
  function state():string{return JSON.stringify({apps:symbols(grid),actions:symbols(deeds),results:symbols(results),filters:symbols(tags)})}
 }
}
'''
# Nine applications whose picture is missing and two favorites, and one symbol for each of the others.
WANTED={'apps':{'actions':9,'star':2},'actions':{'actions':2,'calculator':1,'globe':1},'results':{'actions':4,'calculator':1,'globe':1},'filters':{'folder':1,'star':1}}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--environment',required=True);ap.add_argument('--source',required=True);ap.add_argument('--output');a=ap.parse_args()
    e=os.environ|json.load(open(a.environment));qs=os.environ.get('QUICKINTOSH_TEST_QS') or e.get('QUICKINTOSH_TEST_QS') or 'qs'
    with tempfile.TemporaryDirectory() as home:
        config=Path(home,'config');config.mkdir();log=Path(home,'log')
        for item in Path(a.source).resolve().iterdir():
            if item.name!='shell.qml':(config/item.name).symlink_to(item)
        (config/'shell.qml').write_text(QML)
        icons=Path(home,'share/icons/Test/apps');icons.mkdir(parents=True)
        (icons.parent/'index.theme').write_text('[Icon Theme]\nName=Test\nComment=Test\nDirectories=apps\n\n[apps]\nSize=64\nMinSize=8\nMaxSize=512\nType=Scalable\n')
        (icons/'known.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><circle cx="8" cy="8" r="7" fill="red"/></svg>')
        e|={'HOME':home,'XDG_DATA_HOME':home+'/share','XDG_DATA_DIRS':home+'/share','XDG_CONFIG_HOME':home+'/.config','XDG_CACHE_HOME':home+'/.cache','XDG_STATE_HOME':home+'/.local/state',
            'QS_ICON_THEME':'Test','QUICKINTOSH_ISOLATED':'1','QT_LOGGING_RULES':'qt.gui.icon.loader.debug=true'}
        with log.open('w') as out:
            shell=subprocess.Popen([qs,'-p',config],env=e,stdout=out,stderr=out,start_new_session=True)
            try:
                def ipc(*words):
                    run=subprocess.run([qs,'-p',config,'ipc','call','test',*words],env=e,capture_output=True,text=True,timeout=20)
                    if run.returncode:raise RuntimeError(run.stdout+run.stderr)
                    return run.stdout.strip()
                end=time.monotonic()+20
                while True:
                    try:ipc('state');break
                    except RuntimeError:
                        assert time.monotonic()<end and shell.poll() is None,'the test shell did not start:\n'+log.read_text(errors='replace')[-3000:]
                        time.sleep(.2)
                assert ipc('reveal')=='true'
                while True:
                    state=json.loads(ipc('state'))
                    if state==WANTED:break
                    assert time.monotonic()<end,f'the symbols are {state}\n'+'\n'.join(re.findall(r'.*(?:WARN|ERROR).*',log.read_text(errors='replace'))[-12:]);time.sleep(.2)
                if a.output:
                    time.sleep(1);Path(a.output).mkdir(parents=True,exist_ok=True);subprocess.run(['grim',str(Path(a.output,'symbols.png'))],env=e,check=True)
                nameless=len(re.findall(r'Loading icon ""',log.read_text(errors='replace')))
                assert not nameless,f'the theme was searched {nameless} times for an icon without a name'
            finally:
                if shell.poll() is None:os.killpg(shell.pid,signal.SIGTERM);shell.wait(10)
    print('PASS the symbols show, and no hidden one searches the theme')

if __name__=='__main__':main()
