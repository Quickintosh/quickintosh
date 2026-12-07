"""Measure the real output-button hover mask at normal and enlarged Qt scale."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time,math
from PIL import Image,ImageChops

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);base=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(base['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 for scale in ['1','1.5','2']:
  output=a.output/scale;output.mkdir(exist_ok=True)
  with tempfile.TemporaryDirectory(prefix='qi-review-circle-') as tmp:
   root=Path(tmp)
   for item in a.source.iterdir():
    if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
   (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
import 'island-shelf'
ShellRoot{
 TestCase{id:pointer;when:false;name:'OutputCirclePointer'}
 PanelWindow{id:window;anchors.top:true;margins.top:160;implicitWidth:420;implicitHeight:220;color:'#101018';WlrLayershell.namespace:'qi-output-circle-review';exclusionMode:ExclusionMode.Ignore
  ShelfMedia{id:media;anchors.fill:parent;anchors.margins:22;inlineActions:true;demo:({media:{title:'Private media review',artist:'Fixture',length:200,progress:.3,playing:false}})}
 }
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
 IpcHandler{target:'circleQA'
  function state():string{const button=find(window.contentItem,'player-output-button'),point=button.mapToItem(window.contentItem,0,0),local=button.mapToItem(media,0,0);return JSON.stringify({width:button.width,height:button.height,radius:button.radius,aa:button.antialiasing,x:point.x,y:point.y,localY:local.y,mediaHeight:media.height,windowWidth:window.width,windowHeight:window.height})}
  function interaction(mode:string):void{const button=find(window.contentItem,'player-output-button');if(mode==='idle')pointer.mouseMove(window.contentItem,1,1);else if(mode==='hover')pointer.mouseMove(button,button.width/2,button.height/2);else if(mode==='pressed')pointer.mousePress(button,button.width/2,button.height/2,Qt.LeftButton);else if(mode==='focus')button.forceActiveFocus(Qt.TabFocusReason)}
 }
}''')
   e=dict(base,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_SCALE_FACTOR=scale);e.pop('DISPLAY',None)
   with (output/'qml.log').open('w') as f:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f)
   try:
    def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','circleQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
    end=time.monotonic()+20
    while True:
     assert app.poll() is None,(output/'qml.log').read_text()[-3500:]
     try:state=json.loads(ipc('state'));break
     except (subprocess.SubprocessError,ValueError):pass
     assert time.monotonic()<end;time.sleep(.1)
    assert state['width']==state['height']==40 and state['radius']==20 and state['aa'],state
    assert state['localY']>=0 and state['localY']+40<=state['mediaHeight']+.5,state
    time.sleep(.6)
    layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=e,text=True));layer=next(item for monitor in layers.values() for entries in monitor['levels'].values() for item in entries if item.get('namespace')=='qi-output-circle-review');factor=layer['w']/state['windowWidth'];x=round(layer['x']+state['x']*factor);y=round(layer['y']+state['y']*factor);size=round(40*factor)
    for mode in ['idle','hover','focus','pressed']:
     ipc('interaction',mode);time.sleep(.15);shot=output/(mode+'.png');subprocess.run(['grim',str(shot)],env=e,check=True,timeout=10);Image.open(shot).crop((x,y,x+size,y+size)).save(output/(mode+'-button.png'))
    before=Image.open(output/'idle-button.png').convert('RGB');after=Image.open(output/'hover-button.png').convert('RGB');difference=ImageChops.difference(before,after);mask=difference.convert('L').point(lambda value:255 if value>4 else 0);box=mask.getbbox();assert box and abs((box[2]-box[0])-(box[3]-box[1]))<=2,(scale,box);assert box[1]<=2 and box[3]>=size-2,(scale,box,size)
    # Symmetry of the hover's silhouette catches a flattened lower edge.
    top=[sum(mask.getpixel((col,row))>0 for col in range(size)) for row in range(size)]
    assert max(abs(top[i]-top[-i-1]) for i in range(max(1,size//4)))<=max(3,round(factor*2)),(scale,top)
    (output/'geometry.json').write_text(json.dumps(dict(state,physicalFactor=factor,hoverBounds=box),indent=2)+'\n')
   finally:
    if app.poll() is None:app.terminate();app.wait(timeout=5)
 print('PASS square40 radius20, full bounds and symmetric rendered hover at Qt scales1/1.5/2, focus/pressed captures')
if __name__=='__main__':main()
