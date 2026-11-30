"""Verify the real picker exits on window close but survives region selection."""
from pathlib import Path
import tempfile,subprocess,os,time,json,shutil
assert os.environ['XDG_RUNTIME_DIR'].startswith('/tmp/')
source=Path(__file__).resolve().parents[1]/'modules/quickintosh/share-picker'
qs=os.environ['QI_TEST_QS']
for cycle in range(3):
 with tempfile.TemporaryDirectory(prefix='qi-picker-close-') as tmp:
  root=Path(tmp);qml=(source/'picker.qml').read_text().replace(' id:root',''' id:root
 IpcHandler{target:"pickerQA";function state():string{return JSON.stringify({visible:win.visible})}function region():void{root.selectingRegion=true;win.visible=false}function restore():void{root.selectingRegion=false;win.visible=true}function close():void{win.visible=false}}''',1)
  (root/'shell.qml').write_text(qml);shutil.copy2(source/'display.svg',root/'display.svg');(root/'sources.json').write_text(json.dumps({'groups':[[],[],[]]}))
  env=dict(os.environ,HOME=tmp,XDG_CONFIG_HOME=tmp+'/.config',XDG_CACHE_HOME=tmp+'/.cache',XDG_STATE_HOME=tmp+'/.state',QI_SHARE_DATA=str(root/'sources.json'),QI_SHARE_RESPONSE=str(root/'response.json'))
  with (root/'runtime.log').open('w') as log:
   p=subprocess.Popen([qs,'-p',tmp],env=env,stdout=log,stderr=log)
   try:
    time.sleep(1.5)
    def ipc(method):return subprocess.check_output([qs,'-p',tmp,'ipc','call','pickerQA',method],env=env,text=True,timeout=5)
    assert json.loads(ipc('state'))['visible']
    ipc('region');time.sleep(.15);assert p.poll() is None;assert not json.loads(ipc('state'))['visible']
    ipc('restore');time.sleep(.15);assert json.loads(ipc('state'))['visible']
    ipc('close');assert p.wait(timeout=3)==0
    assert not (root/'response.json').exists()
   finally:
    if p.poll() is None:p.terminate();p.wait(timeout=5)
print('PICKER_CLOSE_AND_REGION_THREE_CYCLES_OK',flush=True)
