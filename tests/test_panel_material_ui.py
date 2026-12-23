"""Render production edit material, PNG sound icons and sliders privately."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image,ImageChops,ImageStat

QML='''import QtQuick
import QtQuick.Shapes
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.components
import qs.components.glass
import "comparison" as Comparison
ShellRoot{
 id:qa
 TestCase{id:pointer;when:false;name:'PanelControls'}
 Comparison.FlatBackdrop{id:flat;color:'#1d456b'}
 PanelWindow{id:window;anchors{top:true;left:true}implicitWidth:760;implicitHeight:310;color:'#102437'
  Item{id:scene;anchors.fill:parent
  Rectangle{anchors.fill:parent;color:'#102437'}
  Rectangle{x:12;y:12;width:360;height:285;color:'#1d456b'}
  Rectangle{x:388;y:12;width:360;height:285;color:'#1d456b'}
  Rectangle{id:oldWidgets;x:32;y:30;width:160;height:28;radius:14;color:'#40000000';border.width:1;border.color:'#30ffffff'
   Text{anchors.centerIn:parent;text:'Editar widgets';color:'white';font.pixelSize:12}
  }
  BoxGlass{id:oldControls;x:204;y:30;width:160;height:28;radius:14;backdrop:flat;color:'transparent';light:'transparent';rimStrength:1
   Text{anchors.centerIn:parent;text:'Editar controles…';color:'white';font.pixelSize:12}
  }
  EditPillGlass{id:widgets;x:408;y:30;width:160;backdrop:flat
   Text{anchors.centerIn:parent;text:'Editar widgets';color:'white';font.pixelSize:12}
  }
  EditPillGlass{id:controls;x:580;y:30;width:160;backdrop:flat
   Text{anchors.centerIn:parent;text:'Editar controles…';color:'white';font.pixelSize:12}
  }
  CFVI{x:34.25;y:98.25;size:16;color:'white';icon:'volume/audio-volume-1.svg'}
  CFVI{x:335.25;y:98.25;size:16;color:'white';icon:'volume/audio-volume-3.svg'}
  Comparison.BeforeSlider{id:oldSlider;x:72.25;y:90.25;width:245;value:.51}
  SoundLevelIcon{id:low;x:410.25;y:98.25;size:16;quiet:true}
  SoundLevelIcon{id:high;x:711.25;y:98.25;size:16}
  TahoeSlider{id:slider;x:448.25;y:90.25;width:245;value:.51;onMoved:qa.moves++}
  Repeater{model:[.05,.35,.75,.95];delegate:Comparison.BeforeSlider{required property real modelData;required property int index;x:72.25;y:140.25+index*34;width:245;value:modelData}}
  Repeater{model:[.05,.35,.75,.95];delegate:TahoeSlider{required property real modelData;required property int index;x:448.25;y:140.25+index*34;width:245;value:modelData}}
 }
 }
 property int moves:0
 function props(item){return {height:item.height,radius:item.radius,color:String(item.color),light:String(item.light),rim:item.rimStrength}}
 IpcHandler{target:'panelQA'
  function state():string{return JSON.stringify({widgets:qa.props(widgets),controls:qa.props(controls),value:slider.value,moves:qa.moves,handleWidth:slider.handle.width,handleHeight:slider.handle.height,shineStart:pointer.findChild(slider,'slider-handle-highlight').startX,shineEnd:pointer.findChild(slider,'slider-handle-highlight-end').x,curveRenderer:pointer.findChild(slider,'slider-handle-curves').rendererType,expectedRenderer:Shape.CurveRenderer,lowReady:low.children[0].status===Image.Ready,highReady:high.children[0].status===Image.Ready,lowSize:low.children[0].sourceSize.width,highSize:high.children[0].sourceSize.width})}
  function drag():void{pointer.mousePress(slider,slider.width*.2,slider.height/2);pointer.mouseMove(slider,slider.width*.8,slider.height/2,60);pointer.mouseRelease(slider,slider.width*.8,slider.height/2)}
  function press():void{pointer.mousePress(slider,slider.width*.51,slider.height/2)}
  function release():void{pointer.mouseRelease(slider,slider.width*.51,slider.height/2)}
  function hover():void{pointer.mouseMove(widgets,30,14)}
  function focus():void{slider.forceActiveFocus(Qt.TabFocusReason)}
  function capture(path:string):void{scene.grabToImage(result=>result.saveToFile(path))}
 }
}'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--environment',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--scale',default='1');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='qi-panel-material-') as directory:
  root=Path(directory);runtime=root/'runtime';runtime.mkdir(mode=0o700);app=root/'app';app.mkdir()
  for item in a.source.iterdir():
   if item.name!='shell.qml':(app/item.name).symlink_to(item)
  (app/'comparison').mkdir();(app/'comparison/qmldir').write_text('BeforeSlider BeforeSlider.qml\nFlatBackdrop FlatBackdrop.qml\n');(app/'comparison/FlatBackdrop.qml').write_text((Path(__file__).parent/'fixtures/FlatBackdrop.qml').read_text());(app/'comparison/BeforeSlider.qml').write_text((a.baseline/'components/TahoeSlider.qml').read_text())
  (app/'shell.qml').write_text(QML)
  env=dict(os.environ,**json.loads(a.environment.read_text()));env.update(HOME=directory,XDG_RUNTIME_DIR=str(runtime),XDG_CONFIG_HOME=directory+'/config',XDG_CACHE_HOME=directory+'/cache',XDG_STATE_HOME=directory+'/state',XDG_DATA_HOME=directory+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_QPA_PLATFORM='wayland',QT_SCALE_FACTOR=a.scale,QT_QPA_PLATFORMTHEME='',WLR_BACKENDS='headless',WLR_RENDERER='gles2',WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128',WLR_LIBINPUT_NO_DEVICES='1')
  for key in ['DISPLAY','WAYLAND_DISPLAY','SWAYSOCK','HYPRLAND_INSTANCE_SIGNATURE']:env.pop(key,None)
  (root/'sway.conf').write_text(f'output * mode {round(1000*float(a.scale))}x{round(500*float(a.scale))}\n')
  processes=[]
  with (a.output/'runtime.log').open('w') as log:
   try:
    sway=subprocess.Popen(['sway','-c',str(root/'sway.conf')],env=env,stdout=log,stderr=log);processes.append(sway)
    end=time.monotonic()+12
    while time.monotonic()<end:
     sockets=[x for x in runtime.glob('wayland-*')if x.is_socket()]
     if sockets:break
     assert sway.poll() is None;time.sleep(.05)
    assert sockets;env['WAYLAND_DISPLAY']=sockets[0].name;qs=env['QUICKINTOSH_TEST_QS']
    proc=subprocess.Popen([qs,'-p',str(app)],env=env,stdout=log,stderr=log);processes.append(proc)
    def ipc(method,*values):return subprocess.check_output([qs,'-p',str(app),'ipc','call','panelQA',method,*map(str,values)],env=env,text=True,stderr=subprocess.DEVNULL,timeout=5)
    end=time.monotonic()+20;state=None
    while time.monotonic()<end:
     assert proc.poll() is None,(a.output/'runtime.log').read_text()[-3500:]
     try:
      state=json.loads(ipc('state'))
      if state['lowReady'] and state['highReady']:break
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.1)
    assert state and state['lowReady'] and state['highReady'],state
    assert state['widgets']==state['controls'],state
    time.sleep(.4)
    for phase in ['normal','hover','focus','pressed']:
     if phase=='hover':ipc('hover')
     if phase=='focus':ipc('focus')
     if phase=='pressed':ipc('press')
     time.sleep(.25);target=a.output/(phase+'.png');target.unlink(missing_ok=True);ipc('capture',target)
     end=time.monotonic()+4
     while time.monotonic()<end:
      try:
       with Image.open(target) as ready:ready.load()
       break
      except (OSError,ValueError):time.sleep(.03)
     assert target.exists()
     current=json.loads(ipc('state'))
     assert current['curveRenderer']==current['expectedRenderer'],current
     expected=(31,21) if phase=='pressed' else (26,18)
     assert abs(current['handleWidth']-expected[0])<.1 and abs(current['handleHeight']-expected[1])<.1,current
     # The full one-pixel shine (including round caps) must stay inside the
     # pill's curved silhouette, including while the pressed handle is larger.
     radius=current['handleHeight']/2
     for x in [current['shineStart']-.5,current['shineEnd']+.5]:
      for y in [1.,2.]:
       center=max(radius,min(current['handleWidth']-radius,x))
       assert (x-center)**2+(y-radius)**2 <= radius**2,(phase,current,x,y)
     with Image.open(target) as image:
      image=image.convert('RGB');factor=image.width/760
      def band(x):return image.crop(tuple(round(v*factor)for v in (x+9,32,x+151,36)))
      after=ImageStat.Stat(ImageChops.difference(band(408),band(580))).mean
      before=ImageStat.Stat(ImageChops.difference(band(32),band(204))).mean
      assert max(after)<2,(phase,after)
      assert max(before)>5,(phase,before)
    ipc('release');ipc('drag');state=json.loads(ipc('state'));assert state['moves']>0 and .75<state['value']<.9,state
    assert state['lowSize']>=32*float(a.scale),state
    (a.output/'result.json').write_text(json.dumps(state,indent=2))
    text=(a.output/'runtime.log').read_text()
    assert not any(issue in text for issue in ['ReferenceError:','TypeError:','Binding loop','Cannot assign','Unable to assign']),text[-3500:]
    print('PASS shared edit material, high-DPI PNGs and real slider drag at',a.scale)
   finally:
    for proc in reversed(processes):
     if proc.poll() is None:proc.terminate();proc.wait(timeout=5)

if __name__=='__main__':main()
