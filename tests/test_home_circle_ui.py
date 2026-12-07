"""Measure the real output-button hover mask at normal and enlarged Qt scale."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time,math
from PIL import Image,ImageChops

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--environment',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--target',choices=['output','queue','focus','reset'],default='output');a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);base=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(base['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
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
import qs.services
import qs.rosa.services
import qs.rosa.overlays
ShellRoot{
 TestCase{id:pointer;when:false;name:'OutputCirclePointer'}
 IslandDashboard{id:window;output:Quickshell.screens[0];visible:true;expanded:true;entered:true}
 Component.onCompleted:{IslandConfig.setStyle('shelfSlot3','focus')}
 readonly property var media:findMedia(window.contentItem)
 function resolveButton(){if(targetName==='focus' || targetName==='reset')return findFocus(window.contentItem);return find(window.contentItem,targetName==='queue' ? 'player-queue-button':'player-output-button')}
 property string targetName:'@TARGET@'
 function findFocus(item){if(item.accessibleLabel!==undefined && ((targetName==='focus' && ['Start timer','Pause timer'].includes(item.accessibleLabel)) || (targetName==='reset' && item.accessibleLabel==='Reset timer')))return item;for(const child of item.children || []){const hit=findFocus(child);if(hit)return hit}return null}
 function findMedia(item){if(item.qaLayout!==undefined)return item;for(const child of item.children || []){const hit=findMedia(child);if(hit)return hit}return null}

 function glyph(item){if(item.asset==='laptop-reference')return item;for(const child of item.children || []){const hit=glyph(child);if(hit)return hit}return null}
 function findOwner(item){let current=item.parent;while(current && current.objectName!=='shelf-focus')current=current.parent;return current}
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
 IpcHandler{target:'circleQA'
  function prepare():void{IslandConfig.setStyle('shelfSlot3','focus')}
  function state():string{const target=resolveButton(),point=target.mapToItem(window.contentItem,0,0),owner=targetName==='focus' || targetName==='reset' ? findOwner(target):media,local=target.mapToItem(owner,0,0);const button=target;return JSON.stringify({width:button.width,height:button.height,radius:button.radius,aa:button.antialiasing,x:point.x,y:point.y,localY:local.y,mediaHeight:owner.height,windowWidth:window.width,windowHeight:window.height})}
  function glyphPixels(path:string):void{const icon=glyph(resolveButton());if(icon)icon.grabToImage(result=>result.saveToFile(path))}
  function interaction(mode:string):void{const target=resolveButton();const button=target;if(mode==='idle')pointer.mouseMove(window.contentItem,1,1);else if(mode==='hover')pointer.mouseMove(button,button.width/2,button.height/2);else if(mode==='pressed')pointer.mousePress(button,button.width/2,button.height/2,Qt.LeftButton);else if(mode==='focus')button.forceActiveFocus(Qt.TabFocusReason)}
 }
}'''.replace('@TARGET@',a.target))
   e=dict(base,HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_DATA_HOME=tmp+'/data',XDG_STATE_HOME=tmp+'/state',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',QT_SCALE_FACTOR=scale);e.pop('DISPLAY',None)
   with (output/'qml.log').open('w') as f:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=f,stderr=f)
   try:
    def ipc(*args):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','circleQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
    end=time.monotonic()+20
    while True:
     assert app.poll() is None,(output/'qml.log').read_text()[-3500:]
     try:
      ipc('prepare');state=json.loads(ipc('state'));(output/'precheck-geometry.json').write_text(json.dumps(state,indent=2));break
     except (subprocess.SubprocessError,ValueError):pass
     assert time.monotonic()<end;time.sleep(.1)
    assert state['width']==state['height'] and state['radius']==state['width']/2 and state['aa'],state
    assert state['localY']>=0 and state['localY']+state['height']<=state['mediaHeight']-2,state
    time.sleep(.6)
    layers=json.loads(subprocess.check_output(['hyprctl','layers','-j'],env=e,text=True));layer=next(item for monitor in layers.values() for entries in monitor['levels'].values() for item in entries if item.get('namespace')=='quickintosh-island-dashboard');factor=layer['w']/state['windowWidth'];x=round(layer['x']+state['x']*factor);y=round(layer['y']+state['y']*factor);size=round(state['width']*factor);padding=max(4,round(4*factor));x-=padding;y-=padding;size+=2*padding
    for mode in ['idle','hover','focus','pressed']:
     ipc('interaction',mode);time.sleep(.15);shot=output/(mode+'.png');subprocess.run(['grim',str(shot)],env=e,check=True,timeout=10);Image.open(shot).crop((x,y,x+size,y+size)).save(output/(mode+'-button.png'))
    # grabToImage pixel coverage can be phased by half a logical pixel.
    if a.target=='output':
     ipc('glyphPixels',str(output/'output-glyph.png'));time.sleep(.15);glyph=Image.open(output/'output-glyph.png').convert('RGBA');alpha=glyph.getchannel('A');data=list(alpha.get_flattened_data());mass=sum(data);center=[sum((i%glyph.width+.5)*v for i,v in enumerate(data))/mass,sum((i//glyph.width+.5)*v for i,v in enumerate(data))/mass];(output/'glyph-center.json').write_text(json.dumps(dict(center=center,expected=[glyph.width/2,glyph.height/2])));assert abs(center[0]-glyph.width/2)<=.55*float(scale) and abs(center[1]-glyph.height/2)<=.55*float(scale),(scale,center,glyph.size)
    before=Image.open(output/'idle-button.png').convert('RGB');after=Image.open(output/'hover-button.png').convert('RGB');difference=ImageChops.difference(before,after);mask=difference.convert('L').point(lambda value:255 if value>4 else 0);
    if a.target=='focus':
     mask=after.point(lambda value:value).convert('RGB');mask=Image.frombytes('L',after.size,bytes(255 if abs(r-89)<6 and abs(g-58)<6 and abs(b-10)<6 else 0 for r,g,b in after.get_flattened_data()))
    box=mask.getbbox();assert box and abs((box[2]-box[0])-(box[3]-box[1]))<=2,(scale,box);assert abs(box[1]-padding)<=2 and abs(box[3]-(size-padding))<=2,(scale,box,size)
    # Symmetry of the hover's silhouette catches a flattened lower edge.
    top=[sum(mask.getpixel((col,row))>0 for col in range(size)) for row in range(size)]
    diameter=box[2]-box[0]
    assert top[box[1]]<=diameter*.5 and top[box[3]-1]<=diameter*.5,(scale,box,top)
    # Fractional device scale also produces fractional pixel coverage at the
    # top/bottom tangents. Fit subpixel phase rather than rounding it to a row;
    # otherwise a correct circle at 150% can fail at its narrow first two rows.
    def coverage(position):
     lower=math.floor(position);fraction=position-lower
     if lower<0 or lower+1>=size:return None
     return top[lower]*(1-fraction)+top[lower+1]*fraction
    errors=[]
    for shift in [i/4 for i in range(-4,5)]:
     pairs=[abs(top[box[1]+i]-value) for i in range(1,max(2,diameter//5)) if (value:=coverage(box[3]-1-i+shift)) is not None]
     errors.append(max(pairs))
    assert min(errors)<=max(4,round(factor*3)),(scale,box,errors,top)
    (output/'geometry.json').write_text(json.dumps(dict(state,physicalFactor=factor,hoverBounds=box),indent=2)+'\n')
   finally:
    if app.poll() is None:app.terminate();app.wait(timeout=5)
 print('PASS actual Home '+a.target+' square/circle, clip clearance, symmetric pixels at Qt scales1/1.5/2 and hover/focus/pressed states')
if __name__=='__main__':main()
