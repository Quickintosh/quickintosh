"""Launch actual Settings with review-only hooks in an existing private compositor.

QUICKINTOSH_PRIVATE_REVIEW: /tmp directory containing qt-env.json for that compositor
QUICKINTOSH_REVIEW_SOURCE: immutable compiled shell source
QUICKINTOSH_TEST_QS: matching qs executable
Never copies personal preferences or enables a production test API.
"""
import json
import os
from pathlib import Path
import subprocess
p=Path(os.environ['QUICKINTOSH_PRIVATE_REVIEW']).resolve()
assert str(p).startswith('/tmp/') and p!=Path('/tmp')
e=json.loads((p/'qt-env.json').read_text())
assert str(e['XDG_RUNTIME_DIR']).startswith(str(p)+'/') and str(e['HOME']).startswith(str(p)+'/')
assert e['HYPRLAND_INSTANCE_SIGNATURE']!=os.environ.get('HYPRLAND_INSTANCE_SIGNATURE')
source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']);root=p/'review';root.mkdir()
for item in source.iterdir():
 if item.name!='settings.qml':(root/item.name).symlink_to(item)
s=(source/'settings.qml').read_text().replace('import QtQuick\n','import QtQuick\nimport QtTest\n',1)
s=s.replace(' id:window', ''' id:window
 TestCase{id:input;name:'Settings interaction';when:false}
 function find(item,kind){if(item.kind===kind)return item;for(let child of item.children || []){const found=find(child,kind);if(found)return found}return null}
 function recorder(){const row=find(loader.item,'shortcut');function seek(item){if(item.recording!==undefined)return item;for(let child of item.children || []){const found=seek(child);if(found)return found}return null}return row ? seek(row):null}
''',1)
s=s.replace("  target:'settingsWindow'", '''  target:'settingsWindow'
  function reviewState():string{let nodes=[];function visit(item){if(item.kind)nodes.push({kind:item.kind,label:item.label,value:item.value,choices:item.choices});for(let child of item.children || [])visit(child)}visit(loader.item);return JSON.stringify(nodes)}
  function theme(value:string):void{Theme.setMode(value)}
  function hoverRow():void{const item=window.find(loader.item,'navigate');if(item)input.mouseMove(item,1,1)}
  function variantMenu():void{const row=window.find(loader.item,'choice');function seek(item){if(item.popup && item.currentIndex!==undefined)return item;for(let child of item.children || []){const v=seek(child);if(v)return v}return null}const combo=seek(row);if(combo)combo.popup.open()}
  function beginRecording():void{const item=window.recorder();if(item)input.mouseClick(item,item.width/2,item.height/2)}
  function recorderState():string{const item=window.recorder();return JSON.stringify({exists:!!item,recording:item?.recording,focus:item?.activeFocus})}
  function recordKey():void{input.keyPress(Qt.Key_K,Qt.ControlModifier|Qt.ShiftModifier);input.keyRelease(Qt.Key_K,Qt.ControlModifier|Qt.ShiftModifier)}
  function cancelKey():void{input.keyClick(Qt.Key_Escape)}
''',1)
(root/'settings.qml').write_text(s)
with (p/'settings.log').open('w') as log:
 app=subprocess.Popen([os.environ['QUICKINTOSH_TEST_QS'],'-p',str(root/'settings.qml'),'--no-duplicate'],env=e,stdout=log,stderr=log,start_new_session=True)
(p/'settings.pid').write_text(str(app.pid))
print('Private Settings fixture started.')
