"""Extend the real status fixture with actual Control/Notification Center panels.
The coordinator is copied verbatim from compiled shell.qml. Uses native pointer
right-clicks for every tray/volume/control-center/notification-center pair.
Same isolated-environment requirements as status-menu-material.py.
"""
from pathlib import Path
import os

def augment(text):
    source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE'])
    main=(source/'shell.qml').read_text();a=main.index('    property var topBarMenuOwners:');b=main.index('    EmojiPicker{}',a);coordinator=main[a:b]
    text=text.replace('import qs.services\n','import qs.services\nimport qs.ui.topbar.statusarea.controlcenter\nimport qs.ui.topbar.statusarea.notifcenter\n')
    text=text.replace('id:root;','id:appRoot;').replace('root.','appRoot.')
    flags=' property bool ccOpened:false;property bool notifCenterOpened:false;property bool appleMenuOpened:false;property bool spotlightOpened:false;property bool aiOpened:false\n'
    text=text.replace(' Component.onCompleted:Theme.setMode("dark")',flags+coordinator+'\n Component.onCompleted:Theme.setMode("dark")')
    text=text.replace(' Component {id:volume;', ' ControlCenter {opened:appRoot.ccOpened;onClosing:appRoot.ccOpened=false}\n NotifCenter {opened:appRoot.notifCenterOpened;onClosing:appRoot.notifCenterOpened=false}\n Component {id:volume;')
    a='  Rectangle{x:360;width:70;'
    extra='''  Rectangle{x:440;width:70;height:32;color:"#404046";Text{anchors.centerIn:parent;text:"Controls";color:"white"}MouseArea{anchors.fill:parent;acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:appRoot.ccOpened=!appRoot.ccOpened}}
  Rectangle{x:520;width:90;height:32;color:"#404046";Text{anchors.centerIn:parent;text:"Notifications";color:"white"}MouseArea{anchors.fill:parent;acceptedButtons:Qt.LeftButton|Qt.RightButton;onClicked:appRoot.notifCenterOpened=!appRoot.notifCenterOpened}}
'''
    text=text.replace(a,extra+a)
    text=text.replace('function showMenu(kind:string)', '''function resetPanels():void{host.opened=false;secondTray.opened=false;volumeHost.opened=false;appRoot.ccOpened=false;appRoot.notifCenterOpened=false;appRoot.appleMenuOpened=false;appRoot.spotlightOpened=false;appRoot.aiOpened=false}
  function openManaged(name:string):void{appRoot[name]=true}
  function showMenu(kind:string)''')
    return text.replace('theme:Theme.mode','cc:appRoot.ccOpened,nc:appRoot.notifCenterOpened,apple:appRoot.appleMenuOpened,spotlight:appRoot.spotlightOpened,ai:appRoot.aiOpened,theme:Theme.mode')

script=Path(__file__).with_name('status-menu-material.py').read_text().replace('path.write_text(text)','path.write_text(augment(text) if name=="shell.qml" else text)')
exec(compile(script,str(Path(__file__).with_name('status-menu-material.py')),'exec'))
# call/wait/capture/e and p are provided by the underlying fixture.
pointer=subprocess.Popen([os.environ['QUICKINTOSH_PRIVATE_POINTER']],env=e,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
owners=[('trayOpen',230),('secondOpen',310),('volumeOpen',390),('cc',470),('nc',550)]
for first,x in owners:
 for second,y in owners:
  call('resetPanels');wait(lambda s:not any(s[k] for k,_ in owners));rightClick(x);wait(lambda s:s[first])
  rightClick(y)
  if first==second:wait(lambda s:not any(s[k] for k,_ in owners))
  else:wait(lambda s:s[second] and sum(bool(s[k]) for k,_ in owners)==1)
call('resetPanels')
for field,key in [('ccOpened','cc'),('notifCenterOpened','nc'),('appleMenuOpened','apple'),('spotlightOpened','spotlight'),('aiOpened','ai')]:
 call('showMenu','volume');wait(lambda s:s['volumeOpen']);call('openManaged',field);wait(lambda s:s[key] and not s['volumeOpen']);rightClick(390);wait(lambda s:s['volumeOpen'] and not s[key])
call('resetPanels');pointer.stdin.write('quit\n');pointer.stdin.flush();pointer.wait(timeout=3)
print('PASS: 25 native pointer pairs plus all five shell-managed flags; no simultaneous opened top-bar panels.',flush=True)
