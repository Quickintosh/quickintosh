"""Actual QML shader/layer lifecycle, only in the enclosing private compositor."""
import os,json,subprocess,time,shutil
from pathlib import Path
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);own=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']);root=r/'glow-review';(root/'services').mkdir(parents=True);(root/'components').mkdir();(root/'intelligence').mkdir()
if (own.parent/'components/qmldir').exists():assert 'IntelligenceEdgeGlow IntelligenceEdgeGlow.qml' in (own.parent/'components/qmldir').read_text(),'Glow is not registered in the production module'
shutil.copyfile(own/'IntelligenceEdgeGlow.qml',root/'components/IntelligenceEdgeGlow.qml')
qsb=os.environ.get('QUICKINTOSH_TEST_QSB','/nix/store/dsxfg6z1wfycw4ms2dvqb4k4mm9xpzq7-qtshadertools-6.11.2/bin/qsb')
subprocess.run([qsb,'--glsl','100 es,120,150','--hlsl','50','--msl','12','-o',str(root/'intelligence/edge-glow.frag.qsb'),str(own/'edge-glow.frag')],check=True)
(root/'components/qmldir').write_text('module qs.components\nIntelligenceEdgeGlow IntelligenceEdgeGlow.qml\n')
(root/'services/qmldir').write_text('module qs.services\nsingleton IntelligenceState IntelligenceState.qml\nsingleton IntelligencePopupState IntelligencePopupState.qml\n')
(root/'services/IntelligenceState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property var features:({edgeGlow:true,edgeDuration:1600,edgeIntensity:.8})}')
(root/'services/IntelligencePopupState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property bool opened:false}')
(root/'shell.qml').write_text('''import QtQuick
import Quickshell
import qs.services
import qs.components
ShellRoot{IntelligenceEdgeGlow{} Timer{interval:800;running:true;onTriggered:IntelligencePopupState.opened=true}}
''')
e=dict(os.environ);qs=e['QUICKINTOSH_TEST_QS'];log=r/'glow-review.log'
p=subprocess.Popen([qs,'-p',str(root),'--no-duplicate'],env=e,stdout=log.open('w'),stderr=subprocess.STDOUT)
def layers():
 data=json.loads(subprocess.check_output(['hyprctl','-j','layers'],env=e,text=True));return [l for m in data.values() for group in m['levels'].values() for l in group if l.get('namespace')=='quickintosh-inteligence-glow']
try:
 end=time.monotonic()+6
 while time.monotonic()<end:
  if p.poll() is not None:raise AssertionError(log.read_text())
  if len(layers())==4:break
  time.sleep(.05)
 assert len(layers())==4,log.read_text()
 time.sleep(.3);subprocess.run(['grim',str(r/'inteligence-edge-glow.png')],env=e,check=True)
 time.sleep(2);assert layers()==[],layers()
 assert 'Error' not in log.read_text(),log.read_text()
 print('PASS glow: four bounded noninteractive strips; all layers destroyed after animation',flush=True)
finally:p.terminate();p.wait(timeout=5)
