"""Validate the moved Menu Bar switches on the private compositor, never the host."""
from pathlib import Path
import os,json,subprocess,time,re
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']).parent
root=r/'menubar-settings-review';root.mkdir()
for child in source.iterdir():
 if child.name!='settings.qml':(root/child.name).symlink_to(child)
s=(source/'settings.qml').read_text().replace('import QtQuick\n','import QtQuick\nimport QtTest\n',1)
s=s.replace(' id:window',''' id:window
 TestCase{id:pointer;when:false;name:'MenuBarControls'}
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const result=find(child,name);if(result)return result}return null}
 function switchControl(item){if(item.checkable===true && item.checked!==undefined)return item;for(const child of item.children || []){const result=switchControl(child);if(result)return result}return null}
 IpcHandler{target:'menubarControlsReview'
  function open(page:string):void{window.navigate(page)}
  function snapshot():string{const volume=window.find(loader.item,'menubar-volume-visibility'),tray=window.find(loader.item,'menubar-tray-reveal');return JSON.stringify({page:window.route,loaded:loader.status===Loader.Ready,volumeFound:!!volume,trayFound:!!tray,volume:ShellConfig.options.topbar.volumeVisible,tray:ShellConfig.options.topbar.trayOnArrowOnly,volumeChecked:volume?.checked,trayChecked:tray?.checked})}
  function click(name:string):void{const row=window.find(loader.item,name);let parent=row.parent;while(parent){if(parent.contentY!==undefined && parent.contentItem){const y=row.mapToItem(parent.contentItem,0,0).y;parent.contentY=Math.max(0,Math.min(parent.contentHeight-parent.height,y-30));break}parent=parent.parent}const control=window.switchControl(row);pointer.mouseClick(control,control.width/2,control.height/2)}
 }
''',1);(root/'settings.qml').write_text(s)
config=Path(os.environ['HOME'])/'.config/quickintosh';config.mkdir(parents=True,exist_ok=True)
(config/'shell-config.json').write_text(json.dumps({'topbar':{'volumeVisible':False,'trayOnArrowOnly':True,'showSystemTray':True}}))
e=dict(os.environ,QUICKINTOSH_PAGE='menubar');wrapper=(Path(e['QUICKINTOSH_REVIEW_PACKAGE'])/'bin/quickintosh').read_text()
for key in ['PATH','QML_IMPORT_PATH','QT_PLUGIN_PATH','XDG_DATA_DIRS']:
 match=re.search(r'^\s*export '+key+r'="([^"]+)"',wrapper,re.M)
 if match:e[key]=match[1].replace('${'+key+':-}',e.get(key,'')).replace('$'+key,e.get(key,''))
log=r/'menubar-settings-review.log';out=log.open('w');p=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'-p',str(root/'settings.qml'),'--no-duplicate'],env=e,stdout=out,stderr=subprocess.STDOUT)
def ipc(method,*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',str(root/'settings.qml'),'ipc','call','menubarControlsReview',method,*map(str,args)],env=e,text=True,stderr=subprocess.DEVNULL,timeout=4).strip()
def wait(check):
 end=time.monotonic()+15
 while time.monotonic()<end:
  assert p.poll() is None,log.read_text()[-6000:]
  try:
   value=json.loads(ipc('snapshot'))
   if check(value):return value
  except (subprocess.CalledProcessError,json.JSONDecodeError):pass
  time.sleep(.06)
 raise AssertionError(log.read_text()[-6000:])
try:
 wait(lambda v:v['loaded'] and v['volumeFound'] and v['trayFound'] and v['volumeChecked'] is False and v['trayChecked'] is True)
 ipc('click','menubar-volume-visibility');wait(lambda v:v['volume'] is True)
 ipc('click','menubar-tray-reveal');wait(lambda v:v['tray'] is False)
 for page in ['sound','appearance','menubar']:
  ipc('open',page);v=wait(lambda v:v['loaded'] and v['page']==page)
  assert v['volumeFound']==(page=='menubar') and v['trayFound']==(page=='menubar'),v
  assert v['volume'] is True and v['tray'] is False,v
 saved=json.loads((config/'shell-config.json').read_text())['topbar']
 assert saved['volumeVisible'] is True and saved['trayOnArrowOnly'] is False,saved
 subprocess.run(['grim',str(r/'menubar-controls.png')],env=e,check=True,timeout=5)
 print('PASS Menu Bar placement, real pointer toggles, saved values, no Sound/Appearance duplicates')
finally:
 p.terminate()
 try:p.wait(timeout=3)
 except subprocess.TimeoutExpired:p.kill();p.wait()
 out.close()
