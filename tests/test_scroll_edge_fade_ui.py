"""Compiled Command Center and Home catalog fades, including small edge offsets."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image,ImageChops

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['source','environment','output']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert e['XDG_RUNTIME_DIR'].startswith('/tmp/qi-i-');e.pop('DISPLAY',None)
 with tempfile.TemporaryDirectory(prefix='qi-scroll-edge-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item)
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',XDG_CACHE_HOME=tmp+'/cache',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.rosa.services
import "island-shelf" as Shelf
ShellRoot{
 TestCase{id:pointer;when:false;name:'ScrollEdgePointer'}
 property bool homeMode:false
 PanelWindow{id:win;anchors{top:true;left:true}implicitWidth:1000;implicitHeight:480;color:'#15252f'
  Shelf.WidgetLibrary{id:catalog;anchors.fill:parent;anchors.margins:22;visible:!homeMode}
  Shelf.HomeEditor{id:editor;anchors.fill:parent;anchors.margins:22;visible:homeMode}
 }
 function find(item,name){if(item.objectName===name)return item;for(const child of item.children || []){const hit=find(child,name);if(hit)return hit}return null}
 function viewport(){return find(homeMode ? editor:catalog,homeMode ? 'home-catalog-scroll':'command-grid')}
 function host(){return homeMode ? editor:catalog}
 function resetLayer(){const v=viewport();v.layer.enabled=Qt.binding(()=>v.visible && (homeMode ? v.contentWidth>v.width:v.contentHeight>v.height+.5))}
 IpcHandler{target:'scrollEdgeQA'
  function mode(home:bool):void{homeMode=home;ShelfState.editing=home;catalog.search='';resetLayer()}
  function state():string{const v=viewport(),p=v.mapToItem(host(),0,0),axis=homeMode ? v.width:v.height,offset=homeMode ? v.contentX-v.originX:v.contentY-v.originY,overflow=homeMode ? v.contentWidth-v.width:v.contentHeight-v.height,zone=Math.max(1,Math.min(32,axis*.2));return JSON.stringify({ready:ShelfState.ready,home:homeMode,x:p.x,y:p.y,width:v.width,height:v.height,hostWidth:host().width,hostHeight:host().height,offset:offset,overflow:overflow,zone:zone,leading:homeMode ? Math.max(0,Math.min(1,offset/zone)):v.fadeLeading,trailing:homeMode ? Math.max(0,Math.min(1,(overflow-offset)/zone)):v.fadeTrailing,layer:v.layer.enabled})}
  function scroll(value:string):void{const v=viewport();if(homeMode)v.contentX=v.originX+Number(value);else v.contentY=v.originY+Number(value)}
  function wheel(delta:int):void{const v=viewport();pointer.mouseMove(v,v.width/2,v.height/2);pointer.mouseWheel(v,v.width/2,v.height/2,0,delta,Qt.NoButton,Qt.NoModifier)}
  function raster(path:string,soft:bool):void{viewport().layer.enabled=soft;Qt.callLater(()=>host().grabToImage(result=>result.saveToFile(path)))}
  function restore():void{resetLayer()}
  function search(value:string):void{catalog.search=value}
 }
}''')
  qs=e['QUICKINTOSH_TEST_QS'];log=a.output/'qml.log';records=[];app=None
  try:
   with log.open('w') as f:app=subprocess.Popen([qs,'-p',tmp],env=e,stdout=f,stderr=f)
   def ipc(*args):return subprocess.check_output([qs,'-p',tmp,'ipc','call','scrollEdgeQA',*args],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def state():return json.loads(ipc('state'))
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,log.read_text()[-5000:]
     try:
      last=state()
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.08)
    raise AssertionError(last)
   def raster(label,soft):
    path=a.output/(label+'.png');path.unlink(missing_ok=True);ipc('raster',str(path),str(soft).lower());end=time.monotonic()+5
    while time.monotonic()<end:
     try:
      im=Image.open(path).convert('RGBA');s=state();rx=im.width/s['hostWidth'];ry=im.height/s['hostHeight'];return im.crop(tuple(round(v) for v in [s['x']*rx,s['y']*ry,(s['x']+s['width'])*rx,(s['y']+s['height'])*ry]))
     except (OSError,ValueError):time.sleep(.05)
    raise AssertionError(label)
   wait(lambda s:s['ready'])
   for mode in ['command','home']:
    ipc('mode',str(mode=='home').lower());s=wait(lambda s:s['overflow']>100 and s['layer']);vertical=mode=='command'
    for offset in [0,.25,.5,1,8,16,32]:
     ipc('scroll',str(offset));time.sleep(.1);s=state();assert abs(s['leading']-min(1,max(0,s['offset']/s['zone'])))<.001,s;records.append(dict(case=mode+'-offset',**s))
    ipc('scroll','120');time.sleep(.15);hard=raster(mode+'-hard',False);soft=raster(mode+'-soft',True);assert hard.size==soft.size
    size=soft.height if vertical else soft.width
    edge=[soft.getpixel((x,0))[3] for x in range(soft.width)] if vertical else [soft.getpixel((0,y))[3] for y in range(soft.height)]
    assert max(edge)<=5,(mode,max(edge))
    scale=size/(s['height'] if vertical else s['width']);margin=round(38*scale)
    box=(0,margin,soft.width,soft.height-margin) if vertical else (margin,0,soft.width-margin,soft.height)
    diff=ImageChops.difference(hard,soft).crop(box);assert max(diff.getextrema()[3])<=3,(mode,diff.getextrema())
    assert ImageChops.difference(hard,soft).getbbox(),mode
    hard.save(a.output/(mode+'-hard-crop.png'));soft.save(a.output/(mode+'-soft-crop.png'))
    ipc('restore');ipc('scroll','0');time.sleep(.1);s=state();assert s['leading']==0 and s['trailing']>0,s
    ipc('wheel','-120');wait(lambda s:s['offset']>0)
    s=state();ipc('scroll',str(s['overflow']));time.sleep(.15);s=state();assert abs(s['offset']-s['overflow'])<1 and s['trailing']<.04,s;records.append(dict(case=mode+'-end',**s));raster(mode+'-end',True)
   ipc('mode','false');ipc('search','Calculator');s=wait(lambda s:s['overflow']<=0 and not s['layer']);records.append(dict(case='no-overflow',**s))
   for term in ['TypeError','ReferenceError','Binding loop','Failed to load configuration','Cannot assign','Failed to build graphics pipeline','Failed to link shader']:assert term not in log.read_text(),log.read_text()[-6000:]
   (a.output/'result.json').write_text(json.dumps(records,indent=2));print('PASS compiled vertical Command Center and horizontal Home fades: continuous 0..32 offsets, actual edge alpha, unchanged center, native wheel, endpoints, no-overflow disabled')
  finally:
   if app and app.poll() is None:app.terminate();app.wait(timeout=5)

if __name__=='__main__':main()
