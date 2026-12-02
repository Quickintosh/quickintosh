"""Compare real baked glyph shader before/after lock clock lens calibration."""
import os,sys,time,tempfile
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen');os.environ.setdefault('QSG_RHI_BACKEND','opengl')
from PySide6 import QtWidgets as W,QtQuick as K,QtCore as C
app=W.QApplication([]);root=Path(__file__).resolve().parents[1];out=root/'docs/reviews/lock-clock-glass';out.mkdir(parents=True,exist_ok=True)
qml='''import QtQuick
Item { width:640;height:260;property bool repaired:false
 Rectangle {id:bg;anchors.fill:parent;gradient:Gradient{orientation:Gradient.Horizontal;GradientStop{position:0;color:'#263a97'}GradientStop{position:.5;color:'#4ab6bc'}GradientStop{position:1;color:'#d8976b'}}}
 ShaderEffectSource{id:back;sourceItem:bg;anchors.fill:parent;visible:false;live:true}
 ShaderEffectSource{id:mask;sourceItem:digits;hideSource:true;live:true;visible:false;textureSize:Qt.size(digits.width*2,digits.height*2)}
 Text{id:digits;x:90;y:25;text:'12:34';font.pixelSize:160;font.weight:Font.DemiBold;color:'white';layer.enabled:true;layer.textureSize:Qt.size(width*2,height*2)}
 ShaderEffect {id:glass;objectName:"clockShader";onStatusChanged:console.log("CLOCK SHADER",status,log);anchors.fill:digits;vertexShader:'file:///tmp/qi-lock-clock-shaders/GlyphGlass.vert.qsb';fragmentShader:'file:///tmp/qi-lock-clock-shaders/GlyphGlass.frag.qsb'
 property variant maskTex:mask;property variant backTex:back
 property vector2d size:Qt.vector2d(width,height)
 property vector2d maskSize:Qt.vector2d(mask.textureSize.width,mask.textureSize.height)
 property vector2d sceneAxisX:Qt.vector2d(width,0)
 property vector2d sceneAxisY:Qt.vector2d(0,height)
 property vector2d screenOrigin:Qt.vector2d(digits.x,digits.y)
 property vector2d backgroundSize:Qt.vector2d(640,260)
 property real ringRadius:parent.repaired ? 4:12;property real thickness:parent.repaired ? 4.48:14.4;property real highlightStrength:.55;property real highlightWidth:parent.repaired ? 2.4:5.28;property real saturation:1.33;property real lift:.10
 }
}'''
with tempfile.TemporaryDirectory(prefix='qi-lock-clock-') as temp:
 path=Path(temp)/'test.qml';path.write_text(qml);view=K.QQuickView();view.setSource(C.QUrl.fromLocalFile(str(path)));assert not view.errors(),view.errors();view.show()
 def wait():
  until=time.monotonic()+.35
  while time.monotonic()<until:app.processEvents();time.sleep(.005)
 wait();print('API',view.graphicsApi(),'shader',view.rootObject().findChild(C.QObject,'clockShader'));image=view.grabWindow();assert not image.isNull(),'No rendered frame';image.save(str(out/'before.png'));view.rootObject().setProperty('repaired',True);wait();after=view.grabWindow();after.save(str(out/'after.png'));assert image!=after,'Lens calibration did not change the rendered output';view.close()
