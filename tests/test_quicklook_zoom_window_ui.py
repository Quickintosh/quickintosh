"""Actual image-viewer Ctrl+wheel anchoring, footer synchronization and scrollbars."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile,time
from PIL import Image


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['environment','source','output']:p.add_argument('--'+key,type=Path,required=True)
 p.add_argument('--qt-input',type=Path);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True);e=dict(os.environ,**json.loads(a.environment.read_text()));assert Path(e['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
 with tempfile.TemporaryDirectory(prefix='qi-zoom-window-') as tmp:
  root=Path(tmp)
  for item in a.source.iterdir():
   if item.name!='shell.qml':(root/item.name).symlink_to(item,target_is_directory=item.is_dir())
  picture=root/'private-pattern.png';im=Image.new('RGB',(1200,900));im.putdata([(int(x*255/1199),int(y*255/899),int((x+y)*255/2098)) for y in range(900) for x in range(1200)]);im.save(picture)
  (root/'shell.qml').write_text('''import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import qs.services
import qs.quicklook
ShellRoot {
 TestCase{id:pointer;when:false;name:'QuickLookZoomPointer'}
 QuickLookWindow{id:preview}
 function named(item,name){if(!item)return null;if(item.objectName===name)return item;for(const child of item.children || []){const hit=named(child,name);if(hit)return hit}return null}
 function viewport(){return named(preview.contentItem,'quicklook-image-scroll')}
 function scrollbar(name){const bar=named(preview.contentItem,name);return {visible:bar.visible,size:bar.size,position:bar.position,width:bar.width,height:bar.height}}
 IpcHandler{target:'zoomWindowQA'
  function open():void{QuickLookState.data={name:'private-pattern.png',path:'@PICTURE@',url:'file://@PICTURE@',preview:'file://@PICTURE@',kind:'image',mime:'image/png'};QuickLookState.opened=true}
  function state():string{const view=viewport(),label=named(preview.contentItem,'quicklook-zoom-label');return JSON.stringify({visible:preview.visible,ready:preview.readyToPresent,zoom:preview.zoom,width:preview.width,height:preview.height,label:label?.text,labelSize:label?.font.pixelSize,scroll:view ? {x:view.contentX,y:view.contentY,width:view.width,height:view.height,contentWidth:view.contentWidth,contentHeight:view.contentHeight,vertical:scrollbar('quicklook-image-vertical-scroll'),horizontal:scrollbar('quicklook-image-horizontal-scroll')}:null})}
  function rotate():void{preview.angle-=90}
  function imageBounds():string{
   const v=viewport(),i=v.contentItem.children[0]
   return JSON.stringify([i.x,i.y,i.width,i.height,v.width,v.height])
  }
  function point():string{const view=viewport(),p=view.mapToItem(preview.contentItem,view.width*.7,view.height*.3);return JSON.stringify({x:p.x,y:p.y})}
  function wheel(delta:int,control:bool):void{const view=viewport();pointer.mouseMove(view,view.width*.7,view.height*.3);pointer.mouseWheel(view,view.width*.7,view.height*.3,0,delta,Qt.NoButton,control ? Qt.ControlModifier:Qt.NoModifier)}
  function click(name:string):void{const item=named(preview.contentItem,name);pointer.mouseClick(item,item.width/2,item.height/2,Qt.LeftButton)}
  function dragScroll(horizontal:bool):void{const bar=named(preview.contentItem,horizontal ? 'quicklook-image-horizontal-scroll':'quicklook-image-vertical-scroll'),thumb=bar.contentItem,p=thumb.mapToItem(bar,thumb.width/2,thumb.height/2);pointer.mousePress(bar,p.x,p.y,Qt.LeftButton);pointer.mouseMove(bar,p.x+(horizontal ? 30:0),p.y+(horizontal ? 0:30),80);pointer.mouseRelease(bar,p.x+(horizontal ? 30:0),p.y+(horizontal ? 0:30),Qt.LeftButton)}
 }
}'''.replace('@PICTURE@',str(picture)))
  if a.qt_input:
   qml=root/'shell.qml';text=qml.read_text().replace('import QtTest','import QtTest\nimport QuickintoshTestInput 1.0').replace(' TestCase{id:pointer;', ' WheelInput{id:deviceInput}\n TestCase{id:pointer;').replace('  function point():string', '  function typedWheel(touchpad:bool,control:bool,delta:int):void{const view=viewport();deviceInput.send(view,view.width*.7,view.height*.3,delta,control,touchpad)}\n  function point():string');qml.write_text(text);e['QML_IMPORT_PATH']=str(a.qt_input)+':'+e.get('QML_IMPORT_PATH','')
  e.update(HOME=tmp,XDG_CONFIG_HOME=tmp+'/config',XDG_CACHE_HOME=tmp+'/cache',XDG_STATE_HOME=tmp+'/state',XDG_DATA_HOME=tmp+'/data',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent');e.pop('DISPLAY',None)
  logpath=a.output/'qml.log';records=[]
  with logpath.open('w') as log:app=subprocess.Popen([e['QUICKINTOSH_TEST_QS'],'--no-duplicate','-p',tmp],env=e,stdout=log,stderr=log)
  try:
   def ipc(*values):return subprocess.check_output([e['QUICKINTOSH_TEST_QS'],'-p',tmp,'ipc','call','zoomWindowQA',*values],env=e,text=True,stderr=subprocess.DEVNULL,timeout=5)
   def wait(predicate):
    end=time.monotonic()+20;last={}
    while time.monotonic()<end:
     assert app.poll() is None,logpath.read_text()[-4000:]
     try:
      last=json.loads(ipc('state'))
      if predicate(last):return last
     except (ValueError,subprocess.SubprocessError):pass
     time.sleep(.08)
    raise AssertionError(last)
   def capture(name):
    state=json.loads(ipc('state'));records.append(dict(name=name,**state));subprocess.run(['grim',str(a.output/(name+'.png'))],env=e,check=True,timeout=10)
   wait(lambda s:True);ipc('open');wait(lambda s:s['visible'] and s['ready'] and s['scroll']);time.sleep(.5)
   clients=json.loads(subprocess.check_output(['hyprctl','clients','-j'],env=e,text=True));client=next(c for c in clients if c['title'].startswith('Quickintosh Quick Look'))
   selector=json.dumps('address:'+client['address']);subprocess.run(['hyprctl','eval','hl.dispatch(hl.dsp.window.float({action="enable",window='+selector+'}));hl.dispatch(hl.dsp.window.resize({x=880,y=650,window='+selector+'}))'],env=e,check=True,stdout=subprocess.DEVNULL);time.sleep(.6);before=json.loads(ipc('state'));capture('initial')
   ipc('wheel','120','true');state=wait(lambda s:s['zoom']>1);v=state['scroll'];assert abs(v['x']-v['width']*.7*(state['zoom']-1))<1 and abs(v['y']-v['height']*.3*(state['zoom']-1))<1,state
   assert state['label']==str(round(state['zoom']*100))+'%' and state['width']==before['width'] and state['height']==before['height'] and state['labelSize']==before['labelSize'],state;capture('cursor-anchored-zoom')
   ipc('wheel','-120','true');state=wait(lambda s:abs(s['zoom']-1)<.001);assert abs(state['scroll']['x'])<1 and abs(state['scroll']['y'])<1,state
   ipc('click','quicklook-zoom-in');state=wait(lambda s:s['zoom']==1.25 and s['label']=='125%');ipc('click','quicklook-zoom-out');wait(lambda s:s['zoom']==1 and s['label']=='100%')
   for _ in range(8):ipc('click','quicklook-zoom-in')
   state=wait(lambda s:s['zoom']==3);v=state['scroll'];assert v['vertical']['visible'] and v['horizontal']['visible'] and v['vertical']['size']<1 and v['horizontal']['size']<1,state
   ipc('wheel','-120','false');state=wait(lambda s:s['scroll']['y']>v['y']);assert state['zoom']==3 and state['label']=='300%',state;time.sleep(.5)
   before_drag=json.loads(ipc('state'));ipc('dragScroll','true');state=wait(lambda s:s['scroll']['x']>before_drag['scroll']['x']);ipc('dragScroll','false');state=wait(lambda s:s['scroll']['y']>before_drag['scroll']['y']);capture('overflow-scrollbars')
   assert state['zoom']==3 and state['width']==before['width'] and state['height']==before['height'],state
   if a.qt_input:
    for touchpad in [False,True]:
     old=json.loads(ipc('state'));ipc('typedWheel',str(touchpad).lower(),'true','15' if touchpad else '120');state=wait(lambda s:s['zoom']>old['zoom']);assert state['width']==before['width'] and state['label']==str(round(state['zoom']*100))+'%',state;capture('qt-'+('touchpad' if touchpad else 'mouse')+'-ctrl-zoom')
    old=json.loads(ipc('state'));ipc('typedWheel','true','false','-30');state=wait(lambda s:s['scroll']['y']>old['scroll']['y']);assert state['zoom']==old['zoom'],state;capture('qt-touchpad-plain-scroll')
   ipc('wheel','20000','true');wait(lambda s:s['zoom']==5 and s['label']=='500%');ipc('wheel','-20000','true');state=wait(lambda s:s['zoom']==.25 and s['label']=='25%');assert state['width']==before['width'] and state['height']==before['height'],state;capture('zoom-limits')
   # At minimum zoom the content area is smaller than its viewport.
   for turned in (False,True):
    if turned:ipc('rotate')
    x,y,w,h,vw,vh=json.loads(ipc('imageBounds'))
    assert abs(2*x+w-vw)<1 and abs(2*y+h-vh)<1,(x,y,w,h,vw,vh)
    assert abs(w-(vh if turned else vw)*.25)<1
    assert abs(h-(vw if turned else vh)*.25)<1
   capture('rotated-minimum-zoom')
   (a.output/'states.json').write_text(json.dumps(records,indent=2)+'\n')
   for term in ['ReferenceError','TypeError','Binding loop','Failed to load configuration']:assert term not in logpath.read_text(),logpath.read_text()[-4000:]
   print('PASS actual Quick Look cursor-anchored Ctrl+wheel, reverse zoom, +/-/percent sync, plain wheel scrolling, two real scrollbar drags, stable window/font dimensions')
  finally:
   if app.poll() is None:app.terminate();app.wait(timeout=5)
if __name__=='__main__':main()
