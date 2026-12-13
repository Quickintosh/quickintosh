"""GPU-render native tray symbols, badge colors and alpha at two bar contrasts.

Only run under capture-native.py's private compositor and isolated state.
"""
from pathlib import Path
import json,os,subprocess,shutil
from PySide6.QtGui import QImage,QPainter
from PySide6.QtSvg import QSvgRenderer
r=Path(os.environ['QUICKINTOSH_REVIEW_DIR']);source=Path(os.environ['QUICKINTOSH_REVIEW_SOURCE']).parent
root=r/'tray-review';root.mkdir();(root/'components').mkdir();(root/'services').mkdir()
for name in ['TrayIcon.qml','tray-tint.frag.qsb']:
 shutil.copyfile(Path(os.environ.get('QUICKINTOSH_REVIEW_TRAY_CODE',str(source/'components/TrayIcon.qml'))) if name=='TrayIcon.qml' else source/'components'/name,root/'components'/name)
(root/'components/qmldir').write_text('module qs.components\nTrayIcon TrayIcon.qml\n')
(root/'services/qmldir').write_text('module qs.services\nsingleton TopBarStyle TopBarStyle.qml\n')
(root/'services/TopBarStyle.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property color ink:"#eeeeee";function colorFor(screen,side){return ink}}')
# Original shipped Discord symbol. Badge fixture changes pixels only in its corner.
svg=(source/'assets/icons_desktop/MacTahoe-dark/apps/symbolic/discord-symbolic.svg').read_text()
import re
svg=re.sub(r'fill="#[0-9a-fA-F]+"','fill="#eeeeee"',svg)
(root/'native.svg').write_text(svg)
(root/'badge.svg').write_text(svg.replace('</svg>','<circle cx="13" cy="3" r="2.3" fill="#e83040"/></svg>'))
(root/'colored.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16"><circle cx="8" cy="8" r="7" fill="#258eea"/></svg>')
for name in ['native','badge']:
 image=QImage(24,24,QImage.Format.Format_ARGB32_Premultiplied);image.fill(0)
 painter=QPainter(image);QSvgRenderer(str(root/(name+'.svg'))).render(painter);painter.end()
 image.save(str(root/(name+'-pixmap.png')))
(root/'shell.qml').write_text('''import QtQuick
import Quickshell
import Quickshell.Widgets
import qs.components
import qs.services
FloatingWindow{visible:true;implicitWidth:520;implicitHeight:80;color:'transparent'
 Item{id:scene;anchors.fill:parent
  Repeater{model:['native','badge','colored','native-pixmap','badge-pixmap'];delegate:Item{
   required property string modelData;required property int index
   x:index*96;width:80;height:80
   IconImage{x:8;y:24;width:18;height:18;source:'file://'+Quickshell.shellDir+'/'+parent.modelData+(parent.modelData.endsWith('pixmap')?'.png':'.svg');backer.sourceSize:Qt.size(18,18);backer.smooth:true;mipmap:true}
   TrayIcon{id:adaptive;x:48;y:24;width:18;height:18;source:'file://'+Quickshell.shellDir+'/'+parent.modelData+(parent.modelData.endsWith('pixmap')?'.png':'.svg')}
  }}
  Timer{interval:1000;running:true;repeat:true;property int stage:0;onTriggered:{
   if(stage===0){stage=-1;scene.grabToImage(result=>{result.saveToFile('''+json.dumps(str(r/'tray-white.png'))+''');TopBarStyle.ink='#222222';stage=1})}
   else if(stage===1){stop();scene.grabToImage(result=>{result.saveToFile('''+json.dumps(str(r/'tray-dark.png'))+''');console.log('TRAY_PIXELS_CAPTURED');Qt.quit()})}
  }}
 }
}''')
e=dict(os.environ);e.pop('QT_PLUGIN_PATH',None)
log=r/'tray-review.log'
with log.open('w') as out:
 p=subprocess.run([e['QUICKINTOSH_TEST_QS'],'-p',str(root/'shell.qml'),'--no-duplicate'],env=e,stdout=out,stderr=subprocess.STDOUT,timeout=12)
print(log.read_text());assert p.returncode==0 and 'TRAY_PIXELS_CAPTURED' in log.read_text()
report={}
for mode in ['white','dark']:
 image=QImage(str(r/('tray-'+mode+'.png')));assert not image.isNull()
 for index,name in enumerate(['native','badge','colored','native-pixmap','badge-pixmap']):
  original=[image.pixelColor(index*96+8+x,24+y) for y in range(18) for x in range(18)]
  adaptive=[image.pixelColor(index*96+48+x,24+y) for y in range(18) for x in range(18)]
  alpha_delta=max(abs(a.alpha()-b.alpha()) for a,b in zip(original,adaptive))
  assert alpha_delta<=1,(mode,name,'changed icon coverage',alpha_delta)
  if mode=='white' or name=='colored':
   assert max(max(abs(a.red()-b.red()),abs(a.green()-b.green()),abs(a.blue()-b.blue())) for a,b in zip(original,adaptive) if a.alpha()>100)<=1,(mode,name,'native pixels changed')
  else:
   neutral=[b for a,b in zip(original,adaptive) if a.alpha()>240 and max(a.red(),a.green(),a.blue())-min(a.red(),a.green(),a.blue())<10]
   assert neutral and max(c.red() for c in neutral)<=36,(mode,name,'neutral body was not tinted')
  if name.startswith('badge'):
   badge=[(a,b) for a,b in zip(original,adaptive) if a.alpha()>240 and a.red()>a.green()*2]
   assert badge and max(abs(a.red()-b.red())+abs(a.green()-b.green())+abs(a.blue()-b.blue()) for a,b in badge)<=3,'badge color changed'
  report[mode+'-'+name]={'alphaDelta':alpha_delta,'pixels':len(original)}
(r/'tray-pixels.json').write_text(json.dumps(report,indent=2))
print('PASS tray GPU pixels: native white unchanged, neutral body adapts, colored icons/badges preserved, coverage unchanged')
